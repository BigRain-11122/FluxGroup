---
name: lod-generation
description: Orchestrate LOD chain generation and screen-space switch points
license: MIT
---

# LOD Generation

## Method
1. LOD0 = authored high-quality mesh within budget.
2. Generate LOD1..n with mesh simplification (meshoptimizer or UnityMeshSimplifier - both MIT).
3. Choose switch points by screen coverage %, not absolute distance.
4. Preserve silhouette: compare LOD silhouette against LOD0 at switch distance.
5. Remove inner faces / hidden detail at far LODs.

## Deliverable
LOD table: level, triangle count, screen coverage switch %, silhouette deviation, memory.
