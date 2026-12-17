# Draft pull request — do not open

Target: trooperthorn/ha_int_kidde

Title: Opt in to signing in again when the Kidde session expires

---

A rejected cookie session starts reauthentication and leaves alarm
entities unavailable until someone types the password. This adds a
checkbox, off by default, on the cloud setup, reauth, reconfigure, and
options forms.

When it is on, the password is stored in the config entry and the client
logs in once per poll, then retries the failed request once. If that
fails, behavior is unchanged: `ConfigEntryAuthFailed` starts reauth.
Turning the checkbox off removes the password.

The password is not encrypted. Core 2026.12 stores config entry data as
local JSON. The form text says that. Diagnostics redact `password`.

A successful renewal writes the new cookies back to the entry. The update
listener reloads only when the interval, the checkbox, or the password
changes, so a cookie refresh does not restart setup in the middle of a
poll.

Depends on the clean-room client, which already accepts optional
credentials. It can be retargeted onto the old client if that client gains
the same one-shot renewal.
