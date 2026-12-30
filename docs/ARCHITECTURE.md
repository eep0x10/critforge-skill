# Architecture

critforge-skill is a Python command-line toolkit and an agent skill, not a server or web app.

| Module | Responsibility |
| --- | --- |
| `workflow.py` | Project lifecycle, approved image hashes, limits, acceptance evidence and report |
| `common.py` | Project boundaries, relative paths, atomic JSON, locks and safe errors |
| `meshy.py` | Authenticated API calls, durable submission marker, recovery, atomic downloads |
| `asset_validation.py` | Validate downloaded assets before acceptance |
| `mesh.py` | Topology/intersections, uniform scaling and before/after comparison |
| `preview.py`, `preview_blender.py` | Actual-mesh Blender views and hash-based cache |
| `transfer.py` | Private archive, checksum verification and restoration to a new folder |
| `public_audit.py` | Explicit public allowlist, reviewed PNG hashes and Git history scanning |
| `validate.py` | Offline test suite and public package audit |

## State and boundaries

`project.json` schema 1 is the durable private state. Images, artifacts and checks are stored with relative paths and hashes. `.submit-intent.json` prevents a duplicate paid request after an uncertain POST. `.workflow.lock` prevents concurrent mutations; inspect an interrupted lock rather than blindly deleting it. Caches may contain machine-specific metadata and can be regenerated in a fresh preview directory after relocation. Historical notes or local processing scripts can mention old paths: inspect them before rerunning.

The repository is independent from private projects. A clean clone restores code and instructions only. Projects, final deliverables and secrets have separate transfer procedures in [HANDOFF.md](HANDOFF.md).

## Integration contract

The Meshy request mode and task ID belong to project state. `image-4k` uses one front image, Meshy 7.1, enhancement enabled, textures/remesh disabled, STL/GLB requested. Rear/face remain QA references. `multi-image-2k` submits the three views with a distinct limit. See [commands](../references/commands.md). These are implemented parameters, not a promise that the external API will remain unchanged.

Acceptance evidence must refer to the current final STL hash. A report indicates that the recorded checks are current; it cannot infer that someone actually viewed the renders or that the physical print is robust. Those are explicit review responsibilities.

## Approval, recovery and delivery

Both modes verify all three approved files before submission. Only the front is sent in 4K mode. Recovery must preserve the recorded mode. A successful response can record available format names in `task.asset_formats` without saving download URLs. Resume incomplete downloads before requesting another generation.

Changing scale limits invalidates previous reviews. The final STL is interpreted in millimetres with Z up. The base check uses a conservative circle around vertices in the bottom 2 mm. Review the entire silhouette, rectangular footprints and flat contact separately.
