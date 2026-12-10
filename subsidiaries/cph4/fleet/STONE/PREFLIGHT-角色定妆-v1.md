# PREFLIGHT-角色定妆-v1 —《石刻之约》v12 男女主前置定稿

> 立：2026-12-06（Asia/Shanghai）· 席位：角色造型定稿席
> 性质：只读研究 + **本文件为唯一写入**。未改产线代码、未启动生成、未落新资产、未定跨底模权重。
> 令源：CEO「男女主前置，然后才分镜/KF」。
> 正典：`20-ASSETS.md`（char-him v3 / jman_v4、char-her v3 / ljher_v1）· `EXPERT-运镜切镜一致性-20261206.md`（一人一底模 / face_cos ≥0.45 / 六角度）· `INTENT-词曲本意-爱在西元前-20261206.md`（她看碑 / 他看她的注视链）· `ERA-2000s-港台MV-20261206.md`（2001 档、年轻女演员模板A型为受众记忆点）· `00-CANON.md` §二.4（真人脸不进数据集）· `subsidiaries/cph4/tools/mv_lora_eval.py` / `subsidiaries/cph4/tools/mv_shot_gate.py`。

---

## 〇、判词（先给结论）

| 交付项 | 结论 | 数值依据 |
|---|---|---|
| 角色锚参数（五官/发型/气质/服装/道具/禁变项） | 写定，见 §2 | 本文首次参数化，可直接进镜头表 |
| 生产底模写死（Krea2 / Qwen 二选一） | **未定，BLOCK** | `V12-ASSEMBLY-SPEC.md` 无 base 字段；用户令为「Krea2/Qwen」并列 |
| 男主权重 | **FAIL** | SDXL `jman_v4` 定妆板对 `ref-jay` SFace=**0.176**（闸 0.40/0.28）；Krea2 唯一候选 `jman_v1_640_rank32_final` 无六角记录 |
| 女主权重 | **FAIL** | SDXL `ljher_v1` 板对 `ref-xu` SFace=**0.152**；目录内无 Krea2/Qwen 身份 LoRA |
| 六角度定妆板 | **FAIL** | him 3/6、her 1/6；同角色跨板 face_cos 最低 **0.1269**（antelopev2） |
| 独立 costume-id | **FAIL** | `20-ASSETS.md` §五明写未独立成 id；registry 中 0 个 `costume-*`。本文 §4 给出补建定义 |
| 机械闸规格 | 写定，见 §5 | 阈值表 + 可跑命令 |
| **总 verdict** | **不得定稿（FAIL）** | 角色锚可先冻结；权重/板/服装三件必须补齐后才可进分镜/KF |

**必须重训吗**：是。女主必须重训（无同底模身份权重）；男主若产线定 Qwen 必须重训，若产线定 Krea2 可先用 `jman_v1_640_rank32_final@0.8` 做六角复验，未过则重训。SDXL 三条权重一律不跨底模进 v12。
**定妆板够吗**：不够。每人必须重出 6 角度 master plate，且板间自洽 face_cos ≥0.45（现状不达，见 §1.3）。

---

## 一、证据基线（本次只读实测）

### 1.1 LoRA 头部解析（`D:\ComfyUI\ComfyUI\models\loras`，safetensors header `__metadata__`）

