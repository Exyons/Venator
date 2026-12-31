#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Tests the parts of cli/venator that the interface needs, on made-up files.

    python3 tests/cli.py
"""
import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
CLI = pathlib.Path(__file__).resolve().parents[2] / "cli" / "venator"
loader = importlib.machinery.SourceFileLoader("venator_cli", str(CLI))
venator = importlib.util.module_from_spec(importlib.util.spec_from_loader("venator_cli", loader))
loader.exec_module(venator)


def run(*args):
    """Exit status, and everything that was printed."""
    out = io.StringIO()
    with mock.patch.object(sys, "argv", ["venator", *args]), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            venator.main()
            code = 0
        except SystemExit as e:
            code = e.code or 0
    return code, out.getvalue()


class Calibrate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = pathlib.Path(tmp.name)
        self.ours, self.bat = root / "battery0", root / "BAT1"
        self.ours.mkdir()
        self.bat.mkdir()
        self.mode = self.ours / "calibration_mode"
        self.mode.write_text("0\n")
        for name, value in (("VENATOR_BATTERY_DIR", self.ours),
                            ("_find_battery", lambda: self.bat),
                            ("_on_ac_power", lambda: self.ac)):
            p = mock.patch.object(venator, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.ac = True

    def test_on_off_and_show(self):
        self.assertEqual(run("battery", "calibrate"), (0, "battery calibration: off\n"))
        code, said = run("battery", "calibrate", "on")
        self.assertEqual((code, self.mode.read_text()), (0, "1"))
        self.assertIn("battery calibration: on", said)
        self.assertEqual(run("battery", "calibrate", "off")[0], 0)
        self.assertEqual(self.mode.read_text(), "0")

    def test_needs_the_charger_to_start_only(self):
        self.ac = False
        code, said = run("battery", "calibrate", "on")
        self.assertEqual((code, self.mode.read_text()), (1, "0\n"))
        self.assertIn("charger", said)
        self.assertEqual(run("battery", "calibrate", "off")[0], 0)

    def test_unknown_charger_state_is_allowed(self):
        self.ac = None
        self.assertEqual(run("battery", "calibrate", "on")[0], 0)

    def test_mainline_driver(self):
        self.mode.unlink()
        other = self.bat / "calibration_mode"
        other.write_text("0\n")
        self.assertEqual(run("battery", "calibrate", "on")[0], 0)
        self.assertEqual(other.read_text(), "1")

    def test_missing_and_wrong(self):
        self.assertNotEqual(run("battery", "calibrate", "maybe")[0], 0)
        self.assertEqual(self.mode.read_text(), "0\n")
        self.mode.unlink()
        self.assertNotEqual(run("battery", "calibrate", "on")[0], 0)

    def test_firmware_that_ignores_it(self):
        with mock.patch.object(venator, "_read_first_line", lambda p: "0"):
            code, said = run("battery", "calibrate", "on")
        self.assertNotEqual(code, 0)
        self.assertIn("still", said)


class Interface(unittest.TestCase):
    """`venator tui`"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.program = pathlib.Path(tmp.name) / "venator-tui"
        self.exec = mock.Mock()
        self.places = venator._tui_programs
        for target, name, value in ((venator, "_tui_programs", lambda: [self.program]),
                                    (venator.os, "execve", self.exec)):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)

    def put(self, text):
        self.program.write_text(text)
        self.program.chmod(0o755)

    def test_starts(self):
        self.put("#!/bin/sh\n")
        run("tui")
        self.assertEqual(self.exec.call_args.args[:2], (self.program, [str(self.program)]))
        self.assertEqual(self.exec.call_args.args[2]["VENATOR_CLI"], str(CLI))

    def test_any_prefix(self):
        with mock.patch.object(venator, "__file__", "/opt/venator/bin/venator"):
            self.assertIn(pathlib.Path("/opt/venator/lib/venator/venator-tui"), self.places())

    def test_not_installed(self):
        code, said = run("tui")
        self.assertEqual((code, self.exec.called), (1, False))
        self.assertIn("isn't installed", said)
        self.assertIn("install.sh", said)

    def test_cannot_run_here(self):
        self.put("#!/bin/sh\necho needs GLIBC_2.34 >&2\nexit 1\n")
        code, said = run("tui")
        self.assertEqual((code, self.exec.called), (1, False))
        self.assertIn("GLIBC_2.34", said)
        self.assertIn("doesn't run here", said)


