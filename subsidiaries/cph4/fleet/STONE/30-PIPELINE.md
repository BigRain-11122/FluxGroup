# 30-PIPELINE —《石刻之约》产线

> 一台机、一条卡、串行。每站先判产物，齐了就 SKIP（幂等），缺了就做。
> 调度器：`subsidiaries/cph4/tools/selfsubsidiaries/media/hub.py`（tick 式，不常驻）。任务卡：队列 JSONL。

---

## 〇、铁律：前置定稿优先于分镜/KF（2026-12-06 CEO 令，覆盖旧 D0-D2 顺序）

> CEO 原话：「男女主、场景、灯光、构图、调色、服化道等等，这些都要前置，然后是分镜、关键帧等等，你自己去排科学的流程」。
> **旧流程的病**：D1 镜头表在 D2 资产定稿之前，且角色/灯光/调色/服化道没有定稿闸——历史上多次在资产未定时就烧 KF/i2v，v9/v11 大批返工即源于此。**本铁律覆盖旧顺序**。

**新执行顺序（fail-closed：前置任一不过，禁止开 D3 分镜/KF）**：

| 段 | 维度 | 定稿件（放行证） | 状态 |
|---|---|---|---|
| P0 | 立意 | `INTENT-词曲本意` + `10-FILM.md` §一 | ✅ 已定稿 |
| P1 | 男女主 | `PREFLIGHT-角色定妆-v1.md` | 🔄 定稿中 |
| P2 | 场景 | `PREFLIGHT-场景服化道-v1.md` | 🔄 定稿中 |
| P3 | 灯光 + 构图 | `PREFLIGHT-灯光构图-v1.md` | 🔄 定稿中 |
| P4 | 调色 | `PREFLIGHT-调色-v1.md` | 🔄 定稿中 |
| P5 | 服化道 | 并入 P2；部件级+三痕链+禁品 | 🔄 定稿中 |
| — | **前置总闸** | `subsidiaries/cph4/tools/preflight_gate.py`（规格见 `PREFLIGHT-流程设计-v1.md`）全部 PASS | ⏳ |
| D1' | 分镜 | `V12-SHOTLIST-v1.md`（引用已定稿的 char/scene/costume/light/grade id） | ⏳ 前置过后 |
| D2' | 关键帧 KF | 只引用前置签名 id，缺字段 fail-closed | ⏳ |
| D3'–D9' | i2v→装配→审计→评审→交付 | 沿用下表的工具链，但每镜须带前置 id 引用 | ⏳ |

**执行纪律**：
- 分镜/KF 提示词必须写 `char-id wearing costume-id at scene-id with prop-id under light-id in grade`，缺任一 id = 闸直接打回（防"文档写了但执行没遵守"，xfade 9/9 空转教训）。
- 前置定稿后不可原地改，要改升版本（沿用 20-ASSETS 四步生命周期）。
- 前置未过就烧片 = 制片事故，导演席拒收。

---

## 一、九站总表（历史参考；执行以 §〇 铁律为准）

| 站 | 名称 | 输入 | 产物 | 工具 |
|---|---|---|---|---|
| D0 | 立项 / 剧本 | 歌词 6 轴 + 受众洞察 | MASTER 叙事分镜总档 | 人 / 导演席 |
| D1 | 场次 + 镜头表 | 分镜总档 | 镜头表（每镜 asset_refs） | `爱在西元前-MASTER-...md` |
| D2 | 资产定稿 | ASSET-SPECS | plates + registry 签名 | `subsidiaries/cph4/tools/selfsubsidiaries/media/asset_build.py` |
| D3 | 关键帧 KF | 资产板 + 镜头提示词 | `subsidiaries/media/.../kf-loop/STONE-<id>_{A,B}.png` | ComfyUI 工作流 + 闸 |
| D4 | i2v | KF + 运动提示词 | `subsidiaries/media/.../clips-loop/stone-<id>_768.mp4` | `local-i2v/h3_i2v_album.py` |
| D5 | 逐镜 QC | clips | `cpu-qc/*.json`（dup/loud/motion） | `subsidiaries/cph4/tools/selfsubsidiaries/media/shot_qc.py` |
| D6 | 装配 | clips + 时间锚 + 字幕 | `release/*.mp4` | `build_stone_final_v*.py` |
| D7 | 全片审计 | 装配母版 | framemd5 零复读 / 亮度 / 冻结 | `subsidiaries/cph4/tools/selfsubsidiaries/media/qc_full_film.py` |
| D8 | 导演席评审 | 母版 + 证据 | `DIRECTOR-REVIEW-*.md`（PASS/REVISE） | 导演席 |
| D9 | 交付 | PASS 母版 | `deliverable/` + 地址 | 制片席 |

## 二、命令（复制即用）

### 2.1 调度器

