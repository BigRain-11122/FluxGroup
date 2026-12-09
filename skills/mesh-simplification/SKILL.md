---
name: mesh-simplification
description: Mesh simplification algorithms and tooling references
license: MIT
---

# Mesh Simplification

## High-star MIT sources (verified in research)
- zeux/meshoptimizer (9195★ MIT): meshopt_simplify, vertex-cache optimization, overdraw optimizer.
- Whinarn/UnityMeshSimplifier (2069★ MIT): Unity-native quadric mesh simplification.
- Fast-Quadric-Mesh-Simplification (1778★): classic QEM implementation.

## Usage rules
1. Simplify on a copy; never mutate the authored high-poly.
2. Preserve UV seams, material boundaries and deform joints via lock flags.
3. Validate silhouette deviation after simplification.
4. Record algorithm/version/ratio in manifest for reproducibility.
