# P2 材质区域重绘席 · 体素材质通道编码与 ComfyUI 受约束重绘研究报告 v1（P3 交付件）

> 日期：2026-12-06（Asia/Shanghai） · 席位：P2 材质区域重绘席
> 性质：**只研究、只写报告；不改任何代码、契约、skills 或门禁配置**。
> 任务来源：把体素材质 ID 灰图重编码为通道图，让 AI 知道每块材质感；挑 ComfyUI 重绘模型，逐个核节点与参数；输出 A/B 矩阵与验收判据。
> **全文纪律**：`[未测]` 的参数一律不是通过；`[建议初值]` 不是门槛；失败记录原样保留，不用推测原因替代实证。

---

## 0 结论摘要

1. **编码**：`material.png` 的 28 个灰度 ID（`matId×9`，相邻仅差 3.5%）不能直接喂 AI。保持引擎 ID 图不动，另出一张 **12 族大色距伪彩语义图**（色相间距 30°，统一 V=255/S=255，最近邻缩放）与 **逐族二值区域图**；区域图再内缩 2px 得"安全内区"，外圈 2px 为"边界区"。`[本地实测 + 建议初值]`
2. **模型优先级（基于能力面，不是实测胜出）**：先跑 **SDXL + ControlNet Union（segment + depth，必要时叠 canny）**——便宜、硬约束强、节点齐；再跑 **Qwen-Image-Edit 2511**——指令式编辑 + 最多 3 张参考图，语义最强，但本机 16GB 显存与 19.09GB DiT + 8.74GB CLIP 的冲突未验，且 4-step Lightning LoRA 本机缺失。`[本地实测节点/模型清单]` + `[模板]` + `[公开资料]`
3. **失败事实**：用户点名的 SDXL+canny 作业 `18282532-24fa-42c3-a20d-40de5fbfbbf9` 在 ComfyUI history 中为 `status=error`，`execution_interrupted` 落在节点 9 `KSampler`，**没有输出，不算成功**。更早的深度 ControlNet 贴合度 0.63、"预览图重绘"G3 15/15 未过（均值 0.385）也已记录在案。`[本地实测]`
4. **交付边界**：AI 只交 `albedo`；其余 7 通道（`beauty / normal / depth / mask / material / emissive / ao`）由体素程序化回写或重算。`[本地实测 + 裁决]`
5. **验收**：IoU≥0.90、材质一致率≥0.95、自带光影 p95≤0.30、50% 缩略记忆钩成立——**目前全部 NOT ASSESSED**，没有任何一条可写成通过。`[未测]`

---

## 1 证据基线（本报告只引用这些件）

