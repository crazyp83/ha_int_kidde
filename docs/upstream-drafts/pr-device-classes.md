# Draft pull request — do not open

Target: trooperthorn/ha_int_kidde

Title: Give water, freeze, battery, and contact their device classes

---

HomeKit only exposes a leak sensor when the binary sensor class is
`moisture`, and a freeze sensor when the class is `cold`. `water_alarm`
and `low_temp_alarm` had no class. `low_battery_alarm` had no class
either. `contact_lost` had no class, and `connectivity` means on =
connected, so the raw "contact lost" flag would have read backwards.

- `water_alarm` → `moisture` (on = wet), name stays "Water Alert"
- `low_temp_alarm` → `cold` (on = cold), name stays "Freeze Alert"
- `low_battery_alarm` → `battery` (on = low)
- `contact_lost` → `connectivity`, inverted, name "Cloud contact"
- `lost` → `problem` (on still means lost)
- `offline` stays the inverted "Online" connectivity sensor

The map lives in `catalog.py` so the pytest suite can check it without
Home Assistant. `smoke_hushed` is unchanged.

Inverting `contact_lost` flips the meaning of that entity's history.
The unique id `{label}_contact_lost` is the same, so it is the same
entity registry row.
