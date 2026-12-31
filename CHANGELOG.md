# Changelog

New features raise the second number (1.1). Fix-only releases add a third
(1.0.1). Changes that break existing commands or saved profiles raise the
first (2.0).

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
