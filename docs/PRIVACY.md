# Privacy and publication

The public package is limited by `PUBLIC_FILES.txt`; binary banner versions are approved by SHA-256 in `PUBLIC_ASSETS.json`. `public_audit.py` checks the current package; `--git` additionally checks all reachable commits, author metadata, filenames and blobs. Pattern matching is useful but does not prove absence of every possible secret.

Never publish project folders, character references, models, slicer profiles, raw API responses, signed download URLs, keys or local user paths. Use synthetic fixtures in tests. Credentials come only from the process environment. Backups made by `transfer.py` are unencrypted private files and are never publication assets.

Before publishing, run the offline suite, history audit and `git diff --check`; review staged filenames, binary metadata and commit identity. A public archive/release must be built from the audited Git tree so it includes the documentation and excludes local extras. Compare the published revision and run CI. See [CONTRIBUTING.md](../CONTRIBUTING.md).

If a secret was exposed, revoke it at the issuer immediately. Removing it from HEAD does not remove it from history or existing clones. History cleanup requires coordination and a private recovery backup; old clones, caches and forks may retain old content.
