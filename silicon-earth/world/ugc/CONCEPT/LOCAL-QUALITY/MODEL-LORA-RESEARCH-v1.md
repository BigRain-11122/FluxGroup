# 本地 SDXL 模型/LoRA/ControlNet/IP-Adapter 候选研究 v1

> 2026-12-06 · 性质：**网络研究清单**，只写本件；不改代码、门禁、世界数据，不出图。
> 用户令：搜 HuggingFace / Civitai / 官方模型中适用于 **SDXL 本地建筑 / 概念图 / clean tech / architecture / painterly** 的 checkpoint / LoRA / ControlNet / IP-Adapter，优先可商用/宽松许可、单文件 ≤3GB、本机 16GB VRAM 可跑。
> 背景基线：`STYLE-MATRIX-v1.md` / `SINGLE-BUILDING-VARIANTS-v1.md` — 本地只有 3 个 checkpoint，45 个 LoRA 里**建筑/场景风格零命中**；DreamShaper 偏暗工业、animagine 漂成道具表、sd_xl_base 灰模缺光色。本清单即针对这三个痛点。
> **声明：本轮只做网络检索，未下载、未安装任何权重。** 下列大小/许可/URL 为 2026-12-06 检索值，落地前必须逐项复核（尤其 Civitai 逐模型许可与文件大小）。

---

## 0. 关键结论（先看这条）

1. **≤3GB 的硬约束把"换新 checkpoint"这条路基本封死**：SDXL 全量 fp16 checkpoint（含双 CLIP + VAE）普遍 **6.94 GB**，DreamShaperXL_Lightning / animagine-xl-4.0 / sd_xl_base_1.0 全部如此。能落在 ≤3GB 且真正提升建筑/概念图质量的，是 **ControlNet（2.5 GB 级）/ IP-Adapter（0.7–0.85 GB）/ LoRA（0.1–0.4 GB）** 三类附加件，以及"只换 UNet"的 fp8 方案。
2. **最高价值 = 空间控制 + 图像参考**：当前建筑出图的三个失败模式（主体漂移 / 正交机位失守 / 灰模偏暗）都不是"换个底模"能解决的，而是缺**几何条件**与**风格参考**。xinsir ControlNet Union + h94 IP-Adapter 组合可直接补上，且两者许可最干净（Apache-2.0）。
3. **许可分层**：Apache-2.0（xinsir ControlNet、h94 IP-Adapter）> CreativeML OpenRAIL-M/++-M（Stability 系、DreamShaper、animagine、SDXL-Lightning、pixel-art-xl，商用允许但有使用限制）> Civitai 自定义（**逐页核实，不可假设**）。Juggernaut 明确**禁止付费 API 部署**。
4. **16GB VRAM 不能"全装同时跑"**：SDXL 底座 ~6–8 GB + ControlNet fp16 2.5 GB + IP-Adapter 0.7–0.85 GB + 图像编码器 2.5 GB 会逼近/超过 16 GB（本机日志已见 13.8/16 GB 满载）。建议互斥加载或 CPU offload，详见 §5。

---

## 1. 现状基线（差异对比的参照系）

| 本地文件 | 来源 / URL | 大小 | 许可 | 实测角色与短板 |
|---|---|---|---|---|
| `DreamShaperXL_Lightning-SFW.safetensors` | `Lykon/dreamshaper-xl-lightning`（https://huggingface.co/Lykon/dreamshaper-xl-lightning） | 6.94 GB | CreativeML OpenRAIL（Lykon 页） | 本地 A：8 steps / cfg2 / euler-normal，快、厚笔触；**偏暗偏工业**，STYLE-A 与建筑组反例 |
| `animagine-xl-4.0.safetensors` | `cagliostrolab/animagine-xl-4.0`（https://huggingface.co/cagliostrolab/animagine-xl-4.0） | 6.94 GB | CreativeML Open RAIL++-M | 本地 B：28 steps / cfg6，干净赛璐璐；**建筑 prompt 大量漂成道具表**，STYLE-B / 本地 B 判负 |
| `sd_xl_base_1.0.safetensors` | `stabilityai/stable-diffusion-xl-base-1.0`（https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0） | 6.94 GB | CreativeML Open RAIL++-M | 本地 C：30 steps / cfg7，材质诚实；**灰模、缺 v4/v5 色彩与阳光**，STYLE-C 反例 |

