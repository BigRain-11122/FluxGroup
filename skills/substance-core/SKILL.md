---
name: substance-core
description: Adobe Substance 3D entry skill - routes to Painter/Designer/Sampler skills, PBR conventions, smart materials, and engine export. Use first for any Substance/PBR texturing task.
license: MIT
compatibility: Adobe Substance 3D Painter / Designer / Sampler; game engines Unity URP / Unreal / Godot.
---

# Substance Core

## Route table
| Task | Skill |
|---|---|
| PBR texturing on meshes, layers, masks, baking | `substance-painter` |
| Procedural material graphs, SBSAR parameters | `substance-designer` |
| Photo/scanned material to PBR | `substance-sampler` |
| Bake maps from high to low poly | `substance-baking` |
| Smart materials & smart masks authoring | `substance-smart-materials` |
| Engine import & material setup | `substance-engine-export` |
| Parameter-driven material variation | `substance-parameters` |
| Performance / texture budget | `substance-optimization` |

## Non-negotiable ground rules
1. PBR channel contract: Base Color (sRGB), Normal (linear, state DirectX/OpenGL convention), Roughness/Metallic/AO/Height (linear, grayscale).
2. Bake before paint: low-poly must enclose or match high-poly cage; verify cage/extrusion before baking.
3. Texel density consistency across a kit - state px/m and verify in engine.
4. Never hand-author noise: use procedural/scan-based sources, then art-direct.
5. Export package must list: maps, channel packing, color spaces, normal convention, target engine.

## MCP route (local verified sources)
- Designer MCP: `dcc-mcp/dcc-mcp-substance3d-designer` (11 stars, MIT) - author procedural graphs, export PBR maps / SBSAR.
- Painter MCP: `dcc-mcp/dcc-mcp-substance3d-painter` (3 stars, MIT) - inspect texture sets, author PBR layers, apply smart materials, export.
- Painter MCP alt: `parodyband/painter-mcp` (3 stars, MIT) - observe, batch, script, recover, bake, export.
- All require Adobe Substance installed locally; MCP is an adapter, not a replacement.