| ID | 证据 | 关键事实 |
|---|---|---|
| E1 | `silicon-earth/world/ugc/REVISION-20261205/SCALE/Q1-CELSHADED-MATERIAL-BENCH.md` | 标杆工艺（2–4 色阶、受控高光带、按材质分区、手修法线）；现状三缺陷：`mask` 只是覆盖率、`material` 灰度序号×9、`normal` 只有 4 轴；建议"多硬条件 + 程序化回写" |
| E2 | `silicon-earth/world/ugc/tools/voxel-render2.mjs` | `material.set([bm*9,...])`；`FACE_NORMAL` 四值；`albedo = brushColor × jit`，无 AO/面明暗；`beauty` 额外乘 AO/面明暗、加接触阴影、1px 暗描边、1px 亮边；2× 超采样后"最近样本"取材质/面/笔触档 |
| E3 | `silicon-earth/world/ugc/tools/palette.mjs` | 9 家族 → 48 角色 ×4 笔触档 = 192 色；`BRUSH_LEVELS=[0.84,0.95,1.06,1.17]`；`MATERIAL_ROLE` 28 键固定映射；`PALETTE_DIGEST` 可追 |
| E4 | `silicon-earth/world/ugc/style.json` | 正交 55/25/ortho13、96 px/m、12m 画幅；`alphaFeatherMaxPx=2`、`minIoU=0.9`、`maxBakedLightContrast=0.30`(p95)、`maxAssetBytes=4194304`；`localBatch` = DreamShaperXL_Lightning / steps8 / cfg2 / euler / normal；`at most 12 materials per asset`；笔触须经 50% 缩略 |
| E5 | `tmp/sd/vox2/shop-repair-p55-x96.{material,mask,albedo,depth,normal,beauty}.png` + `.gb.json` | 肉眼实读：`material` 全为极暗灰阶；`mask` 是整块覆盖矩形而非语义分区；`normal` 只有顶(绿)/正面(橄榄)两类；`depth` 8bit 阶梯；`beauty` 带地面接触阴影与描边；meta 为 1152²、23157 体素、占地 8.5×9.25m、高 9.5m、`originPx=[168,1074.74]`、28 材质键、EMISSIVE=`{glassLit,sign,lamp}` |
| E6 | `silicon-earth/world/ugc/UGC-ASSET-FRAMEWORK-v1.md` | 三前提：机位唯一、像素对齐、颜色图不带光；G1–G5 五关；G3 是 go/no-go；框架自记"深度 ControlNet 贴合度 0.63"；A–G 段流程；发现缺陷"一次只换一个变量、2 件资产 × 2 种子" |
| E7 | `silicon-earth/world/ugc/work/sd-lab/LEDGER.md` | E1/E2/E3 实测：depth 控制美术否决；只管前 35% 步 IoU 均 0.63；预览重绘 0.85 当时选为"机位精确"最优；G3 首次量化 15/15 未过（住宅 0.78–0.82、维修店 0.66–0.79、树/长椅/路灯 0.03–0.26），裁决改为"外观优先、几何反推"；AI 表面增强 0.35 增益有限、默认关 |
| E8 | `silicon-earth/docs/WORLD-CLASS-BARS-v1.md:35-36` | 门槛：50% 缩略仍可辨剪影与记忆钩；8 通道同源、albedo 不带光、cameraDigest 一致 |
| E9 | `http://127.0.0.1:8188/object_info`（本次实读，HTTP 200，3.8MB） | 节点齐备：`ControlNetLoader/ApplyAdvanced/SetUnionControlNetType/CannyEdgePreprocessor/VAEEncodeForInpaint/InpaintModelConditioning/TextEncodeQwenImageEdit(Plus)/QwenImageDiffsynthControlnet/ImageScale/SetLatentNoiseMask/ImageCompositeMasked/KSampler`；`UNETLoader` 7 项、`CLIPLoader` 含 `qwen_image`/`krea2` 等 type、`VAELoader` 含 qwen/sdxl VAE；`SetUnionControlNetType.type` = `auto/openpose/depth/hed·pidi·scribble·ted/canny·lineart·anime_lineart·mlsd/normal/segment/tile/repaint`；`ImageScale` 支持 `nearest-exact` |
| E10 | `D:\ComfyUI\ComfyUI\models\`（本次实读） | DiT：qwen_image_edit_2511_int8_convrot 19.09GB、qwen_image_2512_fp8 19.03GB、qwen_image_2.1_turbo_int8 6.76GB、krea2_turbo_fp8/int8 12.24/12.57GB、minimax_h3 int4/int8；ControlNet 仅 canny-sdxl-fp16 2.33GB 与 union_sdxl_promax 2.34GB；CLIP：qwen_2.5_vl_7b_fp8 8.74GB、qwen3vl_4b/8b/32b；VAE：qwen_image_vae 0.24GB、qwen_image_2.1_vae_bf16 0.63GB、sdxl_vae 0.31GB；checkpoint 含 DreamShaperXL_Lightning/animagine-xl-4.0/sd_xl_base_1.0；**model_patches 空**；本机无 Qwen-Edit-2511-Lightning-4steps LoRA |
| E11 | ComfyUI history（本次实读，`/history?max_items=1000`） | 32 条记录、26 条 success；**0 条**含 `TextEncodeQwenImageEdit` 或 `qwen_image_edit_2511`；SDXL 纯文生图与 krea2/H3 作业有成功记录，但**与材质区域重绘无关，不能挪用为通过证据** |
| E12 | 官方模板 `D:\ComfyUI\python_embeded\Lib\site-packages\comfyui_workflow_templates_json\templates\image_qwen_image_edit_2511{,_int8}.json` | 结构：`UNETLoader → ModelSamplingAuraFlow(3.1) → CFGNorm → [LoraLoaderModelOnly(4step Lightning, 可选)] → KSampler`；双 `TextEncodeQwenImageEditPlus`（正/负）接 image1/2/3 + vae；`CLIPLoader(type=qwen_image)` + `qwen_2.5_vl_7b_fp8_scaled` + `qwen_image_vae`；`FluxKontextImageScale → VAEEncode → KSampler(denoise=1)`；KSampler `euler/simple`，模板注释 Qwen=40步/CFG4、Comfy=20步/CFG4，4-step LoRA 分支=4步/CFG1；本机模板文件存在但**未在本机跑过** |
| E13 | 公开资料 | ComfyUI 官方 2511 模板说明 `TextEncodeQwenImageEditPlus` 接最多 3 张参考图、CLIP type 必须 `qwen_image`（https://comfyuitemplates.com/listings/qwen-image-edit-2511-multi-reference-photo-edits）；SDXL ControlNet Union Promax 把 12 类控制合成一个文件，`segment/canny/depth/normal/repaint` 需与输入图类型匹配、同分辨率（https://docs.cnaps.ai/controlnet-union-sdxl、https://www.stablediffusiontutorials.com/2024/07/controlnet-union-sdxl.html） |

> ⚠️ **文档冲突（只报告，不修）**：`UGC-ASSET-FRAMEWORK-v1.md` §一/§八写"正交 60°"，而 `style.json`/`voxel-render2.mjs`/`Q1` 均为 55°/25°/ortho13。任何 AI 条件必须绑定 `cameraDigest=sha256:db601ffa…`，不得绑文档文字。

---

## 2 ① 材质 ID 灰图 → 大色距伪彩语义图：编码与图例规则

### 2.1 为什么必须重编码

- `material.png` 值为 `matId×9`（0…243），28 个键；相邻 ID 灰度差 9/255≈3.5%。`[本地实测 E2/E5]`
- 扩散过程的下采样、VAE 潜在空间与任何双线性/area/lanczos 缩放都是连续插值。相邻 ID 会被插成"半金属半木"的中间值 → AI 油腻 + 语义漂移。`[事实 + 本地推理]`
- 现有 `mask.png` 是 `[255,255,255,alpha]`，alpha 是覆盖率；它只能锁"有没有"，不能锁"哪块是什么"。实读样张中它是一整块矩形覆盖，不含材质语义。`[本地实测 E5]`
- 结论：保留引擎 ID 图，新增独立的 **AI 条件图**，二者不可互相替代。

### 2.2 三层分工（互不替代）

| 层 | 文件（建议命名） | 作用 | 能否被 AI 改 |
|---|---|---|---|
| A 引擎 ID 图 | `{id}-p55-x96.material.png`（现状，不动） | `matId×9`、28 键、打包器/引擎读；`PALETTE_DIGEST` 追来源 | **否** |
| B 伪彩语义图 | `{id}-p55-x96.semseg.png`（新增） | AI 的 segmentation 条件，12 族大色距 | 否（只做条件） |
| C 逐族区域图 | `{id}-p55-x96.region-<family>.png` + `*-safe.png`（新增） | inpaint / 区域 prompt 门控，内缩 2px 安全内区 | 否（门控用） |

三层都应写进 `.gb.json` 的 `channels` 表与 digest；本次只提出规格，不改打包器。`[建议初值]`

### 2.3 Layer B 图例：12 族 / 30° 色相间距

规则：

1. **查表而非阈值**：`fam = LUT[round(g/9)]`；`g % 9 != 0` 或 `fam` 不存在 → 归入"边界/未知类" `#3F3F3F`（无有效色相，不参与 30° 约束）。禁止用 `g > k` 之类的区间切分。
2. **色相**：12 族固定在 `0°,30°,…,330°`，任意两族圆周色相距离 **≥30°**（相邻恰为 30°）。HSV 统一 `S=255, V=255`；**颜色只是标签，不是外观颜色**，与 `style.json` 的 192 色板无关，不得泄漏进输出 albedo。
3. **重采样**：`ImageScale.upscale_method = nearest-exact`（E9 已验证该选项存在），或用 Pillow `NEAREST`；**禁止** bilinear / bicubic / area / lanczos。
4. **VAE 仍会插值**：即使输入是硬边伪彩，VAE 潜在空间仍产生过渡带。这是必须叠 Layer C 区域门控 + 程序化回写的根本原因，不能靠"再提高分辨率"解决。
5. **降级方案**：若实跑发现 30° 相邻色（如红/橙）仍混淆，降为 **10 族 36° 间距**并把 skin/hazard 并入暖色族；不得用增加亮度和饱和度差来补色相——那会把明暗带信息带进条件图。

