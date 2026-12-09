---
name: normal-map-convention
description: Normal map color space and Y-channel convention across engines
license: MIT
---

# Normal Map Convention

## Rules
1. Normal maps are LINEAR data - never sRGB.
2. DirectX (Y+): Unity, Unreal. OpenGL (Y-): Godot, Blender native.
3. Flipping green channel converts between conventions. Record which was used per asset in manifest.channels.normal.
4. Bake and export must agree; a mismatch makes lighting look inverted (raised areas look recessed).
5. Never rotate a normal map with the texture UV without recomputing tangents.

## Verification
Place a known convex sphere in neutral light: center must be brighter top-left if light is top-left. If inverted, flip green.
