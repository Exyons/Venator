# Lightbar and themes

The PH16-71 has a rear lightbar with three zones. Use `lightbar` to change
it independently or `unified` to set it together with the keyboard.

## Set a colour or effect

```bash
venator lightbar status
venator lightbar modes                       # list effect modes
venator lightbar set --mode static --color 00ffcc --brightness 150
venator lightbar mode breathing
venator lightbar off
venator lightbar wake                         # recover a stuck-off bar
```

`set` updates several fields together. Brightness and speed both accept
0–255. Choose `static` to give the whole bar one colour.

## Control each lightbar zone

On the PH16-71, `venator lightbar zones` takes three six-digit RGB colours
in **left, middle, right** order. The keyboard keeps its current settings.
To check that your lightbar reports three zones, run this command.

```bash
cat /sys/class/venator/lightbar0/zone_count
```

If the result is `0`, the driver reports no separate zones. If it is `3`,
set the left zone to red, the middle to green and the right to blue.
The brightness setting applies to all three.

```bash
venator lightbar zones ff0000 00ff00 0000ff --brightness 150
```

To change **only the middle zone** to white, keep the first and last
colours and replace the second with `ffffff`.

```bash
venator lightbar zones ff0000 ffffff 0000ff --brightness 150
```

Each command sends all three colours. If you started with different
colours, run `venator lightbar status` and copy the two values you want
to keep from `zone_colors`. Use `000000` for any zone you want dark.

You can also [save the three colours as a theme](12-examples.md#lightbar-zones)
or [animate just the middle zone in Python](05-custom-effects.md#animate-one-lightbar-zone).

## Match both lights

```bash
venator unified list
venator unified apply ocean
```

| Theme | Keyboard and rear lightbar |
| --- | --- |
| `rainbow` | Both cycle through the spectrum |
| `ocean` | Both breathe blue |
| `sunset` | Both breathe orange |
| `forest` | Steady green keys with a breathing green bar |
| `cyber-mauve` | Breathing magenta keys with a neon bar |
| `red-alert` | Both stay red |
| `off` | Both switch off |

[View the JSON for every theme](12-examples.md#unified-themes) to change
the colours and effects yourself.

With a built-in keyboard effect or solid colour selected, save your own
combination and recall it later.

```bash
venator unified save evening
venator unified apply evening
```

The theme lives in `~/.config/venator/designs/unified/evening.json`.
Either section can be omitted to leave that device alone. For a layout
painted key by key, use a [keyboard profile](04-profiles.md) instead.

## Synchronised animations

For frame-by-frame control, run a unified animation. These run in the
foreground. Press **Ctrl+C** to stop on the current frame or use
`--timeout` to stop after a fixed number of seconds.

```bash
venator unified anim list
venator unified anim dawn --timeout 120
venator unified anim rainbow_sync
```

For just the rear strip, run `venator lightbar anim list`, then replace
`list` with a name. Use `venator unified apply off` to switch off both
lights after an animation. Copy the source for
[lightbar animations](12-examples.md#lightbar-animations) or
[unified animations](12-examples.md#unified-animations).
