# Draft pull request — do not open

Target: trooperthorn/ha_int_kidde, from a branch that contains only the
clean-room client commit (plus this text). Keep that repo's manifest URLs
and code owner.

Title: Replace the vendored Kidde client with a clean-room implementation

---

## Why

`api.py` credits `kidde-homesafe` as MIT. PyPI and the GitHub `LICENSE`
file say GPL-3.0-or-later. See the draft issue in
`docs/upstream-drafts/license-issue.md`.

This replaces the client with one written from the observed contract in
`docs/api-contract.md`:

- `POST /api/v4/auth/login` with email and password; the session is the
  `Set-Cookie` pairs. A login with no cookies fails.
- `GET /location`, then devices and events per location.
- `POST` device commands `identify`, `identifycancel`, `test`, `hush`.
- `401` / `403` are authentication errors. Other HTTP errors, unreadable
  bodies, and TLS failures are communication errors.
- `is_unreachable` is unchanged: only a connection error or a timeout, and
  only the direct cause. That rule is the one already documented in
  `docs/decisions.md`.

The names `KiddeClient`, `KiddeDataset`, `KiddeCommand`, and the error
types stay, because the entity layer imports them. Event payloads may be
an object with an `events` list, a bare list, or empty. Duplicate ids keep
the later record.

## Tests

`tests/test_api_errors.py` still covers unreachable classification.
`tests/test_cloud_client.py` covers indexing, event shapes, login cookies,
and a single session renewal when credentials were passed in. Renewal is
not wired to the config entry in this pull request.

## Out of scope

No password storage, no device-class changes, no GPL source.
