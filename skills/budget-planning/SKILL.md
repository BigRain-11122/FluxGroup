---
name: budget-planning
description: Allocate triangle and texture budgets by asset tier
license: MIT
---

# Budget Planning

## Method
1. Read project budget table (platform-specific). If absent, mark UNVERIFIED - do not invent numbers.
2. Allocate by tier: hero > near prop > environment filler.
3. LOD chain: LOD0 at closest screen %, each subsequent halves tris roughly; switch points by screen coverage not absolute distance.
4. Texture: allocate resolution by on-screen size; pack ORM/AOR channels; use trim sheets for repeats.

## Deliverable
Budget table: asset_id, tier, tris LOD0..n, texture set resolution, packed channels, measured memory after import.