| 文件 | base_model（元数据原值） | 架构 / 规模 | trigger | 训练图与标注事实 |
|---|---|---|---|---|
| `jman_v4.safetensors` | `sdxl_base_v1-0` / `sd_xl_base_1.0.safetensors` | `stable-diffusion-xl-v1-base/lora`，2166 tensor，dim 32 / alpha 16 | `jman` | 29 图；`a photo of a woman` **29/29**（性别类词错误）；`low light night scene` **29/29**；`front view` 21/29 |
| `ljher_v1.safetensors` | `sdxl_base_v1-0` / `sd_xl_base_1.0.safetensors` | SDXL，2166 tensor，dim 32 / alpha 16 | `ljher` | 15 图；`low light night scene` **14/15**；`head turned right` **13/15**；`front view` **1/15** |
| `face_xuruoyan_v1.safetensors` | `sdxl_base_v1-0` | SDXL，2166 tensor，dim 32 / alpha 32 | `xuruoyan` | 27 图 ×8 repeats=216 step；`natural film grain` / `soft studio or location light` 27/27；`eval: None`（`subsidiaries/cph4/fleet/queue-receipts/era-face-xuruoyan-bm-c.json`） |
| `jman_v1_640_rank32_final.safetensors` | `krea2` / `krea2_raw_bf16.safetensors` | `Krea-2/lora`，792 tensor，dim 32 / alpha 32，3072 step，640² 桶 | 未留档 | 469,315,376 B；同尺寸同时间存在 `jman_v1_rank32.safetensors` |
| （旁证）`jayman_v4.safetensors` | `sdxl_base_v1-0` | SDXL，2958 tensor（含 TE） | `jayman` | 45 图，`early twenties` / `2001` / `35mm` 45/45 |
| （旁证）`xugirl_v2.safetensors` | `sdxl_base_v1-0` | SDXL，2958 tensor | `xugirl` | 20 图，`35mm` 20/20 |
| （旁证）`qwen_image_2.1_turbo_lora_avg_rank_178_bf16.safetensors` | Qwen-Image | 665 tensor，`diffusion_model.*` | — | 加速 adapter，非身份权重 |
| （旁证）`Wuli-Qwen-Image-2512-Turbo-LoRA-2steps-V1.0-bf16.safetensors` | Qwen-Image | 加速 adapter | — | 非身份权重 |

**底模判定**：四个候选里只有 `jman_v1_640_rank32_final` 是 Krea2；其余三条为 SDXL。Qwen 线没有任何身份 LoRA。`subsidiaries/cph4/tools/mv_lora_eval.py:88` 已记同款约束：「Krea2=Qwen 架构键无处映射=零效果」。

### 1.2 已有六角闸结果（`SFace`，`subsidiaries/cph4/tools/mv_lora_eval.py`，中位 ≥0.40 / 最低 ≥0.28 / coverage=6/6）

| 权重 | strength | median | min | verdict | 文件 |
|---|---:|---:|---:|---|---|
| `jayman_v4` | 0.9 | 0.146 | 0.072 | REVISE | `subsidiaries/media/cast-raw/lora-eval/jayman_v4.json` |
| `jayman_v3` | 0.9 | 0.173 | 0.089 | REVISE | 同上 |
| `jayman_v2` | 0.9 | 0.193 | 0.031 | REVISE | 同上 |
| `jayman_v1` | 0.85 | -0.018 | -0.035 | REVISE | 同上 |
| `xugirl_v2` | 0.9 | 0.395 | 0.260 | REVISE | `subsidiaries/media/cast-raw/lora-eval/xugirl_v2.json` |
| `xugirl_v2s1200` | 0.9 | 0.395 | 0.237 | REVISE | 同上 |
| `xugirl_v2`（s=1.0） | 1.0 | 0.372 | 0.203 | REVISE | `xugirl_v2-s100.json` |
| `xugirl_v1` | 0.85 | -0.088 | -0.151 | REVISE | 同上 |

注：`mv_lora_eval.py` 的提示词模板不含 trigger token（`DEFAULT_ID` 无 `jayman` / `xugirl` / `xuruoyan`），上述数值是「权重生效、触发词缺席」条件下的读数；作为对照尺使用，不作最终身份证明。

### 1.3 本次新测（只读，不落中间文件）

尺 A：SFace（`D:\AI\models\face\sface.onnx` + `yunet.onnx`，经 `subsidiaries/cph4/tools/mv_shot_gate.face_detect_full`，_face_w_ratio_ 与 _clipped_ 闸生效）
尺 B：`antelopev2/glintr100`（`D:\ComfyUI\ComfyUI\models\insightface\models\antelopev2`，onnxruntime CPU provider）

