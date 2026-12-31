# Custom effects

A design sets the keyboard colours once. An animation calculates a new
set of colours many times a second. Create the folders in your own account.

```bash
mkdir -p ~/.config/venator/designs ~/.config/venator/animations
```

Files appear in the **Scenes** screen and the command-line lists. A user
file with the same name as a bundled effect takes precedence. Python
effects run code as your user, so only install scripts you trust.

## A design without Python

Save the following as `~/.config/venator/designs/focus.json`. Venator fills
the background, applies numbered cell overrides, then looks up the named
keys in your [keymap](02-keyboard.md#paint-individual-keys).

```json
{
  "name": "focus",
  "base_color": "#151025",
  "cells": {"5": "#ff7755"},
  "keys": {"W": "#00ffbb", "A": "#00ffbb", "S": "#00ffbb", "D": "#00ffbb"}
}
```

Run `venator rgb design focus`. On the supplied map cell 5 is Esc.

## A Python design

The function `render(t, num_cells, keymap)` returns three bytes per cell
in red, green, blue order. On the PH16-71 that means **384 bytes** for
128 cells. A design runs once with `t = 0`. Cell order follows the
controller, so use `keymap["keys"].get("W")` to locate a physical key.

Save this as `~/.config/venator/designs/split.py` and run
`venator rgb design split`.

```python
NAME = "split"
DESCRIPTION = "Red and blue halves"

def render(t, num_cells, keymap):
    half = num_cells // 2
    return bytes((255, 0, 0)) * half + bytes((0, 0, 255)) * (num_cells - half)
```

## A Python animation

Save this as `~/.config/venator/animations/pulse.py`. Venator calls
`render` with the elapsed time in seconds. `FPS` sets the number of
frames per second. The sine wave makes the whole keyboard brighten
and fade once every two seconds.

```python
import math

NAME = "pulse"
DESCRIPTION = "whole keyboard breathes magenta"
FPS = 30

def render(t, num_cells, keymap):
    level = (math.sin(t * math.pi) + 1) / 2          # 0..1, ~0.5 Hz
    r, g, b = int(255 * level), 0, int(120 * level)
    return bytes((r, g, b)) * num_cells
```

Run `venator rgb animate pulse` and stop it with `venator rgb off`.
An optional `PREVIEW` list such as `[(255, 0, 120), (80, 0, 40)]` gives
the terminal interface colours to display without running your script.

## Bundled examples

Explore [keyboard designs](https://github.com/Exyons/Venator/tree/main/cli/designs)
and [keyboard animations](https://github.com/Exyons/Venator/tree/main/cli/animations).
For [unified animations](https://github.com/Exyons/Venator/tree/main/cli/animations/unified),
use `step(t)` to return a dictionary with `keyboard` and `lightbar` settings
instead of sending a frame of individual keys.
