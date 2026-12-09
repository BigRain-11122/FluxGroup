---
name: substance-smart-materials'
description: Substance smart materials and smart masks - authoring reusable, parameter-driven material systems for fast iteration.
license: MIT
---

# Smart Materials & Masks

## Authoring rules
- Smart material = base material + generators + smart masks, exposed parameters only.
- Every parameter must have a clear visual effect and safe range.
- Smart masks driven by mesh maps (curvature/AO/position/normal) so they transfer across meshes.
- Version the .sbsar / .spmaterial with parameter changelog.

## Transfer test
- Apply the smart material to 3 meshes with different topology.
- Check: wear lands on edges, grime in cavities, no UV-dependent artifacts.
- If it fails transfer, it is not a smart material - it is a one-off material.
