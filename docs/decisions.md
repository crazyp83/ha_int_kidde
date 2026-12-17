# Decisions

Dated decisions with the alternative considered and why.

## The cloud client is clean-room

Recorded 2026-12-16. `api.py` is a new client written from the endpoint
facts in `docs/api-contract.md`. PyPI lists `kidde-homesafe` 0.0.3 as
`GPL-3.0-or-later`, and the GitHub `LICENSE` file is GPL-3.0. The previous
module docstring called that package MIT. The exported names stay, because
the entity layer already imports them. The request flow does not.

Rejected: keeping the previous module and only editing the license sentence.
The docstring was the problem, and the implementation sat next to a GPL
library with the same type names.

## Water, freeze, battery, and contact use device classes

Recorded 2026-12-16. Home Assistant's binary-sensor device classes are what
the HomeKit bridge reads. `water_alarm` is `moisture` (on means wet).
`low_temp_alarm` is `cold` (on means cold). `low_battery_alarm` is `battery`
(on means low). `contact_lost` is `connectivity` and inverted, shown as
"Cloud contact", because `connectivity` means on = connected. `lost` is
`problem` so "on" still means the account marked the device lost. The
mapping lives in `catalog.py` so the suite can check it without Home
Assistant.

Rejected: setting `connectivity` on the raw `contact_lost` flag. That would
report Connected while contact is lost. Inverting the existing entity flips
the meaning of its history; the unique id is unchanged so it stays the same
entity. `smoke_hushed` stays unclassified.

## Silent re-login is opt-in and stores the password in entry data

Recorded 2026-12-16. The Kidde cloud has no documented refresh token. A
rejected session normally starts reauthentication. When the user turns on
"Sign in again automatically", the password is kept in config entry data
and the client logs in once per poll, then retries the failed request once.
The default remains cookies only. Turning the option off deletes the
password. Diagnostics redact it. Core 2026.12 does not encrypt individual
config-entry fields, so the UI says the copy is local and not encrypted.

A cookie write must not reload the entry. The update listener reloads only
when `reload_key` changes (interval, opt-in flag, or password). `runtime_data`
is assigned before the first poll so that listener can see the coordinator.

Rejected: always storing the password, and a local Fernet key sitting next
to the ciphertext. That would look like encryption without being one.

## An unreachable cloud raises a repairs notice

Recorded 2026-12-16. `UpdateFailedUnreachable` already logs once at info and
marks entities unavailable. That log is easy to miss for a life-safety
integration, so the same condition creates a repairs issue. The text tells
the user to check the internet link and the Kidde app, and not to treat a
gap as an all-clear. The issue is cleared on the next update that is not an
unreachable failure. It is not deleted on unload. `is_fixable` is false
because Home Assistant cannot repair the Kidde cloud. The issue id includes
the config entry id.

Rejected: a repair flow with a Fix button. There is nothing to submit.
Also rejected: raising the issue for HTTP errors and certificate failures.
Those stay error-log events, matching the unreachable rule above.

## Brand images are vendored from the MIT integration

Recorded 2026-12-16. `brand/icon.png` and `brand/logo.png` are the files
shipped by tache/homeassistant-kidde (MIT), with credit in `NOTICE`. A
code search of home-assistant/brands on this date found no
`kidde_homesafe` path. The HACS brands check on `main` previously passed
by falling back to that repository, so the ignore list is unchanged.

The quality-scale file uses that project's rule ids and records this
fork's actual status, including the rules that are still todo.

## CO sensor uses `SensorDeviceClass.CO`, not `CARBON_MONOXIDE`

Home Assistant's `SensorDeviceClass` enum has no `CARBON_MONOXIDE` member;
the carbon monoxide device class is `SensorDeviceClass.CO` (value
`"carbon_monoxide"`). Using `SensorDeviceClass.CARBON_MONOXIDE` raises an
`AttributeError` at import time. Both `co_level` (older models) and `co_ppm`
(DETECT-series) sensor descriptions in `sensor.py` use `SensorDeviceClass.CO`.

## Releases are cut automatically from every merge to main

A merge to `main` is the only release path. `Release` publishes the version already
written in `manifest.json`, validated through `.release.json`, with the signed archive,
SBOM, checksums, and attestations; `Prepare release` writes the next CalVer into the
manifest in a reviewed, auto-merged PR when release-bearing files changed. `operations.md`
has the full path. Nobody sets the version or pushes a tag by hand.

Rejected on 2026-09-04: the previous flow, where the release job computed the next
version, committed the manifest bump straight to `main` with `[skip ci]`, and tagged it.
That flow needed a partial-failure recovery rule (a bump pushed but never tagged), could
not coexist with branch protection, and put unreviewed bytes on the default branch.

