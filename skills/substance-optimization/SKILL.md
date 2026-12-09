---
name: substance-optimization'
description: Substance texture performance - resolution budgets, channel packing, mip handling, and memory planning for game targets.
license: MIT
---

# Substance Optimization

## Budget method
1. Start from platform texture memory budget (device-specific - measure, do not guess).
2. Allocate resolution per material importance: hero > prop > environment filler.
3. Pack channels (ORM: AO/Roughness/Metallic) to reduce texture count.
4. Use shared detail maps / trim sheets for repeated surfaces.
5. Generate mipmaps; check distance appearance, not just close-up.

## Decision table
- High-frequency detail visible close → higher res + normal map.
- Mostly rough/color variation → lower res, skip normal.
- Repeating across many assets → trim sheet / shared material.

## Verification
- Engine texture memory profiler after import.
- 2x2 tiling check and distance LOD check.
- Record measured numbers in project baseline, not from internet rules of thumb.