| 族 ID | 色相 | 伪彩（HSV 255/255） | 覆盖 `palette.mjs` 的 28 个材质键 | 语义提示词（区域 prompt 用） |
|---|---|---|---|---|
| F00 | 0° | `#FF0000` 红 | `brick, brickDark` | rust brick, chipped enamel over oxidized steel |
| F01 | 30° | `#FF8000` 橙 | `wood, woodDark, trunk` | weathered wood, brush drag, edge wear |
| F02 | 60° | `#FFFF00` 黄 | `hazard, lamp` | hazard ochre marking; lamp body（发光形状另见 emissive） |
| F03 | 90° | `#80FF00` 黄绿 | `asphalt, coal` | dark ground, matte coal, no specular |
| F04 | 120° | `#00FF00` 绿 | `leaf, leafDark, grass` | sage weeds, foliage, joint weeds |
| F05 | 150° | `#00FF80` 青绿 | `stone, stoneDark` | weathered concrete, dust in joints |
| F06 | 180° | `#00FFFF` 青 | `glass, glassLit, sign` | signal-cyan glass / sign；只在 emissive 区允许发光 |
| F07 | 210° | `#0080FF` 蔚蓝 | `teal, tealDark` | oxide teal trim, restrained specular |
| F08 | 240° | `#0000FF` 蓝 | `roof, roofAlt, roofDark` | oxide-teal roof planes, panel seams |
| F09 | 270° | `#8000FF` 紫 | `wall, wallDark, trim` | anime cream wall, clean colour separation |
| F10 | 300° | `#FF00FF` 品红 | `metal, metalDark` | riveted galvanized sheet, matte cartoon-PBR |
| F11 | 330° | `#FF0080` 玫红 | `skin` | skinWarm, no character/animal generation |
| — | N/A | `#3F3F3F` 中性灰 | 非法灰度 / 族边界 1px | **边界类：只许微调颜色，不许改形** |

