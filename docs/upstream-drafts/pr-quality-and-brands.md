# Draft pull request — do not open

Target: trooperthorn/ha_int_kidde

Title: Track the quality scale and ship brand images

---

`quality_scale.yaml` follows the rule list in tache/homeassistant-kidde
(MIT). Statuses are this integration's, not tache's. Rules that are not
met (`config-flow-test-coverage`, `docs-removal-instructions`,
`strict-typing`) are `todo` rather than marked done.

`brand/icon.png` and `brand/logo.png` are the images from that MIT
repository, credited in `NOTICE`. A code search of home-assistant/brands
on 2026-12-16 found no `kidde_homesafe` files. HACS may still pass the
brands check by falling back to the brands repository, which is why the
`license` ignore on feature branches is left as it is.

Do not copy this fork's manifest URL or code-owner change into the
upstream pull request. Those point at crazyp83/ha_int_kidde on purpose.

Release workflow actions in trooperthorn are already pinned to commit
SHAs, and the release job already attests the archive and the SBOM. This
pull request does not need to redo that. The separate CI note is that
ruff and `build_release_artifacts.py --validate-only` can leave the
pytest job so a lint failure is its own check. Keep the pytest job's
display name `pytest (Python 3.14)` if branch protection requires it.
Pip caching should stay `actions/setup-python` `cache: pip` with
`cache-dependency-path` set to the requirements file, so the cache is the
download cache only.
