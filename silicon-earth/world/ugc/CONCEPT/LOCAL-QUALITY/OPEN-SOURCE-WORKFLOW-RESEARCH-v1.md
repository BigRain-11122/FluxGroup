# 本地 ComfyUI 开源工作流研究报告 v1（2026-12-06）

> 性质：**只读网络研究件**。不改代码、不改 `style.json`、不改任何工作流 JSON、不下载任何权重。所有"适合"均为**基于 README / GitHub API / HF 文件页的推断**，本机未安装、未实测 → 一律 `[NOT ASSESSED]`。
> 用户令：搜 GitHub 高星且近期活跃的 ComfyUI 本地方案，覆盖 architecture/concept art workflow、ControlNet lineart/depth/seg、IP-Adapter/InstantStyle/Style 参照、Figure/Atmosphere/soft light、upscale/refiner、prompt style presets；按星数、活跃度、许可证、是否需大下载、是否兼容 ComfyUI 0.47/SDXL 排序，输出 TOP 10，每个给 repo URL、安装命令、适合我们问题、风险；不无脑推荐、不照搬第三方工作流素材。
> 数据抓取时间：2026-12-06（GitHub REST API `repos/{owner}/{repo}`，星数/许可证/pushed_at 为当日快照，会漂移）。

---

## 0. 结论先行（先读这五条）

1. **没有"高星 + 近期活跃 + 专门做建筑/概念草图"的现成 ComfyUI 工作流仓库**。GitHub 搜索 `comfyui architecture` / `comfyui concept art` 的最高星结果只有 253★ / 67★，且多为 SD1.5 或非工作流。**不要找"一键建筑工作流"来抄**；正确做法是用高星、活跃、许可证清晰的**节点包**自己拼我们自己的草模→ControlNet→img2img→后处理链。
2. **最该先装的四件**：`ComfyUI-Manager`（快照/回滚，保护 0.47）→ `comfyui_controlnet_aux`（线稿/深度/分割预处理器）→ `ComfyUI-Impact-Pack`（detailer/迭代放大，含 SDXL refiner pipe）→ `rgthree-comfy`（单变量实验的对照/上下文节点，MIT）。四件合计代码体积极小，只有 ControlNet aux 的 annotator 需要中等下载。
3. **风格参照用 `cubiq/ComfyUI_IPAdapter_plus`（6203★，支持 InstantStyle / Composition SDXL），但它已停更约 19 个月**（`pushed_at=2025-04-14`），且必须外挂 **2.53 GB CLIP-ViT-H** + ~848 MB SDXL ip-adapter。属于"能力对、维护差、下载重"，排第 6 而不是第 1。
4. **IC-Light 是本次最需要劝阻的一项**：V1 基于 **SD 1.5**、权重 **OpenRAIL-M**、官方示例搭配 **BRIA RMBG 1.4（非商用）**；V2 基于 FLUX、权重未开放且非商用。更重要的是它**把光直接烘进像素**，与本项目 `style.json` 的"albedo 只给基色+笔触、光/AO 走独立通道、`p95 ≤0.30`"结构性冲突。只可作为**打光研究参考**，不得进 albedo 交付链。放在 TOP 10 末位并带强警告。
5. **所有 upscale/refiner 与 IP-Adapter 的产物都必须回到我们的机械闸**：alpha 锁回草模 mask（IoU ≥0.90）、色数压到 ≤96、去烘焙光、55/25/0 ortho13 机位不变。第三方工作流 JSON 一张都不复制；只学节点接法，输入一律用我们自己的 `concept-ref/*-p55-x96.{beauty,albedo,mask}.png`。

---

## 1. 对齐"我们的问题"（本报告的适配目标）

来源：`.codely-cli/memory/topics/silicon-local-art-quality-20261206.md`、`CONCEPT/INDEX.md` §3e/3f/3g/3h、`CANON-AUDIT-v1.md` C17–C20。