> 一句话差异骨架：**三者都是"纯文本条件 + 无空间约束"的通用底模**；下面所有候选的价值点，都是给这套基线加上"几何锁 / 参考图锁 / 风格短 Adapter"，而不是再买一个同尺寸底模。

---

## 2. 候选 A：ControlNet（建筑几何锁定；≤3GB ✅）

### A1. xinsir ControlNet Union SDXL（首推）

- **名称 / URL**：`xinsir/controlnet-union-sdxl-1.0` — https://huggingface.co/xinsir/controlnet-union-sdxl-1.0
- **许可证**：**apache-2.0**（本清单许可最干净的一档，商用友好）
- **大小**：单文件 `diffusion_pytorch_model_promax.safetensors` = **2.51 GB**（仓库两文件合计约 5.0 GB，只下一个 fp16 文件即可 ≤3GB）；1.3B 参数
- **用途**：一个权重覆盖线稿 / 深度 / 法线 / 语义分割 / 涂鸦等多种条件；对本项目的用法是把 D24 正交 blockout 的轮廓或深度图喂进去，**锁住三段剪影、1.6×2.2 m 门尺度、55/25/0 机位**，专治"主体漂移 / 机位乱转"
- **与当前差异**：当前三个 checkpoint 无任何空间条件，只能靠负面词和 prompt 祈求构图；Union 是确定性的几何约束，非风格改动，可与任一现有 ckpt 叠加
- **下载 / 安装命令**（仅记录，未执行）：
  ```powershell
  hf download xinsir/controlnet-union-sdxl-1.0 diffusion_pytorch_model_promax.safetensors --local-dir D:\ComfyUI\ComfyUI\models\controlnet
  ```
- **风险**：①需 ComfyUI ControlNet 打包器 + 对应预处理器节点；②训练偏写实/通用，风格化建筑要把 control_weight 压到 0.6–0.9，否则会压平"厚笔触"；③fp16 2.5 GB 与底座同载时 16GB 紧张，需 offload。

### A2. diffusers ControlNet Depth SDXL

- **名称 / URL**：`diffusers/controlnet-depth-sdxl-1.0` — https://huggingface.co/diffusers/controlnet-depth-sdxl-1.0
- **许可证**：`openrail++`（CreativeML Open RAIL++-M 系）
- **大小**：`diffusion_pytorch_model.fp16.safetensors` = **2.5 GB** ✅
- **用途**：深度条件锁定建筑体块前后关系；官方血统，与 `sd_xl_base_1.0` 同分布，最稳
- **与当前差异**：比 A1 只做深度但更贴合 sd_xl_base；给"灰模 C 路线"加几何骨架而不改其材质诚实性
- **下载 / 安装命令**：
  ```powershell
  hf download diffusers/controlnet-depth-sdxl-1.0 diffusion_pytorch_model.fp16.safetensors --local-dir D:\ComfyUI\ComfyUI\models\controlnet
  ```
- **风险**：①许可 provenance 有争议——仓库元数据残留旧 `base_model: runwayml/stable-diffusion-v1-5` 字段，社区已提 issue #14595 澄清，**商用前须复核**；②需额外深度预估器；③只管深度不管线稿。

### A3. diffusers ControlNet Canny SDXL

- **名称 / URL**：`diffusers/controlnet-canny-sdxl-1.0` — https://huggingface.co/diffusers/controlnet-canny-sdxl-1.0
- **许可证**：`openrail++`
- **大小**：`diffusion_pytorch_model.fp16.safetensors` = **2.5 GB** ✅
- **用途**：边缘条件锁轮廓；适合把已有建筑线稿直接转为受控上色/风格化
- **与当前差异**：给"参考图可取元素→重绘"提供确定通道，替代当前纯靠 prompt 复刻轮廓
- **下载 / 安装命令**：
  ```powershell
  hf download diffusers/controlnet-canny-sdxl-1.0 diffusion_pytorch_model.fp16.safetensors --local-dir D:\ComfyUI\ComfyUI\models\controlnet
  ```
- **风险**：同 A2 的许可 provenance 争议；canny 阈值敏感，正交细线易断。

### A4. xinsir ControlNet Canny SDXL（许可更干净的替代）

