---
name: zbrush-sculpting
description: ZBrush high-poly sculpt workflow and export conventions
license: MIT
---

# ZBrush Sculpting (workflow spec)

## Scope
GitHub has no high-star ZBrush agent skill; this is a workflow spec, not tool automation.

## Workflow
1. Start from approved blockout; match silhouette before detail.
2. Detail hierarchy: primary forms → secondary forms → tertiary micro detail.
3. Use subtools by anatomical/functional part; name them by intent.
4. Symmetric sculpting for characters; break symmetry only with intent.
5. Export: decimate to bake-friendly high-poly, preserve UVs if present, apply scale.

## Handoff
- High-poly mesh + target low-poly + bake cage notes.
- Note which details live in normal map vs geometry.
