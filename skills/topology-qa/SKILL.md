---
name: topology-qa
description: Topology quality gate for game-ready meshes
license: MIT
---

# Topology QA

## Gate criteria
1. Quads dominate; triangles only where intentional; no n-gons on visible/deforming surfaces.
2. Edge loops at joints (eyes, mouth, elbows, knees) for deformation.
3. No non-manifold edges, no flipped normals, no overlapping vertices.
4. Pole placement away from high-curvature / deforming areas.
5. Consistent scale (1 unit = 1 m), applied transforms, pivot at meaningful point.

## Automated checks
- non-manifold count = 0
- flipped face count = 0
- n-gon count on visible = 0
- loop density at joints >= 2 rings

## Deliverable
QA table with pass/fail per criterion and mesh stats.