| 对比 | 尺 A (SFace) | 尺 B (glintr100) |
|---|---:|---:|
| `char-him-v3`(jman_v4@0.85) vs `ref-jay.png` | **0.1760** | — |
| `char-him-v3-threequarter` vs `ref-jay.png` | 0.1686 | — |
| `char-him-v3-profile` vs `ref-jay.png` | 0.1568 | — |
| `char-her-v3`(ljher_v1@0.85) vs `ref-xu.png` | **0.1522** | — |
| `char-her-v3-fullbody_modern` vs `ref-xu.png` | 0.1482 | — |
| `char-him-v3` vs `char-her-v3`（跨角色） | **0.3045**（闸 ≤0.30） | 0.2133 |
| `ref-jay` vs `ref-xu` | 0.0961 | — |
| `char-him-v3` vs `char-him-v3-threequarter` | — | 0.6461 |
| `char-him-v3` vs `char-him-v3-profile` | — | **0.4014** |
| `char-him-v3` vs `wardrobe_ancient` | — | **0.2912** |
| `char-him-v3` vs `wardrobe_modern` | — | **0.1269** |
| `char-her-v3` vs `char-her-v3-fullbody_modern` | — | **0.1034** |
| `char-her-v3-back_ancient` | 检脸 0（无正脸） | 检脸 0 |

`face_xuruoyan_v1` 遗留六角图（`subsidiaries/media/lora-eval/face_xuruoyan_v1/`，11-26，strength 未留档，trigger 缺席）以 12-05 的 `ref-xu.png` 回测：front -0.0857 / q34_left -0.0524 / q34_right -0.1243 / low -0.0707 / profile +0.0862 / warm_dim -0.1836，**中位 -0.0707、最低 -0.1836**。参考图不同期且触发词缺席，仅作相对证据；结论：无可用 PASS 记录。

**环境核对**：系统 `python` = 3.13.15 / torch 2.15.0+cpu / **cuda=False**；ComfyUI 内置 `D:\ComfyUI\python_embeded\python.exe` = 3.13.14 / torch 2.11.0+cu130 / **cuda=True** / RTX 3070。两者 onnxruntime 均仅 `AzureExecutionProvider, CPUExecutionProvider`。涉及 torch 的命令一律走内置解释器；人脸闸走 CPU 即可，不需 GPU。

---

## 二、角色锚（可复用身份块，写入定妆卡与镜头表）

> 用法：镜头表只写 `<char-id> wearing <costume-id>`；本节为闸表字段与正向提示词锚。禁变项不写进生成提示词（违反 `00-CANON.md` §二.8 禁否定句），只作为机检字段；提示词用 §2.3 的正向句式。

### 2.1 `char-him-v4-anchor`（2001-09 至 2002-07 档）

```
age_band        : 2001-09..2002-07 (早期专辑风格A→早期专辑风格B发行窗口)
face.zygomatic_width_ratio : 0.70..0.76 × face_width
face.mandibular_angle      : 100..112 deg (下颌角钝化，无 V 形收尖)
face.chin_corner_radius    : 8..12 px @ face_width=256 px
face.lower_upper_lip_ratio : 1.15..1.30
face.upper_lid_iris_cover  : 0.20..0.35 × iris_height
face.double_eyelid_crease  : 0 (single lid)
face.palpebral_height      : 8..10 mm @ 1:1 正面
skin.retouch               : 0 ; foundation : 0 ; pore_visible : 1
hair.fringe_type           : blunt straight
hair.fringe_bottom         : eyebrow_upper_edge ±2 mm
hair.side_length           : ear_top..ear_lobe
hair.parting               : 0 (无中分)
gaze.default_target        : stele / chisel / hand / her (off-lens)
mouth.default              : closed ; teeth_visible : 0
expression.amp             : neutral ; head_yaw_drift ≤8 deg/shot
blink.count                : ≥1 per 4..6 s face shot (或闭眼 ≥6 帧)
prop_fixed                 : prop-chisel / prop-tablet-clay / prop-stele-black
```

