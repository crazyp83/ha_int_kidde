# Draft pull request — do not open

Target: trooperthorn/ha_int_kidde

Title: Add synthetic P4010ACSCOAQ-WF and 60WLDR-W fixtures

---

The suite had no device payload for the two models this integration lists
as verified for a smoke/CO/air-quality alarm and a water/freeze detector.

`tests/fixtures/p4010acscoaq_wf.json` and `tests/fixtures/60wldr_w.json`
are synthetic. They use placeholder serials (`EXAMPLE-`), `example-ssid`,
and zero coordinates. They are not captures. `tests/fixtures/README.md`
says what they were built from: the public library README's device shape,
the keys this integration already reads, and the 60WLDR-W product guide
(water on the probes, freeze below 3 °C / 37 °F).

The tests load both devices through the client and check the device
classes HomeKit cares about: moisture, cold, battery, and connectivity.
They also reject fixtures that contain `@`, `password`, or `cookie`.
