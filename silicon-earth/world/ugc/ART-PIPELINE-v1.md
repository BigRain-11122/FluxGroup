# 硅基世界 · 本地美术批产管线 v1（2026-12-05）

> 目标：符合硅基世界美学与美术管线、以定版俯视为基准、团结引擎为底层、满足 UGC 模块化、支持本地持续大批量 AI 生成。
> 本件只定义"怎么生产"，不替代 `art-world-v1.json`（唯一参数源）或 D15–D23 裁决。

## 〇 三条不可混的轨道

| 轨道 | 用途 | 产物 | 能否进正式链 |
|---|---|---|---|
| **A 体素原生（主产线）** | 参数化套件 → 8 通道 → 团结资产 | `voxel-kits.mjs` + `voxel-render2.mjs` + `art_world_check.py` | **是**（按构造 IoU=1，G3 可过） |
| **B 本地 AI 批产（候选线）** | 大量风格/外观变体候选，美术筛选、皮肤参考 | `silicon_art_batch.py` + `silicon_art_post.py` → candidate-albedo | **否**，只是候选；必须人工过 Reject Checklist |
| **C 云端终稿** | 只烧定稿、不做普查 | TJGenerators | 需额度闸，非本件范围 |

`work/sd-lab/LEDGER.md` 已实证：AI 草模重绘 G3 IoU 0/15 过闸（均值 0.385），体素原生按构造对齐。因此 B 轨道的定位是**前期批产候选**，不是替代 A。

## 一 锁定的技术框（不可在作业里覆盖）

- 正交、Euler `(55°,25°,0°)`、OrthoSize 13、距离 44 m；`cameraDigest=sha256:db601ffa…`。D23 明确：46.22 m 视宽 < 48 m 域由 pan 承担，不为看全改相机。
- 1 引擎单位 = 1 米；世界坐标存整数毫米；96 px/m、1152 px/12 m 块、PPU96；48 m 工坊域 = 4×4 个 12 m 块；地形 0.5 m、结构 0.25 m、挂点 0.125 m；世界旋转仅 0/90/180/270，相机 25° 只作投影。
- 风格（机器可读）：`silicon-earth/world/ugc/style.json`，`schema=flux.art-style/1`。色板角色 `#E8752C` 搪瓷橙 / `#6F8B8A` 结构钢 / `#B9B3A6` 风化混凝土 / `#2B3233` 开口 / `#F2E8D5` 帆布 / `#7E4A32` 锈 / `#C9A227` 警戒黄 / `#6F7B4F` 苔；48–64 色（目标 56）；硬边色块、无渐变、无烘焙光、真 alpha、羽化 ≤2px；每件一个可读记忆点。
- 模块化数据模型：五类几何 `solid/walkable/install/clearance/anchor` + 四类占用；Work（不可变、禁 `affects/effects`）→ Placement（采用即锁版）→ Adoption（世界结算，作者不声明）；跨块单实例 ID；净空被占必须禁用能力并定位。

## 二 完整门链（任何一门 FAIL 即停）

| 门 | 命令（在 `K:\Fluxgroup\FluxGroup` 下） | 判据 |
|---|---|---|
| G0 判据可信 | `cd silicon-earth/world/ugc && node tools/verify-pin.mjs && node tools/judge.mjs --json --level unit` | pinOk=true、62 组全绿；变异判据必须被 BLOCK |
| G1 几何 | `node tools/voxel-render2.mjs --out tmp/sd/vox2 --pxm 96 --tile 12 --pitch 55 --ss 2`；`node test/unit/voxel-kits.mjs` | 占地与掩码一致、两次渲染逐字节一致、每块 ≤12 材质 |
| G2 干净 | `python tools/sd/matt.py --dir <gen> --manifest <manifest>` 或 `D:\ComfyUI\python_embeded\python.exe subsidiaries/cph4/tools/fleet/rmbg_matte.py <图> --out-dir <目录>` | 单物体、最大连通域 ≥0.98、无白边黑边、真 alpha |
| G3 对齐+去光（go/no-go） | `python tools/sd/align.py --image <png> --gb <底图> --out <前缀> --pitch 55 --pxm 96 --min-iou 0.90 --max-baked 0.30` | IoU≥0.90 且 baked≤0.30；体素原生按构造为 1 |
| G4 8 通道+预算 | `node tools/voxel-render2.mjs --passes beauty,albedo,normal,depth,mask,material,emissive,ao`；`node tools/export-block.mjs` | 8 通道矩形同源、1152²、PPU96、单件 ≤4MB（与 mip 冲突时须打包/压缩分档） |
| G5 来源 | `python tools/deliver.py <任务号> <agent>` | provenance/digest/命名空间齐全；review pass ≠ adopted |
| W 世界坐标 | `python silicon-earth/tools/art_world_check.py --json --params silicon-earth/CONTRACTS/art-world-v1.json` | 16/16 PASS、digest 一致、跨块共享顶点、BFS、锚点 |
| A 资产底座 | `cd silicon-earth/world/ugc && node tools/asset-check.mjs samples/repair-shop/assets.json` | 33/33 PASS |
| T 团结装载 | `UgcPackageLoader` / `PlacementComposer`（**尚不存在**） | loaded=2、fallback=0、实机截图；未实现前不得声称通过 |

