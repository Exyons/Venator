# Keyboard lighting

RGB means red, green and blue. In a colour like `'#ff0000'` each pair of
hexadecimal digits sets one channel, from `00` to `ff`. Keep the quotes
so your shell passes the `#` to Venator.

## Solid colours and effects

Check the current settings, then try one command at a time. Each `rgb`
command applies immediately.

```bash
venator status
venator rgb static '#ff0000'
venator rgb effect breathing --color '#0000ff'
venator rgb effect rainbow --speed 9 --direction left
venator rgb off
```

Speed ranges from 1 to 9, with 9 fastest. Rainbow supports `left`, `right`,
`up`, `down`, `clockwise` and `anticlockwise`. See the
[effect table](sysfs.md#available-modes) for every mode and which ones
accept a colour.

## Paint individual keys

The installer supplies a PH16-71 keymap, a file that pairs key names with
lighting cells. Start with a dim background, then add the keys you want
to highlight.

```bash
venator rgb fill '#160e28'
venator rgb key F1 '#ff0000'
venator rgb keys 'W,A,S,D' '#00ff00'
```

Use `venator map show` to check names. If your layout differs, back up
`~/.config/venator/keymap.json` and run `venator map discover`. It lights
one cell at a time so you can record the corresponding key.

With Pillow installed, `venator rgb image wallpaper.png` maps an image
across the 128 cells. For a raw RGB frame, see `venator rgb perkey --help`.

## Designs and animations

A design draws a layout once. An animation redraws it continuously.

```bash
venator rgb design --list
venator rgb design pride
venator rgb design gaming --brightness 200
```

```bash
venator rgb animate --list
venator rgb animate rolling_rainbow
venator rgb animate fire --timeout 60
```

Keyboard animations run in the background. Use the **Fn brightness keys**
to adjust a running animation. To **stop it**, run `venator rgb off` or
choose a static colour or design.

`--timeout 60` pauses the animation after 60 seconds without a keypress
and resumes it when you type. The range is 0–60 seconds. Zero disables
Venator’s idle timer. The timer needs access to keyboard events through
the `input` group.

Copy a [bundled design](12-examples.md#keyboard-designs) or
[animation](12-examples.md#keyboard-animations), or
[write your own effect](05-custom-effects.md).

## Stage several changes

The low-level `mode`, `color`, `brightness` and `effect-id` commands
stage settings in the driver. Use `venator apply` once at the end or add
`--apply` to the last command. Brightness ranges from 0 to 255.

```bash
venator mode static
venator color '#0078d4'
venator brightness 200 --apply
```

For an explicit firmware effect byte, use `venator effect-id 0x14` followed
by `venator apply`. Clear the override with `venator effect-id 0 --apply`
to use the named mode again.
