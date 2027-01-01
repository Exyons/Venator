# Lighting examples

Open a filename to copy the command and source for that preset.
For your own version, [create the folders](05-custom-effects.md#prepare-your-folders)
and save a copy with a new name. Keep the file extension, but leave it
out of the command.

## Keyboard designs

A design draws one frame. Start with `gaming.json` to highlight WASD,
`coding.json` for symbols and function keys or `navigation.json` for
the arrow keys. These files use a [keymap](02-keyboard.md#paint-individual-keys).
The Python designs calculate colours from cell numbers.

Save your copy in `~/.config/venator/designs/`.
[Browse the design files on GitHub](https://github.com/Exyons/Venator/tree/main/cli/designs).

<!-- presets: designs -->

### Adapt a design to your keyboard

Save a copy of `gaming.json` as `~/.config/venator/designs/gaming_blue.json`.
Change the colour of `W` to `#0088ff` and run `venator rgb design gaming_blue`.

If Venator reports missing names, the rest of the design still applies.
Run `venator map show` to check the spelling on your machine. With the
PH16-71 keymap supplied in v1.1.1, make these edits in your own copies.

| File | Change |
| --- | --- |
| `gaming.json` | Rename `LCtrl` to `Ctrl` for the left Control key. |
| `coding.json` | Rename `Enter` to `Return` for the main Enter key. |
| `navigation.json` | Omit `PgUp`, `PgDn`, `Home` and `End`. They have no entries in this map. |

## Keyboard animations

Try `rolling_rainbow.py` to see how time changes the colour of a cell,
`wasd_pulse.py` for named keys or `matrix_rain.py` for movement down
the columns. `lightning.py` contains bright flashes. Animations continue
in the background until you run `venator rgb off` or set another look.

Save your copy in `~/.config/venator/animations/`.
[Browse the animation files on GitHub](https://github.com/Exyons/Venator/tree/main/cli/animations).

<!-- presets: animations -->

## Lightbar zones

Save a red, white and blue preset for the PH16-71 rear lightbar. The
three colours run from left to right. Omitting the `keyboard` section
keeps the keys unchanged.

Save as `~/.config/venator/designs/unified/tricolour.json`.

```json
{
  "name": "tricolour",
  "lightbar": {
    "mode": "zones",
    "zone_colors": "ff0000 ffffff 0000ff",
    "brightness": 150
  }
}
```

```bash
venator unified apply tricolour
```

For a quick change, [set the zones from the terminal](03-lightbar.md#control-each-lightbar-zone).
For movement, [pulse the middle zone in Python](05-custom-effects.md#animate-one-lightbar-zone).

## Lightbar animations

`rainbow_cycle.py` changes the colour of the whole strip.
`breathing_rotate.py` lets the firmware handle the fade while Python
changes the colour. Press **Ctrl+C** to stop and turn the bar off.

Save your copy in `~/.config/venator/animations/lightbar/`.
[Browse the lightbar files on GitHub](https://github.com/Exyons/Venator/tree/main/cli/animations/lightbar).

<!-- presets: animations/lightbar -->

## Unified themes

A theme sets the keyboard and lightbar together. Compare `ocean.json`,
which gives both lights the same effect, with `forest.json`, which
keeps the keyboard steady while the bar fades. The `sunset.json` theme
controls both lights, while the `sunset.py` keyboard design paints only
the keys.

Save your copy in `~/.config/venator/designs/unified/`.
[Browse the theme files on GitHub](https://github.com/Exyons/Venator/tree/main/cli/designs/unified).

<!-- presets: designs/unified -->

## Unified animations

`rainbow_sync.py` uses one colour calculation for both devices so they
stay in sync. `color_pulse.py` changes brightness and `dawn.py` simulates
sunrise. Stop a background keyboard effect with `venator rgb off` before
starting one of these. **Ctrl+C** holds the last frame. Use
`venator unified apply off` to switch both lights off.

Save your copy in `~/.config/venator/animations/unified/`.
[Browse the unified animations on GitHub](https://github.com/Exyons/Venator/tree/main/cli/animations/unified).

<!-- presets: animations/unified -->
