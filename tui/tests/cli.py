#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Tests the parts of cli/venator that the interface needs, on made-up files.

    python3 tests/cli.py
"""
import contextlib
import importlib.machinery
import importlib.util
import io
import pathlib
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
                _open_keyboard_event_devices=lambda: list(fds), _close_fds=lambda _: None,
                _drain_kbd_events=lambda _: False, _drain_kbd_events_ex=lambda _: (False, 0),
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


if __name__ == "__main__":
    unittest.main()