| 维度 | 本机现状 / 硬约束 |
|---|---|
| 服务 | ComfyUI **0.47.0**，`127.0.0.1:8188`，RTX 3070（本机记录 16GB 档，装大件前须自查真实显存），`--disable-smart-memory` |
| 底模 | `DreamShaperXL_Lightning-SFW`、`animagine-xl-4.0`、`sd_xl_base_1.0`（均 SDXL） |
| 现有 ControlNet | `controlnet-canny-sdxl-1.0-fp16`、`controlnet_union_sdxl_promax` |
| 失败画像 | 旧批 8 步 / cfg2 / 纯 txt2img → 俯视工业平面拼贴，不是定版机位下的模块化建筑；用户判负"质量很差 / 设计没意思" |
| 已定修正方向 | 草模 G-buffer → canny/union ControlNet → img2img 低 denoise → 高步数；**不是继续裸 txt2img** |
| 交付硬闸 | alpha IoU ≥0.90、色数 ≤96、albedo 不带光、单物体、透明底、无可读文字；机位 55/25/0、ortho13、PPU96 |
| 实验纪律 | 一次只换一个变量、固定种子 42/7、2–3 主体、4–6 张一组、机读分 + 人眼 1–5 分、复盘写台账 |

---

## 2. 排序口径（不是门禁，是本次筛选的判断依据）

五个维度逐条打分后取综合序，**星数不是唯一键**：

| 维度 | 权重考虑 |
|---|---|
| ① 星数 | 社区验证广度；>3000★ 视为强验证，<500★ 需明确降级理由 |
| ② 活跃度 | `pushed_at` 距 2026-12-06：≤90 天=活跃，90–365 天=缓慢，>365 天=停更（显著扣分） |
| ③ 许可证 | MIT / Apache-2.0 最友好；GPL/AGPL 仅本机内部使用可接受；OpenRAIL-M / 非商用=交付风险 |
| ④ 大下载 | 代码 <50MB=轻；需外挂 >1GB 权重=重，本机大件下载有瞬断史（记忆有 hf-mirror 断点续传律），重项扣分 |
| ⑤ 0.47 / SDXL 兼容 | 明确支持 SDXL 或纯预处理器/工具节点=高；仅 SD1.5/FLUX 或在 README 中要求更高 ComfyUI=低 |

> 纯星数单维序（仅供交叉核对）：Manager 17032 > IPAdapter_plus 6203 > controlnet_aux 4312 > rgthree 3741 > KJNodes 3522 > Impact-Pack 3397 > Easy-Use 2862 > UltimateSDUpscale 1590 > workflow_templates 1572 > IC-Light 1168。综合序把"停更"和"大下载+许可证"两项罚分计入，故 IPAdapter_plus 与 IC-Light 下沉。

---

## 3. TOP 10 一览

| # | 仓库 | ★ / pushed_at | 许可证 | 下载 | 0.47/SDXL | 覆盖焦点 |
|---|---|---|---|---|---|---|
| 1 | Comfy-Org/ComfyUI-Manager | 17032 / 2026-12-06 | GPL-3.0 | 轻 | 原生 | 环境安全（前置） |
| 2 | Fannovel16/comfyui_controlnet_aux | 4312 / 2026-11-17 | **Apache-2.0** | 中（annotator） | 预处理器与底模无关 | lineart / depth / seg |
| 3 | ltdrdata/ComfyUI-Impact-Pack | 3397 / 2026-12-06 | GPL-3.0 | 中（detector 可选） | SDXL refiner pipe | upscale / refiner / detailer / seg |
| 4 | rgthree/rgthree-comfy | 3741 / 2026-10-30 | **MIT** | 极轻 | 兼容 | 单变量实验设施 |
| 5 | kijai/ComfyUI-KJNodes | 3522 / 2026-12-05 | GPL-3.0 | 极轻 | 兼容 | mask/composite/DetailTransfer |
| 6 | cubiq/ComfyUI_IPAdapter_plus | 6203 / **2025-04-14 停更** | GPL-3.0 | **重 3.4GB+** | SDXL 支持 | IP-Adapter / InstantStyle / style |
| 7 | yolain/ComfyUI-Easy-Use | 2862 / 2026-11-20 | GPL-3.0 | 轻 | 兼容 | prompt style presets / 光照预设 |
| 8 | ssitu/ComfyUI_UltimateSDUpscale | 1590 / 2026-06-22 | GPL-3.0 | 极轻 | 兼容 | tiled upscale（大图小显存） |
| 9 | Comfy-Org/workflow_templates | 1572 / 2026-12-06 | **MIT** | JSON only | 0.47 原生 | architecture/concept 节点接法参考 |
| 10 | kijai/ComfyUI-IC-Light | 1168 / **2025-05-30 停更** | Apache-2.0（**权重 OpenRAIL-M**） | **重 1.72GB×3** | **仅 SD1.5** | atmosphere/soft light（降级警告） |

