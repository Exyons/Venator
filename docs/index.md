# Venator for Linux

Control lighting, power and charging on the **Acer Predator Helios 16**.
These guides cover [Venator v1.1.1](https://github.com/Exyons/Venator/releases/tag/v1.1.1).

[Install Venator](INSTALL.md) ·
[Check your model](MODELS.md)

## Try a lighting theme

Set the keyboard and rear lightbar together. Run this command after installation.

```bash
venator unified apply rainbow
```

Use `venator unified list` to see every theme or `venator unified apply off` to
turn both lights off. [See the code for these themes](12-examples.md#unified-themes).

## Find a guide

| I want to… | Start here |
| --- | --- |
| Explore the controls | [Terminal interface](01-terminal.md) |
| Highlight WASD or display an image | [Keyboard lighting](02-keyboard.md) |
| Set three separate colours behind the screen | [Lightbar zones](03-lightbar.md#control-each-lightbar-zone) |
| Bring my settings back at login | [Profiles and services](04-profiles.md) |
| Write a design or animation | [Custom effects](05-custom-effects.md) |
| Copy and adapt a built-in preset | [Lighting examples](12-examples.md) |
| Switch profiles when I unplug | [Power and cooling](06-power.md) |
| Cap the battery at 80% or charge a phone while shut down | [Battery and USB](07-battery.md) |
| Replace the startup image | [Boot logo and display](08-boot-logo.md) |
| Fix a build error or a dark keyboard | [Troubleshooting](09-troubleshooting.md) |

## Inside Venator

Read [how Venator works](10-architecture.md), look up the
[driver attributes](sysfs.md) or [contribute a change](11-contributing.md).
See the [changelog](https://github.com/Exyons/Venator/blob/main/CHANGELOG.md)
for the history of each release.

Venator is an unofficial project. Firmware behaviour can vary between
models and BIOS versions. Check [hardware support](MODELS.md) before
using it on another laptop.
