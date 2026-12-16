# Kidde HomeSafe cloud contract

Facts the clean-room client is written against. These are endpoint paths,
status codes, and JSON field names. They are not a copy of anyone's client.

Sources:

- Requests this integration already makes, confirmed against the public
  README example from `865charlesw/kidde-homesafe` 0.0.3 (a `wifidetector`
  object, not a capture from this fork).
- `docs/decisions.md` for how a missing answer is classified.
- Kidde publishes no API reference. Paths below are the ones a working
  account poll uses.

## Session

- Base URL: `https://api.homesafe.kidde.com/api/v4`
- `POST /auth/login` with JSON `{"email", "password"}`.
- A successful login is the `Set-Cookie` pairs on that response. The body is
  not required. A 200 with no cookies is a failure.
- Later calls send those cookies back. There is no documented refresh token.
- `401` and `403` mean the credentials or the cookie session were rejected.
- Any other status of 400 or above is a communication error.
- `204` has no JSON body.
- Each call uses a 20 second timeout. The coordinator wraps a full poll in
  its own 30 second timeout.

## Account poll

1. `GET /location` returns a JSON list of location objects. Each object has
   an integer `id`.
2. For each location, `GET /location/{id}/device` returns a JSON list of
   device objects. Each object has an integer `id` and a `location_id`.
3. `GET /location/{id}/event` is optional. Observed payloads are an object
   with an `events` list, a bare list, or an empty body. Each event object
   used by the client has an integer `id`.

Records are indexed by `id`. If the same id appears twice, the later record
replaces the earlier one. A record that is not an object, or that has no
`id`, fails that poll.

Device fields the entity layer reads are listed in `binary_sensor.py`,
`sensor.py`, and `entity.py`. The public example object includes `model`,
`label`, `serial_number`, `smoke_alarm`, `co_alarm`, `battery_state`,
`last_seen`, and `ssid`. Water and freeze devices add `water_alarm` and
`low_temp_alarm`. IAQ readings are objects with `value`, `Unit`, and
`status`.

## Commands

`POST /location/{location_id}/device/{device_id}/{command}`

| Command | Meaning in the Kidde app |
| ------- | ------------------------ |
| `identify` | Ping / locate |
| `identifycancel` | Stop identify |
| `test` | Test |
| `hush` | Hush |

## Unreachable versus answered

`is_unreachable` is true only when the direct cause of a communication error
is an aiohttp connection error or a timeout. An HTTP status, a body that
could not be parsed, and a TLS or certificate failure are answers from the
host. See `docs/decisions.md`.
