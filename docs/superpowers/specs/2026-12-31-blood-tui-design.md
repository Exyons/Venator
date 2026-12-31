# Venator TUI in Blood: design

Status: screens, look and approach approved on 2026-12-31. You then changed the
language from Rust to Blood; the parts that changed are How it works,
Installing and Checking it. Build plan:
`docs/superpowers/plans/2026-12-31-blood-tui.md`.

"You" marks what the owner decided. "Call" marks a choice made for them that
they can change.

## Why

You: the current TUI is ugly and laggy. You mostly open it to change keyboard
and lightbar colours and to see the power mode.

Measured on the current Textual version (no real terminal, 160x50):

| | Now | Target (call) |
|---|---|---|
| Launch to usable | 0.68 s | first frame under 0.1 s |
| Switching to Keyboard, Battery, Lightbar, Unified | 0.30-0.43 s | next frame, under 20 ms |
| CPU when idle, Home / Power | 7.9% / 12.1% of a core | under 1% |
| Colour change | a new Python process, 0.07 s before any work | follows the drag |

## Goals

- Changing a colour is the first thing on screen and is visible on the
  hardware while you drag.
- The power mode is visible on every screen and changes with one key or click.
- Everything the current TUI does is still possible (see Parity).
- Looks like one calm design: dark neutral background, one accent.
- Works in a half-width niri column; shows more when fullscreen.
- Every action works by keyboard and by mouse.

## Non-goals

- Rewriting the `venator` command, the kernel module, or the Python animations
  and designs.
- New hardware features in this version. They come next; see After the TUI.
- Imitating the keyboard's built-in effects frame by frame in the preview.

## Would count as failure

- A drag that makes the interface stutter or leaves a queue of old colours
  playing out.
- Any continuous redraw while nothing changes.
- A colour that looks right but is gone after the next login.
- Losing a feature because it was awkward to move.

## Approaches considered

1. **Every change through the `venator` command.** Simplest. Each change waits
   for Python to start, so dragging stays laggy.
2. **Live colours straight to the driver, everything else through `venator`.**
   You picked this. Dragging is immediate and the tested code stays. The cost
   is a little colour code in two places.
3. **Rewrite all of Venator in one new program.** Tidy, but about 4,100 working
   lines to redo and retest, and Python is still needed for animations.

## Screens

Five screens on keys `1` to `5`. A header with temperatures, fans, charger and
battery, and the power mode row, stay on top of all of them.

```
 VENATOR            CPU 48°  GPU 44°  fans 1782/1763   AC  80%
 POWER   Eco   Quiet  [Balanced]  Performance   Turbo
 ──────────────────────────────────────────────────────────────
 ▸ KEYBOARD   static                 LIGHTBAR   zones
   ┌ live key preview ───────────┐     ▐████▌▐████▌▐████▌
   │ ▇▇▇▇▇▇▇▇▇▇▇▇▇▇▇▇▇▇▇▇▇▇▇▇▇▇▇ │      left   mid   right
   └─────────────────────────────┘
 ──────────────────────────────────────────────────────────────
   COLOUR  #c800ff   ■ ■ ■ ■ ■ ■ recent
   hue         ━━━━━━━━━━━━━●━━━━
   saturation  ━━━━━━━━━━━━━━━━━●
   brightness  ━━━━━━━━━━━━●━━━━━
   EFFECT  [static] breathing  rainbow  snake  ripple  more…
 ──────────────────────────────────────────────────────────────
 1 Lights  2 Scenes  3 Power  4 Battery  5 System      ? help
```

1. **Lights.** Pick a target (keyboard, whole lightbar, one zone, or selected
   keys), then colour, brightness and effect. Speed appears for moving effects
   and direction for the rainbow. Clicking or dragging over keys in the preview
   selects them for painting; this replaces the Paint Keys tab.
2. **Scenes.** Colour, brightness, speed and effect for the keyboard and
   lightbar together, with only the effects both have. Below it, one list with
   a filter: unified themes, designs, animations and
   saved profiles. Enter applies. Profiles can be saved, loaded and deleted.
3. **Power.** Modes, the separate charger and battery choices (with Advanced),
   detach and attach other power managers, fans and all temperatures.
4. **Battery.** Status, 80% limit, calibration, USB charging while off.
5. **System.** Boot logo, LCD overdrive, keyboard timeout, theme, versions.

Under 110 columns the screens are one column, as above. At 110 or more, Lights
puts the preview beside the colour controls and Power puts temperatures beside
the modes. Under 60x20 it asks for a larger window. (Call)

## Look

- Dark neutral background, thin rules instead of boxes, one accent.
- The accent is the current keyboard colour. It is lightened when too dark to
  read. When the keyboard is off or multicoloured, it is Predator red. (Call)
- `t` cycles three themes: keyboard colour, fixed red, terminal colours. The
  choice is remembered in `~/.config/venator/tui.json`. (Call)
- No banner, shimmer or spinning fans. Fans show as a number and a short bar.

## Input

- `1`-`5` screens, Tab and arrows to move, Left/Right to adjust, Enter to
  apply, `p` to focus the power row, `t` theme, `?` help, `q` or Esc to quit.
- `#` types a hex colour.
- Click to select, drag sliders. The wheel only scrolls and never changes a
  value.

## How it works

You: written in Blood. One program, `venator-tui`, using Blood 0.0.28 and its own
first-party `tui` package; no other dependencies. Source goes in `tui-blood/`
until the old TUI is removed, then moves to `tui/`.

