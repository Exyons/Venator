# Installation

Start with a [supported laptop](MODELS.md), a recent Linux kernel with
`acer-wmi` and a system that uses systemd. Venator builds a kernel module,
the driver that lets Linux talk to the hardware.

## Dependencies

Install the development files (headers) for your **running** kernel.
`uname -r` shows its exact version. Pick the command for your distribution.

### Fedora

```bash
sudo dnf install git python3 curl kernel-devel-$(uname -r) make gcc
```

### Arch Linux

```bash
sudo pacman -S --needed git python curl base-devel linux-headers
```

For a different kernel, use the corresponding headers, for example
`linux-lts-headers` for `linux-lts`.

### CachyOS

```bash
sudo pacman -S --needed git python curl base-devel linux-cachyos-headers clang lld llvm
```

The installer detects kernels built with Clang and switches to `LLVM=1`
to use the matching compiler tools.

### Debian and Ubuntu

```bash
sudo apt install git python3 curl linux-headers-$(uname -r) build-essential
```

### Other distributions

Install Git, Python 3, `curl` or `wget`, kernel headers, `make` and the
compiler your kernel was built with. Use `gcc` for a GCC kernel or
`clang`, `lld` and `llvm` for a Clang kernel.

## Run the installer

```bash
git clone https://github.com/Exyons/Venator.git
cd Venator
```

The installer adds the user running `sudo` to two groups. The `venator`
group grants access to hardware settings. The `input` group lets the lighting
worker detect keypresses, and **also grants access to raw input events**
for other programs running as that user. Use `--skip-group` if you manage
device permissions yourself.

If your kernel enforces module signatures, follow [Secure Boot](#secure-boot)
instead of using the default unsigned build. Otherwise run this once.

```bash
sudo ./install.sh
```

This installs both the driver and the user tools. Skip ahead to
[Verify the installation](#verify-the-installation) when it finishes.

## Secure Boot

Request signing during installation.

```bash
sudo ./install.sh --secureboot
```

**Fedora and related systems** use the kernel installation hook. It looks
for a key in `/etc/pki/akmods/`. If necessary, install `akmods` and
`mokutil` so the installer can generate a key and print the import command.
Run the printed `sudo mokutil --import …` command for your certificate.
Reboot and choose **Enroll MOK** in the startup menu. A Machine Owner Key
(MOK) lets the system recognise modules signed with your key. After
enrolment, check that the driver loads.

**Manual builds** look for an akmods key first, then a shim MOK in
`/var/lib/shim-signed/mok/`, then an `sbctl` database key in
`/var/lib/sbctl/keys/db/`. Venator signs the module using the kernel’s
`sign-file` tool. The kernel must already trust the signing key. Without a
usable key, signing fails.

To specify an existing key pair, supply both paths. This selects signing
and a one-time build even on Fedora. Replace the examples with your own paths.

```bash
sudo ./install.sh --manual --mok-priv ~/MOK.priv --mok-cert ~/MOK.der
```

## Verify the installation

**Log out of your desktop session and back in** to pick up the new groups.
Run these checks as your usual user.

```bash
id -nG
ls /sys/class/venator/
venator --version
venator status
venator tui
```

Look for a `keyboard` entry such as `keyboard0` and matching command and
module versions. `venator status` should show the keyboard settings.
Try the [terminal interface](01-terminal.md) or set a colour from the
[command line](02-keyboard.md). If a check fails, see
[troubleshooting](09-troubleshooting.md).

To bring back a saved keyboard profile at login, load it once with
`venator profile load NAME`. Venator remembers the last settings you
applied. See [profiles and login](04-profiles.md) for a full example.

## What gets installed

| Location | Purpose |
| --- | --- |
| `/usr/local/bin/venator` | Python command-line interface (CLI) |
| `/usr/local/share/venator/` | Animations, designs and keymaps |
| `/usr/local/lib/venator/venator-tui` | Optional terminal user interface (TUI) |
| `/lib/modules/<kernel>/extra/` | Driver for the selected kernel |
| `/etc/modules-load.d/venator.conf` | Load the driver at boot |
| `/etc/udev/rules.d/70-venator.rules` | Give group members access to devices |
| `/etc/systemd/` | [Permissions, login restore and power switching](04-profiles.md) |

The CLI uses Python’s standard library. The installer first tries to
build the TUI as your user with [Blood](https://github.com/anomalyco/blood)
0.0.28 in `~/.blood`. Otherwise it downloads the matching
[release](https://github.com/Exyons/Venator/releases) and checks its SHA-256
checksum against `packaging/venator-tui.sha256`. The download requires
a 64-bit Intel or AMD processor and glibc 2.34 or newer. If both methods
fail, you can still use the CLI.

Optional packages include Pillow for keyboard images, ImageMagick for
boot logos and `udisks2` for disk information.

## Kernel upgrades

The default `--auto` method reads `/etc/os-release`.

- **Fedora and RHEL-like systems** use `--hook`. The installer stages
  driver sources in `/usr/src/venator/`. The hook at
  `/etc/kernel/install.d/99-venator.install` rebuilds the driver for each
  new kernel and signs it when an akmods key is present.
- **Arch, CachyOS, Debian, Ubuntu and other distributions** use `--manual`.
  After booting a new kernel, install its matching headers and rerun the
  installer with the same signing options. Keep the clone for this step.

Run `./install.sh --help` for all flags, including `--no-sign`. The
`sudo make module-install`, `sudo make hook-install` and
`sudo make manual-install` wrappers accept `SECUREBOOT=1` for signing.
`sudo make install` alone installs only the user tools and integration files.

## Uninstall

If you set a [custom boot logo](08-boot-logo.md) or
[disabled another power manager](06-power.md#other-power-managers), undo
those changes first. From the repository directory run the following.

```bash
sudo ./install.sh --uninstall
```

This removes the module, command, terminal interface, services, device
rules, Fedora hook, staged sources and `venator` group. Signing keys and
membership in `input` remain. Review whether you still need that membership.

Your profiles, keymap, effects and cache remain in `~/.config/venator/`
and `~/.cache/venator/`. Only use `sudo make purge` if you also want to
**delete those personal files**. Back them up first.
