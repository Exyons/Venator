# Venator for Linux

Control the keyboard, rear lightbar, power modes and battery on the **Acer
Predator Helios 16 (PH16-71)** from Linux. Venator is an unofficial
alternative to Acer PredatorSense with a terminal interface and a command
line for scripts.

**[Documentation](https://exyons.github.io/Venator/)** ·
[Read on GitHub](docs/index.md) · [Tested hardware](docs/MODELS.md) ·
[v1.1.1 changelog](CHANGELOG.md)

![Venator’s Lights screen with independent keyboard and lightbar controls](docs/images/tui.png)

## Quick start

Check the [kernel packages for your distribution](docs/INSTALL.md#dependencies)
first. The installer builds a kernel module and adds your account to the
`venator` and `input` groups. If your kernel requires signed modules,
follow the [Secure Boot instructions](docs/INSTALL.md#secure-boot).

```bash
git clone https://github.com/Exyons/Venator.git
cd Venator
sudo ./install.sh
```

Log out and back in, then run `venator status` and `venator tui`.
You can also use commands directly.

```bash
venator unified apply ocean
venator thermal
venator battery info
```

## Guides

- [Use the terminal interface](docs/01-terminal.md) or [paint individual keys](docs/02-keyboard.md).
- [Write a custom design or animation](docs/05-custom-effects.md).
- [Match the lightbar to the keyboard](docs/03-lightbar.md) and [restore settings at login](docs/04-profiles.md).
- [Switch modes on battery power](docs/06-power.md), [limit charging](docs/07-battery.md) or [change the boot logo](docs/08-boot-logo.md).
- [Troubleshoot](docs/09-troubleshooting.md), [uninstall](docs/INSTALL.md#uninstall) or [contribute](docs/11-contributing.md).

Venator writes to laptop firmware. Behaviour can vary by model and BIOS
version. Use at your own risk. Acer does not endorse or maintain this project.

[GPL-2.0-only](LICENSE) · [Credits](docs/11-contributing.md#credits)
