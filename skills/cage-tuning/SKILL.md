---
name: cage-tuning
description: Bake cage setup and ray distance tuning
license: MIT
---

# Cage Tuning

## Procedure
1. Low-poly must enclose high-poly, or use a cage object.
2. Start with cage = low-poly extruded outward by avg high-poly detail depth.
3. Set Max Ray Distance just beyond detail depth - too short = black spots, too long = ghosting.
4. Check AO/normal maps at 100% zoom; adjust per region if needed.
5. UV padding must scale with map resolution to avoid seam bleed.

## Artifact → fix
- Black spots: cage too tight / ray distance too short.
- Wavy normals: smoothing group mismatch.
- Seam bleed: UV padding insufficient.
- Ghosting: overlapping HP parts or excessive ray distance.
