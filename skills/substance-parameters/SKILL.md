---
name: substance-parameters'
description: Parameter-driven material variation - exposing, naming and validating SBSAR parameters for controlled reuse across assets.
license: MIT
---

# Substance Parameters

## Parameter design
- Expose 3-8 meaningful knobs maximum; more means the graph is not abstracted enough.
- Names describe intent (`wear_amount`, `pattern_scale`), not node names.
- Ranges must be safe: test min/mid/max before shipping.
- Group parameters: Color / Pattern / Wear / Surface.

## Validation
- Generate presets at min/max and check for artifacts.
- Verify determinism: same seed + same params = same output.
- Document parameter effect in one line each.

## Handoff
- .sbsar with preset list and parameter table.
- Example renders for each preset.
- Engine import configuration.
