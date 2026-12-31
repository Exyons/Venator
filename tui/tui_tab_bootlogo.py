# SPDX-License-Identifier: GPL-2.0-only
"""Boot logo tab: replace the logo the firmware shows at power-on."""
from __future__ import annotations

import threading
from pathlib import Path

from textual.app import ComposeResult, SuspendNotSupported
from textual.containers import Horizontal
from textual.widgets import Button, Checkbox, Input, Label, Static

from tui_widgets import Panel, InfoButton


class BootLogoTabMixin:
    """Compose + behaviour for the Boot logo tab."""

    def _compose_bootlogo(self) -> ComposeResult:
        yield InfoButton(
            "Shows your own image at power-on instead of Acer's logo. Images "
            "are checked and re-encoded first; animated GIFs stay animated. "
            "The boot animation and sound option must be on in the BIOS setup "
            "menu. Installing writes to the EFI partition, so the terminal "
            "asks for your sudo password."
        )
        yield Static("…", id="bl_status")
        with Panel(title="◆ BOOT LOGO", variant="magenta"):
            with Horizontal(classes="row"):
                yield Label("Image:")
                yield Input(id="bl_path", placeholder="~/Pictures/logo.png",
                            classes="bl-path")
            yield Checkbox("Shrink it if it is too large", id="bl_resize")
            with Horizontal(classes="btn-row"):
                yield Button("Install",      id="bl_install", variant="success")
                yield Button("Restore Acer", id="bl_reset",   variant="error")

    def _bootlogo_handle_button(self, bid: str, event) -> bool:
        if bid == "bl_install":
            text = self.query_one("#bl_path", Input).value.strip()
            path = Path(text).expanduser()
            if not text or not path.is_file():
                self.notify(f"No such image: {text or '(empty)'}",
                            severity="error")
            else:
                self._bootlogo_install(str(path.resolve()))
        elif bid == "bl_reset":
            self._bootlogo_run("reset")
        else:
            return False
        return True

    def _bootlogo_install(self, image: str) -> None:
        """Check the image before asking for a password."""
        resize = self.query_one("#bl_resize", Checkbox).value
        self.notify("Checking the image…")

        def _go() -> None:
            try:
                r = self.client.boot_logo_check(image, resize=resize)
                error = (r.stderr.strip().removeprefix("venator: ")
                         if r.returncode else "")
            except Exception as e:
                error = f"check failed: {e}"
            if error:
                self.call_from_thread(self.notify, error, severity="error",
                                      timeout=10)
            else:
                self.call_from_thread(self._bootlogo_run, "set", image,
                                      *(["--resize"] if resize else []))
        threading.Thread(target=_go, daemon=True).start()

    def _bootlogo_run(self, *args: str) -> None:
        """Hand the terminal to sudo, then come back to the TUI."""
        try:
            with self.suspend():
                rc = self.client.boot_logo_sudo(*args)
        except SuspendNotSupported:
            self.notify("This terminal can't be suspended. Run: sudo venator "
                        f"boot-logo {args[0]}", severity="error")
            return
        if rc == 0:
            self.notify("Done. Reboot to see it.")
        else:
            self.notify("Boot logo not changed.", severity="error")
        self._refresh_bootlogo()

    def _refresh_bootlogo(self) -> None:
        self.query_one("#bl_status", Static).update(
            self.client.boot_logo_status() or "status not available")
