# How Venator works

The terminal user interface (TUI) writes live colour changes directly
and delegates other settings to the Python command-line interface (CLI).
Both use **sysfs**, a Linux filesystem where the kernel exposes devices
and settings as files under `/sys`.

## From a command to the laptop

```text
Terminal interface ──► venator CLI
       │                    │
       └── live colours ──► sysfs
                             ├── venator.ko
                             │   ├── USB keyboard controller
                             │   └── firmware controls
                             └── acer-wmi
                                 ├── platform profile
                                 └── hardware sensors
```

For example, `venator rgb static '#0078d4'` sets a colour and mode in
the driver. Writing to `apply` sends those settings together.
The [driver attributes](sysfs.md) describe the files a script or another
interface can use.

## Keyboard

The PH16-71 uses a Chicony microcontroller (MCU) with USB identifier
`04F2:0117`. It receives Human Interface Device (HID) reports over USB.
This explains why a driver for a different Predator’s embedded-controller
lighting can load successfully and leave this keyboard dark.

A command uses an eight-byte HID feature report. For per-key colours,
the driver converts 128 red, green and blue triplets into 128 four-byte
cells (`0x00,R,G,B`) and sends eight 64-byte packets. Applications
supply only the 384 colour bytes.

## Firmware and sensors

The embedded controller handles the lightbar and other hardware settings.
Venator reaches them through firmware interfaces exposed by Linux’s
Windows Management Instrumentation (WMI) support.

| Interface | Purpose |
| --- | --- |
| `WMBH` | Lightbar, LCD overdrive and boot sound |
| `WMBE` | Battery limit and calibration |
| `WMAA` | USB charging while shut down |
| `acer-wmi` | Linux platform power profiles and hardware monitoring |

The driver registers these devices independently. The keyboard can work
even when a firmware control is unavailable.

## Repository layout

```
install.sh       OS-aware kernel-module installer (build/sign/install/uninstall)
kernel/          out-of-tree module (HID + WMBH/WMBE/WMAA) + DKMS config
cli/             venator — the CLI (stdlib Python); designs/, animations/, keymaps/
tui/             terminal UI, written in Blood
systemd/         restore-at-login, powerwatch, and perms units
udev/            group-based sysfs permissions
modules-load.d/  auto-load the module at boot
packaging/       installs the terminal UI, builds it for a release, and the
                 Fedora kernel-install hook (fedora/99-venator.install)
docs/            user guides, driver reference and site assets
```
