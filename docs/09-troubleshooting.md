# Troubleshooting

Start by comparing the installed command and the loaded driver, then check
which devices the module created.

```bash
venator --version
uname -r
lsmod | grep venator
ls /sys/class/venator/
```

If the versions differ after an update, reboot and check again. If the
driver is missing, check the build and signing steps below.

## Kernel headers missing

`/lib/modules/$(uname -r)/build` must point to the development files for
the running kernel. Install the [matching packages](INSTALL.md#dependencies).
If a package update installed headers for a newer kernel, boot that kernel
first and rerun the installer.

## Clang flags rejected on CachyOS

An error such as `unrecognized command-line option '-mllvm'` usually means
GCC tried to compile against a Clang kernel. Install `clang lld llvm` and
rerun `sudo ./install.sh`. For a manual compilation use
`make -C kernel LLVM=1`.

## Missing module after a kernel upgrade

On Fedora, check `journalctl -t venator-hook -b` and verify that the new
kernel has its matching `kernel-devel` package. The hook logs failures
without interrupting the kernel upgrade. On other distributions, rerun
the [installer](INSTALL.md#kernel-upgrades) after booting the new kernel.

## Key was rejected by service

The kernel could not verify the module signature. Check that you used
`--secureboot` and enrolled the certificate corresponding to the signing
key. For a new Fedora key, use the exact import command printed by the
installer and complete **Enroll MOK** on reboot.
See [Secure Boot](INSTALL.md#secure-boot).

## Permission denied

After installation, log out of your entire desktop session and back in.
Check group membership and device permissions.

```bash
id -nG
ls -l /sys/class/venator/keyboard*/mode
systemctl status venator-perms
```

The keyboard control should belong to group `venator` and allow group
writes. The `input` group is needed for the keyboard idle timer. If the
driver loaded before the device rules, ask the device manager (udev)
to process the devices again.

```bash
sudo udevadm control --reload
sudo udevadm trigger -s venator -c add
```

## Missing devices

- **Keyboard stays dark.** Check the [USB identifier](MODELS.md#identify-your-laptop)
  and look for `keyboard0` or another numbered keyboard. If present,
  try `venator rgb static '#ffffff' --brightness 200`.
- **No lightbar0 or gaming0.** The developer module `wmbh_probe` can
  claim the same firmware interface. Check `lsmod | grep wmbh_probe`.
  If you loaded it for diagnostics, unload it with `sudo rmmod wmbh_probe`
  and reboot with Venator installed.
- **No battery0.** The kernel’s `acer_wmi_battery` driver can claim the
  battery first. The installer sets the load order for the next boot.
  Check `venator battery info` after restarting.
- **No usb0.** The module only creates this control if the firmware
  reports the expected layout. Inspect `journalctl -k -b | grep -i venator`
  and include the relevant lines in a [model report](MODELS.md#report-another-model).

## Missing terminal interface

Read the installer’s TUI message. Confirm you have `curl` or `wget`, a
matching [release binary](https://github.com/Exyons/Venator/releases),
a 64-bit Intel or AMD CPU and glibc 2.34 or newer. Retry the installer
with network access, or use the [Blood build path](INSTALL.md#what-gets-installed).
If the checksum fails, leave the download uninstalled and use the CLI.

## Power profile keeps changing

Check `venator power-policy` and `systemctl --user status venator-powerwatch`.
If the policy is correct, run `venator power` to look for
[competing managers](06-power.md#other-power-managers).
