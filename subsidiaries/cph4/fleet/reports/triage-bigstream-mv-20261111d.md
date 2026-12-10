# 线级体检 bigstream-mv · 2026-11-11 05:04

## 工段与证据目录
- mv-plan        owner=导演席      lane=-      证据 2/2 存在 · 文件 452 · 最新 32.5h
- mv-kf          owner=导演席·美术   lane=bm-c   证据 1/1 存在 · 文件 47 · 最新 65.3h
- mv-i2v         owner=导演席      lane=bm-c   证据 0/1 存在 · 文件 0 · 最新 —
- mv-cut         owner=剪辑席      lane=bm-a   证据 1/1 存在 · 文件 1003 · 最新 0.2h
- mv-gate        owner=质检席      lane=bm-a   证据 1/1 存在 · 文件 955 · 最新 314.2h
- mv-approve     owner=导演席（自决放行） lane=-      证据 1/1 存在 · 文件 104 · 最新 32.5h

## 判定
- 最近产出 0.2h 前（阈值 24.0h）→ FRESH 在阈内
- 工段超阈 4/6（线级最近值不代表最差工段）：mv-plan 32.5h、mv-kf 65.3h、mv-gate 314.2h、mv-approve 32.5h
- 另有 1 个证据目录只在别的节点上（本机不据此判缺口）：D:/FluxGroup/subsidiaries/media/mv-album-001-jay/clips-local-768

## 下一步（按缺口）
- mv-plan：产出已停 32.5h（阈值 24.0h）→ 补产出或正式收线（责任人=导演席）
- mv-kf：产出已停 65.3h（阈值 24.0h）→ 补产出或正式收线（责任人=导演席·美术）
- mv-gate：产出已停 314.2h（阈值 24.0h）→ 补产出或正式收线（责任人=质检席）
