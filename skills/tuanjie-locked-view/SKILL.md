---
name: tuanjie-locked-view
description: Maintain the locked orthographic camera contract in Tuanjie projects - camera digest, MANIFEST sync, and 1:1 screenshot verification. Use when touching camera, projection, or art-world parameters in Tuanjie.
license: MIT
---

# Tuanjie Locked View

## Contract (do not change without MANIFEST update)
- Orthographic, pitch 55 deg, yaw 25 deg, half-height 13 m, distance 44.
- cameraDigest sha256:666c09e5... (verify against MANIFEST).
- 1 unit = 1 meter, PPU 96 (12 m tile = 1152 px).

## Rules
1. Read MANIFEST cameraDigest before any camera change.
2. If camera parameters change, regenerate MANIFEST and re-run blocking geometry checks.
3. Screenshot must be 1:1 with the reference frame; compare pixel-level, not by eye.
4. Art assets must use the same camera digest - a mismatch is a contract violation, not a style choice.

## Verification
- Screenshot at locked camera, compare with baseline.
- Confirm digest equals MANIFEST value.
