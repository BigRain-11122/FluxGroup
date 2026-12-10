---
name: tuanjie-build-pipeline
description: Build and package Tuanjie Engine players - build settings, scene lists, scripting backend, stripping, and clean-clone reproducibility. Use for release builds of Tuanjie projects.
license: MIT
---

# Tuanjie Build Pipeline

## Pre-build checklist
1. Confirm scene list and build index order.
2. Confirm scripting backend (Mono vs IL2CPP) and API compatibility level.
3. Confirm managed stripping settings (high stripping can remove reflected types).
4. Confirm package manifest resolves with zero console errors.
5. Regenerate any MANIFEST/tool digests if assets changed.

## Reproducibility
- Pin engine version, package versions and tool versions in `tools/config/toolchain.yaml`.
- Build artifacts named with gitSha.
- Clean clone -> one command -> artifact with manifest, lint/test/import zero errors.

## Gotchas
- Editor-fast does not mean build-fast: always test the built player.
- Domain reload after build setting changes can drop VolumeProfile components (see tuanjie-urp-rendering).