class Finished(Exception):
    pass


class Timeout(unittest.TestCase):
    """The keyboard must never go dark when no key press could wake it."""

    def loop(self, call, fds):
        clock = [0.0]

        def sleep(seconds):
            clock[0] += seconds
            if clock[0] > 60:
                raise Finished

        self.dark = 0
        frames = mock.Mock(FPS=1, render=lambda *_: bytes(venator.PERKEY_BYTES))

        def turn_off(_):
            self.dark += 1

        with mock.patch.multiple(
                venator, find_device=lambda: None, write_text_attr=mock.Mock(),
                write_bin_attr=mock.Mock(), commit=mock.Mock(), _turn_off=turn_off,
                KeyPresses=lambda: mock.MagicMock(**{"__bool__.return_value": bool(fds), "poll.return_value": (False, 0)}),
                find_animation=lambda n: n, load_animation=lambda _: frames, load_keymap=dict), \
                mock.patch.object(venator.time, "sleep", sleep), \
                mock.patch.object(venator.time, "monotonic", lambda: clock[0]), \
                contextlib.suppress(Finished):
            call()

    def test_static(self):
        self.loop(lambda: venator._loop_keepalive(10), [3])
        self.assertEqual(self.dark, 1)
        self.loop(lambda: venator._loop_keepalive(10), [])
        self.assertEqual(self.dark, 0)

    def test_animation(self):
        self.loop(lambda: venator._loop_animation("x", 100, 10), [3])
        self.assertEqual(self.dark, 1)
        self.loop(lambda: venator._loop_animation("x", 100, 10), [])
        self.assertEqual(self.dark, 0)


class Keys(unittest.TestCase):
    """The key presses that wake the keyboard after the timeout. Key remappers
    and hotkey programs take over the real keyboards, which are silent from
    then on, and pass everything on through virtual ones."""

    LETTERS = sum(1 << code for code in range(1, 60))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dev, self.about = pathlib.Path(tmp.name) / "dev", pathlib.Path(tmp.name) / "class"
        self.dev.mkdir()
        self.clock = 0.0
        for target, name, value in ((venator, "INPUT_DEV_DIR", self.dev), (venator, "INPUT_CLASS_DIR", self.about),
                                    (venator.time, "monotonic", lambda: self.clock)):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)

    def device(self, name, keys):
        """A pipe instead of a device; returns what presses a key on it."""
        folder = self.about / name / "device" / "capabilities"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "key").write_text(f"{keys >> 64:x} {keys & (1 << 64) - 1:x}\n")
        os.mkfifo(self.dev / name)
        return lambda code=30, value=1: self.send(name, code, value)

    def send(self, name, code, value):
        fd = os.open(self.dev / name, os.O_RDWR | os.O_NONBLOCK)
        self.addCleanup(os.close, fd)
        os.write(fd, struct.pack("<qqHHi", 0, 0, 1, code, value))

    def watch(self):
        keys = venator.KeyPresses()
        self.addCleanup(keys.close)
        return keys

    def test_virtual_keyboard(self):
        self.device("event3", self.LETTERS)
        virtual = self.device("event25", self.LETTERS)
        keys = self.watch()
        self.assertEqual(keys.poll(), (False, 0))
        virtual()
        self.assertEqual(keys.poll(), (True, 0))
        self.assertEqual(keys.poll(), (False, 0))

    def test_only_presses_count(self):
        press = self.device("event3", self.LETTERS)
        keys = self.watch()
        press(value=0)
        self.assertEqual(keys.poll(), (False, 0))
        press(venator._KEY_KBDILLUMUP)
        self.assertEqual(keys.poll(), (True, 1))

    def test_other_devices(self):
        mouse = self.device("event1", 1 << 0x110)
        keys = self.watch()
        self.assertFalse(keys)
        mouse(0x110)
        self.assertEqual(keys.poll(), (False, 0))

    def test_a_keyboard_that_appears_later(self):
        self.device("event3", self.LETTERS)
        keys = self.watch()
        later = self.device("event26", self.LETTERS)
        self.clock += 10
        keys.poll()
        later()
        self.assertEqual(keys.poll(), (True, 0))

    def test_a_keyboard_that_was_replaced(self):
        self.device("event3", self.LETTERS)
        keys = self.watch()
        with mock.patch.object(venator.select, "select", lambda r, *_: (r, [], [])), \
                mock.patch.object(venator.os, "read", side_effect=OSError(19, "No such device")):
            self.assertEqual(keys.poll(), (False, 0))
        self.assertFalse(keys)
        (self.dev / "event3").unlink()
        again = self.device("event3", self.LETTERS)
        self.clock += 10
        keys.poll()
        again()
        self.assertEqual(keys.poll(), (True, 0))


