---
name: substance-painter
description: Substance 3D Painter workflow - texture set setup, baking, layers, masks, smart materials, stencils, and PBR export. Use for any mesh texturing task in Painter.
license: MIT
---

# Substance Painter

## Workflow (order matters)
1. Import mesh with correct UVs and naming; confirm texel density.
2. Bake mesh maps (normal/AO/curvature/height/position) - set cage properly, check for artifacts.
3. Fill base material; block large shapes before detail.
4. Layer stack: base → generators → paint layers → smart masks → decals/stencils.
5. Use masks driven by baked maps (curvature for edge wear, AO for cavities).
6. Verify in target engine lighting, not just Painter viewport.

## Layer discipline
- Name layers by intent (`edge_wear`, `grime_bottom`, `scratches_horizontal`).
- One concern per layer; stack order must be explainable.
- Keep mask sources reversible - avoid destructive merges until export.

## Export contract
- State target engine (Unity URP / Unreal / Godot).
- Map set: Basecolor, Normal, Roughness, Metallic, AO, Height (pack channels if engine expects).
- Normal convention: DirectX (Unity/Unreal) vs OpenGL (Godot) - state explicitly.
- Color spaces: Base Color sRGB, data maps linear.

## MCP path
`dcc-mcp-substance3d-painter` tools: inspect texture sets, create PBR layers, apply smart materials, export maps.
`parodyband/painter-mcp` adds: observe, batch, script, recover, bake, export.