---

## 4. 逐项详情

> 安装命令中的 `<ComfyUI>` 为占位符，**先在本机解析真实 ComfyUI 根目录再执行**；本报告不执行任何安装。所有 `git clone` 均在 `<ComfyUI>\custom_nodes` 下运行（PowerShell）。建议每装一个就重启并用 `GET /system_stats` 验活，装前用 Manager 做快照。

### 1. Comfy-Org/ComfyUI-Manager — 环境闸门（必装前置）
- URL：https://github.com/Comfy-Org/ComfyUI-Manager
- 快照：**17032★ / 2656 forks / GPL-3.0 / pushed 2026-12-06 / 346 open issues**
- 安装：`cd <ComfyUI>\custom_nodes; git clone https://github.com/Comfy-Org/ComfyUI-Manager.git`；或 ComfyUI 内 Manager → Custom Nodes Manager。
- 适合我们问题：本机钉在 **0.47.0**，而下面 9 个包混装最容易出问题的是版本漂移。Manager 的 snapshot/rollback 让我们能在"换一个变量"失败后**整链回退**，而不是手工删节点目录。这是实验纪律的基础设施，不是风格工具。
- 风险：①它本身不承担任何画质提升，别指望装了就变好；②Manager 一键更新可能把 ComfyUI 或前端拉到新版，**只装不 UPDATE**，快照先做；③仓库体积/索引较大（size≈204MB），首次启动更新列表慢；④GPL-3.0 仅内部使用无碍。

### 2. Fannovel16/comfyui_controlnet_aux — 线稿/深度/分割预处理器（直击本问题）
- URL：https://github.com/Fannovel16/comfyui_controlnet_aux
- 快照：**4312★ / 408 forks / Apache-2.0（本单最佳许可证） / pushed 2026-11-17 / 275 open issues**；Comfy Cloud 记录 v1.1.6，2026-09-28 更新。
- 安装：
  ```
  cd <ComfyUI>\custom_nodes
  git clone https://github.com/Fannovel16/comfyui_controlnet_aux.git
  cd comfyui_controlnet_aux
  <ComfyUI>\python_embeded\python.exe -s -m pip install -r requirements.txt
  ```
  （Windows 也可用目录内 `install.bat`；Manager 搜索 `controlnet_aux` 安装亦可。）
- 能力：Canny / HED / PiDiNet / Standard·Realistic·Anime·Manga Lineart / MLSD / Depth(MiDaS, LeReS, Zoe, Depth Anything V2, Metric3D) / Normal(BAE, DSINE) / OneFormer ADE20K 语义分割 / anime-face segment。annotator 首次使用自动下载到 `models/annotator`（README 点名 `sk_model.pth`、`ControlNetHED.pth`、`dpt_hybrid-midas-501f0c75.pt`、`mlsd_large_512_fp32.pth` 等）。
- 适合我们问题：仓库**只产 hint 图，不改底模**，因此与 SDXL 完全兼容。我们已有 canny/union SDXL 模型 + 草模 G-buffer；最省的做法是**先用草模自身深度/mask 过 canny/union**，只在线稿维度缺质量时才启用它的 lineart；不要一上来拉 Depth Anything V2。
- 风险：①**它不含 ControlNet 模型本身**，depth/lineart 的 SDXL 权重仍需另下（每个约 2–2.5GB 级），本机现有 canny/union 已够第一轮；②onnxruntime GPU 在 CUDA 12 环境需手工装 `onnxruntime-gpu`，装错会回退 CPU 拖慢批产；③275 open issues，说明小众预处理器踩坑概率不低；④PiDiNet 在上游有研究/非商用限制字样，商用前逐节点查许可证（本单主用 canny/lineart/depth，避开 PiDiNet）。