class Profiles(unittest.TestCase):
    """Loading a profile makes it the look that comes back at login, and
    after the keyboard timeout."""

    OLD = {"mode": "static", "color": "#ff0000", "brightness": "200", "effect_id": "1",
           "speed": "5", "direction": "right"}
    NEW = {"mode": "perkey", "color": "#00ff00", "brightness": "90", "effect_id": "2",
           "speed": "3", "direction": "left", "frame_hex": "0a" * venator.PERKEY_BYTES}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = pathlib.Path(tmp.name)
        self.sys, self.profiles = root / "sys", root / "profiles"
        self.kb, self.bar = self.sys / "keyboard0", self.sys / "lightbar0"
        for folder in (self.kb, self.bar, self.profiles):
            folder.mkdir(parents=True)
        for name, value in self.OLD.items():
            (self.kb / name).write_text(value + "\n")
        (self.kb / "frame").write_bytes(bytes(venator.PERKEY_BYTES))
        (self.kb / "apply").write_text("")
        for name, value in {"mode": "static", "brightness": "70", "speed": "5", "color": "0000ff", "set": ""}.items():
            (self.bar / name).write_text(value + "\n")
        self.put("default", {**self.OLD, "timeout": 5})
        self.put("mine", self.NEW)
        self.worker = []

        def start(kind):
            # The worker reads the login profile, so it has to be ready.
            return lambda *args: self.worker.append((kind, *args, self.saved()["mode"]))

        p = mock.patch.multiple(
            venator, SYSFS_ROOT=self.sys, VENATOR_LIGHTBAR_DIR=self.bar, PROFILE_DIR=self.profiles,
            BG_PID_FILE=root / "background.pid",    # not the one that may be running here
            stop_background=mock.Mock(), _apply_power_policy=mock.Mock(),
            start_keepalive=start("timeout"), start_animator=start("animation"))
        p.start()
        self.addCleanup(p.stop)

    def put(self, name, snap):
        (self.profiles / f"{name}.json").write_text(json.dumps(snap))

    def saved(self):
        return json.loads((self.profiles / "default.json").read_text())

    def load(self, *args):
        code, said = run("profile", "load", *args)
        self.assertEqual(code, 0, said)

    def test_comes_back_at_login(self):
        self.load("mine")
        saved = self.saved()
        self.assertEqual({k: saved[k] for k in self.NEW}, self.NEW)
        # The profile says nothing about the lightbar, so that stays.
        self.assertEqual(saved["lightbar"]["color"], "0000ff")

    def test_timeout(self):
        self.load("mine", "--timeout", "10")
        self.assertEqual(self.saved()["timeout"], 10)
        self.assertEqual(self.worker, [("timeout", 10, "perkey")])

    def test_own_timeout(self):
        self.put("mine", {**self.NEW, "timeout": 20})
        self.load("mine")
        self.assertEqual((self.saved()["timeout"], self.worker[0][1]), (20, 20))
        self.load("mine", "--timeout", "0")
        self.assertEqual((self.saved()["timeout"], self.worker[1][1]), (0, 0))

    def test_animation(self):
        self.put("mine", {"mode": "perkey", "brightness": "90", "animation_name": "comet"})
        self.load("mine", "--timeout", "10")
        saved = self.saved()
        self.assertEqual((saved["animation_name"], saved["mode"], saved["timeout"]), ("comet", "perkey", 10))
        self.assertEqual(self.worker, [("animation", "comet", 90, 10, "perkey")])

    def test_login_changes_nothing(self):
        before = (self.profiles / "default.json").read_bytes()
        self.load("default")
        self.assertEqual((self.profiles / "default.json").read_bytes(), before)
        self.assertEqual(self.worker, [("timeout", 5, "static")])

    def test_failure_keeps_the_old_one(self):
        before = (self.profiles / "default.json").read_bytes()
        (self.kb / "apply").unlink()
        self.assertEqual(run("profile", "load", "mine")[0], 1)
        self.assertEqual((self.profiles / "default.json").read_bytes(), before)

    def test_without_a_keyboard(self):
        for f in self.kb.iterdir():
            f.unlink()
        self.kb.rmdir()
        self.put("mine", {**self.NEW, "lightbar": {"mode": "static", "color": "00ff00"}})
        self.load("mine")
        self.assertEqual(self.saved()["color"], "#ff0000")

    def darken(self, kind):
        """The timeout has turned the light off, and a worker waits for a key."""
        worker = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "_run-loop", *kind])
        self.addCleanup(worker.wait)
        self.addCleanup(worker.kill)
        pid = self.sys.parent / "background.pid"
        pid.write_text(str(worker.pid))
        p = mock.patch.object(venator, "BG_PID_FILE", pid)
        p.start()
        self.addCleanup(p.stop)
        (self.kb / "mode").write_text("off\n")

    def painted(self):
        self.put("default", {**self.NEW, "timeout": 5})
        (self.kb / "frame").write_bytes(bytes.fromhex(self.NEW["frame_hex"]))

    def test_saved_while_dark(self):
        self.painted()
        self.darken(["--keepalive", "--timeout", "5"])
        self.assertEqual(run("profile", "save", "night")[0], 0)
        snap = json.loads((self.profiles / "night.json").read_text())
        self.assertEqual((snap["mode"], snap["frame_hex"]), ("perkey", self.NEW["frame_hex"]))
        self.load("night", "--timeout", "5")
        self.assertEqual((self.kb / "mode").read_text().strip(), "perkey")
        self.assertEqual(self.saved()["mode"], "perkey")

    def test_animation_saved_while_dark(self):
        self.darken(["--anim", "comet"])
        run("profile", "save", "night")
        self.assertEqual(json.loads((self.profiles / "night.json").read_text())["mode"], "perkey")

    def test_theme_saved_while_dark(self):
        self.darken(["--keepalive", "--timeout", "5"])
        with mock.patch.object(venator, "_real_home", lambda: self.sys.parent):
            self.assertEqual(run("unified", "save", "night")[0], 0)
        theme = self.sys.parent / ".config/venator/designs/unified/night.json"
        self.assertEqual(json.loads(theme.read_text())["keyboard"]["mode"], "static")

    def test_a_key_painted_while_dark(self):
        for args in (("key", "a", "#ffffff"), ("keys", "a", "#ffffff")):
            self.painted()
            self.darken(["--keepalive", "--timeout", "5"])
            with mock.patch.object(venator, "load_keymap", lambda: {"keys": {"a": 0}}):
                code, said = run("rgb", *args)
            self.assertEqual(code, 0, said)
            frame = (self.kb / "frame").read_bytes()
            self.assertEqual((frame[:3], frame[3:]), (b"\xff" * 3, b"\x0a" * (len(frame) - 3)))

    def test_dark_and_back(self):
        """The real worker: the light goes out, and a key press brings the
        loaded profile back."""
        self.load("mine", "--timeout", "5")
        clock, seen = [0.0], {}

        def sleep(seconds):
            seen[round(clock[0])] = (self.kb / "mode").read_text().strip()
            clock[0] += seconds
            if clock[0] > 20:
                raise Finished

        keys = mock.MagicMock(**{"poll.side_effect": lambda: (10 <= clock[0] < 10.3, 0)})
        with mock.patch.object(venator, "KeyPresses", lambda: keys), \
                mock.patch.object(venator.time, "sleep", sleep), \
                mock.patch.object(venator.time, "monotonic", lambda: clock[0]), \
                contextlib.suppress(Finished):
            venator._loop_keepalive(5)
        self.assertEqual([seen[t] for t in (2, 8, 12, 18)], ["perkey", "off", "perkey", "off"])
        self.assertEqual((self.kb / "frame").read_bytes().hex(), self.NEW["frame_hex"])

    def test_turned_off_by_hand_stays_off(self):
        (self.kb / "mode").write_text("off\n")
        run("profile", "save", "night")
        self.assertEqual(json.loads((self.profiles / "night.json").read_text())["mode"], "off")

    def test_the_lightbar_is_no_keyboard(self):
        (self.kb / "mode").unlink()
        self.kb.rename(self.sys / "other0")
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            venator.find_device()


if __name__ == "__main__":
    unittest.main()