## 三 本地批产实现（本轮新增，已实跑）

**文件**：
- `silicon-earth/world/ugc/style.json` — 风格与机位锁，启动时逐字段核对 `art-world-v1.json`，不一致直接拒绝开批。
- `silicon-earth/world/ugc/art-jobs-v1.json` — spec 驱动 JOBS：`{id, kind, subject, footprintM, seeds, memoryHook, tags}`；作业不得覆盖机位/PPU/色板字段。
- `silicon-earth/world/ugc/tools/silicon_art_batch.py` — spec→JOBS→ComfyUI `POST /prompt`→`/history`→`/view`→落盘→`manifest.jsonl`；单实例锁、SKIP（>100KB）、VRAM 闸、`--dry-run`。
- `silicon-earth/world/ugc/tools/silicon_art_post.py` — BRIA RMBG 抠真 alpha → 56 色量化 → 尺寸/alpha/色数/体积四闸 → `*.qc.json` + manifest 追加。

**命令**：
```bash
cd K:\Fluxgroup\FluxGroup\world\ugc
python tools\silicon_art_batch.py --dry-run
python tools\silicon_art_batch.py --only bld-repair-01 --seeds 42
python tools\silicon_art_post.py --limit 1
```

**实跑结果（2026-12-05）**：
- dry-run：锁定字段核对通过，prompt digest `sha256:1ba1f55e…`，未调用 GPU。
- 真跑：ComfyUI 0.47.0 / RTX3070 16GB / 空闲 15,273MB；checkpoint `DreamShaperXL_Lightning-SFW.safetensors`、8 步、1152²、30.2s、1,751KB，产物 `subsidiaries\media\silicon-art\r1\bld-repair-01-p55-x96-s42.png`，manifest 1 行。
- 后处理：RMBG 18.5s，量化 55 色，RGBA、alpha 0–255、371,894 B，候选闸 PASS：`subsidiaries\media\silicon-art\r1\bld-repair-01-p55-x96-s42-q56.png` + `.qc.json`。
- 门禁回归：`judge unit` PASS（pinOk=true、62/62）、`art_world_check` 16/16、`asset-check` 33/33。

**视觉 Reject Checklist 实跑判定：FAIL**。首张候选出现 4 层楼、三条雨棚、货车、乱码招牌 `COMFOR...`、小机器人丢失、齿轮徽章变成符号——所以它是候选，不是资产。结论：**自由 txt2img 的提示词约束不足以锁住模块化几何**；B 轨道要继续用必须加体素草模 depth/normal 做 ControlNet 条件，或退化为纯皮肤参考。

## 四 团结接入边界（设计目标，非现状）

- 相机：URP2D + 正交 MainCamera、Euler 55/25/0、orthoSize13、dist44、pan-only、`pixelSnap=screenPixel`；交付预览必须回定版机位。
- 导入：PPU96、1152²、albedo sRGB / 数据通道线性、mip+Trilinear、目标 BC7/ASTC；2D 锚点 + cameraDigest；**禁止按 sprite alpha 自动生成 Collider**，用毫米盒与 0.5m 通行格。
- 表现：`Flux/SpriteRelight` + `Flux/ShadowProjector` + `FluxTimeOfDay`；只烘 AO + Light Probes，窗灯走 emission。
- 三入口共用：Work/Placement/Adoption 三份契约 + `UgcPackageLoader`/`PlacementComposer` + 同一份机检；权限/目录差异只在入口，不在运行时。
- 当前缺件：两个团结工程都不在 D18 基线（A4 ortho8/PPU32；FS 60°/PPU192）、加载器零命中、版本钉 t17 与实装 t15 不符、`subsidiaries/cph4/docs/engine-reference/unity/VERSION.md` 缺失 → 版本限定 API 全部 NOT ASSESSED。

## 五 边界与下一步

1. **不得**把 B 轨道产物登记为 Work、写进 `assets.registry.json`、当 A1–A10 证据或声称过 G3/G4。
2. 主产线仍走 A：`voxel-kits` + `voxel-render2` 按 55/25/96 重出 8 通道；B 只提供外观候选与色板验证。
3. 下一步依赖顺序：①修 `voxel-render2`/`align.py` 默认 60/48→55/96 并写 cameraDigest ②加体素 depth/normal 条件控制 AI 候选 ③补 `channels.py`/`pack-atlas.mjs`/`pkg-check.mjs` ④补 `UgcPackageLoader`/`PlacementComposer` ⑤恢复权威世界运行时数据（D22，本机零备份，禁止造 day1）。
4. 本轮新增文件已纳入 `verify-pin` 判据集（97 项）；任何风格/机位改动都必须重跑 G0。