### 2.2 `char-her-v4-anchor`（2001 年轻档，女演员模板A型特征参数化，非真人复刻）

```
age_band        : 2001 ±12 mo ; 20..23
face.eye_opening_width     : 28..32 mm
face.eye_round_index       : 0.55..0.62 (height/width)
face.iris_diameter         : 11..12 mm
face.cheek_apple_height    : 3..5 mm @ zygomatic region, neutral expression
face.interocular_ratio     : 0.44..0.48 × face_width
face.lower_upper_lip_ratio : 1.00..1.10
skin.retouch               : 0 ; foundation : 0 ; pore_visible : 1
hair.fringe_type           : full blunt bangs
hair.fringe_bottom         : 5..8 mm above eyebrow
hair.length                : shoulder..upper_chest
hair.parting               : 0 (齐刘海覆盖发缝)
gaze.default_target        : stele (看碑); gaze.camera_quota : 1 / whole film
mouth.default              : closed ; teeth_visible : 0
smile.corner_rise          : 3..5 mm ; eye_narrow ≤10% (仅允许镜位已声明的甜感镜)
blink.count                : ≥1 per 4..6 s face shot
prop_fixed                 : prop-silver-hoop-earring (跨时空唯一物证)
身份证实约束                : 不进真人肖像训练/推理（00-CANON §二.4）；仅取年代特征参数
```

### 2.3 正向提示词锚（无否定句）

```
him : "<char-him-v4-anchor>, one practical warm source from frame left, eyes on the chisel mark, lips closed, pores visible, 35mm grain, same face and same costume as master plate"
her : "<char-her-v4-anchor>, one case light from frame right, eyes on the stele surface, lips closed, full blunt bangs visible, pores visible, 35mm grain, same face and same costume as master plate"
```

### 2.4 禁变项（跨镜恒等，机检字段）

| 字段 | him | her | 检查频率 |
|---|---|---|---|
| `face.mandibular_angle` / `face.eye_round_index` | 100..112° | 0.55..0.62 | 每镜 |
| `hair.fringe_bottom` | eyebrow ±2 mm | brow+5..8 mm | 每镜 |
| `skin.retouch` | 0 | 0 | 每镜 |
| `mouth.teeth_visible` | 0 | 0 | 每镜 |
| `costume_id` | `costume-him-modern-v1` / `costume-him-ancient-v1` | `costume-her-modern-v1` | 每镜 |
| `prop-silver-hoop-earring` | — | 古今锚镜均出现 | 锚镜 |
| `necklace` | 0（`char-him-v3-threequarter` 遗留细项链判为漂移，定稿取 0） | 0 | 每镜 |
| `gaze.camera` | 0 | ≤1（全片配额） | 全片累计 |

---

## 三、LoRA 选型与 strength（本次定稿口径）

### 3.1 四候选裁定

| 候选 | 底模匹配 | 身份数值 | 裁定 |
|---|---|---|---|
| `jman_v4` | SDXL；与 Krea2/Qwen 不匹配 | 板 vs `ref-jay` = 0.176；29/29 夜景 + 29/29 错误性别类词 | **不进 v12 生产**。仅作 SDXL 对照；现行 0.85 保留在 `ASSET-SPECS.json` 作历史值 |
| `ljher_v1` | SDXL；不匹配 | 板 vs `ref-xu` = 0.152；14/15 夜景、13/15 右转头、正面仅 1 张 | **不进 v12 生产** |
| `face_xuruoyan_v1` | SDXL；不匹配 | 六角回测中位 -0.0707；无 trigger 测试记录；真人数据集来源与 `00-CANON.md` §二.4 冲突 | **不定稿**。仅作年代特征参照，不进权重链 |
| `jman_v1_640_rank32_final` | Krea2（`modelspec.implementation=krea-2`） | 无六角记录；历史配方 `LoraLoaderModelOnly` strength 0.8（`subsidiaries/cph4/fleet/memory/topics/mv-production.md:163`） | **Krea2 线唯一同底模男主候选；strength=0.8 暂存，待六角复验后锁** |

