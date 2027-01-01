# Power and cooling

Run `venator power` to see your current mode, the choices offered by the
kernel and any active power managers. The available modes depend on your
firmware. They can include Eco, Quiet, Balanced, Performance and Turbo.

## Change mode now

```bash
venator power balanced
```

Replace `balanced` with another available mode, such as `turbo`. This
changes the current mode. Set a policy if you want Venator to select a mode
automatically when you connect or disconnect the charger.

## Choose a mode for each power source

The defaults are **Balanced on AC power** (plugged in) and **Quiet on
battery**. The following example switches to Performance at your desk
and Balanced on the move.

```bash
venator power-policy ac performance
venator power-policy battery balanced
venator power-policy
```

Changing the current source’s setting applies it immediately.
`venator-powerwatch` detects charger changes. The policy lives in
`~/.config/venator/power-policy.json`. Use `venator power-policy apply`
to apply it again or `venator power-policy clear` to remove your choices.

Battery mode normally accepts Eco, Quiet and Balanced. An explicit
`venator power-policy battery turbo --advanced` overrides this restriction.
Higher power modes can drain the battery faster and increase fan noise.

## See fan speeds and temperatures

```bash
venator fan
venator thermal
```

`fan` reports revolutions per minute (RPM). `thermal` also shows available
processor, graphics, chassis and storage temperatures. Venator currently
reads fan speeds. The firmware controls them.

## Link a colour to a mode

Give a mode a keyboard colour so you can recognise it when using
`venator power`. Adding a mapping enables the feature.

```bash
venator power-rgb set turbo '#ff0000'
venator power-rgb list
```

Use `venator power-rgb disable` to pause colour changes while keeping
your mappings, or `venator power-rgb enable` to resume.

## Other power managers

If your selection keeps changing, inspect `venator power` first.
`power-profiles-daemon`, `tuned`, `auto-cpufreq`, `system76-power` and
`tlp` can write to the same Linux setting.

Only use `venator power --detach-ppd` if you want Venator to manage
power alone. Despite its name, this stops and masks **all detected active
managers** system-wide. Masking prevents a service from starting again.

`venator power --attach-ppd` unmasks and starts detected masked managers.
Check which services were already masked before you run either command.
