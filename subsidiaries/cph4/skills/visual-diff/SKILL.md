---
name: visual-diff
description: Visual regression method for asset revisions
license: MIT
---

# Visual Diff

## Method
1. Fixed camera, fixed lighting, fixed exposure - a baseline scene per asset class.
2. Capture baseline PNG at revision N; capture candidate at N+1.
3. Compare pixel-level; report delta regions, not just a single number.
4. Human review focuses on changed regions; ignore noise below threshold.

## Rules
- Never change camera/lighting between baseline and candidate.
- Store baseline with the manifest version it belongs to.
- A visual diff cannot prove correctness - it proves what changed. Pair with QA checklist.