### 3.2 生产赋值（按底模分支，本次不跨底模落权）

```
IF production_base == "Krea2":
    him.lora = "jman_v1_640_rank32_final.safetensors"
    him.strength_model = 0.8          # provisional，非 locked
    him.lock_gate = "6-angle SFace median>=0.40, min>=0.28, coverage=6/6"
    her.lora = NULL                   # 目录内无 Krea2 身份 LoRA
    her.action = "RETRAIN_REQUIRED"
IF production_base == "Qwen-Image-2512":
    him.lora = NULL ; her.lora = NULL
    both.action = "RETRAIN_REQUIRED"  # jman_v1_640 是 Krea2，不可移入 Qwen
IF production_base == "SDXL (legacy only)":
    him = "jman_v4@0.85" ; her = "ljher_v1@0.85"
    verdict = "FAIL — 仅对照，禁止进入 v12 镜头表"
```

`production_base` 由制片闸在分镜前写死进 `registry.json`：`{id, version, base_model, trigger, seed, signed_by}`。未写死前，分镜/KF 不开工。

### 3.3 重训建议（参数级，非本次执行）

- 训练器：Krea2 用 `musubi-tuner`（12 GB Recipe：`--fp8_base --fp8_scaled --blocks_to_swap 26`）；Qwen 线待制片确认后另定。
- 每人样本 24–32 张，六角度各 ≥4 张；正面占 25%（修正 `ljher_v1` 正面 1/15 的偏斜）。
- caption 首 token = trigger，`keep_tokens=1`；时间与光线词从身份 caption 中移除（修正 `jman_v4` 29/29 `low light night scene` 与 `ljher_v1` 14/15 的纠缠）。
- rank 32 / alpha 32；640² 桶起步；每 200 step 出六角验证；闸 `median≥0.40 & min≥0.28` 连续两次不达标 → 换素材源或换底模，不加步数硬磨。
- trigger-off 对照：同一 seed 关触发词，SFace 对参考 ≤0.20；否则判底污染。
- 跨角色 `cos ≤0.30`；现有 him↔her = 0.3045，重训后须回落。

---

## 四、costume-id 补建（补 `20-ASSETS.md` §五缺口）

> 命名 `costume-<role>-<era>-v1`。签名后不可原地改；改则升 v2 并留旧板。镜头表只写 `<char-id> wearing <costume-id>`，禁止逐镜重述衣着。

### 4.1 `costume-him-modern-v1`

| 部件 | 参数 |
|---|---|
| 外层 | 水洗牛仔夹克，靛蓝 `#3B4A5A`，水洗级别 3，纽扣门襟 5 枚 |
| 领口 | 翻领，领座 3 cm，领尖 6 cm；内搭圆领，罗纹 2 cm |
| 内搭 | 白色棉汗布 180 gsm，`#F2F0EA` |
| 袖长 | 夹克至腕骨 −2 cm；内搭至肱骨中点 |
| 下装 | 直筒牛仔，`#2F3A47`，裤脚宽 18 cm，腰线自然位 |
| 鞋 | 深色低帮，鞋头宽 9..10 cm |
| 材质 | denim 12 oz / cotton jersey 180 gsm |
| 配饰 | 0（腕表 0、项链 0、帽子 0） |

### 4.2 `costume-her-modern-v1`

| 部件 | 参数 |
|---|---|
| 上衣 | 米白绞花高领针织，`#D8CDB4`，绞花宽 8 mm，针距 3 mm |
| 领口 | 高领 6 cm，罗纹 2×2 |
| 袖长 | 至腕骨 ±1 cm |
| 下装 | 深灰长裙，`#23262B`，长度至小腿中段，腰头 4 cm |
| 材质 | wool/acrylic 混纺 320 gsm；裙料 220 gsm |
| 配饰 | `prop-silver-hoop-earring`（现代镜同一枚），项链 0，腕饰 0 |
| 鞋 | 深色平底，鞋头宽 7..8 cm |

