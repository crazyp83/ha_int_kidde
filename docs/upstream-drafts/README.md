# Upstream drafts

Nothing in this directory has been posted. Paul reviews these and decides
what, if anything, is opened on trooperthorn/ha_int_kidde or
865charlesw/kidde-homesafe.

Do not open the issue or the pull requests from this fork as-is. The
manifest `documentation` and `issue_tracker` URLs, the code owners, and the
README install badge point at crazyp83/ha_int_kidde. Those lines stay on
this fork. An upstream pull request should keep trooperthorn's URLs and
code owner.

| Draft | Where it would go | This fork's commit |
| ----- | ----------------- | ------------------ |
| [license-issue.md](license-issue.md) | Issue on trooperthorn/ha_int_kidde | Plan plus the client replacement |
| [pr-clean-room-client.md](pr-clean-room-client.md) | Pull request | Clean-room client |
| [pr-device-classes.md](pr-device-classes.md) | Pull request | Device classes |
| [pr-silent-relogin.md](pr-silent-relogin.md) | Pull request | Opt-in re-login |
| [pr-cloud-repairs.md](pr-cloud-repairs.md) | Pull request | Repairs notice |
| [pr-device-fixtures.md](pr-device-fixtures.md) | Pull request | P4010 and 60WLDR-W fixtures |
| [pr-quality-and-brands.md](pr-quality-and-brands.md) | Pull request | Quality scale and brand images |

The CI job split can ride with any of those or stay fork-only. It does not
change runtime behavior. Branch protection on trooperthorn requires the
pytest job's display name `pytest (Python 3.14)`, which the split keeps.