## Minimum Home Assistant is 2026.12.0, and the suite stays on plain pytest

Recorded 2026-12-07. `hacs.json` sets `homeassistant` to 2026.12.0, the current stable
core. The cloud coordinator raises `UpdateFailedUnreachable`, which core added in
2026.12, so an older core cannot import the integration. CI runs on Python 3.14 and
fails on anything older than 3.14.2, the `REQUIRED_PYTHON_VER` of core 2026.12.0.

The suite still imports no Home Assistant runtime and keeps plain `pytest`, for the
reason in `operations.md`. Core now publishes its own harness, `pytest-homeassistant`,
but nothing in this suite needs it.

Recorded 2026-12-16, added to this decision: lint and the release-artifact
check run as their own CI jobs. A ruff failure is no longer inside the pytest
log. The local commands are the same three commands.

Rejected: keeping the 2026.9.0 floor, which would offer this release to cores that lack
`UpdateFailedUnreachable`.

## An unreachable Kidde cloud is logged once at info level

Recorded 2026-12-07. Core 2026.12 adds `UpdateFailedUnreachable`, a subclass of
`UpdateFailed` that the coordinator logs once at info level instead of error (developer
blog 2026-11-13). The cloud coordinator raises it only when the cloud gave no answer: its
own 30 s timeout, or a client error whose direct cause is an aiohttp connection error or
a timeout (`is_unreachable` in `api.py`). An outage of the internet link or of the Kidde
cloud then reads as an outage, not as an integration error.

Three failures stay `UpdateFailed`, logged at error level, because the host answered:

- an HTTP error status (an auth status still raises `ConfigEntryAuthFailed`);
- a reply that could not be read, such as a truncated payload;
- a TLS or certificate failure. aiohttp 3.14.5 raises `ClientSSLError` and
  `ClientConnectorCertificateError` as subclasses of `ClientConnectorError`, and
  `ssl.SSLError` is an `OSError`, so these are matched before the connection errors. A
  trust failure has to stay visible at the default log level.

Only the direct cause is checked. A TLS error after the handshake reaches the client as a
`ClientOSError` caused by the `ssl.SSLError`; that is a dropped connection and counts as
unreachable.

Rejected: raising `UpdateFailedUnreachable` for every `KiddeClientCommunicationError`,
which would hide HTTP errors and certificate failures at info level.

## Manifest categories and connectivity

Recorded 2026-12-07. `categories` is `security_safety.smoke_co_alarms`, the subcategory
core lists for smoke and CO alarms (`homeassistant/generated/integration_categories.json`).
Smoke and CO alarms are what the integration is for, and the only devices its Bluetooth
path supports. The cloud path also supports the Water Leak + Freeze Detector, which would
fit `water.meters_leak_detection`; it is left out so the listing names one purpose, and
can be added later, since a manifest takes up to three categories.

`connectivity` lists every way the integration reaches its devices, as the connectivity
docs ask: `cloud` for the Kidde HomeSafe API that cloud entries poll, and `bluetooth` for
the passive advertisements that Bluetooth entries receive through a local adapter or a
proxy (the manifest's Bluetooth matchers). The Ayla LAN code in `transport/lan.py` is a
disabled scaffold that no entry uses, so `network` is left out until a LAN path ships.

Rejected: `cloud` alone, which would hide the local Bluetooth path from the Marketplace
connectivity filter.

## The HACS action skips `license` on feature branches

Recorded 2026-12-07. The Marketplace catalog wants the HACS action to pass with no
`ignore` (contributors docs, `marketplace/guides/catalog.md`). On `main` it already runs
with none: `brands` passes because the domain has images in `home-assistant/brands`
(the 2026-11-30 run on `main` fell back to that repository and passed all ten checks), and
the manifest has `version` and `issue_tracker`. Feature branches still skip `license`,
because HACS reads license metadata from the default branch. That ignore can go once the
action has passed on a feature branch without it; the Validate workflow was disabled for
inactivity when this was written, so that run could not be made.

Rejected: dropping the ignore without a passing run on a feature branch.

Recorded 2026-12-17. The HACS run on this fork also failed `topics` and
`issues`. Those validators read GitHub repository settings: the topic list
was empty, and Issues was turned off. Neither is a file in the tree, and
the workflow cannot change them. Both slugs are ignored until the owner
enables Issues and adds a topic. Manifest, `hacs.json`, brands, and
category checks still run. `license` stays ignored only off `main`.