### 3. ltdrdata/ComfyUI-Impact-Pack — detailer / 迭代放大 / SDXL refiner
- URL：https://github.com/ltdrdata/ComfyUI-Impact-Pack
- 配套（seg 必装，**不单独占 TOP 名额**）：https://github.com/ltdrdata/ComfyUI-Impact-Subpack — **406★ / AGPL-3.0 / pushed 2026-11-30**。
- 快照：**3397★ / 413 forks / GPL-3.0 / pushed 2026-12-06（本单最活跃之一） / 仅 28 open issues（维护质量最好）**。Comfy Cloud 记录 v9.4.0。
- 安装：
  ```
  cd <ComfyUI>\custom_nodes
  git clone https://github.com/ltdrdata/ComfyUI-Impact-Pack.git
  git clone https://github.com/ltdrdata/ComfyUI-Impact-Subpack.git
  <ComfyUI>\python_embeded\python.exe -s -m pip install -r ComfyUI-Impact-Pack\requirements.txt
  ```
- 能力：`Detailer (SEGS)` / `FaceDetailer` / `MaskDetailer` / `Iterative Upscale (Latent/Image)` / `PixelKSampleUpscalerProvider` / `PixelTiledKSampleUpscalerProvider` / `FromDetailer (SDXL/pipe)`、`BasicPipe -> DetailerPipe (SDXL)`（README 明写可用 `sd_xl_refiner_1.0`）。Subpack 提供 `UltralyticsDetectorProvider` + `SAMLoader (Impact)`（v9.1 起可载 SAM3）。
- 适合我们问题：旧批"平、没细节"的直接对症件是 **SDXL refiner pipe + MaskDetailer**，只在我们指定的材质区做低 denoise 补细节，而不是全图重绘。seg 通道靠 Subpack 的 SAM 可做"单物体"判定，但最终 alpha 仍要锁回草模 mask。
- 风险：①V8.0 起 Subpack **不再自动安装**，漏装则 detector 节点全缺；②V8.24 需要 ComfyUI ≥0.3.63（0.47 满足），但升级包时可能要求更新 Manager；③SAM2 需另装 `requirements-sam2.txt`，SAM/GDINO 模型是 GB 级下载；④AGPL-3.0 的 Subpack 若将来对外提供网络服务需注意传染性，本机离线使用无碍；⑤detailer/upscale **会加微细节与烘焙光**，直接冲撞色数 ≤96 与 p95 baked ≤0.30 → 只能用于 beauty 通道研究，albedo 必须回到量化 + 去光流程。

### 4. rgthree/rgthree-comfy — 单变量实验设施（MIT，最干净许可证）
- URL：https://github.com/rgthree/rgthree-comfy
- 快照：**3741★ / 285 forks / MIT / pushed 2026-10-30 / 320 open issues**（JS 前端包）。
- 安装：`cd <ComfyUI>\custom_nodes; git clone https://github.com/rgthree/rgthree-comfy.git`，重启。
- 适合我们问题：CEO 闭环律要求"一次只换一个变量、固定种子、看对照板"。该包的 Comparer / Context / Seed / Progress 节点让我们在一张工作流里切 prompt A/B、ControlNet 权重 A/B 而**不改连线**，直接服务 `work/sd-lab/LEDGER.md` 式复盘。纯前端节点，**不下载任何权重**。
- 风险：①不产出任何画质，属于效率件，别因星高就误当"建筑工作流"；②320 open issues + 前端 JS，ComfyUI 前端大版本升级时易出 UI 层面的兼容问题 → pin commit，跟 Manager 快照走；③MIT 无商用顾虑。

### 5. kijai/ComfyUI-KJNodes — mask / composite / DetailTransfer 胶水
- URL：https://github.com/kijai/ComfyUI-KJNodes
- 快照：**3522★ / 379 forks / GPL-3.0 / pushed 2026-12-05（活跃） / 408 open issues**。
- 安装：`cd <ComfyUI>\custom_nodes; git clone https://github.com/kijai/ComfyUI-KJNodes.git; python -m pip install -r requirements.txt`，重启。
- 适合我们问题：我们的链要反复做"草模 mask ↔ 生成图"的贴回、光照图生成、局部保留高频细节。KJNodes 的 ImageComposite/Mask 族 + `DetailTransfer`（IC-Light 官方示例也依赖它）正好补 ComfyUI 原生节点的缺口；也是 #10 若真要试 IC-Light 时的硬依赖。
- 风险：①408 open issues 为全单最高，接口变动较频繁 → 锁定 commit，别跟 latest；②GPL-3.0；③它本身不解决"形态准不准"，别把它当 ControlNet 用。

