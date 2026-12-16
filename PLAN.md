# Plan: Kidde HomeSafe fork improvements

Research notes for crazyp83/ha_int_kidde before the code changes. Nothing in
this file was posted upstream.

## What was read

- `uploads/review.md` (2026-12-11 comparison of snell, tache, and trooperthorn).
- This tree: cloud client, coordinator, config flow, binary sensors, diagnostics,
  strings, workflows, `docs/decisions.md`, `docs/operations.md`, `docs/protocol.md`.
- Home Assistant contributor docs current as of December 2026:
  - Config flow, including unique id and `strings.json`.
  - Reauthentication and reconfiguration (`async_step_reauth`,
    `async_update_reload_and_abort`; `data` replaces entry data,
    `data_updates` merges and cannot delete a key).
  - Data update coordinator: `UpdateFailed`, `UpdateFailedUnreachable`
    (info log, added in core 2026.12), `ConfigEntryAuthFailed` starts reauth.
  - Binary sensor device classes: `moisture` on means wet, `cold` on means
    cold, `battery` on means low, `connectivity` on means connected.
  - Repairs: `issue_registry.async_create_issue`, text under `issues` in
    `strings.json`, `config_entry_id` so the issue goes away with the entry.
    Do not delete an issue on unload. The gold rule says a repair should tell
    the user what to do.
  - Quality scale rule ids used by tache (`repair-issues`, `brands`,
    `reauthentication-flow`, `entity-device-class`, and the rest of that file).
- Upstream: trooperthorn/ha_int_kidde has no open issues. snell still has open
  reports (polling both location and devices, UnitOfRatio on older cores,
  temperature vs IAQ temperature). Those are already addressed or out of
  scope here.
- License evidence, without reading the library's Python:
  - GitHub `865charlesw/kidde-homesafe` `LICENSE` is GPL-3.0.
  - PyPI `kidde-homesafe` 0.0.3 (10 Nov 2023) `license` is `GPL-3.0-or-later`.
  - The library README shows the public method names and one example device
    JSON object. It does not say MIT.
  - This repo's README and `api.py` docstring call that library MIT. That is
    wrong.
- Public protocol facts used for the client and fixtures:
  - Host `https://api.homesafe.kidde.com/api/v4`.
  - `POST auth/login` with `email` and `password`, session comes back as cookies.
  - `GET location`, `GET location/{id}/device`, `GET location/{id}/event`.
  - `POST location/{location_id}/device/{device_id}/{identify|identifycancel|test|hush}`.
  - 401 and 403 mean the session was rejected. 204 has no body.
  - Example device fields from the library README (a `wifidetector`, not Paul's
    hardware): `id`, `label`, `model`, `smoke_alarm`, `co_alarm`, `serial_number`,
    and the rest of that sample.
  - This integration's entity layer (Apache-2.0) already selects
    `water_alarm`, `low_temp_alarm`, `low_battery_alarm`, `contact_lost`,
    `offline`, and IAQ objects shaped `{value, Unit, status}`.
  - Kidde's own 60WLDR-W user guide: water on the probes, and freeze below
    3 °C / 37 °F. The guide does not publish the JSON.
- tache/homeassistant-kidde (MIT): `quality_scale.yaml`, `brand/icon.png`,
  `brand/logo.png`. Release assets in this repo are already SHA-pinned and
  attested; tache is the attribution source for the scale file and the images,
  not a second client to copy.
- A code search of home-assistant/brands on 2026-12-16 found no
  `kidde_homesafe` files. `docs/decisions.md` says the 2026-11-30 HACS run
  passed by falling back to that repository. Local images are still shipped
  so the fork does not depend on that fallback.

No GitHub issue or pull request will be opened on trooperthorn/ha_int_kidde
or on 865charlesw/kidde-homesafe. Drafts live in `docs/upstream-drafts/`.

## Decisions

1. Replace `api.py` with a clean-room client. Keep the names the rest of the
   integration already imports (`KiddeClient`, `KiddeDataset`, `KiddeCommand`,
   the error types, `is_unreachable`, `get_data`, `device_command`,
   `from_login`). Those names are the integration's current interface. The
   control flow, request helper, and dataset indexing are new. `is_unreachable`
   stays behavior-compatible with `docs/decisions.md` and `tests/test_api_errors.py`
   because that rule was added in this Apache tree in December 2026, not taken
   from the library's public README.
2. Device classes, HomeKit semantics:
   - `water_alarm` → `moisture` (on = wet).
   - `low_temp_alarm` → `cold` (on = freeze).
   - `low_battery_alarm` → `battery` (on = low).
   - `contact_lost` → `connectivity`, inverted, renamed "Cloud contact"
     (on = the cloud still has contact). `connectivity` means on = connected.
     Leaving the raw flag uninverted would show Connected while contact is lost.
   - `offline` stays an inverted `connectivity` sensor named "Online".
   - `lost` gets `problem` (on = the account marked it lost). It is not a
     second connectivity sensor.
   - `smoke_hushed` stays unclassified. Disabling it was not part of this pass.
3. Silent re-login is opt-in and off by default. The password is stored in
   config entry data only when the checkbox is on, and it is removed when the
   checkbox is off. Diagnostics redact `password`. On 401/403 the client
   logs in once per poll and retries that request once. If that fails, or
   the option is off, the coordinator still raises `ConfigEntryAuthFailed`.
