# Battery and USB

Start with `venator battery info` to inspect the current state. The
PH16-71 supports an 80% charge limit, a calibration cycle and a separate
cutoff for powering USB devices when the laptop is off.

## Limit charging

If you mostly keep the laptop plugged in, set the charging ceiling to 80%.

```bash
venator battery limit 80
```

Check the setting with `venator battery limit`. Before travelling, run
`venator battery limit off` to allow charging to 100% again.

## Calibrate the battery

Calibration measures capacity by charging, draining and recharging the
battery. **Allow several hours and keep the charger connected.** To begin,
plug in the charger and run the following.

```bash
venator battery calibrate on
```

Check the state with `venator battery calibrate`. When the battery is
full again, end calibration with `venator battery calibrate off`.

## Charge a phone while the laptop is off

On the PH16-71, use the right-hand port marked with a small battery icon.
The percentage is the remaining **laptop** charge at which the port stops
supplying power. The firmware accepts 10, 20 or 30.

```bash
venator usb-charging 20
venator usb-charging
```

Use `venator usb-charging off` to turn the feature off. If the control
is missing, check [which firmware features loaded](09-troubleshooting.md#missing-devices).
