---
name: marmoset-toolbag
description: Marmoset Toolbag lookdev and presentation workflow
license: MIT
---

# Marmoset Toolbag

## Role
Lookdev preview and presentation render - NOT ground truth for engine.

## Workflow
1. Import low-poly + baked maps + PBR set.
2. Neutral HDRI first; check material response under uncolored light.
3. Add presentation lights only after material passes neutral check.
4. Turntable + hero shot for review; annotate issues.

## MCP adapter
dcc-mcp/dcc-mcp-marmoset (low-star, verify before use) may drive Toolbag via DCC-MCP.

## Handoff
Presentation render + neutral-light render + issue notes.
