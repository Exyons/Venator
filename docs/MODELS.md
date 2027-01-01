# Supported hardware

Venator targets the **Acer Predator Helios 16 (PH16-71)**. The similar
**PHN16-71** is a Helios Neo with a different keyboard controller.
Neither the PHN16-71 nor PHN16-72 has confirmed Venator support.

## Identify your laptop

```bash
cat /sys/class/dmi/id/product_name
cat /sys/class/dmi/id/bios_version
uname -r
lsusb -d 04f2:0117
```

The last command uses `lsusb` from `usbutils`. On a PH16-71 it should
find the Chicony keyboard controller. That USB identifier only tells you
about the keyboard. The rear lightbar, battery and USB charging use separate
firmware interfaces and can be available independently.

## What works on the PH16-71

| Feature | Support |
| --- | --- |
| Keyboard | Built-in effects, individual keys, images and animations over USB |
| Rear lightbar | Firmware effects, static colour and three independent zones |
| Power | Modes exposed by the Linux `acer-wmi` driver and automatic switching on battery |
| Cooling | Fan speeds and temperatures. Manual fan control is planned. |
| Battery | 80% charge limit and calibration |
| USB charging | Charge a device through the marked port while the laptop is off |
| Startup | Custom boot logo on the firmware partition |

## Tested configurations

| Device   | OS        | Kernel                    | BIOS | Tested version |
| -------- | --------- | ------------------------- | ---- | -------------- |
| PH16-71  | Fedora 43 | `7.0.9-105.fc43.x86_64`   | 1.16 | [`69ad0a6`](https://github.com/Exyons/Venator/commit/69ad0a6) (pre-release) |
| PH16-71  | Fedora 43 | `7.0.10-101.fc43.x86_64`  | 1.16 | [`69ad0a6`](https://github.com/Exyons/Venator/commit/69ad0a6) (pre-release) |
| PH16-71  | CachyOS   | `7.0.12-1-cachyos`        | 1.16 | [`63f4d08`](https://github.com/Exyons/Venator/commit/63f4d08) |
| PH16-71  | CachyOS   | `7.1.2-3-cachyos`         | 1.16 | [`dc5d70c`](https://github.com/Exyons/Venator/commit/dc5d70c) |
| PH16-71  | CachyOS   | `7.2.4-3-cachyos`         | 1.18 | [`edb326e`](https://github.com/Exyons/Venator/commit/edb326e) |
| PH16-71  | CachyOS   | `7.2.8-2-cachyos`         | 1.18 | [`edb326e`](https://github.com/Exyons/Venator/commit/edb326e) |
| PH16-71  | CachyOS   | `7.3.1-1-cachyos`         | 1.18 | [`edb326e`](https://github.com/Exyons/Venator/commit/edb326e) |
| PH16-71  | CachyOS   | `7.4.0-6-cachyos`         | 1.18 | v1.0, [`4c3fb70`](https://github.com/Exyons/Venator/commit/4c3fb70) |
| PH16-71  | CachyOS   | `7.4.0-6-cachyos`         | 1.18 | v1.1, [`d5420f9`](https://github.com/Exyons/Venator/commit/d5420f9) |
| PH16-71  | CachyOS   | `7.4.0-6-cachyos`         | 1.18 | v1.1.1, [`cdecc7a`](https://github.com/Exyons/Venator/commit/cdecc7a) |

Each row covers Venator as it was at that commit. Features added later weren't
part of that test. The pre-release rows were tested just before the first public
commit.

## Report another model

[Open a hardware report](https://github.com/Exyons/Venator/issues/new)
with your product name, BIOS version, distribution, kernel, keyboard USB
identifier and Venator version. If already installed, include the entries in
`/sys/class/venator/` and say which features worked. Omit serial numbers.

A matching product name alone cannot establish compatibility. Discuss any
differences in USB or firmware interfaces before trying hardware writes.
