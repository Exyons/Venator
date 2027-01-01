# Boot logo and display

The **System** screen in `venator tui` covers the startup image, display
overdrive, keyboard timeout and versions. The command line also lets you
check a logo and preview the converted file before installing it.

## Prepare a logo

Enable the boot animation and sound option in the BIOS setup menu.
The firmware ignores custom logos when that option is off. On BIOS 1.18,
`venator misc boot-sound on` did not survive a reboot.

Install ImageMagick to convert your file. Venator accepts JPEG, PNG,
BMP, WebP and GIF. The file must be at most 35 MB and a GIF can have up
to 120 frames. Width and height must each fit within 40% of the built-in
display. For a 2560 × 1600 panel the limit is 1024 × 640.

```bash
venator boot-logo status
venator boot-logo check logo.png
venator boot-logo set logo.png --preview out.jpg
```

Run the preview **without sudo**. It writes only the converted image to
the specified file. Add `--resize` to shrink an oversized image. Venator
rejects damaged files and images too large to convert.

## Install or reset

Venator checks firmware support and stores a re-encoded image in
`EFI/OEM/` on the EFI system partition, the disk partition used by the
firmware at startup. Installing and resetting require administrator access.

```bash
sudo venator boot-logo set logo.png --resize
```

Restart to see your new logo. To return to Acer’s original logo, run
`sudo venator boot-logo reset`.

## Display overdrive

LCD overdrive changes how quickly the panel responds. Check the current
setting before changing it.

```bash
venator misc lcd-overdrive
venator misc lcd-overdrive on
```

Use `venator misc lcd-overdrive off` to disable it. If the command reports
a missing device, check for `gaming0` in [Troubleshooting](09-troubleshooting.md#missing-devices).
