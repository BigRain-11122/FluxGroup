---
name: tuanjie-core
description: Tuanjie Engine (Unity China fork) entry skill - routes to tuanjie-* specialized skills, C# API compatibility, URP setup, tuanjie CLI workflow, and project conventions. Use first for any Tuanjie/团结 project task.
license: MIT
compatibility: Tuanjie Engine 1.x (Unity-compatible API), URP. Local project E:\Flux\world\ugc\tuanjie\FluxStreet.
---

# Tuanjie Core

Tuanjie Engine is Unity's China edition. C# API is largely compatible but the editor binary, CLI, package registry and some UI differ. **Never assume Unity 6 features exist** - verify in the local project.

## Route table
| Task | Skill |
|---|---|
| Scene/prefab/renderer/material inventory | `unity-insight` agent (VFS), `vfs_*` tools |
| Editor CLI automation (eval/command/dialog) | `tuanjie-cli-workflow` |
| URP rendering & post-processing | `tuanjie-urp-rendering` |
| Locked-view orthographic camera | `tuanjie-locked-view` |
| Build & package settings | `tuanjie-build-pipeline` |

## Ground rules (local verified)
- Project root: `E:\Flux\world\ugc\tuanjie\FluxStreet`.
- Scripts executed via `tuanjie command eval --stdin` (Roslyn scripting model: top-level `return` required).
- Screenshots must be inside the project dir; `SaveScene` opens a modal - close with `tuanjie command dialog click 保存` (regex-match label, avoid parentheses).
- Pipe raw bytes with `cmd /c "... < file.cs"` when C# comments end with full-width `）` - PowerShell pipeline eats the next line.
- Camera digest is locked (orthographic 55 deg / yaw 25 / half-height 13 / distance 44). Do not change without updating MANIFEST.

## Verify before claiming
- Console zero errors after any package change.
- Screenshot with actual geometry before judging render quality (black frame != broken renderer).