4. A repairs issue is created when the cloud gives no answer
   (`UpdateFailedUnreachable` cases only). It is cleared on the next update
   that is not an unreachable failure, including a successful poll. Severity
   is error because smoke, CO, leak, and freeze state is stale now. The text
   tells Paul to check the internet link and the Kidde app, and not to treat
   a missing update as an all-clear. `is_fixable` is false: Home Assistant
   cannot repair Kidde's cloud. `config_entry_id` is set. The issue is not
   deleted in `async_unload_entry`.
5. Tests stay on plain pytest, with no Home Assistant runtime, matching
   `docs/operations.md`. Device-class meaning lives in a small catalog module
   the binary sensor platform reads. Fixtures are synthetic and anonymized.
   They are not live captures.
6. Borrow from tache, with attribution in `NOTICE`: quality scale file
   rewritten for this integration's real status, and the two brand images.
   Action SHAs and release attestation stay as they are. CI splits ruff and
   the release-artifact check out of the pytest job. The pytest job keeps the
   display name `pytest (Python 3.14)` because branch protection requires it.
   Pip caching stays on `actions/setup-python` `cache: pip` keyed by
   `requirements_test.txt` (the download cache only, not the home directory).

## Pitfalls

- Do not copy `kidde_homesafe.py` or adapt the old `api.py` line by line. The
  old module's docstring claims a MIT origin that the LICENSE and PyPI record
  contradict. Endpoint URLs and JSON keys are facts; the library's expression
  is not.
- Do not open upstream issues or pull requests. Paul reviews
  `docs/upstream-drafts/` first.
- Do not commit a real account, cookie, serial, SSID, or coordinate. The
  published sample in the library README is already a toy (`00123456789Z`,
  `YourHomeWiFi`). Fixtures use `EXAMPLE-` serials and `example-ssid`.
- Config entry data is plaintext in `.storage/core.config_entries`. Core
  2026.12's config flow docs do not offer field-level encryption. The UI must
  not call the stored password encrypted. Opt-in, redaction, and no logging
  of the password are the controls.
- `async_update_entry` notifies the update listener. A cookie refresh must
  not reload the entry, or a session renewal restarts setup in the middle of
  a poll. The listener reloads only when the interval, the opt-in flag, or
  the password changes. Cookie-only writes return immediately.
- `async_update_reload_and_abort(..., data_updates=)` cannot delete
  `password`. Turning the option off replaces the whole `data` mapping.
- Inverting `contact_lost` flips the meaning of that entity's history and of
  automations that used "on" to mean lost. The unique id stays
  `{label}_contact_lost`, so the entity is the same registry row. The name
  becomes "Cloud contact" so the connectivity labels (Connected /
  Disconnected) read correctly.
- First refresh can renew a session before `runtime_data` was assigned.
  Assign `runtime_data` before `async_config_entry_first_refresh` so the
  listener can see the coordinator.
- Shared `aiohttp` session: keep using Home Assistant's client session
  (quality scale `inject-websession`). The session cookie jar may also
  remember the login cookie. That was already true; requests still send the
  entry's cookie dict explicitly.
- Login that returns 200 with no `Set-Cookie` is a communication failure, not
  a client with an empty jar. An empty jar would poll until 401 and, with
  silent re-login, could loop. Renewal is latched once per `get_data` or
  command.
- Event payloads have been seen as an object with an `events` array. A bare
  list or a 204 is also accepted. Anything else is a communication error
  instead of a crash.
- Duplicate device ids: the later row wins, so one bad duplicate cannot take
  the poll down. A row that is not an object or has no `id` is a
  communication error.
- Repairs gold rule: an issue that only says "something failed" trains people
  to ignore Repairs. This one is specific because life-safety state is stale
  and the user has to check the path. It is not a repair flow.
- `hpa` values are still labeled pascals by the existing sensor code when the
  payload unit is `HPA`. That unit mismatch is pre-existing and is not "fixed"
  here.
- BLE and LAN stay as they are. The review says they do not give Paul's
  P4010 alarm state. No Bluetooth capture is part of this pass.
- Faster polling while an alarm is active, and any websocket the Kidde app
  might use, are out of scope. Both need traffic Paul has not captured.
- HACS still skips the `license` check on branches other than `main`
  (`docs/decisions.md`). Do not drop that ignore in this pull request.
- Job display names `pytest (Python 3.14)`, `HACS validation`,
  `hassfest (manifest sanity)`, `CodeQL (python)`, and
  `Python static security checks` stay. Protection on `main` requires them.
- Manifest `documentation` and `issue_tracker` point at this fork so a
  Marketplace install of the fork does not file bugs on trooperthorn.
  Code owner is `@crazyp83`.
- Brand images are Kidde marks used the same way tache already ships them.
  `NOTICE` records the MIT source. This does not grant a trademark license.
- Fixture files are synthetic compositions of the public example object, the
  entity keys this integration already understands, and the 60WLDR-W product
  guide. Tests must not be described as captures from Paul's account.
- `translations/en.json` is currently identical to `strings.json` and stays
  that way when strings change.

## Commits

Each commit is one improvement so an upstream pull request can be split later.

1. This plan.
2. Clean-room cloud client and `docs/api-contract.md`.
3. Device classes and the catalog module.
4. Opt-in silent re-login.
5. Repairs notice when the cloud is unreachable.
6. Anonymized P4010ACSCOAQ-WF and 60WLDR-W fixtures and tests.
7. Quality scale, brand images, `NOTICE`, README credit correction.
8. CI: lint and release-artifact check split from pytest; pip cache unchanged
   and limited to the requirements file.
9. Upstream drafts only.

## Explicitly not done

- Posting or opening anything on trooperthorn or 865charlesw.
- Merging the fork's pull request.
- Storing a password unless the new checkbox is on.
- Claiming the stored password is encrypted.
- Copying GPL source.