### 4.3 `costume-him-ancient-v1`

| 部件 | 参数 |
|---|---|
| 主体 | 本色亚麻短袍，`#C9B99A`，织纹 0.6 mm 可见，袍长至膝上 5 cm |
| 领口 | 圆形套领，领口宽 16 cm；无翻领 |
| 袖长 | 至肘上 5 cm |
| 腰带 | 细编织绳，直径 8 mm，自然腰位，单结在左侧 |
| 下装 | 同色亚麻裹布，长度至膝 |
| 足部 | 赤足（书吏棚屋/案头镜）；户外镜改用草履，全片择一 |
| 材质 | plain-weave linen 180 gsm |
| 配饰 | 0（项链 0、臂环 0、头巾 0） |

### 4.4 未启用项

`costume-her-ancient-v1`：v12 古代段她只出背影与手，暂不建 id；若后续加正面镜，必须按同一流程出板、签名、写 `registry.json` 后才可引用。

---

## 五、机械闸（跨镜一致性）

### 5.1 阈值表（v12 初值，换 backbone 须重标）

| 项 | 阈值 | 取样 | 失败处置 |
|---|---|---|---|
| 六角 LoRA 闸 | SFace median ≥0.40 且 min ≥0.28 且 coverage 6/6 | 六固定角度（front / q34_left / q34_right / low / profile / warm_dim），832×1216，seed 固定 | REVISE → 重训 |
| 镜内 vs master plate | SFace **≥0.45**；取镜内最大脸 | 每镜 2 fps（0.5 s），剔除 clipped 与 face_w_ratio<0.06 帧 | 该镜重烧，调色不救 |
| 跨角色 | SFace ≤0.30 | 同帧双脸比对 | 重烧 |
| 板间自洽 | 同角色六角板两两 ≥0.45（侧脸≥0.40） | antelopev2 或 SFace 二选一，写进卡 | 板重出 |
| `gaze=camera` | 全片 ≤1 | 0.5 s 抽帧接触片 + 人工计数；连续 ≥3  sampling 点虹膜正对镜头记 1 次 | 删除/重烧 |
| 玻璃反脸 | 0 帧 | 0.5 s 抽帧，展柜 ROI 内 YuNet 检到第二脸且面积 <0.35×主脸 → 计数 | 重烧 |
| 服装/发型锚 | 上衣/下装 Lab a,b 直方图 L1 ≤0.12；锚镜 pHash/dHash ≤8；同镜 0.3 s 间隔 L1 >0.12 = FAIL | 每镜首/中/末 + 锚镜 | 重烧 |
| 眨眼 | 4–6 s 脸镜 ≥1 次完整眨眼或闭眼 ≥6 帧 | 24 fps 逐帧 | 重烧 |

**backbone 纪律**：`0.45 / 0.40 / 0.28 / 0.30` 是 SFace 口径（与 `subsidiaries/cph4/tools/mv_shot_gate.py` 同一把尺）；§1.3 的 antelopev2 数值只作板间相对诊断，不得直接套同一阈值。换模型按 FMR/FNIR 重标后冻结。

### 5.2 六角度 master plate 规格

```
角度     : front / q34_left / q34_right / low / profile / warm_dim
resolution : 1344×768（与 20-ASSETS 一致）
light   : 单光源，方向固定（him 左 / her 右），warm_dim 档 2200 K
seed    : 每角色一个固定 base seed + angle index
output  : <char>-v4-<angle>.png, 同时写 kf-cards/<char>-v4-<angle>.json
signature: signed_by=director, signed_at, plate_sha, base_model, lora, strength
```
现状：him = front / threequarter / profile（3/6，wardrobe 板非角度板）；her = front（1/6，fullbody 非标准角度，back_ancient 无脸）。

### 5.3 可跑命令

