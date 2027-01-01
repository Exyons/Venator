# Profiles and login

Use a **keyboard profile** to save a layout of individual keys. Use a
[unified theme](03-lightbar.md#match-both-lights) for a pair of keyboard
and lightbar effects. Your [power policy](06-power.md) applies independently
of both.

## Save a keyboard layout

```bash
venator rgb design gaming
venator profile save my-setup
venator profile list
venator profile load my-setup
```

The saved file contains keyboard settings and a snapshot of the colours
at the time you saved it. Use `venator profile show my-setup` to inspect
the file or `venator profile delete my-setup` to remove it.

## What returns at login

Venator updates a special profile called `default` as you change the keyboard
and lightbar. It can also remember a running keyboard animation. The
`venator-restore` service loads this profile when you log in and applies the
power policy for the current source.

Since **v1.1.1**, loading a named profile also updates `default`. The
**Scenes** screen shows your own saved profiles and hides `default`.
Use `venator profile show default` to check what will return, or
`venator profile load default` to restore it immediately.

## Load a profile with an idle timer

To restore the layout above and switch off its lights after 30 seconds
without a keypress, run the following.

```bash
venator profile load my-setup --timeout 30
```

Press a key to wake the lights. The timer accepts 0–60 seconds. Set it to
`0` to disable the timer. In the terminal interface, loading a profile
keeps the timeout you chose on the **System** screen.

If an older version saved a profile or theme as `off` while the keyboard
was asleep, recreate the lighting and save it again. Version 1.1.1
remembers the lit mode even when you save during a timeout.

## Check the services

The installer tries to enable both user services for the account that
ran `sudo`. Inspect them from your own desktop session.

```bash
systemctl --user status venator-restore venator-powerwatch
```

`venator-restore` runs once and can show as inactive after success.
`venator-powerwatch` keeps running to detect charger changes. If the
installer could not enable them, run these as your regular user.

```bash
systemctl --user enable --now venator-restore
systemctl --user enable --now venator-powerwatch
```

A separate system service, `venator-perms`, gives members of the `venator`
group write access to power and battery settings. For permission problems
see [Troubleshooting](09-troubleshooting.md#permission-denied).
