#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Runs the built venator-tui in a pseudo-terminal, against made-up /sys files.

    mkdir -p build && blood build venator_tui.main --release -o build/venator-tui
    python3 tests/terminal.py [path to venator-tui]
"""
import fcntl
import json
import os
import pathlib
import pty
import re
import select
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time

HERE = pathlib.Path(__file__).resolve().parent
COLS, ROWS = 100, 34
failures = []


def check(name, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'}  {name}  {detail}")
    if not ok:
        failures.append(name)


def fake_machine(root):
    def put(rel, text):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(text, bytes):
            path.write_bytes(text)
        else:
            path.write_text(text)

    kb, bar = "sys/class/venator/keyboard0", "sys/class/venator/lightbar0"
    put(f"{kb}/mode", "static\n")
    put(f"{kb}/color", "#c800ff\n")
    put(f"{kb}/brightness", "200\n")
    put(f"{kb}/speed", "5\n")
    put(f"{kb}/direction", "right\n")
    put(f"{kb}/apply", "")
    put(f"{kb}/frame", bytes(384))
    put(f"{kb}/info/available_modes", "off static breathing rainbow snake perkey\n")
    put(f"{bar}/mode", "static\n")
    put(f"{bar}/color", "ff0000\n")
    put(f"{bar}/brightness", "100\n")
    put(f"{bar}/speed", "5\n")
    put(f"{bar}/zone_count", "3\n")
    put(f"{bar}/zone_colors", "ff0000 00ff00 0000ff\n")
    put(f"{bar}/modes", "0x00 off\n0x01 breathing\n0xff static\n0xfe zones\n")
    put(f"{bar}/set", "")
    put("sys/firmware/acpi/platform_profile", "balanced\n")
    put("sys/firmware/acpi/platform_profile_choices", "quiet balanced performance\n")
    put("sys/class/power_supply/AC/type", "Mains\n")
    put("sys/class/power_supply/AC/online", "1\n")
    put("sys/class/hwmon/hwmon0/name", "acer\n")
    put("sys/class/hwmon/hwmon0/temp1_input", "48000\n")
    put("sys/class/hwmon/hwmon0/fan1_input", "2243\n")
    put("sys/class/hwmon/hwmon0/fan2_input", "2257\n")
    put("sys/class/power_supply/BAT1/type", "Battery\n")
    put("sys/class/power_supply/BAT1/capacity", "67\n")
    put("sys/class/power_supply/BAT1/status", "Charging\n")
    put("sys/class/power_supply/BAT1/cycle_count", "308\n")
    put("sys/class/power_supply/BAT1/charge_full", "3640000\n")
    put("sys/class/power_supply/BAT1/charge_full_design", "5884000\n")
    put("sys/class/venator/battery0/health_mode", "1\n")
    put("sys/class/venator/battery0/calibration_mode", "0\n")
    put("sys/class/venator/usb0/off_charging", "20\n")
    put("sys/class/venator/gaming0/lcd_overdrive", "0\n")
    (root / "sys/firmware/dmi/entries/172-0").mkdir(parents=True)
    # The logo of the last start: a ring on black, as a BMP.
    w, h = 800, 450
    head = b"BM" + struct.pack("<IHHIIiiHHIIiiII", 54 + w * h * 3, 0, 0, 54, 40, w, h, 1, 24, 0, 0, 0, 0, 0, 0)
    ring = lambda x, y: 110 ** 2 < (x - w // 2) ** 2 + (y - h // 2) ** 2 < 190 ** 2
    dots = b"".join(b"\x28\xd2\xff" if ring(x, y) else b"\0\0\0" for y in range(h) for x in range(w))
    (root / "sys/firmware/acpi/bgrt").mkdir(parents=True)
    (root / "sys/firmware/acpi/bgrt/image").write_bytes(head + dots)
    manager = "sys/fs/cgroup/system.slice/power-profiles-daemon.service"
    (root / manager).mkdir(parents=True)
    for folder in ("config/profiles", "units"):
        (root / folder).mkdir(parents=True)
    put("bin/xdg-open", f'#!/bin/sh\necho "xdg-open $*" >> "{root}/log"\n')
    (root / "bin/xdg-open").chmod(0o755)
    # Found before the real one, which must never run here.
    put("bin/sudo", f'#!/bin/sh\necho "sudo $*" >> "{root}/log"\nexec "$@"\n')
    (root / "bin/sudo").chmod(0o755)
    put("objects.json", json.dumps(objects()))
    put("attributes.json", json.dumps(attributes()))
    put("attributes2.json", json.dumps(attributes(2)))
    put("bin/busctl", f'#!/bin/sh\ncase "$*" in *drives/games*SmartGetAttributes*) cat "{root}/attributes2.json";; *SmartGetAttributes*) cat "{root}/attributes.json";; *) cat "{root}/objects.json";; esac\n')
    put("bin/df", '#!/bin/sh\necho "1B-blocks Used Mounted on"; echo "682929246208 483679731712 /"; echo "2000000000000 900000000000 /games"\n')
    for name in ("busctl", "df"):
        (root / "bin" / name).chmod(0o755)
    put("venator", '#!/bin/sh\n'
        f'echo "$*" >> "{root}/log"\n'
        # Asks on the terminal itself, as sudo does.
        'if [ "$2" = --detach-ppd ]; then\n'
        '  printf "password: " > /dev/tty; read -r x < /dev/tty\n'
        f'  echo "got $x" >> "{root}/log"; rmdir "{root}/{manager}"; : > "{root}/units/power-profiles-daemon.service"\n'
        '  exit 0\nfi\n'
        f'[ "$1 $2" = "profile save" ] && : > "{root}/config/profiles/$3.json"\n'
        f'[ "$1" = power ] && echo "$2" > "{root}/sys/firmware/acpi/platform_profile"\n'
        '[ "$1" = --version ] && echo "venator 1.0 (kernel module 1.0)"\n'
        f'[ "$1 $2 $3" = "battery limit off" ] && echo 0 > "{root}/sys/class/venator/battery0/health_mode"\n'
        'case "$1 $2 $3" in "boot-logo check "*bad*) echo "venator: image refused: the file is damaged" >&2; exit 1;; esac\n'
        # The driver reports what it was last set to.
        f'cd "{root}/{bar}"\n'
        'case "$1 $2" in\n'
        '"lightbar zones") echo zones > mode; echo "$3 $4 $5" > zone_colors;;\n'
        '"lightbar set") echo "$4" > mode; echo "$6" > color;;\n'
        'esac\n'
        'exit 0\n')
    (root / "venator").chmod(0o755)
    put("log", "")


def objects():
    """What udisks2 says about a machine with an encrypted SSD and another one."""
    def props(**values):
        return {name: {"type": kind, "data": data} for name, (kind, data) in values.items()}
    udisks = "org.freedesktop.UDisks2."
    return {"type": "a{oa{sa{sv}}}", "data": [{
        "/u/drives/games": {
            udisks + "Drive": props(Model=("s", "GAMES SSD 2TB"), Size=("t", 2000398934016), Optical=("b", False),
                                    Removable=("b", False), RotationRate=("i", 0)),
            udisks + "NVMe.Controller": props(SmartUpdated=("t", 1798725976), SmartCriticalWarning=("as", []),
                                              SmartPowerOnHours=("t", 812), SmartTemperature=("q", 312))},
        "/u/block_devices/q1": {
            udisks + "Block": props(Drive=("o", "/u/drives/games"), CryptoBackingDevice=("o", "/")),
            udisks + "Filesystem": props(MountPoints=("aay", [[47, 103, 97, 109, 101, 115, 0]]))},
        "/u/drives/fast": {
            udisks + "Drive": props(Model=("s", "FAST SSD 1TB"), Size=("t", 1024209543168), Optical=("b", False),
                                    Removable=("b", False), RotationRate=("i", 0)),
            udisks + "NVMe.Controller": props(SmartUpdated=("t", 1798725976), SmartCriticalWarning=("as", []),
                                              SmartPowerOnHours=("t", 7138), SmartTemperature=("q", 318))},
        "/u/block_devices/dm1": {
            udisks + "Block": props(Drive=("o", "/"), CryptoBackingDevice=("o", "/u/block_devices/p2")),
            udisks + "Filesystem": props(MountPoints=("aay", [[47, 0]]))},
        "/u/block_devices/p2": {udisks + "Block": props(Drive=("o", "/u/drives/fast"), CryptoBackingDevice=("o", "/"))}}]}


def attributes(used=9):
    values = {"avail_spare": 100, "spare_thresh": 10, "percent_used": used, "total_data_read": 240106985984000,
              "total_data_written": 90620515840000, "power_cycles": 15248, "unsafe_shutdowns": 10175,
              "media_errors": 0, "wctemp": 354}
    return {"type": "a{sv}", "data": [{name: {"type": "t", "data": n} for name, n in values.items()}]}


class Tui:
    def __init__(self, program, root):
        env = {k: v for k, v in os.environ.items() if not k.startswith("VENATOR_")}
        env.update(TERM="xterm-256color", COLORTERM="truecolor",
                   VENATOR_SYS=str(root / "sys"), VENATOR_CONFIG=str(root / "config"),
                   VENATOR_CACHE=str(root / "cache"), VENATOR_CLI=str(root / "venator"),
                   VENATOR_SHARE=str(HERE.parent.parent / "cli"), VENATOR_UNITS=str(root / "units"),
                   PATH=f"{root / 'bin'}:{os.environ['PATH']}")
        self.start = time.monotonic()
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            try:
                fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
                os.execve(program, [program], env)
            finally:
                os._exit(127)
        self.saved = termios.tcgetattr(self.fd)
        self.out = b""

    def read(self, seconds, until=None):
        """Collects output for a time, or until a text appears."""
        end = time.monotonic() + seconds
        got = b""
        while (left := end - time.monotonic()) > 0:
            if not select.select([self.fd], [], [], left)[0]:
                break
            try:
                part = os.read(self.fd, 65536)
            except OSError:
                break
            if not part:
                break
            got += part
            if until and until in got:
                break
        self.out += got
        return got

    def send(self, data):
        os.write(self.fd, data)

    def cpu(self):
        parts = pathlib.Path(f"/proc/{self.pid}/stat").read_text().rsplit(")", 1)[1].split()
        return (int(parts[11]) + int(parts[12])) / os.sysconf("SC_CLK_TCK")

    def finish(self, seconds=5):
        """The exit status, or None if it had to be killed."""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.read(0.02)
            pid, status = os.waitpid(self.pid, os.WNOHANG)
            if pid:
                return status
        os.kill(self.pid, signal.SIGKILL)
        os.waitpid(self.pid, 0)
        return None


def plain(data):
    return re.sub(rb"\x1b\[[0-9;?<>=:]*[a-zA-Z]", b"", data).decode("utf-8", "replace")


def restored(data):
    """Left the alternate screen, and mouse reporting is off."""
    return data.rfind(b"\x1b[?1049l") > data.rfind(b"\x1b[?1049h") >= 0 and \
        data.rfind(b"\x1b[?1003l") >= data.rfind(b"\x1b[?1003h")


def row_of(tui, word):
    """The screen row a word was first drawn on, counted from 1."""
    row = 1
    for m in re.finditer(rb"\x1b\[(\d*)(?:;\d*)?H|(\n)|(" + word + rb")|\x1b\[[0-9;?<>=:]*[a-zA-Z]", tui.out):
        if m.group(3):
            return row
        if m.group(2):
            row += 1
        elif m.group(0).endswith(b"H"):
            row = int(m.group(1) or 1)
        elif m.group(0).endswith(b"B"):
            row += int(m.group(0)[2:-1] or 1)
    return 0


def field_row(tui):
    """The last row of the colour field, where colours are at full strength."""
    return row_of(tui, b"#c800ff") - 2


def started(program, root):
    tui = Tui(program, root)
    tui.read(2, until=b"System")
    tui.read(0.3)
    return tui


def idle(program, root):
    """On battery nothing moves by itself."""
    (root / "sys/class/power_supply/AC/online").write_text("0\n")
    tui = Tui(program, root)
    tui.read(2, until=b"Mode")
    took = (time.monotonic() - tui.start) * 1000
    check("first frame", b"Mode" in tui.out and took < 100, f"{took:.0f} ms")
    tui.read(1)
    before = tui.cpu()
    drawn = tui.read(5)
    used = (tui.cpu() - before) / 5 * 100
    check("idle CPU", used < 1, f"{used:.2f}%, {len(drawn)} bytes drawn")
    slowest = 0
    for key in b"2345671234":
        t = time.monotonic()
        tui.send(bytes([key]))
        tui.read(1, until=b"\x1b[")
        slowest = max(slowest, (time.monotonic() - t) * 1000)
        tui.read(0.1)
    check("screen switch", slowest < 20, f"slowest {slowest:.1f} ms")
    tui.send(b"q")
    status = tui.finish()
    check("q quits", status == 0, f"status {status}")
    check("terminal restored", restored(tui.out))


def drag(program, root):
    colour = root / "sys/class/venator/keyboard0/color"
    log = root / "log"
    tui = started(program, root)
    row = field_row(tui)
    before, t = tui.cpu(), time.monotonic()
    tui.send(f"\x1b[<0;20;{row}M".encode())
    for i in range(600):
        tui.send(f"\x1b[<32;{4 + i % 45};{row}M".encode())
        tui.read(0.003)
    used = (tui.cpu() - before) / (time.monotonic() - t) * 100
    live = colour.read_text()
    check("live colour during the drag", live != "#c800ff\n", f"{live.strip()}, {used:.0f}% CPU")
    check("nothing saved during the drag", log.read_text() == "")
    # Past the right end, where the hue is red again.
    tui.send(f"\x1b[<32;99;{row}M\x1b[<0;99;{row}m".encode())
    tui.read(1)
    check("last colour on the hardware", colour.read_text() == "#ff0000\n", colour.read_text().strip())
    saves = log.read_text().splitlines()
    check("one save", saves == ["rgb static #ff0000 --brightness 200 --timeout 0"], repr(saves))
    kept = root / "config/tui.json"
    check("recent colour kept", kept.exists() and "#ff0000" in kept.read_text())
    tui.send(b"q")
    tui.finish()


def outside(program, root):
    venator = root / "sys/class/venator"
    tui = started(program, root)
    (root / "sys/firmware/acpi/platform_profile").write_text("performance\n")
    check("outside change appears", "Turbo" in plain(tui.read(2.5, until=b"Turbo")))
    venator.rename(root / "gone")
    check("driver unloaded", "modprobe" in plain(tui.read(1.5, until=b"modprobe")))
    (root / "gone").rename(venator)
    check("driver back", "Brightness" in plain(tui.read(1.5, until=b"Brightness")))
    tui.send(b"q")
    tui.finish()


def ending(program, root):
    log = root / "log"
    tui = started(program, root)
    tui.send(f"\x1b[<0;40;{field_row(tui)}Mq".encode())
    status = tui.finish()
    check("quit while dragging still saves", status == 0 and len(log.read_text().splitlines()) == 1, repr(log.read_text()))
    tui = started(program, root)
    os.kill(tui.pid, signal.SIGTERM)
    status = tui.finish()
    check("SIGTERM", status is not None and restored(tui.out), f"status {status}")


def closed(program, root):
    """The window is closed before the pause after an arrow key is over."""
    log = root / "log"
    for how in ("window closed", "SIGHUP and window closed"):
        log.write_text("")
        tui = started(program, root)
        tui.send(b"\x1b[C")
        tui.read(0.1)
        early = log.read_text()
        if how != "window closed":
            os.kill(tui.pid, signal.SIGHUP)
        os.close(tui.fd)
        end, ended = time.monotonic() + 4, 0
        while time.monotonic() < end and not ended:
            ended = os.waitpid(tui.pid, os.WNOHANG)[0]
            time.sleep(0.02)
        if not ended:
            os.kill(tui.pid, signal.SIGKILL)
            os.waitpid(tui.pid, 0)
        colour = (root / "sys/class/venator/keyboard0/color").read_text().strip()
        check(f"{how}: still saves", early == "" and log.read_text().startswith(f"rgb static {colour} "), repr(log.read_text()))
        check(f"{how}: ends", ended != 0)


def picked(program, root):
    """Pick a key, click a colour, change it with the arrows, close the window."""
    kb, log = root / "sys/class/venator/keyboard0", root / "log"
    (root / "config/keymap.json").write_text((HERE.parent.parent / "cli/keymaps/ph16-71.json").read_text())
    tui = started(program, root)
    tui.send(b"2")
    tui.read(0.3)
    tui.send(b"kW\r")
    tui.read(0.3)
    # Another size draws everything again, so its place can be found.
    tui.out = b""
    fcntl.ioctl(tui.fd, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS + 1, 0, 0))
    tui.read(0.4)

    def painted():
        frame = (kb / "frame").read_bytes()
        cells = [frame[i:i + 3].hex() for i in range(0, 384, 3)]
        return [c for c in cells if c not in ("c800ff", "000000")]
    # The first ready-made colour is this red.
    row = row_of(tui, rb"\x1b\[[0-9;]*48;2;255;42;42[0-9;]*m")
    for col in range(2, 40):
        tui.send(f"\x1b[<0;{col};{row}M\x1b[<0;{col};{row}m".encode())
        tui.read(0.05)
        if painted():
            break
    tui.read(0.4)
    before = painted()
    check("a click on a colour paints the key", before == ["ff2a2a"], f"{before} at {col},{row}")
    tui.send(b"\x1b[C\x1b[C")
    tui.read(0.1)
    after = painted()
    check("then the arrows change it", len(after) == 1 and after != before, repr(after))
    os.close(tui.fd)
    end = time.monotonic() + 4
    while time.monotonic() < end and not os.waitpid(tui.pid, os.WNOHANG)[0]:
        time.sleep(0.02)
    check("and closing the window saves it", bool(after) and after[0] in log.read_text().lower())


def asleep(program, root):
    """The timeout has darkened a painted keyboard. A change keeps the keys."""
    kb = root / "sys/class/venator/keyboard0"
    (kb / "frame").write_bytes(bytes([0, 255, 0]) * 128)
    (kb / "mode").write_text("off\n")
    (root / "config/profiles/default.json").write_text('{"mode": "perkey", "timeout": 5}')
    worker = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", "--keepalive"])
    (root / "cache").mkdir(exist_ok=True)
    (root / "cache/background.pid").write_text(str(worker.pid))
    try:
        tui = started(program, root)
        row = row_of(tui, b"Brightness")
        tui.send(f"\x1b[<0;40;{row}M\x1b[<0;40;{row}m".encode())
        tui.read(1)
        check("painted keys survive the timeout", (kb / "mode").read_text() == "perkey\n" and
              (kb / "frame").read_bytes() == bytes([0, 255, 0]) * 128, (kb / "mode").read_text().strip())
        saved = (root / "log").read_text()
        check("and are saved", "00ff00" in saved and "static" not in saved, saved[:60])
        tui.send(b"q")
        tui.finish()
    finally:
        worker.kill()
        worker.wait()


def stuck(program, root):
    """A command that hangs must not keep the user from their shell."""
    cli = root / "venator"
    cli.write_text("#!/bin/sh\nexec sleep 15\n")
    tui = started(program, root)
    tui.send(f"\x1b[<0;40;{field_row(tui)}M\x1b[<0;40;{field_row(tui)}m".encode())
    tui.read(0.3)
    t = time.monotonic()
    tui.send(b"q")
    status = None
    while time.monotonic() - t < 6 and status is None:
        tui.read(0.05)
        pid, code = os.waitpid(tui.pid, os.WNOHANG)
        if pid:
            status = os.waitstatus_to_exitcode(code)
    took = time.monotonic() - t
    check("quits despite a stuck command", status is not None and 2 < took < 4, f"{took:.1f} s, status {status}")
    check("terminal restored after that", restored(tui.out))
    check("says it may not be saved", "saved" in plain(tui.out))
    if status is None:
        os.kill(tui.pid, signal.SIGKILL)
        os.waitpid(tui.pid, 0)


def zones(program, root):
    """Clicking a zone and then a colour changes only that zone."""
    bar = root / "sys/class/venator/lightbar0"
    (bar / "zone_colors").write_text("ff0000 ff0000 ff0000\n")
    tui = started(program, root)
    blocks, hue = row_of(tui, b"Middle"), field_row(tui)

    def click(x, y):
        tui.send(f"\x1b[<0;{x};{y}M\x1b[<0;{x};{y}m".encode())
        tui.read(0.5)

    seen = []
    for block, spot in ((33, 19), (41, 33)):
        click(block, blocks)
        click(spot, hue)
        seen.append((bar / "zone_colors").read_text().split())
    first, second = seen
    check("only the middle zone changes", first[0] == first[2] == "ff0000" != first[1], " ".join(first))
    check("then only the right one", second[:2] == first[:2] and second[2] != "ff0000", " ".join(second))
    check("both saved", (root / "log").read_text().splitlines()[-1] == f"lightbar zones {' '.join(second)} --brightness 100")
    tui.send(b"q")
    tui.finish()


def scenes(program, root):
    log = root / "log"

    def last():
        return (log.read_text().splitlines() or [""])[-1]

    tui = started(program, root)
    t = time.monotonic()
    tui.send(b"3")
    shown = plain(tui.read(1, until=b"Cyber mauve"))
    check("scenes listed", "Cyber mauve" in shown and "Both together" in shown, f"{(time.monotonic() - t) * 1000:.0f} ms")
    tui.send(b"/comet\r")
    tui.read(0.4)
    check("finding and applying a scene", last() == "rgb animate comet", last())
    tui.send(b"\x1b")
    tui.read(0.3)
    tui.send(b"smy look\r")
    shown = plain(tui.read(1.5, until="×".encode()))
    check("saving a profile", last() == "profile save my look" and "my look" in shown, last())
    tui.send(b"o")
    tui.read(0.5)
    check("opening the folder", last() == f"xdg-open {root / 'config'}", last())
    tui.send(b"q")
    check("quits from Scenes", tui.finish() == 0)


def password(program, root):
    """A command that needs a password gets the terminal, then gives it back."""
    log = root / "log"
    tui = started(program, root)

    def stop_managers():
        tui.send(b"4")
        tui.read(0.5)
        row = row_of(tui, b"Only Venator")
        tui.out = b""
        tui.send(f"\x1b[<0;4;{row}M\x1b[<0;4;{row}m".encode())
        tui.read(2, until=b"password: ")

    stop_managers()
    check("the interface steps aside", restored(b"\x1b[?1049h\x1b[?1003h" + tui.out) and b"password: " in tui.out)
    tui.send(b"\x03")
    tui.read(1, until=b"Press Enter")
    check("Ctrl-C stops the command only", "got" not in log.read_text() and b"Press Enter" in tui.out)
    tui.send(b"\n")
    check("and comes back", b"Mode" in tui.read(2, until=b"System"))
    tui.read(0.3)
    tui.send(b"1")
    tui.read(0.3)
    stop_managers()
    tui.send(b"secret\n")
    tui.read(1, until=b"Press Enter")
    check("the password reaches the command", log.read_text().splitlines()[-1] == "got secret")
    tui.out = b""
    tui.send(b"\n")
    tui.read(2, until=b"stopped")
    check("the result shows", "stopped" in plain(tui.out))
    tui.send(b"\x03")
    check("Ctrl-C still quits after that", tui.finish() == 0 and restored(tui.out))


def both(program, root):
    """An effect chosen on Scenes reaches the keyboard and the lightbar."""
    (root / "sys/class/power_supply/AC/online").write_text("0\n")
    log = root / "log"
    tui = started(program, root)

    def click(x, y):
        tui.send(f"\x1b[<0;{x};{y}M\x1b[<0;{x};{y}m".encode())
        tui.read(0.6)

    turbo = row_of(tui, b"Turbo")
    # Lights has the same words and may only be moved for Scenes, so come from
    # a screen that has none of them.
    tui.send(b"5")
    tui.read(0.3)
    tui.out = b""
    tui.send(b"3")
    tui.read(0.5)
    click(88, row_of(tui, b"Breathing"))
    saves = log.read_text().splitlines()
    check("both are saved", len(saves) == 2 and saves[0].startswith("rgb effect breathing --color #c800ff")
          and saves[1].startswith("lightbar set --mode breathing --color c800ff"), repr(saves))
    live = [(root / f"sys/class/venator/{f}").read_text().split() for f in ("keyboard0/mode", "lightbar0/set")]
    check("both are lit", live[0] == ["breathing"] and live[1][:1] == ["1"] and live[1][3:] == ["200", "0", "255"], repr(live))
    click(31, turbo)
    check("Turbo is locked on battery", len(log.read_text().splitlines()) == 2 and "Advanced" in plain(tui.out))
    tui.send(b"q")
    tui.finish()


def switches(program, root):
    """Battery and System: a switch, a refused logo and one that is installed."""
    log = root / "log"
    tui = started(program, root)

    def click(x, word):
        row = row_of(tui, word)
        tui.out = b""
        tui.send(f"\x1b[<0;{x};{row}M\x1b[<0;{x};{row}m".encode())
        tui.read(0.6)

    tui.out = b""
    tui.send(b"5")
    tui.read(0.5)
    click(60, b"Charge to")
    check("charge limit", log.read_text().splitlines() == ["battery limit off"], repr(log.read_text()))
    tui.out = b""
    tui.send(b"6")
    tui.read(0.6)
    shown = plain(tui.out)
    check("disk health", all(word in shown for word in ("FAST SSD", "91%", "7138 hours", "484 of 683 GB",
                                                  "GAMES SSD", "98%", "812 hours", "900 GB of 2.0 TB")))
    tui.out = b""
    tui.send(b"7")
    tui.read(0.6)
    check("versions", "1.0 (kernel module 1.0)" in plain(tui.out))
    click(6, b"Choose an")
    log.write_text("")
    tui.send(b"/tmp/bad.png\r")
    tui.read(0.6)
    check("a refused logo stops there", "damaged" in plain(tui.out) and "sudo" not in log.read_text(), repr(log.read_text()))
    log.write_text("")
    tui.out = b""
    tui.send(b"\r")    # still on the same button
    tui.read(0.3)
    tui.send(b"\x1b[200~'/tmp/my logo.png'\x1b[201~\r")
    tui.read(3, until=b"Press Enter")
    tui.send(b"\r")
    tui.read(0.8)
    check("a good logo is installed with sudo", log.read_text().splitlines() == [
        "boot-logo check /tmp/my logo.png", f"sudo {root}/venator boot-logo set /tmp/my logo.png",
        "boot-logo set /tmp/my logo.png"], repr(log.read_text()))
    check("says what the next start shows", "Next start: new logo" in plain(tui.out[tui.out.rfind(b"Press Enter"):]))
    check("back on System", "Boot logo" in plain(tui.out[tui.out.rfind(b"Press Enter"):]))
    tui.send(b"q")
    check("quit after the logo", tui.finish() == 0)


def effects(program, root):
    """Effects move on Lights, cheaply."""
    tui = started(program, root)
    before = tui.cpu()
    drawn = tui.read(4)
    used = (tui.cpu() - before) / 4 * 100
    check("effects move", len(drawn) > 2000, f"{len(drawn) / 4 / 1024:.1f} kB/s")
    check("CPU with effects", used < 4, f"{used:.1f}%")
    tui.send(b"q")
    check("quit from Lights", tui.finish() == 0)


def fans(program, root):
    """Fans turn on Power, cheaply, and nothing moves on Battery."""
    tui = started(program, root)
    tui.send(b"4")
    tui.read(0.5)
    before = tui.cpu()
    drawn = tui.read(4)
    used = (tui.cpu() - before) / 4 * 100
    check("fans turn", len(drawn) > 2000, f"{len(drawn) / 4 / 1024:.1f} kB/s")
    check("CPU with fans", used < 4, f"{used:.1f}%")
    tui.send(b"5")
    tui.read(0.5)
    check("nothing moves on Battery", not tui.read(1.5))
    tui.send(b"q")
    check("quit from Battery", tui.finish() == 0)


def still(program, root):
    """Fans that stop turning stand still."""
    tui = started(program, root)
    tui.send(b"4")
    tui.read(0.5)
    check("fans turn before they stop", tui.read(0.5))
    for fan in (1, 2):
        (root / f"sys/class/hwmon/hwmon0/fan{fan}_input").write_text("0\n")
    tui.read(2.5)
    check("stopped fans stand still", not tui.read(1.5))
    tui.send(b"q")
    check("quit from Power", tui.finish() == 0)


PARTS = {"effects": effects, "fans": fans, "still": still, "both": both, "switches": switches, "scenes": scenes, "password": password, "zones": zones, "stuck": stuck, "idle": idle, "drag": drag, "closed": closed, "asleep": asleep, "picked": picked, "outside": outside, "ending": ending}


def main():
    program = str(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "build/venator-tui").resolve())
    if len(sys.argv) > 2:
        with tempfile.TemporaryDirectory() as tmp:
            fake_machine(pathlib.Path(tmp))
            PARTS[sys.argv[2]](program, pathlib.Path(tmp))
        sys.exit(bool(failures))
    # The parts don't share anything, so they run side by side.
    running = [subprocess.Popen([sys.executable, __file__, program, part]) for part in PARTS]
    bad = [part for part, p in zip(PARTS, running) if p.wait()]
    print(f"failed: {' '.join(bad)}" if bad else "all passed")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