> 色相分配是"可分性优先"，不追求与真实材质颜色相似。若把 F09 墙画成紫色用于 AI 条件，这是正确的；若成品 albedo 里出现紫色墙，这是 Reject。

### 2.4 Layer C 区域图与 2px 安全内区

定义（对每一族 `f`）：

```
R_f = { p | LUT(g[p]) = f 且 alpha[p] > 0 }
S_f = erode(R_f, kernel=3×3, iterations=2)      # 安全内区
B_f = R_f \ S_f                                  # 2px 边界区
O_f = 全图 \ R_f                                 # 外来区
```

- `S_f`：AI 可自由画笔触/磨损/尘埃；`B_f`：只许在既有颜色内微调，形状由草模锁定；`O_f`：直接保留原 albedo，用 `ImageCompositeMasked(destination=原albedo, source=AI输出, mask=R_f)` 合成（E9 已验证节点存在）。
- 96 px/m 下 2px≈0.021m，远小于 0.25m 结构体素（24px），属"子体素安全边"，不会吃掉可见细节。`[本地实测 E4/E5]`
- 小于 3×3 的孤立族块：整个视为 `B_f`，不给安全内区（防止 AI 在噪点里长出细节）。
- 侵蚀只用 4/8 邻接的形态学操作；**不做羽化**。成品 alpha 羽化仍受 `alphaFeatherMaxPx=2` 约束。`[建议初值]`

---

## 3 ② 两类候选工作流：节点图与参数 A/B 矩阵

### 3.0 节点可用性探针（本次实做，只探测不生成）

| 用途 | 节点 / 参数 | 探测结果 |
|---|---|---|
| 载入 | `UNETLoader`, `CheckpointLoaderSimple`, `CLIPLoader`, `VAELoader` | 全部存在；`CLIPLoader.type` 同时含 `qwen_image` 与 `krea2`，`UNETLoader.unet_name` 列出 E10 的 7 个 DiT |
| 硬约束 | `ControlNetLoader`, `ControlNetApplyAdvanced`, `ControlNetApply`, `SetUnionControlNetType`, `CannyEdgePreprocessor` | 全部存在；union type 选项含 `segment/depth/normal/canny…/repaint/tile` |
| 区域门控 | `VAEEncodeForInpaint(grow_mask_by)`, `InpaintModelConditioning(noise_mask)`, `SetLatentNoiseMask`, `ImageCompositeMasked(mask)`, `ImageScale(nearest-exact)`, `InvertMask`, `FeatherMask` | 全部存在 |
| Qwen 编辑 | `TextEncodeQwenImageEdit`, `TextEncodeQwenImageEditPlus(image1/2/3,vae)`, `QwenImageDiffsynthControlnet`, `ModelSamplingAuraFlow`, `CFGNorm` | 节点存在；但 `ModelPatchLoader.name` 选项为空 + `models/model_patches` 目录空 → `QwenImageDiffsynthControlnet` **当前无可用 patch，BLOCKED** |
| 采样 | `KSampler`, `KSamplerAdvanced`, `VAEDecode` | 存在；sampler 含 `euler`，scheduler 含 `normal/simple/sgm_uniform` |
| 模型缺口 | SDXL depth ControlNet | 目录仅 canny + union 两个文件 → depth-only 路线在本机不可直接复现历史 E1/E2 配置 |
| 模型缺口 | Qwen-Edit-2511-Lightning-4steps LoRA | 本机 `models/loras` 无该文件；官方模板引用它但只是引用，**不是已安装** |
| 显存 | 19.09GB DiT + 8.74GB CLIP vs 16GB GPU | 本机 runbook 已记 krea2 组合 17.1GB 时进程消失；Qwen Edit 组合更大 → 高风险、`[未测]` |

> 探测方式：`GET /object_info` + 本地模型目录只读枚举。**没有提交任何生成作业**，所以上表只证明"节点/文件在"，不证明"跑得通"。

### 3.1 路线 A：SDXL + canny / ControlNet Union

**A 路线节点图（通用骨架）**

