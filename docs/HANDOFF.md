# Continue on another PC or with another AI

Read [AGENTS.md](../AGENTS.md) first, then [SKILL.md](../SKILL.md). This guide is the portable entry point; it does not depend on the original chat, plugins or memory service.

## What GitHub contains

Code, tests, banner, agent instructions and documentation. It intentionally contains no user miniatures, approved reference images, private project state or API key. GitHub alone cannot restore the creative projects. Preserve the private archive described below as well.

## New machine

1. Clone the repository and install the environment using [QUICKSTART.md](QUICKSTART.md). Do not clone over an existing skill directory.
2. Install Blender separately and supply its executable with `--blender` if it is not on PATH. Install the review dependencies for intersection detection.
3. Configure `MESHY_API_KEY` privately on the new machine. Never send it to another person/AI or include it in an archive. Machine-scoped environment variables do not move with Git.
4. Run the offline suite and `workflow.py doctor`. Meshy access and available credits require a separately authorized online check; offline success does not verify them.
5. Transfer private archives through a trusted private channel. They are **not encrypted** by this toolkit. Verify their checksums and restore to a NEW empty destination.
6. Run `workflow.py status PROJECT`. Preserve task IDs and submission markers; do not submit again to resume a task. If a generation exists, recover/watch/download it rather than creating a duplicate.

## Private archive

Stop writers before archiving; a project with an active lock must not be copied. Use paths appropriate to your OS, outside the checkout and outside the source folder:

```sh
python scripts/transfer.py pack PRIVATE_ROOT --out PRIVATE_BACKUP.zip
python scripts/transfer.py verify PRIVATE_BACKUP.zip
python scripts/transfer.py restore PRIVATE_BACKUP.zip --to NEW_PRIVATE_ROOT
```

The ZIP output filesystem must support hardlinks for atomic publication (for example a local NTFS volume). If a USB/network/cloud-mounted filesystem lacks support, create the archive on a supported local volume, then copy the completed archive and verify it at the destination. Empty workflow stage folders are recreated for schema-1 project states on restore.

Pack either one project or the dedicated critforge-skill project collection. Also preserve final STL delivery folders if they contain work not represented in the project archive. The manifest records relative names, sizes and SHA-256; restore verifies every file and refuses an existing destination. No overwrite/merge is provided. Backups are private and must never be committed or attached to public releases.

Do not include unrelated projects, credentials, virtual environments or exported printer profiles. Transfer blocks known sensitive filenames and recognizable token patterns as a safeguard, not a guarantee that arbitrary private text is sanitized. Keep references required by the project inside its folder; files referenced only in Temp or generated-image caches must be copied into the project before departure. The archive cannot capture an image that no longer exists.

## Before resuming an existing model

Read `project.json`, briefing, source URLs, approved image files and `00-documentacao/report.md` where present. Check hashes and evidence, not just a historical `passed` label. Inspect the original and final STL renders. Identify the latest revision; do not silently choose an older rejected attempt. Re-check old scripts that contain absolute coordinates or machine paths before use. Do not reuse tail-repair coordinates between characters.

The current task state belongs in a private `CONTINUITY.md` beside the project collection: latest artifacts, rejected revisions, unresolved issues, next action and the repository commit used. Keep public documentation generic.

## Prompt for another AI

> Read AGENTS.md, SKILL.md, docs/HANDOFF.md and CONTRIBUTING.md. Inspect the checkout and run the offline checks. If a private project is supplied, read its state and continuity note before doing anything paid. Preserve original files and approval hashes. Explain any missing evidence, dependencies or credentials; do not assume the previous chat is available. Continue the requested work within the documented workflow and report actual verification.

## Recovery limits

Archives do not move account credentials, installed applications, browser sessions or host-specific AI tools. A restored project can preserve previous paid task IDs but does not guarantee that the remote service retains expired downloads. Keep original downloaded models. No claim of print strength or anatomical correctness follows from a checksum alone.
