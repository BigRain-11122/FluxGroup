---
name: pbr-principles
description: Physically based rendering fundamentals for artists
license: MIT
---

# PBR Principles (artist-facing)

1. Energy conservation: diffuse + specular <= incoming light. No emission in Base Color.
2. Base Color: dielectric 0.04 specular; metals use colored specular and zero diffuse; albedo values physically plausible (charcoal ~0.04, fresh snow ~0.9).
3. Roughness: 0 = mirror, 1 = fully diffuse; most real surfaces 0.2-0.8; avoid uniform 0.5.
4. Metallic: binary for most materials - 0 or 1; blended only at edges/transition.
5. Normal: describes micro-facets; never contains large-scale silhouette change (that is geometry).
6. AO: contact darkening only; not a substitute for lighting.
7. Height/Displacement: parallax is a bonus, not a replacement for geometry.

## Verification
Inspect under neutral HDRI and under target engine lighting. If a value only "looks right" in one light, it is wrong.
