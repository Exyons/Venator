# Write your own lighting effects

Start with the example that matches what you want to change. Each one
includes a complete file and the command to run it. For the code behind
`gaming`, `matrix_rain` and the other presets, open the
[bundled examples](12-examples.md).

| What you want to make | File | What Venator does |
| --- | --- | --- |
| [Highlight WASD and Esc](#a-design-without-python) | `focus.json` | Looks up key names and paints them once |
| [Split the keyboard into two colours](#a-python-design) | `split.py` | Calls `render` once |
| [Pulse the whole keyboard](#a-python-animation) | `pulse.py` | Changes every key together |
| [Pulse the arrow keys](#animate-specific-keys) | `arrows.py` | Calls `render` for every frame |
| [Fade the rear lightbar](#animate-the-lightbar) | `tide.py` | Sends each `step` to the bar |
| [Pulse the middle lightbar zone](#animate-one-lightbar-zone) | `centre_pulse.py` | Keeps the left and right colours steady |
| [Pair the keyboard with three zones](#a-theme-for-both-lights) | `lagoon.json` | Applies settings to both devices once |
| [Fade both lights together](#animate-both-lights) | `ember.py` | Sends each `step` to both devices |

## Prepare your folders

Run this once as your regular user. The folders are under your home directory,
so you can edit examples without administrator access.

```bash
mkdir -p ~/.config/venator/designs/unified
mkdir -p ~/.config/venator/animations/lightbar
mkdir -p ~/.config/venator/animations/unified
```

Copy a code block into the file shown above it, then run the matching
command in your terminal. Venator looks up the **filename without its
extension**. A file with the same name as a bundled effect can override it.
Choose a new filename for experiments. Python files run as your user, so
only install code you trust.

## A design without Python

This design sets a dark purple background, marks Esc in coral and colours
W, A, S and D mint green. JSON is a text format for storing settings.
You can change the colours without writing a program.

Save as `~/.config/venator/designs/focus.json`.

```json
{
  "name": "focus",
  "base_color": "#151025",
  "cells": {"5": "#ff7755"},
  "keys": {
    "W": "#00ffbb",
    "A": "#00ffbb",
    "S": "#00ffbb",
    "D": "#00ffbb"
  }
}
```

```bash
venator rgb design focus
```

Venator paints `base_color` first, then the numbered `cells`, then the
named `keys`. On the PH16-71, cell 5 is Esc. Try adding `"Esc": "#ffffff"`
to `keys` with a comma between entries. Esc turns white because a named
key takes priority over a cell number.

If some keys stay purple, run `venator map show` to check the
[keymap](02-keyboard.md#paint-individual-keys), the list that connects
key names to cells. Venator skips names it cannot find.

## A Python design

For a pattern that follows a rule, let Python build a **frame**, the
colours of all the keys at one instant. Each cell needs three bytes for
red, green and blue, each from 0 to 255. A PH16-71 frame has
128 × 3 = **384 bytes**.

Save as `~/.config/venator/designs/split.py`.

```python
NAME = "split"
DESCRIPTION = "Red and blue halves"

def render(t, num_cells, keymap):
    half = num_cells // 2
    red = bytes((255, 0, 0))
    blue = bytes((0, 0, 255))
    return red * half + blue * (num_cells - half)
```

```bash
venator rgb design split --brightness 160
```

Venator calls `render` once with `t = 0`. The first half of the **cell
numbers** gets red and the rest gets blue. Physical key positions depend
on how the controller numbers them. To pick exact keys, use the keymap
as in the [arrow key example](#animate-specific-keys).

## A Python animation

This example brightens and dims the whole keyboard once every two seconds.
Save as `~/.config/venator/animations/pulse.py`.

```python
import math

NAME = "pulse"
DESCRIPTION = "A magenta pulse"
FPS = 30

def render(t, num_cells, keymap):
    level = (math.sin(t * math.pi) + 1) / 2
    colour = bytes((int(255 * level), 0, int(120 * level)))
    return colour * num_cells
```

```bash
venator rgb animate pulse
```

Venator calls `render` repeatedly. `t` is elapsed time in seconds and
`FPS` is the requested number of frames per second. The sine wave moves
`level` between 0 and 1. Multiply `t` by 2 inside `math.sin` to double
the speed. Run `venator rgb off` to stop the background animation.

## Animate specific keys

The four arrows brighten and fade every two seconds while the other keys
stay dim. Save as `~/.config/venator/animations/arrows.py`.

```python
import math

NAME = "arrows"
DESCRIPTION = "Blue arrows on a dim violet keyboard"
FPS = 24
PREVIEW = [(20, 8, 35), (40, 170, 255)]

def render(t, num_cells, keymap):
    frame = bytearray((20, 8, 35)) * num_cells
    level = (1 - math.cos(math.pi * t)) / 2
    colour = bytes((40, int(170 * level), int(255 * level)))
    keys = keymap.get("keys", {})
    for name in ("Up", "Down", "Left", "Right"):
        cell = keys.get(name)
        if cell is not None and 0 <= cell < num_cells:
            start = 3 * cell
            frame[start:start + 3] = colour
    return bytes(frame)
```

```bash
venator rgb animate arrows --timeout 30
```

`PREVIEW` supplies sample colours for **Scenes**. The three bytes for
cell 5 start at position 15. Replace the arrow names with `"W", "A", "S", "D"`
to move the pulse.

Keyboard animations run in the background. Here `--timeout 30` pauses
the effect after 30 idle seconds and a keypress wakes it. To stop the animation
before trying another effect, run the following.

```bash
venator rgb off
```

## Animate the lightbar

A lightbar script returns a dictionary of settings from `step(t)`.
This one varies brightness from 40 to 200 over four seconds and keeps the
whole strip turquoise. Save as `~/.config/venator/animations/lightbar/tide.py`.

```python
import math

NAME = "tide"
DESCRIPTION = "A slow turquoise fade"
FPS = 8

def step(t):
    brightness = round(120 - 80 * math.cos(math.tau * t / 4))
    return {"mode": "static", "color": "00ddcc", "brightness": brightness}
```

```bash
venator lightbar anim tide --timeout 12
```

The script runs in the foreground for three cycles. Press **Ctrl+C**
to finish early. The bar turns off when the animation ends. This command
sets one colour across the bar.

## Animate one lightbar zone

On a [three-zone lightbar](03-lightbar.md#control-each-lightbar-zone),
keep the left side red and the right side blue while the middle fades
from dark to white and back every four seconds.

Use `unified anim` for this example. In v1.1.1 it reads `zone_colors`,
while `lightbar anim` only handles a single colour for the strip.
Returning just the `lightbar` section leaves the keyboard alone.

Save as `~/.config/venator/animations/unified/centre_pulse.py`.

```python
import math

NAME = "centre_pulse"
FPS = 6

def step(t):
    level = round(255 * (1 - math.cos(math.tau * t / 4)) / 2)
    middle = f"{level:02x}" * 3
    return {
        "lightbar": {
            "mode": "zones",
            "zone_colors": f"ff0000 {middle} 0000ff",
            "brightness": 150
        }
    }
```

```bash
venator unified anim centre_pulse --timeout 12
```

Each frame repeats the same two hexadecimal digits for red, green and
blue to make a shade of grey. Only the middle colour changes. The shared
brightness stays at 150. After three cycles or **Ctrl+C**, the bar holds
its last colours. Run `venator lightbar off` to switch it off.

## A theme for both lights

Set the keyboard to a steady blue and give the three lightbar zones
different colours. Save as `~/.config/venator/designs/unified/lagoon.json`.

```json
{
  "name": "lagoon",
  "keyboard": {
    "mode": "static",
    "color": "#0078d4",
    "brightness": 170
  },
  "lightbar": {
    "mode": "zones",
    "zone_colors": "0055ff 00ddcc 8040ff",
    "brightness": 150
  }
}
```

```bash
venator unified apply lagoon
```

`zone_colors` is a single string with three space-separated colours in
left, middle and right order. Leave off the `#` in this string. On a bar
without separate zones, use `"mode": "static"` and replace the
`zone_colors` entry with `"color": "#00ddcc"`. You can leave out the
entire `keyboard` or `lightbar` section to keep that device unchanged.

## Animate both lights

A unified animation returns both sets of settings from one `step(t)`.
Calculating one brightness value for each frame keeps the keyboard and
bar in sync. If a keyboard animation is running, stop it first with
`venator rgb off` so it cannot overwrite these frames.

Save as `~/.config/venator/animations/unified/ember.py`.

```python
import math

NAME = "ember"
DESCRIPTION = "Matching amber pulses"
FPS = 6

def step(t):
    brightness = round(125 - 95 * math.cos(math.tau * t / 5))
    light = {"mode": "static", "color": "ff7020", "brightness": brightness}
    return {"keyboard": light, "lightbar": light}
```

```bash
venator unified anim ember --timeout 15
```

After 15 seconds or **Ctrl+C**, both devices hold the last frame.
Run `venator unified apply off` to turn them off. To return to a saved
keyboard layout, see [profiles and login](04-profiles.md).

## Check that Venator found the files

```bash
venator rgb design --list
venator rgb animate --list
venator lightbar anim list
venator unified list
venator unified anim list
```

If an effect is missing, check the folder, filename and extension.
The lightbar commands require a detected [lightbar](09-troubleshooting.md#missing-devices).
For a working example in each format, browse the [bundled source code](12-examples.md).