### 6. cubiq/ComfyUI_IPAdapter_plus — 风格参照 / InstantStyle / Composition（能力对，维护差）
- URL：https://github.com/cubiq/ComfyUI_IPAdapter_plus
- 快照：**6203★ / 493 forks / GPL-3.0 / pushed 2025-04-14（停更约 19 个月） / 226 open issues**。
- 安装：
  ```
  cd <ComfyUI>\custom_nodes
  git clone https://github.com/cubiq/ComfyUI_IPAdapter_plus.git
  ```
  权重（手动或 ComfyUI-Manager）：`models/clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors`（**2.53 GB**，实测 HF 文件页）、`models/ipadapter/ip-adapter-plus_sdxl_vit-h.safetensors`（**848 MB**）、可选 `ip_plus_composition_sdxl.safetensors`。README 的"Unified Model Loader"要求**文件名逐字一致**。
- 支持点：README 列齐 SDXL 系列（`ip-adapter_sdxl_vit-h` / `ip-adapter-plus_sdxl_vit-h` / `ip-adapter-plus-face_sdxl_vit-h`）；Issue #409 维护者明确答复 **InstantStyle 已在仓内支持**（cubiq 为该论文共同作者）；Style&Composition 节点为 **SDXL-only**，正好匹配本机底模。
- 适合我们问题：我们要"照着一张已锁定的厚笔触/明亮正向参考图取风格，同时用草模控构图"——Composition 双参考（style 权重 / composition 权重分离）是唯一对症的本地方案，比训练 LoRA 便宜且可 A/B。
- 风险：①**停更 19 个月**，0.47 之后的新节点/前端可能需自行打补丁；②3.4GB+ 外挂权重，本机大件下载有瞬断史，需断点续传且先探活代理；③CLIP-ViT-H 常驻吃显存，与 16GB 卡上的 SDXL + ControlNet 叠用可能触发 `/free` 卸载；④**风格迁移会把色板/笔触带偏** `style.json` 的 48–64 色与"无烘焙光"，只能当**风格变量**参与实验，最终仍要过量化与去光；⑤GPL-3.0。

### 7. yolain/ComfyUI-Easy-Use — prompt style presets / 光照预设 / 简化接线
- URL：https://github.com/yolain/ComfyUI-Easy-Use
- 快照：**2862★ / 241 forks / GPL-3.0 / pushed 2026-11-20 / 589 open issues**。
- 安装：
  ```
  cd <ComfyUI>\custom_nodes
  git clone https://github.com/yolain/ComfyUI-Easy-Use.git
  <ComfyUI>\python_embeded\python.exe -s -m pip install -r requirements.txt
  ```
- 能力（README 更新日志逐字可查）：v1.1.7 `easy prompt` = **主体 + 光照预设**、`easy icLightApply`；v1.1.6 `easy ipadapterApply` 增 **COMPOSITION** 预设、`easy promptLine/Replace/Concat`、wildcards；v1.2.1 `easy controlnetLoader++`；另有 `easy stylesSelector`、`easy imageRemBg`（inspyrenet）、A1111 prompt 模式。
- 适合我们问题：本题的 "prompt style presets / Figure / Atmosphere / soft light" 有一大半可**不装 IC-Light** 就用 `easy prompt` 的光照预设 + `stylesSelector` 做快速变量扫描；`easy controlnetLoader++` 也能少接线。作为"一次换一个变量"的提示词层工具，比改 YAML 好用。
- 风险：①589 open issues 为全单第二高，包体聚合了大量第三方节点，版本冲突面广 → pin commit；②其预设是 **SD1.5 时代标签词传统**（Comfy Cloud 节点说明亦指出 2026 年新模型更吃自然语言），直接套用可能引入我们 negative 清单里的词（flat / watermark 类），必须逐条对照 `style.json.prompt.negative`；③`easy icLightApply` 只是 IC-Light 的封装，**继承 IC-Light 的 SD1.5 + 烘焙光问题**，不要用；④GPL-3.0。

