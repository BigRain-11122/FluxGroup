# UGC 共享分支 `ugc/main`（机队同步说明）

> 2026-12-04 立 · 维护者 bm-b · 上位正典：`silicon-earth` 分支 D18–D21

## 这个分支是什么

**硅基世界 UGC 的独立集成分支**：资产契约、构件生成器、机检工具、样板数据、素材全部在这里。
与 `main` 的关系：`main` 只放已验收的稳定快照；`ugc/main` 是 UGC 的日常集成面，**别人拉这个分支就能拿到全套资源与数据**。

## 怎么同步（任意机器）

```bash
git fetch origin ugc/main
# 只取 UGC 一棵树（不动自己工作区）
git checkout origin/ugc/main -- world/ugc
# 核对是不是同一份数据
node world/ugc/tools/ugc-manifest.mjs
git diff --exit-code world/ugc/MANIFEST.json   # 无差异 = 同源
```

`MANIFEST.json` 里锁了三件东西：
1. **cameraDigest** —— 机位（55°/25°/13/44、96px/m、PPU96）不一致就说明两边素材不能混用；
2. **契约文件 digest** —— `world.units.json / block.schema.json / contracts/*.schema.json`；
3. **samples / tools 清单** —— 别人缺哪件一眼看出来。

## 写权限与边界

| 允许写 | 禁止写 |
|---|---|
| `world/ugc/**`（本分支） | `silicon-earth/modules/**`（引擎模块） |
| `world/ugc/MANIFEST.json`（跑脚本生成） | `silicon-earth/CONTRACTS/**`（正典契约，走 canon 分支） |
| — | `docs/**`、他人车道文件 |

## 稳定度标记

| 路径 | 稳定度 |
|---|---|
| `world.units.json`、`block.schema.json`、`contracts/*` | **冻结**（改要过 canon） |
| `assets/voxel/kits16/` | 稳定素材（8 通道） |
| `samples/first-street`、`samples/street-96x48`、`samples/repair-shop` | 样板，可随工具演进 |
| `tools/*.mjs` | 活跃开发 |
| `assets/ai/shop-seedpro/` | 实验件，不作正式资产 |

## 已知未完成（别当已交付）

- `tools/render3.mjs` 投影未过参照测试（`proj-test` 1.852 vs 2.546），**不要据此判断画质**；
- 工坊 UI、团结实机接入、编辑录像：未开始；
- `assets/ai/shop-repair/` 四态图为缺陷证据，不是成品。

## 冲突处理

同一文件两边都改：**以 `ugc/main` 为准**（本分支是 UGC 的集权面），合进 `main` 由集成席执行，不在本分支反向覆盖 `main` 的其他内容。