Tried on this laptop with small throwaway programs before planning:

| | Result |
|---|---|
| First frame | 3 ms |
| Idle for 5 seconds | 0.0% CPU, nothing redrawn |
| 600 mouse moves while a second thread writes the values | 6% CPU, the last value written |
| Memory / program size | 3.5 MB / 1.1 MB |
| Mouse drag, position inside a slider, 24-bit colour | work |
| Handing the terminal to another command and coming back | works |
| Terminal restored after quit, `SIGTERM` and a crash | works |

What choosing Blood means:

- It is version 0.0.28 and promises no compatibility before 1.0. The compiler
  and package versions are pinned, so the TUI keeps building; moving to a newer
  Blood may mean editing code, and is done on purpose, never automatically.
- Few people have the compiler, so most will use the ready-made program.
- If Blood ever becomes a dead end, only the TUI is affected. The driver and
  the `venator` command do not depend on it.

- **Interface thread.** Handles input and drawing. It never waits for hardware
  or a command. It draws only after input or changed data, at most 60 times a
  second, 30 on battery.
- **Reader thread.** Reads `/sys` every second while the window is in use:
  power profile, temperatures, fans, charger, battery, light state. It reports
  only values that changed.
- **Live colour threads,** one for the keyboard and one for the lightbar. Each
  holds only the newest colour, so old ones are dropped. The driver's zone
  update takes at least 0.12 s because of the gaps Acer's own code uses, so
  zones update about 8 times a second and the keyboard faster. Those gaps stay.
- **Command thread.** Runs `venator` commands one at a time, in order.

The threads only send messages. All decisions, such as when to save, are made in
the interface thread, so they can be tested without threads or hardware.

**A drag, step by step**

1. If an animation is running, `venator` first applies a solid colour, which
   stops the animation cleanly.
2. While dragging, colours go straight to the driver. The keyboard gets
   `color`, `brightness`, then `apply`. The lightbar gets `zone_colors` when
   needed, then `set`.
3. On release, live writing stops and the last write finishes. Then the same
   colour is sent once through `venator`, which saves it for the next login.
4. Quitting during a drag does step 3 before exiting.

If the current effect ignores colour (rainbow, for example), changing the
colour switches the target to static. `COLOUR_MODES` in `cli/venator` is the
reference list. (Call)

## When something goes wrong

- A failed command shows its own message in the bottom line until the next
  action, and the controls go back to what the hardware reports.
- No driver loaded: Lights explains how to load it; other screens still work.
- An older driver without speed, direction or zones: those controls are hidden.
- No permission to write: say which group is needed, and disable live colours.
- Boot logo needs a password: the TUI steps aside, runs `sudo venator
  boot-logo`, waits for Enter, then comes back.
- A crash restores the terminal before printing the error.

## Parity

| Current | New place |
|---|---|
| Home | Header, power row and Lights |
| Keyboard: brightness, effects, speed, direction, off | Lights |
| Keyboard: designs, animations, profiles | Scenes |
| Keyboard: paint keys, by selection or by name, reset | Lights |
| Keyboard: timeout | System |
| Power: modes, automatic choices, managers, fans, temps | Power |
| Battery: limit, calibration, USB charging | Battery |
| Lightbar: modes, colour, brightness, speed, zones | Lights |
| Unified: scenes, open folder | Scenes |
| Boot logo: check, install, resize, restore | System |
| Themes, help, refresh | `t`, `?`, automatic |

LCD overdrive is new to the TUI; the command already has it.

## Installing

- `venator tui` starts the new program. It goes in
  `/usr/local/lib/venator/venator-tui`.
- `install.sh` uses the ready-made program for this version: it downloads it
  from the matching GitHub release and checks its SHA-256. If Blood 0.0.28 is
  installed, it builds from source instead, as the normal user, never as root.
  It never installs Blood itself. (Call)
- The ready-made program runs on any x86-64 processor and needs glibc 2.34 or
  newer: Ubuntu 22.04, Debian 12, Fedora 35, or a current Arch. Older systems
  keep the Python TUI until it is removed, then only have the command. (Call)
- The Python TUI stays as `venator tui --old` until every Parity row is
  confirmed on the laptop. Then it and the Textual dependency are removed.
  (Call)
- This is a new feature, so it is v1.1. (Call)

## Checking it

- The `/sys` folder and `venator` path can be replaced, so tests use fake files
  and a fake command and never touch the hardware.
- Tests cover: only the newest colour is written; one save after a drag; the
  save happens after the last live write; quitting mid-drag; older drivers;
  failed commands.
- Screens are drawn in memory at 60, 80, 120 and 200 columns and checked.
- The targets in the first table are measured the same way as the old TUI.
- The owner tests colours, effects and power modes on the PH16-71 before
  anything is committed.

## Order of work

1. Header, power row and Lights, with live colours. Usable on its own; try it
   on the laptop before going further.
2. Scenes and Power.
3. Battery and System.
4. Installer, docs, then removal of the Python TUI.

## After the TUI

You: add the other hardware features as next steps. In order: fan control, the
keyboard light's 30-second timeout, the heartbeat effect, discrete-GPU-only
mode, Windows key lock, CoolBoost. What is known about each, and the risk, is
at the end of the build plan. The last three need their firmware calls
confirmed before they are promised.