```
[CheckpointLoaderSimple: DreamShaperXL_Lightning-SFW.safetensors]
        ├─ MODEL ──────────────────────────────────┐
        ├─ CLIP ─→ CLIPTextEncode(正/负，style.json prompt) ─┐
        └─ VAE ───────────────────────────────────────┤     │
                                                      │     │
[LoadImage: albedo] ─→ VAEEncode ──────────────────────┤     │
[LoadImage: albedo] ─→ CannyEdgePreprocessor ─→ CN(canny)──┤
[LoadImage: semseg] ─→ ImageScale(nearest-exact) ─→ CN(segment)─┤
[LoadImage: depth]  ─→ ImageScale(nearest-exact) ─→ CN(depth)──┤
[LoadImage: mask]   ─→ VAEEncodeForInpaint / SetLatentNoiseMask ┤
                                                              ▼
ControlNetApplyAdvanced ×N → KSampler → VAEDecode → ImageCompositeMasked(原albedo, AI, R_f) → SaveImage
```

- union 走法：`ControlNetLoader` 指向 `controlnet_union_sdxl_promax.safetensors`，每个条件一个 `SetUnionControlNetType(type=…)` 分支；同一文件可多次加载。多类型叠加能否在本机正确共存 **未测**。
- canny 路线注意：对**伪彩语义图**做 canny 只能得到区域边界，得不到"这是金属"的类别身份；类别身份必须由 `segment` 型 union 或文字 prompt 承载。
- `mask` 的 alpha 是覆盖率，不是语义分区；语义分区只能来自 Layer B/C。

**A/B 矩阵（全部是候选，不是通过记录）**

| 行 | 底模 / 控制模型 | 条件图 | 关键节点与起始参数 `[建议初值]` | steps / cfg / sampler / sched / denoise | seed / 尺寸 | 状态 |
|---|---|---|---|---|---|---|
| **A0 失败** | DreamShaperXL_Lightning + canny-sdxl-fp16 | `shop-repair-canny.png` + albedo | `ControlNetApplyAdvanced strength=0.9,start=0,end=0.8`；`VAEEncode(albedo)` | 8 / 2.0 / euler / normal / 0.55 | 42 / 1152² | **`[失败]`** `execution_interrupted` @ KSampler(node 9)，无产物 |
| A1 | 同 A0，重跑复核 | canny + albedo | 与 A0 完全相同（只验证是否偶发中断） | 8 / 2.0 / euler / normal / 0.55 | 42 / 1152² | `[未测]` |
| A2 | DreamShaperXL_Lightning + union | semseg + albedo | `SetUnionControlNetType(segment)`；`strength=1.0,start=0,end=0.8` | 8 / 2.0 / euler / normal / 0.55 | 42 / 1152² | `[未测]` |
| A3 | 同 A2，多条件 | semseg + depth + albedo | union×2：`segment=1.0`、`depth=0.8`；各 `start=0,end=0.8` | 8 / 2.0 / euler / normal / 0.55 | 42 / 1152² | `[未测]` |
| A4 | 同 A2，叠局部重绘 | semseg + depth + mask | 在 A3 上加 `VAEEncodeForInpaint(grow_mask_by=2)` 或 `SetLatentNoiseMask` | 8 / 2.0 / euler / normal / 0.55 | 42 / 1152² | `[未测]` |
| A5 | 同 A2，再加 canny | semseg + depth + canny + albedo | canny `strength=0.7`；seg 1.0；depth 0.8；`CannyEdgePreprocessor(low=100,high=200,res=1152)` | 12 / 3.5 / euler / sgm_uniform / 0.55 | 42 / 1152² | `[未测]` |
| A6 | `sd_xl_base_1.0` + union | 同 A2 | 非 Lightning 底模，步数按公开惯例 25 / CFG 7 `[公开惯例·未测]` | 25 / 7.0 / euler / normal / 0.55 | 42 / 1152² | `[未测]` |

**判读**：A 路线一次只换一个变量；A2 是"语义条件是否成立"的最小实验，A3 才加深度，A4 才加区域，A5 才加 canny。A1 只是复现失败作业，不计入优化。

### 3.2 路线 B：Qwen-Image-Edit 2511（指令式编辑）

**B 路线节点图（据官方模板 E12 改造成材质分区版）**

```
LoadImage(image1=albedo) ─→ FluxKontextImageScale ─→ VAEEncode(qwen_image_vae) ─→ KSampler.latent_image
LoadImage(image2=semseg) ─→ TextEncodeQwenImageEditPlus.image2
LoadImage(image3=mask 或 depth) ─→ TextEncodeQwenImageEditPlus.image3
CLIPLoader(qwen_2.5_vl_7b_fp8_scaled, type=qwen_image) ─→ TextEncodeQwenImageEditPlus(clip)
UNETLoader(qwen_image_edit_2511_int8_convrot, weight_dtype=default)
   → ModelSamplingAuraFlow(shift=3.1) → CFGNorm(1.0,false) → [LoraLoaderModelOnly(4step, 本机缺)] → KSampler.model
TextEncodeQwenImageEditPlus(正/负 prompt) → KSampler → VAEDecode → ImageCompositeMasked → SaveImage
```

