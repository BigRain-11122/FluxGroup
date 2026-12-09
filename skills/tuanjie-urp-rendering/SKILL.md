---
name: tuanjie-urp-rendering
description: Configure and validate URP rendering in Tuanjie Engine - render pipeline assets, quality tiers, lights/shadows, global volume post-processing, and evidence-based verification. Use for any Tuanjie rendering/lighting task.
license: MIT
---

# Tuanjie URP Rendering

## Local verified baseline (FluxStreet)
- Pipeline: `Assets/Settings/UniversalRP.asset`, renderer `UniversalRendererData` (Forward).
- msaa=4, hdr=1, depth=1, shadowDist=80, cascades=2, soft=1.
- Main light shadow 2048, additional light 1024, 4 additional lights per object.
- Color space Linear, all quality tiers point to same pipeline with High shadows.
- Global volume `GlobalPost` + `Assets/Flux/Post/FluxGlobalPost.asset`: ACES / Bloom 0.35 / ColorAdjustments / Vignette 0.18.
- Ambient Trilight, key light soft shadow.

## Critical gotchas
1. VolumeProfile components created via `prof.Add<T>()` are LOST after domain reload (components=0). Must use `ScriptableObject.CreateInstance` + `AssetDatabase.AddObjectToAsset` + `prof.components.Add`.
2. Black screenshot is NOT proof of broken rendering - check whether the scene has renderable geometry first.
3. When cleaning up, remove temporary objects from the user's open scene and reset camera post-processing flag.

## Verification checklist
- Screenshot with real geometry in project dir.
- Console zero errors.
- Quality tiers all reference the intended pipeline.
