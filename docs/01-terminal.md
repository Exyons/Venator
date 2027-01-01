# Terminal interface

Run `venator tui` after [installation](INSTALL.md). The terminal user
interface (TUI) works with a mouse or keyboard. On the **Lights** screen,
choose **Keyboard**, **Lightbar** or one of the three zones. Drag across
the palette to see the colour change on your laptop.

![Lights screen showing the palette, effects and brightness slider](images/tui.png)

## Switch screens

| Key | Screen | What it does |
|-----|--------|--------------|
| `1` | Lights | Colour, effect and brightness of the keyboard, the lightbar or one of its zones |
| `2` | Keyboard | Colour single keys: click them, drag over several, or type their names |
| `3` | Scenes | Themes for both lights, designs, animations and saved profiles |
| `4` | Power | Modes for charger and battery, fans, temperatures, other power managers |
| `5` | Battery | 80 % limit, calibration, USB charging while off |
| `6` | Disk | Health, temperature and space of your disks (needs `udisks2`) |
| `7` | System | Boot logo, display overdrive, keyboard timeout, versions |

`t` changes the theme, `?` lists all keys and `q` quits. It works from 60×20
characters up, also in terminals with 256 colours or none. In kitty and Ghostty
the boot logo is shown as a real picture.

## Colour a group of keys

Press `2`, then click or drag across the keys to select them. You can
also enter key names in the field above the keyboard. Choose a colour
from the palette. For repeatable commands, see [Keyboard](02-keyboard.md).

![Keyboard screen with the PH16-71 layout and colour palette](images/tui-keyboard.png)

Use **Scenes** for a [theme](03-lightbar.md) or [saved profile](04-profiles.md).
If the interface is missing, check [the TUI installation](09-troubleshooting.md#missing-terminal-interface).