- **参考图槽位语义**：`image1` = 要编辑的主图（albedo）；`image2` = 语义条件（semseg）；`image3` = 区域图或 depth（二选一，先测区域图）。`[模板 + 公开资料 E13]`
- **CLIP 不可混用**：`qwen3vl_4b/8b/32b` 是 krea2/H3 的文本编码器；`qwen_image` type 只认 `qwen_2.5_vl_7b_fp8_scaled`。E10/E12 已核。`[本地实测]`
- **LoRA 分支**：官方模板的 4-step Lightning LoRA 本机不存在；无 LoRA 时按模板注释 40 步/CFG4（或 Comfy 口径 20 步/CFG4），全部 `[模板]`，本机 `[未测]`。
- **显存风险**：19.09+8.74GB 权重 > 16GB；必须先 `/free {"unload_models":true,"free_memory":true}`，起服加 `--lowvram`，并改用样张裁剪（对象只占 1152² 画布约 408×529 px `[本地目视]`，可裁到 512×640 再跑）。**这些缓解措施本身也未测**。

| 行 | 模型三件套 | 参考图 | 采样参数 `[模板/建议初值]` | 显存策略 | 状态 |
|---|---|---|---|---|---|
| B0 | 2511 int8 + qwen_2.5_vl_7b + qwen_image_vae | image1=albedo, image2=semseg | 40 steps / CFG4 / euler / simple / denoise=1 / AuraFlow 3.1 | 全图 1152² | `[未测]` |
| B1 | 同 B0 | + image3=region mask | 同 B0 | 全图 1152² | `[未测]` |
| B2 | 同 B0 | + image3=depth（不接 mask） | 同 B0 | 全图 1152² | `[未测]` |
| B3 | 同 B1 + 4step Lightning LoRA | 同 B1 | 4 steps / CFG1 | 本机 LoRA 缺失 | **`[BLOCKED]`** 需先下载权重（非本次任务） |
| B4 | 同 B1 | 同 B1 | 同 B0，但裁到 512×640 + `--lowvram` | 低清验证律 | `[未测]`（建议作为 B 路线首个尝试） |
| B5 | 2512 fp8 + 2step LoRA / 2.1 turbo / krea2 / minimax_h3 | — | — | — | **`[NOT ASSESSED]`**：本机未找到与"3 参考图 + 区域门控"匹配的已验证节点路径，不作能力否定也不推荐 |

### 3.3 模型裁决（基于能力面，非实测胜负）

| 候选 | 几何锁定 | 材质语义 | 笔触/重绘能力 | 本机可行性 | 裁决 |
|---|---|---|---|---|---|
| SDXL + canny-sdxl | 强（边缘） | **弱**：canny 只知道边界，不知道类别 | 弱，且历史作业失败 | 文件在、8 步快 | 只作对照，不作主路线 |
| SDXL + union(segment/depth/repaint) | 强 | 中（伪彩色相可编码类别） | 中 | 文件在、节点齐、显存轻 | **首选 A2/A3 做 go/no-go** |
| Qwen-Image-Edit 2511 | 中（靠参考图，非硬几何） | **强**：指令 + 最多 3 图 | 强（模板定位为编辑模型） | 显存高风险、LoRA 缺 | **次选 B4/B1**，A 路线过闸后再试 |
| Qwen 2512 / 2.1 turbo / krea2 / minimax_h3 | NOT ASSESSED | NOT ASSESSED | NOT ASSESSED | 有文件或有成功生成记录，但**均非本任务路径** | 不进入本次 A/B |

---

## 4 ③ 为什么 AI 只交 albedo，其余 7 通道程序化回写

### 4.1 交付清单

| 通道 | 来源 | 处理方式 |
|---|---|---|
| `albedo` | **AI**（仅 `S_f` 内） | 与草模 albedo 合成；`O_f` 与 `B_f` 保留草模 |
| `beauty` | **程序** | 由新 albedo + 原 AO/面明暗/接触阴影/1px 暗线/亮边重算；**绝不采用 AI 输出** |
| `normal` | **程序** | 原 4 轴值逐字节覆盖；不允许 AI 画出第 5 种法线 |
| `depth` | **程序** | 原 8bit 深度覆盖；8bit≈4cm/档的已知精度问题另行登记，不靠 AI "补" |
| `mask` | **程序** | 原 alpha 覆盖；保证 `alphaFeather≤2px`、单物体、原点行不变 |
| `material` | **程序** | 原 `matId×9` 覆盖；AI 颜色不得反推 ID |
| `emissive` | **程序** | EMISSIVE 区域形状锁定；若颜色需跟随，只能由程序在 EMISSIVE 遮罩内从新 albedo 采样重算 `[建议初值]`，不接受 AI 直接交图 |
| `ao` | **程序** | 原 4 档覆盖；防止把引擎要再算的阴影烘进底色 |

### 4.2 硬理由

