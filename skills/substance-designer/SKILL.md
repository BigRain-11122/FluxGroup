---
name: substance-designer
description: Substance 3D Designer procedural material authoring - node graphs, SBSAR parameters, tileable patterns, and PBR output. Use for procedural material creation.
license: MIT
---

# Substance Designer

## Graph architecture
1. Start from a reference: break into large shape / mid detail / micro detail.
2. Build bottom-up: reusable sub-graphs for noise, wear, pattern.
3. Expose only meaningful parameters (scale, color, wear amount) - hide internals.
4. Evaluate tileability early - check seams at 2x2 tiling before adding detail.

## Node discipline
- Use named frame groups with purpose labels.
- Avoid deep chains of identical noise nodes - use parameter-driven variants.
- All outputs must feed PBR maps: Base Color / Height / Normal / Roughness / Metallic / AO.

## SBSAR contract
- Parameter list with ranges and defaults.
- Preset list for common variants.
- Target resolution and tile size documented.
- Engine import test before handoff.

## MCP path
`dcc-mcp/dcc-mcp-substance3d-designer` (11★ MIT): author procedural graphs, generate PBR maps, export SBSAR via DCC-MCP gateway.
