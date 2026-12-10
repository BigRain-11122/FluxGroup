---
name: asset-qa-checklist
description: Unified QA checklist for PBR assets across all stages
license: MIT
---

# Asset QA Checklist

## Per-stage gates
1. Brief: refs licensed, budget from table.
2. High poly: silhouette matches ref at gameplay distance.
3. Retopo: topology-qa pass (manifold, loops, n-gons).
4. UV: texel density within tolerance, padding adequate.
5. Bake: no artifacts, normal convention recorded.
6. Texturing: PBR values plausible, map set complete, channel contract met.
7. LOD: budget met, silhouette preserved at switch points.
8. Rig (if any): deform QA, no weight bleed.
9. Engine: neutral-light check, memory measured, no pink/missing textures.
10. Manifest: all depends_on versions pinned, all FAILs resolved.

## Verdict
PASS only if every applicable gate is checked. REVISE names the earliest failing stage.