1. **像素对齐**：8 通道共用同一矩形与世界原点像素 `originPx=[168,1074.74]`（E5）。AI 输出即便 IoU 0.95 也会带来亚像素错位；覆盖是唯一能按构造保住对齐的手段。
2. **防双重光照**：`beauty`/`ao`/`normal` 含面明暗与遮蔽；AI 若在 albedo 里画高光或接触阴影，引擎 2D 光再打一次就是双重光照，直接违反三前提之三（E6）。
3. **垂直/水平语义不可逆**：`material` 是离散 ID，`depth` 是 8bit 度量，`normal` 是四值枚举。从 RGB 反推这些通道是病态问题；让 AI 生成等于放弃可复算性。
4. **动态效果依赖**：昼夜、投影、雨雪、积雪、风摆、破碎全部读 material/normal/depth/emissive（E6 §六）。AI 每次重画这些通道会让同一资产在不同天气下行为漂移。
5. **来源与回滚**：框架要求 `contentHash`/`recipe@hash` 不可变（E6 §2.1）。只有"AI 改一张、程序重写七张"才能把差异收敛到可审计的一张图上。
6. **G3 纪律**：风格定稿放在 G3 之后（E6 §三）。先让几何/对齐过关，再谈笔触；本席不推翻该裁决。

> 框架 E7 另记有"外观优先、几何反推"路线（AI 自由生成后从贴片反推底图）。**本席不评估、不采用该路线**；本报告只在"几何以草模为准"前提下讨论受约束区域重绘。

---

## 5 ④ 验收判据（候选，不进契约）

> 所有阈值挂靠 `style.json` gates 与 Q1 §5；按 gate-rigor 要求，标定依据、负控样本、能力边界、唯一判据、失效条件、验证记录尚未补齐，故**当前一律为候选**。

| 维度 | 计算口径 | 门槛 | 现状 |
|---|---|---|---|
| 剪影 IoU | AI 合成 albedo 的 alpha vs 草模 `mask` alpha；`originPx` 偏移 0px；占地变化 ≤1 体素 | **≥0.90** | `[未测]`；旧路线 E7 均值 0.385、G3 15/15 未过 |
| 材质一致率 | 在 `S_f` 内，把 AI 像素归到最近 192 色板色，取其材质族；族号 == 区域族号的像素占比。跨区渐变像素占比另计 | **≥0.95**；跨区渐变 ≤1% | `[未测]` |
| 自带光影 | `p95(|L_albedo − L_beauty|/255)`，不透明像素，`L=0.299R+0.587G+0.114B`（E4 原公式） | **≤0.30** | `[未测]`；另记相关系数 `r≤0.30` 作交叉判据（E7 用法），两数都要报 |
| 50% 缩略记忆钩 | 对象 bbox 裁切后缩至 50%；边缘能量保留 ≥0.7；3/5 评审能指认"一个可读记忆钩"（E8） | 保留 ≥0.7 且钩可辨 | `[未测]` |
| alpha 羽化 | 合成后 alpha 过渡带宽度 | ≤2 px | `[未测]` |
| 预算 | 源 PNG 单件字节 | ≤4,194,304 B | `[未测]` |
| 发光纪律 | 非 EMISSIVE 区发光像素 | =0 | `[未测]` |
| 颜色纪律 | 单件用色数 / 全局 192 色板 | 16–96 / 192 | `[未测]` |
| 描边 | 1px 轮廓连续、无双线；玻璃/面部区豁免 | 人眼 + 程序计数 | `[未测]` |

### 5.1 Reject Checklist（任一命中即拒收，不进 G3）

- [ ] 剪影越出草模容差、原点行偏移、占地变化、出现第二个物体。
- [ ] `S_f` 外出现 AI 新笔触（说明 `ImageCompositeMasked` 门控失效）。
- [ ] 成品 albedo 里出现伪彩色泄漏（红/品红/青块与 semseg 图同形同色相）。
- [ ] 跨材质渐变（金属渐变到木、布渐变到玻璃），或材质一致率 <0.95。
- [ ] albedo 自带高光/接触阴影/AO 带；p95 或相关系数任一超限。
- [ ] 出现第 5 种法线方向、深度断层、材质 ID 被改写。
- [ ] 非 EMISSIVE 区出现 neon/window glow；EMISSIVE 形状被改。
- [ ] alpha 羽化 >2px、描边断开或双线。
- [ ] 出现文字、logo、人物、动物、水印。
- [ ] 50% 缩略后记忆钩不可辨。
- [ ] 用错 CLIP type（qwen3vl 配 qwen_image）或混用 VAE（sdxl_vae 配 qwen DiT）。
- [ ] **没有 history receipt 却声称某参数组"通过"**——本席一律不接受。

---

## 6 ⑤ NOT ASSESSED 与失败记录

### 6.1 失败记录（原样保留）