六角闸（**会生成**，本次未执行；执行前须把 `subsidiaries/cph4/tools/mv_lora_eval.py:88` 的 SDXL checkpoint 改为与 `production_base` 同底模）：

```powershell
& 'D:\ComfyUI\python_embeded\python.exe' 'K:\Fluxgroup\FluxGroup\subsidiaries\cph4\tools\mv_lora_eval.py' `
  --lora 'jman_v1_640_rank32_final.safetensors' `
  --ref 'K:\Fluxgroup\FluxGroup\subsidiaries\media\cast-raw\_eval\ref-jay.png' `
  --char him --strength 0.8 `
  --out 'K:\Fluxgroup\FluxGroup\subsidiaries\media\cast-raw\lora-eval\jman_v1_640_krea2.json'
```

逐镜 face_cos（只读视频，不落中间文件；脚本思路，可直接粘入 `python -c`）：

```python
import subprocess, cv2, numpy as np, sys
sys.path.insert(0, r'K:\Fluxgroup\FluxGroup\Tools')
import mv_shot_gate as G
FF = r'C:\Program Files\ffmpeg\bin\ffmpeg.exe'
def feat(path):
    return G.face_detect_full(cv2.imread(path))[0]
master = feat(r'...\char-him-v4-front.png')          # 或 char-her
p = subprocess.run([FF,'-v','error','-i',video,'-vf','fps=2,scale=640:360',
                    '-f','rawvideo','-pix_fmt','bgr24','pipe:1'], capture_output=True).stdout
w,h = 640,360; arr = np.frombuffer(p,np.uint8).reshape(-1,h,w,3)
sims = []
for im in arr:
    f,n,ratio,clipped = G.face_detect_full(im)
    if f is not None: sims.append(float((f*master).sum()))
print('min', min(sims), 'median', float(np.median(sims)), 'n', len(sims))
# FAIL if min < 0.45 ; 缺脸帧单独计数
```

玻璃反脸与服装锚复用同一抽帧循环：`G.face_detect_full` 对展柜 ROI（按 `prop-glass-case` 板标定坐标）计第二脸；服装取上衣/下装 mask，用 `cv2.calcHist([lab],[1,2],mask,[16,16],[0,256,0,256])` 归一化后 L1 对 master plate。

### 5.4 与既有闸的衔接

- EDL 每行必须含 `char/costume/loc/prop ids, camera_motion, action_phase, gaze, mouth, face_cos, source_id`；缺项不进装配（`EXPERT-运镜切镜一致性` §C4）。
- 注视链三锚（她看碑 / 他看她 / 玻璃三者同框）必须引用同一个 `char-her-v4` + `char-him-v4` plate；anchor 镜 face_cos 单独存档。
- 提示词只写 `<char-id> wearing <costume-id>`；`禁变项` 写进闸表，不写进提示词。

---

## 六、执行序（男女主前置，分镜/KF 之前）

1. 制片写死 `production_base` ∈ {Krea2, Qwen-Image-2512}。
2. 按 §3.2 确定 LoRA；无同底模权重即开重训（§3.3），本次不赋跨底模 weight。
3. 重出每人 6 角度 master plate（§5.2），过六角闸与板间自洽。
4. 出并签名 3 个 `costume-*` 板（§4），写 `registry.json`。
5. 冻结角色卡 `char-him-v4` / `char-her-v4` 并双签；此后才允许分镜/KF 引用。

---

## 七、边界声明

- 本件为前置定稿规格，不是成片评审；v11.1 verdict 仍以十席 `PANEL-SUMMARY-v11.1.md` 的 REVISE 为准。
- 所有阈值均为初值；SFace 与 glintr100 不可互套阈值。
- 未修改任何产线文件、未启动生成、未上传、未签名任何资产；§1.3 数值全部来自只读测量。
- `face_xuruoyan_v1` 的年代特征仅作参数参照；真人肖像进权重链违反 `00-CANON.md` §二.4，本件不授权。

署：角色造型定稿席 ｜ 2026-12-06 ｜ 供 v12「男女主前置」直接执行