```powershell
cd K:\Fluxgroup\FluxGroup
python subsidiaries\cph4\tools\selfsubsidiaries\media\hub.py status    # 看板
python subsidiaries\cph4\tools\selfsubsidiaries\media\hub.py add       # 从 jobs/seed.jsonl 入队（同 id 跳过）
python subsidiaries\cph4\tools\selfsubsidiaries\media\hub.py tick      # 调度一次（计划任务每 3 分钟跑）
```

任务卡字段：`{id,title,line,lane,cmd,cwd,deliverable,deps,prio,timeout_s,note}`；车道 `gpu(1)/cpu(3)/io(2)`。

### 2.2 D2 出资产板

```powershell
python subsidiaries\cph4\tools\selfsubsidiaries\media\asset_build.py --only char-him
python subsidiaries\cph4\tools\selfsubsidiaries\media\asset_build.py --only loc-museum-hall --force
```
前置：ComfyUI `127.0.0.1:8188` 在线。产物：`ASSET-CANON/plates/`。

### 2.3 D3 关键帧

工作流在 `subsidiaries/cph4/fleet/mv-album-001-jay/kf-workflows/`：

| 工作流 | 用途 |
|---|---|
| `wf_qwen_image_2512_2steps.json` | 资产板 / 场景 KF（快） |
| `wf_qwen_image_21_turbo_4steps.json` | 备选 |
| `wf_dreamshaper_xl_lightning_8steps.json` | SDXL 路线（通用） |

角色镜（纯 LoRA）：`subsidiaries/cph4/tools/kf_d03b_jman.py`（`--refs none` 走 LoRA）；表演 take：`subsidiaries/cph4/tools/kf_d03b_take_v729.py` / `kf_e04_take_v729.py`。
产物命名：`STONE-<镜号>_A.png` / `_B.png`（双帧闸：A/B 两个种子各一张，取一致者）。

### 2.4 D4 i2v

```powershell
python subsidiaries\cph4\fleet\mv-album-001-original\local-i2v\h3_i2v_album.py `
  --repo K:\Fluxgroup\FluxGroup --lane bmc `
  --manifest <清单.json> --only <id 逗号分隔> `
  --width 1344 --height 768
```
- 服务：`127.0.0.1:8188`（MiniMax-H3 int8 768P，4 步 turbo）。
- 产物：`subsidiaries/media/mv-album-001-jay/clips-loop/stone-<id>_768.mp4`（480P 验证件落 `_480`，永不进正片）。
- 单镜 ≤10s；>10s 必拆（本机 16GB 长镜墙，2026-11-09 判例）。
- 清单格式：`{units:[{id,track,win_s,speed,src_s,frame,i2v_prompt,...}]}`。

### 2.5 D5 逐镜 QC

```powershell
python subsidiaries\cph4\tools\selfsubsidiaries\media\shot_qc.py --clips <目录>
```
产出 `dup/loud/motion` 三类 JSON：复读（同哈希帧对）、响度、运动量（YAVG 差）。

### 2.6 D6 装配

```powershell
python subsidiaries\cph4\fleet\mv-album-001-original\build_stone_final_v6.py
```
装配器是**版本化脚本**（v1→v6）：改动必须新开 v7，不许改旧版。输出 `subsidiaries/media/mv-album-001-jay/final-v*/` 与 `release/`。

### 2.7 D7 全片审计

```powershell
python subsidiaries\cph4\tools\stone_delivery_gate.py `
  --video subsidiaries/media/mv-album-001-jay/release/STONE-v8-2160p60.mp4 `
  --expect 234.25 --tol 0.1 --fps 60 `
  --json subsidiaries/cph4/fleet/out/mv/stone-v8-gate.json
```
判据：时长 234.25±0.1 / 帧率 60 / 有音轨 / framemd5 同哈希帧对=0 / freezedetect 段=0。
30s 版用 `--expect 30 --tol 0.2 --fps 24`。退出码 0=PASS、1=FAIL。

## 三、两条硬纪律

1. **SKIP 语义**：同 id 产物存在即跳过。重烧前必须先把旧片归档（`_archive-<日期>/`），否则命令秒过零产出（2026-10-24 判例）。
2. **烧批在飞时禁 pause/resume**（会重启 ComfyUI 打断批）。要停先用 `POST /interrupt` + `/queue clear`，再 kill。

## 四、环境

| 件 | 位置 |
|---|---|
| ComfyUI | `D:\ComfyUI\ComfyUI`，`python_embeded\python.exe main.py --listen 127.0.0.1 --port 8188` |
| 工作流 | `kf-workflows/`（KF）+ `h3_i2v_local_768p_v4.json`（i2v） |
| ffmpeg | `C:\Program Files\ffmpeg\bin\`（或 `.tools\ffmpeg-9.0.2\...\bin`） |
| python | `C:\Users\Dasheng\AppData\Local\Programs\Python\Python313\python.exe`（pythonw 同目录） |