| ID | 作业 / 实验 | 实证 | 结论 |
|---|---|---|---|
| F-1 | SDXL+canny 重绘 `18282532-24fa-42c3-a20d-40de5fbfbbf9` | history: `status=error, completed=False`；`execution_interrupted` @ node 9 `KSampler`；已执行节点 1,6,5,2,7,4,8,3；无 output 节点。配置：DreamShaperXL_Lightning / canny-sdxl-fp16 strength 0.9 start 0 end 0.8 / seed42 steps8 cfg2 euler-normal / denoise0.55 / 输入 `shop-repair-canny.png` + `shop-repair-p55-x96.albedo.png` | **`[失败]`**，不计成功、不计 A1 通过；中断原因未查证，不写"OOM"或"模型问题" |
| F-2 | E1/E2 深度 ControlNet（E7） | 美术否决；E2 只管前 35% 步，IoU 0.50–0.77，均 0.63 | 历史失败，depth-only 不可作主路线 |
| F-3 | 草模预览图重绘 0.7/0.85（E7） | 当时"0.85 采用为机位精确最优"，但 G3 首次量化 15/15 未过（均值 0.385） | 旧"最优"仅指机位/洁净，不得当作 G3 通过 |
| F-4 | AI 表面增强 0.35（E7） | 增益有限、IoU 0.45 为测量口径问题；默认关 | 不作为本次证据 |
| F-5 | QwenImageDiffsynthControlnet | 节点在，但 `models/model_patches` 空、`ModelPatchLoader` 选项空 | `[BLOCKED]`，不是失败也不是通过 |

### 6.2 NOT ASSESSED 清单

1. **全部 A1–A6、B0–B5 参数组**：只做了节点/模型/模板探测，**没有提交任何生成作业**，全部 `[未测]`。
2. **Qwen-Image-Edit 2511 在 16GB 卡上的可运行性**：19.09+8.74GB 权重、lowvram、裁剪尺寸、是否进程消失——`[未测]`。
3. 同一 union 文件多次 `ControlNetLoader` + 不同 `SetUnionControlNetType` 叠加时的实际行为与显存占用——`[未测]`。
4. 4-step Lightning LoRA（本机缺失）下载后的 4 步/CFG1 表现——`[BLOCKED]`。
5. 12 族伪彩在 VAE 潜在空间里的实际混淆矩阵、30° 是否够——`[未测]`；10 族 36° 降级方案也未测。
6. 2px 内缩在 1152² 与裁剪 512² 两种尺度下的等价性——`[未测]`。
7. 四项验收判据（IoU/一致率/p95/记忆钩）在材质区域重绘产物上的实测值——全部 `[未测]`。
8. 单件内存、运行时帧率、通道打包/压缩分档——`style.json` 自记 `runtimeBudget: NOT_ASSESSED`，本报告不触碰。
9. 16bit 深度、去光 LoRA、季节/破损变体与 AI albedo 的交互——沿用 Q1 未解项，本报告不裁决。
10. "外观优先、几何反推"路线（E7）——本报告明确不评估。

### 6.3 建议的下一步（仍是不改代码的实验计划）

1. 先按 A2 最小实验跑 1 件资产 × 2 种子，收 `prompt_id` / status / 产物 / history receipt。
2. A2 若出现类别混淆，再跑 A3（+depth）；若出现区域越界，再跑 A4（+mask）。**一次只换一个变量**。
3. A 路线过了 IoU 与材质一致率候选阈值，再用 B4（512×640，lowvram）做 Qwen Edit 低清验证；B4 未过不跑 B1 全图。
4. 每轮把实测值写进 `work/sd-lab/LEDGER.md`，并把通过/否决结论交人眼与导演席落笔；跑器不做采用决定（E6 §四）。

---

## 7 参考与落点

- 本报告输出：`K:\Fluxgroup\FluxGroup\silicon-earth\REVISION-20261205\SCALE\P3-MATERIAL-REGION-REDRAW.md`
- 上游基准：`Q1-CELSHADED-MATERIAL-BENCH.md`（同目录）、`silicon-earth/world/ugc/UGC-ASSET-FRAMEWORK-v1.md`、`silicon-earth/world/ugc/style.json`、`silicon-earth/world/ugc/tools/{voxel-render2,palette}.mjs`
- 本机探测：ComfyUI `/object_info`、`/history`、`D:\ComfyUI\ComfyUI\models\`、`D:\ComfyUI\python_embeded\Lib\site-packages\comfyui_workflow_templates_json\templates\`
- 公开资料：https://comfyuitemplates.com/listings/qwen-image-edit-2511-multi-reference-photo-edits 、https://docs.cnaps.ai/controlnet-union-sdxl 、https://www.stablediffusiontutorials.com/2024/07/controlnet-union-sdxl.html

> **收尾声明**：本报告没有改代码、没有改契约、没有提交生成作业；所有 A/B 行均为候选，所有未测项均标 `[未测]` / `[BLOCKED]` / `[NOT ASSESSED]`。任何把它读成"参数已通过"的用法都是误用。