- **名称 / URL**：`xinsir/controlnet-canny-sdxl-1.0` — https://huggingface.co/xinsir/controlnet-canny-sdxl-1.0
- **许可证**：**apache-2.0**
- **大小**：约 **2.5 GB** ✅
- **用途**：边缘控制；1000 万+ 高质量数据训练，官方宣称高分辨率质量接近 Midjourney
- **与当前差异**：同 A3 但许可为 Apache-2.0，商用风险更低
- **下载 / 安装命令**：
  ```powershell
  hf download xinsir/controlnet-canny-sdxl-1.0 --local-dir D:\ComfyUI\ComfyUI\models\controlnet
  ```
- **风险**：偏写实训练，可能把 painterly 笔触压成平滑；与 A1 同族，二选一即可，不要同时下。

### A5. xinsir ControlNet Tile SDXL（笔触/细节增强）

- **名称 / URL**：`xinsir/controlnet-tile-sdxl-1.0` — https://huggingface.co/xinsir/controlnet-tile-sdxl-1.0
- **许可证**：**apache-2.0**
- **大小**：`diffusion_pytorch_model.safetensors` = **2.5 GB**（Civitai 镜像标 2.33 GB）✅
- **用途**：tile 重绘，在 1152×1152 出图后以低 denoise 增强/保持刷痕与材质细节，正对"8–24 px 主笔触、50% 缩略仍读得出方向"
- **与当前差异**：当前无"二次细化"通道，一笔出图笔触粗糙就整张重来；tile 可局部补笔触
- **下载 / 安装命令**：
  ```powershell
  hf download xinsir/controlnet-tile-sdxl-1.0 diffusion_pytorch_model.safetensors --local-dir D:\ComfyUI\ComfyUI\models\controlnet
  ```
- **风险**：denoise 过高会引入噪点/伪造细节；与"无噪点做旧"的硬规则冲突，须严格低幅度试。

---

## 3. 候选 B：IP-Adapter（参考图风格/结构锁定；≤3GB ✅，编码器注意）

> 共同点：均为 **Apache-2.0**（h94/IP-Adapter），与现有三 ckpt 的差异都是**新增"图像条件"通道**——当前只能写 prompt，给一张参考图即可锁风格/配色/结构。需 ComfyUI IP-Adapter 节点 + **CLIP ViT-H 图像编码器**（`ip_adapter_clip_vision_vith.safetensors` 2.53 GB，MIT 许可，https://huggingface.co/h94/IP-Adapter blob 页）。编码器 + 适配器合计约 3.2–3.4 GB，**严格按"单文件 ≤3GB"算适配器合格，合计略超**。

### B1. IP-Adapter SDXL（通用参考）

- **名称 / URL**：`h94/IP-Adapter` → `sdxl_models/ip-adapter_sdxl.safetensors` — https://huggingface.co/h94/IP-Adapter
- **许可证**：Apache-2.0
- **大小**：**703 MB** ✅
- **用途**：给一张参考图做 image prompt，跨 12 张建筑卡锁"同一世界/同一材质语言"；轻量、权重可调
- **与当前差异**：当前 15 张建筑变体是"同提示词不同模型"，没有参考图一致性手段；IP-Adapter 让"同一张参考 → 多主体"成为可控变量
- **下载 / 安装命令**：
  ```powershell
  hf download h94/IP-Adapter sdxl_models/ip-adapter_sdxl.safetensors --local-dir D:\ComfyUI\ComfyUI\models\ipadapter
  hf download h94/IP-Adapter models/image_encoder/model.safetensors --local-dir D:\ComfyUI\ComfyUI\models\clip_vision
  ```
- **风险**：需确认编码器文件名/目录与所用 ComfyUI IP-Adapter 插件匹配（不同插件约定不同）；对透明底 + 正交机位参考图的效果取决于参考图本身是否干净。

### B2. IP-Adapter Plus SDXL ViT-H（更细粒度）

- **名称 / URL**：`h94/IP-Adapter` → `sdxl_models/ip-adapter-plus_sdxl_vit-h.safetensors` — 同上仓库
- **许可证**：Apache-2.0
- **大小**：**847.5 MB** ✅
- **用途**：plus 版用 Resampler + 更多 token，色彩/结构还原更细，适合"厚笔触 + 70/20/10 色脚本"参考图风格迁移
- **与当前差异**：比 B1 更贴"painterly 色彩脚本"这类精细参考，普通版容易只抓大色块
- **下载 / 安装命令**：
  ```powershell
  hf download h94/IP-Adapter sdxl_models/ip-adapter-plus_sdxl_vit-h.safetensors --local-dir D:\ComfyUI\ComfyUI\models\ipadapter
  ```
