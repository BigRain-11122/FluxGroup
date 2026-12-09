---
name: handoff-manifest
description: Per-stage handoff manifest schema and versioning
license: MIT
---

# Handoff Manifest

Every asset carries one manifest.json, appended at each stage.

## Required fields
- asset_id, stage, version (int), depends_on {stage: version}
- outputs: relative paths; channels: {normal: DirectX|OpenGL, roughness: linear, basecolor: sRGB}
- budget: {tris, texture_mb} filled from project budget table (never guessed)
- qa: {status PASS|FAIL, checker, notes}

## Rules
1. Version increments on every revision; never overwrite a PASS record.
2. depends_on pins exact upstream versions - a new upstream version invalidates downstream PASS.
3. Manifest is the single source of truth for "is this asset done".
4. Any FAIL blocks downstream; orchestrator logs reason and owner.
