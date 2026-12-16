# Draft issue — do not post

Target: https://github.com/trooperthorn/ha_int_kidde/issues/new

Title: `api.py` may be derived from the GPL-3.0 kidde-homesafe library

---

`custom_components/kidde_homesafe/api.py` (as of `2026.12.08.1`) says it was
"originally inspired by" the PyPI package `kidde-homesafe` by 865charlesw
and that the package is MIT. The README repeats the MIT credit.

That license statement does not match the upstream package:

- GitHub `865charlesw/kidde-homesafe` ships a `LICENSE` file that is the
  GNU GPL version 3.
- PyPI metadata for `kidde-homesafe` 0.0.3 (uploaded 2023-11-10) sets
  `license` to `GPL-3.0-or-later`.
  https://pypi.org/project/kidde-homesafe/0.0.3/
- The library README documents `KiddeClient`, `KiddeDataset`,
  `KiddeCommand`, `from_login`, cookie reuse, and `get_data`. It does not
  say the code is MIT.

The vendored module uses those same type names and the same endpoint
family (`https://api.homesafe.kidde.com/api/v4`, login, location, devices,
events, identify / identifycancel / test / hush). I have not diffed it
against `kidde_homesafe.py`. If the module was copied or closely adapted
from that file, the GPL would apply to the derivative, which this
repository currently distributes under Apache-2.0.

Could you confirm whether `api.py` was copied or adapted from
`865charlesw/kidde-homesafe`? If it was, the practical fixes are to correct
the MIT credit and either comply with GPL-3.0 for that code or replace the
client with a clean-room implementation written from the endpoint facts.
Endpoint URLs and JSON field names are not the copyrighted expression.

I have not opened a pull request here. Happy to send a replacement client
as a separate pull request if you want one.

This note is not a claim that the current module is a verbatim copy. It is
a request to check, because the published license and the credit in this
repo disagree.