- **风险**：同 B1 编码器依赖；plus 对参考图构图敏感，容易把参考图的物件一起搬过来（违反"不照搬具体道具"）。

### B3. IP-Adapter Plus Face SDXL / FaceID（角色线，非建筑）

- **名称 / URL**：`h94/IP-Adapter` → `sdxl_models/ip-adapter-plus-face_sdxl_vit-h.safetensors`（848 MB）；`h94/IP-Adapter-FaceID` — https://huggingface.co/h94/IP-Adapter-FaceID
- **许可证**：Apache-2.0（h94 系列）
- **大小**：plus-face **848 MB** ✅；FaceID 有 `.bin` 与 `.safetensors` lora 版（小文件）
- **用途**：居民/角色一致性（`RESIDENT-VISUAL-SYSTEM-v1.md` 的一致性锁），与本轮建筑主体无直接关系
- **与当前差异**：当前角色一致性靠人物 LoRA + prompt，无图像 ID 输入
- **下载 / 安装命令**：
  ```powershell
  hf download h94/IP-Adapter sdxl_models/ip-adapter-plus-face_sdxl_vit-h.safetensors --local-dir D:\ComfyUI\ComfyUI\models\ipadapter
  ```
- **风险**：`.bin` 是 pickle 格式有加载风险，优先 safetensors；**仅角色场景，建筑任务不用下**，列此仅为完整性。

---

## 4. 候选 C：LoRA（小文件风格 Adapter；≤3GB ✅）

### C1. ByteDance SDXL-Lightning 8-step LoRA（加速现有 ckpt）

- **名称 / URL**：`ByteDance/SDXL-Lightning` → `sdxl_lightning_8step_lora.safetensors` — https://huggingface.co/ByteDance/SDXL-Lightning
- **许可证**：`openrail++`（SDXL 底座衍生）
- **大小**：393,854,592 B ≈ **376 MB** ✅
- **用途**：给任意 SDXL checkpoint 加 8-step 蒸馏加速（Euler + sgm_uniform）；让"材质诚实的 sd_xl_base"或"animagine"也能快速批量出草稿
- **与当前差异**：当前只有 DreamShaper 自带 Lightning；这个把加速能力**解耦**到中性/赛璐璐底模
- **下载 / 安装命令**：
  ```powershell
  hf download ByteDance/SDXL-Lightning sdxl_lightning_8step_lora.safetensors --local-dir D:\ComfyUI\ComfyUI\models\loras
  ```
- **风险**：8-step 细节弱于 30-step；蒸馏倾向可能把 high-key 画面拉回偏暗（与 STYLE-A 反例同机制），须把 `bright optimistic sunny high-key` 前置加权。

### C2. nerijs Pixel-Art XL（补 HD-2D 风格位）

- **名称 / URL**：`nerijs/pixel-art-xl` — https://huggingface.co/nerijs/pixel-art-xl
- **许可证**：CreativeML OpenRAIL-M（商用允许，含使用限制）
- **大小**：`pixel-art-xl.safetensors` = **171 MB** ✅
- **用途**：触发词 `pixel art`；补 `STYLE-MATRIX` 里缺的 HD-2D 像素块面风格（STYLE-F 当时只能用云端 Seedream）
- **与当前差异**：本地首次有像素/块面风格 LoRA，无需云端
- **下载 / 安装命令**：
  ```powershell
  hf download nerijs/pixel-art-xl pixel-art-xl.safetensors --local-dir D:\ComfyUI\ComfyUI\models\loras
  ```
- **风险**：像素风与"clean tech painterly 主线"有张力，只适合做风格矩阵的一格，不宜进主线资产。

### C3. Civitai Textured Painterly Style（笔触质感；许可待核）

