---
name: substance-engine-export'
description: Export Substance materials into Unity URP / Unreal / Godot - channel packing, color spaces, normal convention, and in-engine verification.
license: MIT
---

# Substance Engine Export

## Per-engine contract
| Engine | Normal | Color spaces | Common packing |
|---|---|---|---|
| Unity URP | DirectX (Y+) | Base sRGB, data linear | ORM in RGB or separate |
| Unreal | DirectX (Y+) | Base sRGB, data linear | ORM/AOR channel pack |
| Godot | OpenGL (Y-) | Base sRGB, data linear | ORM supported |

## Export checklist
1. Map list matches engine material input names.
2. Normal convention correct (flip green for OpenGL).
3. Data maps imported as linear / non-color.
4. Mipmaps and compression settings match target platform.
5. Verify under engine lighting - Painter viewport is not ground truth.

## Verification
- Import into a neutral-lit test scene.
- Compare base/normal/roughness against source at 100% zoom.
- Check tiling at 2x2 and distance LOD.
