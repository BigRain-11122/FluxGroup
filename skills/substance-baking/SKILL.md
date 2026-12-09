---
name: substance-baking'
description: Substance baking - high-to-low mesh map baking (normal/AO/curvature/height), cage setup, artifact diagnosis and verification.
license: MIT
---

# Substance Baking

## Pre-bake checklist
1. Low-poly must enclose high-poly (or use cage) - adjust Max Ray Distance / Extrusion.
2. UVs non-overlapping, sufficient padding for map resolution.
3. Smoothing groups / normals correct on low-poly.
4. High and low aligned at origin; scale applied.

## Maps
- Normal: geometry detail transfer; check green channel convention.
- AO: cavity darkening; verify no self-shadow artifacts.
- Curvature: edge wear masks; check both convex/concave.
- Height/Position: displacement and procedural mask sources.

## Artifact diagnosis
- Black spots → cage too tight or ray distance too short.
- Wavy normals → low-poly smoothing mismatched with high-poly.
- Seam bleed → insufficient UV padding.
- Ghosting → overlapping high-poly parts or incorrect cage.

## Verification
- Check baked maps at 100% zoom in neutral lighting.
- Apply to low-poly in engine and compare silhouette/shading with high-poly render.
