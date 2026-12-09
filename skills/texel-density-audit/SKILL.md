---
name: texel-density-audit
description: Audit texel density consistency across an asset kit
license: MIT
---

# Texel Density Audit

## Method
1. State target density (px/m) from project contract. If absent, mark UNVERIFIED.
2. For each mesh, measure UV island area vs world area; compute px/m at target texture resolution.
3. Flag islands outside tolerance; fix by scaling UV islands or re-layout.
4. Keep hero assets denser than fillers, but document the ratio.

## Deliverable
Per-mesh table: world area, UV area, density px/m, deviation, fixed Y/N.
