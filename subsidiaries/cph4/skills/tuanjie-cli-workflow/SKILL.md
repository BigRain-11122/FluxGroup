---
name: tuanjie-cli-workflow
description: Drive Tuanjie Editor from CLI - eval scripts, scene commands, dialog handling, screenshot capture, and the raw-byte pipe workaround for Chinese C# comments. Use when automating the Tuanjie editor headlessly.
license: MIT
---

# Tuanjie CLI Workflow

## Commands
- `tuanjie command eval --stdin` - run C# script via stdin (Roslyn scripting model).
- `tuanjie command dialog click <label>` - dismiss modal dialogs (regex match label).
- Screenshot output must be inside project directory.

## Hard-won rules (local verified 2026-12-07)
1. Top-level `return` required - eval is a script model, not a class body.
2. Chinese comments ending with full-width `）` get the next line swallowed by PowerShell pipe. Feed raw bytes: `cmd /c "tuanjie command eval --stdin < script.cs"`.
3. `SaveScene` opens a Save modal. Close it explicitly with `dialog click 保存`; avoid parentheses in the regex.
4. Do not place scripts under project `Temp/` - it is volatile.
5. After package manifest changes, trigger resolve and verify console zero errors.

## Workflow
1. Read current scene state via eval (read-only) before mutating.
2. Write script to a stable path, feed raw bytes.
3. Verify with a screenshot + console check.
4. Close any modal dialogs, then re-verify state.
