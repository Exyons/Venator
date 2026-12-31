# Changelog

New features raise the second number (1.1). Fix-only releases add a third
(1.0.1). Changes that break existing commands or saved profiles raise the
first (2.0).

## v1.1.1 (not released yet)

### Changed
- The Scenes screen only shows profiles that you saved. `default`, where
  Venator keeps the current look for the next login, is no longer among them.

### Fixed
- A saved profile that you load now comes back at the next login. Before, the
  last look set by hand came back instead, also after the keyboard timeout.
- With a key remapper or a hotkey program such as the one of GPU Screen
  Recorder running, the keyboard timeout turned the light off even while
  typing, and no key brought it back.
- A profile or theme saved while the keyboard timeout had turned the light off
  was saved as "off", so loading it left the keyboard dark. Profiles saved that
  way by an older version have to be saved again.
- `venator rgb key` and `rgb keys` no longer wipe the other painted keys when
  the timeout had turned the light off.
- Loading a profile in the interface no longer turns the keyboard timeout off.
  For the command there is `venator profile load NAME --timeout SECONDS`.
- The interface is also installed on systems that don't run programs from
  `/tmp`. The installer said that glibc was too old there.
- Colours changed in the interface reach the keyboard if the driver gave it
  another number than 0.
- Without a keyboard, for example while it is still starting at login, the
  command no longer takes the lightbar for one.

## v1.1 (2026-12-31)

### Added
- **A new terminal interface** for `venator tui`, written in Blood. Colours
  change on the laptop while you drag, and it works with mouse and keyboard.
  - Colour single keys by clicking them, dragging over them or typing their
    names.
  - Scenes, designs, animations and saved profiles on one screen, with
    previews.
  - The health of your disks, through `udisks2`.
  - LCD overdrive, which needed the command before, and previews of the boot
    logo.
  - Several themes, for dark and light terminals.
- `install.sh` installs it ready-made, after checking its checksum, or builds
  it if you have Blood 0.0.28.

### Changed
- The new interface replaces the Python one, so `python3-textual` is no longer
  needed. Where it can't run (glibc older than 2.34, or no 64-bit Intel or AMD
  processor), every setting still works as a command.
- Calibration only starts with the charger connected.

### Fixed
- Battery, lightbar, USB charging and overdrive could fail or show wrong
  values when they were used at the same moment. The kernel module now makes
  one firmware call at a time, and reads battery and USB charging values twice
  because Acer's own Linux driver can still get in between.
- The keyboard timeout could turn the keyboard dark with no way to wake it, for
  users outside the `input` group. It is now ignored for them.
- On Arch, Debian and others, updating kept the old kernel module running until
  the next reboot. The installer now replaces it.
- `make uninstall` with `DESTDIR` no longer touches the running system.

## v1.0 (2026-12-31)

The first numbered version. Tested on a PH16-71 with BIOS 1.18 and kernel
7.4.0-6-cachyos.

### Added
- **Keyboard:** effect speed (1-9) and rainbow direction.
- **Lightbar:** a separate colour for each of the 3 zones.
- **Boot logo:** use your own image or animated GIF at power-on, with checks
  that refuse unsuitable files.
- **USB charging while off:** on until the battery drops to 10, 20 or 30%.
- `venator --version`, and this changelog.

### Fixed
- LCD overdrive could not be set.
- Calibration status was read from the wrong place.
- `battery0` could be missing after a boot.
- `lightbar off` left the middle zone lit.

### Known limits
- Boot sound changes made from Linux are lost at the next boot. Use the BIOS
  menu.
- The boot logo needs the BIOS option for the boot animation and sound.

Everything before this, from the first public commit in June 2026, was
unnumbered.