- **名称 / URL**：`[Concept] Textured Painterly Style (SDXL + ILL + ZIT)` — https://civitai.com/models/2570886/concept-textured-painterly-style-sdxl-ill-zit
- **许可证**：⚠️ **Civitai 逐模型自定义，必须打开模型页核实**（常见于 CreativeML OpenRAIL / 作者自定义）
- **大小**：页面未稳定取得，LoRA 通常 100–300 MB；下载前以页面显示为准
- **用途**：触发词 `ED_Painterly`；强化画布纹理与可见笔触，正对"厚笔触、硬边材质区"
- **与当前差异**：当前笔触只靠 DreamShaper 底模自带，不可控；此 LoRA 权重 0.5–1.5 可调
- **下载 / 安装命令**：Civitai 无稳定 CLI，网页下载 `.safetensors` 后放入 `D:\ComfyUI\ComfyUI\models\loras`（本轮不下载）
- **风险**：①**训练数据偏奇幻/暗黑**，可能带回暗调违反 v4/v5 亮版硬规则；②许可未核实前不得进入商用资产链；③触发词会改变整体色彩，与 70/20/10 冲突需实测。

### C4. ClassipeintXL（油画笔触；许可待核）

- **名称 / URL**：Tensor.Art `ClassipeintXL (oil paint style LoRA)` — https://tensor.art/models/634920806570337128
- **许可证**：⚠️ 第三方平台，逐页核实
- **大小**：未在检索中稳定取得（LoRA 级别，预计 <300 MB）
- **用途**：油画笔触风格，建议权重 0.7–1.0，配 SDXL base 不用 refiner
- **与当前差异**：与 C3 同类但油画味更重；可作为 painterly 对照
- **下载 / 安装命令**：网页下载后放入 `D:\ComfyUI\ComfyUI\models\loras`（本轮不下载）
- **风险**：非 HuggingFace/Civitai 主渠道，供应链与许可双重不确定；与 C3 二选一即可。

### C5. 建筑/室内专项 LoRA（风格错配，仅登记）

| 名称 / URL | 许可 | 大小 | 用途 / 差异 | 风险 |
|---|---|---|---|---|
| `Art Deco (Architecture) SDXL v2.0` https://civitai.com/models/722048 | ⚠️ 逐页核实 | 99.69 MB | 装饰艺术建筑几何/对称参考；当前无建筑专项 LoRA | 历史风格，与 clean future-tech 错配 |
| `Authoritarian Architecture SDXL` https://civitai.com/models/712789 | ⚠️ 逐页核实 | 86.59 MB | 纪念性体块参考 | 同上；易带雕像/绿屋顶 |
| `Zaha Hadid4Architect SDXL` https://civitai.com/models/246826 | ⚠️ 逐页核实 | 未取得 | 流线建筑体块 | 风格与"模块化工程表面"冲突 |
| `Sasha0202/interior_design_LoRA` https://huggingface.co/Sasha0202/interior_design_LoRA | HuggingFace 页标注（多为 openrail） | 小文件 | 室内设计，触发词 `interior design` | 本轮主体是**单体外景**，室内 LoRA 错配 |

---

## 5. 候选 D：超出 ≤3GB 的参考项（仅记录，不推荐下载）

| 名称 / URL | 许可 | 大小 | 为何仍列出 | 不推荐原因 |
|---|---|---|---|---|
| `RunDiffusion/Juggernaut-XL-v9` https://huggingface.co/RunDiffusion/Juggernaut-XL-v9 | CreativeML OpenRAIL-M，**明确禁止付费 API 部署** | 6.94 GB | 写实 SDXL workhorse，8GB VRAM 可跑，可验证"写实 clean tech"方向 | 超预算 2 倍多；且与三个现有 ckpt 同质，不解决几何/风格控制 |
| `SG161222/RealVisXL_V4.0` https://huggingface.co/SG161222/RealVisXL_V4.0 | openrail++，作者确认可商用 | 6.94 GB | 写实+光色比 sd_xl_base 强，可治"灰模" | 超预算；写实质感与 painterly/2.5D 主线相悖 |
| `wangkanai/sdxl-fp8` 等社区 fp8 量化 https://huggingface.co/wangkanai/sdxl-fp8 | 随底座 openrail++ | 仓库标称 base FP8 6.5 GB（含 CLIP）；UNet-only fp8 约 2.5–3.2 GB | 理论上能把 sd_xl_base 压进 3GB | 不是新风格；需单独配 CLIP/VAE；fp8 在部分 AMD/DirectML/MPS 硬件崩溃；社区量化无官方背书 |

---

## 6. 16GB VRAM 装载建议（本机实测口径）

