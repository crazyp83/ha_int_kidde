# Draft pull request — do not open

Target: trooperthorn/ha_int_kidde

Title: Raise a repairs notice when the Kidde cloud is unreachable

---

`UpdateFailedUnreachable` already logs once at info and marks entities
unavailable. For smoke, CO, leak, and freeze state that log is easy to
miss.

When the cloud gives no answer (the coordinator timeout, or a client error
whose direct cause is a connection error or a timeout), the integration
creates one repairs issue for that config entry. The text tells the user
to check the internet connection and the Kidde app, and not to treat a
missing update as an all-clear. The issue clears on the next update that
is not an unreachable failure. It is not deleted on unload, and
`config_entry_id` drops it when the entry is removed.

`is_fixable` is false. There is no Fix button, because Home Assistant
cannot repair the Kidde cloud. HTTP errors and certificate failures stay
on the error log and do not raise this issue. Expired credentials still
use reauthentication.
