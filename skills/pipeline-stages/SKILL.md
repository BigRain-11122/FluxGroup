---
name: pipeline-stages
description: PBR asset pipeline stages and handoff gates
license: MIT
---

# 3A PBR Asset Pipeline - 10 Stages

| # | Stage | Output | Gate |
|---|---|---|---|
| 1 | Brief/reference | asset brief + refs | refs licensed, scope agreed |
| 2 | High poly | sculpt .blend/.ztl | silhouette matches ref |
| 3 | Retopology | low-poly mesh | quad loops at deform joints, no n-gons on visible |
| 4 | UV | UV set(s) | texel density logged, padding adequate |
| 5 | Bake prep | cage + settings | cage encloses HP, ray distance stated |
| 6 | Baked maps | N/AO/Curv/Height | no black spots/wavy normals/seam bleed |
| 7 | PBR texturing | map set | PBR values plausible, channel contract met |
| 8 | LOD | LOD0..n | screen-space switch points, budget met |
| 9 | Rig (character) | skeleton + weights | deform QA pass |
| 10 | Engine + QA | prefab + manifest | neutral-light check, memory measured |

## Handoff rule
No stage may start until upstream stage PASS is recorded in the manifest.
Every FAIL records: stage, defect, root cause, version, owner.

## Manifest fields
asset_id, stage, version, depends_on, outputs, channels, budget, qa.status, qa.checker, qa.notes.
