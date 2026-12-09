---
name: substance-sampler
description: Substance 3D Sampler - convert photos/scans into tileable PBR materials, scan cleanup, and material library building. Use for photo-based material capture.
license: MIT
---

# Substance Sampler

## Capture workflow
1. Source image: even lighting, no shadows, perpendicular to surface (or use photogrammetry).
2. Auto PBR conversion → inspect height/normal for noise and artifacts.
3. Tile the result: use Make Tileable / content-aware fill; verify 2x2 seams.
4. Remove unwanted features (labels, seams, directional light) before finalizing.
5. Export PBR set with consistent color spaces.

## Quality gates
- No visible repeating pattern at 2x2 tile.
- Normal map from height, not from color.
- Roughness derived from material physics, not contrast guess.

## MCP path
`khangng162/SamplerMCP` (0★ MIT): drive Sampler live - layers, library materials, viewport, export, screenshots.