- 基线负载：本机日志SDXL 满载曾到 **13.8/16 GB**，余量很小；**不要同时挂载** ControlNet + IP-Adapter 全套。
- 推荐三种互斥工作流：
  1. **几何优先**：`sd_xl_base` + ControlNet Union/Depth（2.5 GB）→ 出正交构图；关闭 ControlNet 后再进入下一步。
  2. **风格优先**：`sd_xl_base` + IP-Adapter Plus（0.85 GB）+ ViT-H 编码器（2.5 GB）→ 锁参考图风格。
  3. **速度优先**：`DreamShaperXL_Lightning` 或 `sd_xl_base + Lightning 8step LoRA`（0.38 GB），8 steps / cfg2。
- ComfyUI 侧用 `enable_model_cpu_offload` 或 ControlNet/IP-Adapter 节点的 device 切换；VAE 用 `madebyollin/sdxl-vae-fp16-fix` 避免 fp16 黑图。
- 脚本侧：`char_gen.probe` 现走 ckpt（clip/vae 自带），新模型接入须沿用此路径，避免 5120 维 clip 与 30720 维文本编码器错配的旧坑（见 CODELY.md 2026-11-03 条）。

---

## 7. 许可与商用风险汇总

| 等级 | 候选 | 商用结论 | 必做动作 |
|---|---|---|---|
| ✅ Apache-2.0 | A1/A4/A5（xinsir ControlNet）、B1/B2/B3（h94 IP-Adapter） | 可商用，无使用限制 | 保留 LICENSE / attribution |
| ⚠️ OpenRAIL-M / ++-M | 三个现有 ckpt、A2/A3（diffusers ControlNet）、C1（Lightning）、C2（pixel-art-xl） | 商用允许，但违反禁止用途无效；须传递使用限制与许可声明 | 复核 A2/A3 的 base_model 元数据争议（issue #14595） |
| ⚠️ 禁止付费 API | Juggernaut 全系 | 个人/创意可用；付费 API 部署须单独授权 | 若未来上线 API，避开 Juggernaut |
| ❓ 逐页核实 | C3/C4/C5 全部 Civitai/Tensor.Art LoRA | 未知，不可假设 | 下载前打开模型页看 License 字段；不明则不用 |

---

## 8. 推荐组合（针对本项目三痛点，按优先级）

1. **首选（不破坏现有基线、许可最干净、全部 ≤3GB）**
   `sd_xl_base_1.0` + `xinsir ControlNet Union`（2.51 GB，canny/depth from D24 blockout）+ `h94 IP-Adapter Plus`（0.85 GB，参考图锁风格）。
   直击：主体漂移 → 几何锁；灰模缺光色 → 参考图带色脚本；机位乱转 → 深度/边缘锁。
2. **快速草稿**：`sd_xl_base` + `SDXL-Lightning 8step LoRA`（0.38 GB），high-key 段前置加权防回暗。
3. **笔触补强**：低 denoise 的 `ControlNet Tile`（2.5 GB）做 1152 出图后的刷痕增强，严控噪点。
4. **风格矩阵补格**：`pixel-art-xl`（0.17 GB）补 HD-2D；painterly LoRA 仅在核实许可 + 通过亮版验收后引入。
5. **明确不做**：新下 6.94 GB checkpoint（违反预算且与现有同质）；Civitai 历史建筑 LoRA 进主线（风格错配 + 许可未核）。

---

## 9. 风险与复核清单（落地前逐条打勾）

- [ ] 每个 URL 仍可访问、文件名未变（HuggingFace 会有 Xet 指针/版本变动）。
- [ ] Civitai / Tensor.Art LoRA 的 License 字段逐页截图存档；不明许可一律不进商用。
- [ ] A2/A3 diffusers ControlNet 的许可 provenance issue #14595 是否已澄清。
- [ ] IP-Adapter 插件所用图像编码器文件名/目录与本地 ComfyUI 版本匹配；编码器 2.53 GB 是否接受"合计略超 3GB"。
- [ ] 16GB VRAM 实测：ControlNet + IP-Adapter 不同时加载，或启用 CPU offload 后无 OOM。
- [ ] 所有新模型只用于**概念候选**，不绕过 G-DESIGN/G-TECH/G-ART、asset-check/IoU/色数/引擎导入门禁。

> 本轮未下载、未安装、未改动任何其他文件。以上命令均为**待执行参考**，不是已执行记录。