### 8. ssitu/ComfyUI_UltimateSDUpscale — 分块放大（小显存友好）
- URL：https://github.com/ssitu/ComfyUI_UltimateSDUpscale
- 快照：**1590★ / 126 forks / GPL-3.0 / pushed 2026-06-22 / 66 open issues**。Comfy Cloud 记录 v1.7.2，2026-03-28 更新。
- 安装（README 原文，注意当前版本**不要** `--recursive`）：
  ```
  cd <ComfyUI>\custom_nodes
  git clone https://github.com/ssitu/ComfyUI_UltimateSDUpscale
  ```
  或 `comfy node install comfyui_ultimatesdupscale`；节点在 `image/upscaling`。
- 适合我们问题：256px 第一落点要放大到可审图尺寸时，titled img2img 能把单次扩散维持在底模训练分辨率，**对 16GB 卡是关键**；提供 `Ultimate SD Upscale` / `(Custom Sample)` / `(Guider)` / `(No Upscale)` 四种接法，可用我们的 sampler 与草模控制。
- 风险：①分块重绘会**改变笔触方向与硬边材质分区**，与 `BRUSHWORK-REFERENCE-v1.md` 的 8–24px 主笔触要求冲突 → 只放大 beauty 审图，不放大 albedo；②denoise 稍高即出现第二物体/伪文字，必须配草模 mask；③pushed 2026-06-22，约 5.5 个月未更新；④GPL-3.0。

### 9. Comfy-Org/workflow_templates — 官方节点接法参考（**只学不抄**）
- URL：https://github.com/Comfy-Org/workflow_templates
- 快照：**1572★ / 296 forks / MIT / pushed 2026-12-06（当日） / 115 open issues**；本机 wheelhouse 已有 `comfyui_workflow_templates-0.11.126` 等包（`.codely-cli/ai-env-update-20261205/wheelhouse`），说明 0.47 环境已具备该能力。
- 安装（通常无需手动装，随 ComfyUI 前端/模板包分发）：`python -m pip install comfyui-workflow-templates`；或在 ComfyUI Templates 菜单中查看。
- 适合我们问题：本题 "architecture/concept art workflow" **没有合格的高星专用仓库**，官方模板是唯一可靠的结构来源：可从中读 SDXL + ControlNet + IPAdapter + upscale 的**连线语义**（哪个输出接哪个输入、权重量级），再按我们自己的草模/机位/色板重搭。MIT、只有 JSON，零权重下载。
- 风险：①**严禁照搬第三方工作流素材**——用户明确要求；模板图、示例图、提示词、节点组都不复制，只抽象"接法"；②模板面向通用出片，不含我们的 55/25/0、PPU96、alpha IoU、色数闸；③仓库 size≈5.7GB（大量 JSON/资源），**不要整仓 clone**，用 pip 包或按需看单文件；④模板更新频繁，0.47 环境里个别新模板可能引用我们不存在的模型。

### 10. kijai/ComfyUI-IC-Light — atmosphere / soft light（**强降级警告**）
- URL：https://github.com/kijai/ComfyUI-IC-Light
- 快照：**1168★ / 58 forks / Apache-2.0（代码） / pushed 2025-05-30（停更约 18 个月） / 45 open issues**。
- 安装（若只做离线打光研究）：`cd <ComfyUI>\custom_nodes; git clone https://github.com/kijai/ComfyUI-IC-Light.git`；Manager 搜 `IC-light` 自动下权重到 `models/unet/IC-Light`。手动权重来自 https://huggingface.co/lllyasviel/ic-light ：`iclight_sd15_fc.safetensors` / `fbc` / `fcon` 各 **1.72 GB**。示例工作流依赖 #5 的 KJNodes。
- 适合我们问题：**仅限研究**：理解"同一物体在柔光/氛围光下怎么变"，给 `COLOR-LIGHT-SCRIPT-v1.md` 的光照脚本做视觉参考；不进资产链。
- 风险（本单最重）：
  1. **架构不符**：IC-Light V1 基于 **SD 1.5**，V2 基于 **FLUX 且权重未开放**；本机是 SDXL 产线，混用等于引入第二渲染/底模栈。
  2. **许可证不符**：V1 权重 **CreativeML OpenRAIL-M**，V2 非商用；官方示例用 **BRIA RMBG 1.4（非商用）** 抠图，商用交付链有污染风险。
  3. **结构性不符**：它把光**烘进像素**，与 `style.json` 的"albedo 只基色 + 笔触、光/AO 独立通道、`p95 baked ≤0.30`"正面冲突；用了就等于自造平色/烘焙光回流（CANON-AUDIT T06）。
  4. **下载重 + 停更**：≥1.72GB 权重、18 个月无提交。
  → 结论：**不安装也可完成本报告目标**；soft light 需求由 #7 `easy prompt` 光照预设在 SDXL 内解决。

