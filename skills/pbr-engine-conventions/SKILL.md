---
name: pbr-engine-conventions
description: Engine-specific PBR import and material conventions
license: MIT
---

# PBR Engine Conventions

| Engine | Normal | Base Color | Data maps | Notes |
|---|---|---|---|---|
| Unity URP | DirectX Y+ | sRGB | linear | ORM packing optional |
| Unreal | DirectX Y+ | sRGB | linear | OR/M channel packing common |
| Godot | OpenGL Y- | sRGB | linear | flip green if from DX bake |

## Import checklist
- Maps assigned to correct material inputs.
- sRGB flags correct (Base Color only).
- Normal convention matches engine.
- Mipmaps enabled; compression per platform.
- Verify in neutral-lit test scene before shipping.