---

## 5. 明确不推荐 / 降级（防止无脑推荐）

| 候选 | 数据 | 不推荐理由 |
|---|---|---|
| `ChrisColeTech/ComfyUI-ControlNet-Nodes` | **4★**，Apache-2.0，2026-08 新建 | 从 controlnet_aux 重写的新端口，其中 PiDiNet/OpenPose 节点有 research/non-commercial 限制；星数过低、无社区验证。用 #2 原版。 |
| `lexlex47/game-art-prompt-kit` | 67★，MIT，pushed 2026-06-16 | 主题极对口（pixel spritesheet / 2D environment prompt profiles），但只有 67★、无节点、无 ComfyUI 集成验证。可作为**提示词写法的阅读参考**，不进 TOP 10、不复制其 prompt 原文。 |
| `xzs-Gemini/ComfyUI-GameArt` 等"本地 SDXL 概念美术工作台" | 1★ 原型 | 低星原型，依赖 SeargeSDXL 等额外栈，稳定性未知。 |
| 各类"建筑风格 LoRA / 工作流 JSON 合集" | — | `INDEX.md` §3e 已记录"本地无适合建筑/场景的风格 LoRA"；且用户令禁照搬第三方工作流素材。 |
| `lllyasviel/IC-Light` V2 / fal.ai API 封装 | 非商用 / 需云端 | 违反"本地方案"与交付许可。 |

---

## 6. 建议的落地顺序（**仅建议，本轮未执行**）

1. Manager 做一次完整 snapshot，记录 0.47.0 + 当前 checkpoint/ControlNet 清单。
2. 只装 #2 controlnet_aux；用现有 `concept-ref/shop-repair-p55-x96.beauty.png` 跑 canny → union SDXL → img2img 低 denoise / 高步数，**单件**对照；这一步验证"草模 + ControlNet 是否比裸 txt2img 好"。
3. 达标后再加 #4 rgthree + #7 Easy-Use，用固定种子 42/7 做"提示词风格预设"与"光照预设"两组单变量对照，每组 4–6 张。
4. 需要风格参照才加 #6 IPAdapter_plus（先下 2.53GB CLIP-ViT-H + 848MB SDXL 适配器，断点续传）；只做 style 权重扫描，不把它的输出当 albedo。
5. 放大审图用 #8；detailer 用 #3，seg 用 #3 的 Subpack 配套；**所有产物回到机械闸**：alpha 锁草模 mask、色数 ≤96、去烘焙光、机位 digest 不变。
6. 每步写台账；四栋样件跑通后才扩量。任何一步让 ComfyUI 起不来 → Manager 回快照，不原地修。

---

## 7. 数据来源与边界

- 星数 / forks / 许可证 / `pushed_at` / open issues：**GitHub REST API**，2026-12-06 抓取（本文件中所有数字均为该时点快照）。
- 能力描述：各仓库 README（GitHub raw / 页面）与 Comfy Cloud 节点页（版本、更新时间）。
- 文件大小：HF 文件页 `lllyasviel/ic-light`（1.72GB×3）、`CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors`（2.53GB）、`ip-adapter-plus_sdxl_vit-h.safetensors`（848MB）。
- 本机现状：`.codely-cli/memory/topics/silicon-local-art-quality-20261206.md`；风格约束：`CONCEPT/CANON-AUDIT-v1.md`、`INDEX.md`、`style.json`。
- **边界**：未安装、未跑节点、未测 VRAM、未验证任何工作流 JSON；所有"适合"为文档层推断 `[NOT ASSESSED]`。本报告不含任何第三方工作流素材、JSON、示例图或提示词原文。许可证判断仅供内部使用参考，商用前由 CEO/法务复核。
