# v3 重烧回执 —《爱在西元前》（编剧/导演复审 → 本地烧制）

> 令源：CEO 2026-11-27「剧本让编剧和导演重新去审，好好弄，然后去同时烧不合格的镜头和新的镜头，本地算力用满用足，排满单子！」
> 状态：**正在烧制**（ComfyUI 8188 · H3 768P int8 · GPU 100%）

## 一、复审结论（正身：`REVIEW-SCRIPT-DIRECTOR-v3.md`）

- 编剧席：结构成立、27 句全覆盖；**三处叙事缺口**（时间重量／深埋纵深／收尾一口气）+ 轮回缺回环镜。
- 导演席：**7 条不合格镜头**（脸漂韩系 ×3、世界错位 ×1、性别冲突 ×1、年代错位 ×1、动作不成立 ×1）+ **8 支补镜**。
- 结论：不推翻 v2 结构（97 镜/零重复已达成），只做**换镜 + 插镜**。

## 二、烧单（23 单·两波）

### 第一波（15 单·在烧）
| # | ID | 类型 | 替换/用途 |
|---|---|---|---|
| 1 | A1_C01v2_carver_face | 重烧 | 换 C01@i2v（韩系脸）|
| 2 | A2_B01v2_weary | 重烧 | 换 B01@i2v（开场脸）|
| 3 | A3_D01v2_carver_words | 重烧 | 换 D01@i2v（白衫白装置）|
| 4 | A4_KF3v2_male_carver | 重烧 | 换 KF3v3（红衣女性刻字）|
| 5 | A5_SIL2v2_tablet_hand | 重烧 | 换 SIL2（手持平板·年代错位）|
| 6 | A6_E04v2_replay_faces | 重烧 | 换 E04@i2v（两女并列）|
| 7 | A7_R02v2_she_turns | 重烧 | 换 R02（回望不成立）|
| 8 | B1_N_plain_burial | 新镜 | 沙暴平原·碑半埋 |
| 9 | B2_N_river_flow | 新镜 | 底格里斯河·水纹 |
| 10 | B3_N_gold_glyph_wall | 新镜 | 金色楔形字墙 |
| 11 | B4_N_modern_her_glass | 新镜 | 现代她在玻璃前 |
| 12 | B5_N_loop_lights_out | 新镜 | 回环·开场同机位火熄 |
| 13 | B6_N_tablet_close | 新镜 | 泥板字迹微距 |
| 14 | B7_N_stars_time | 新镜 | 星空·三千七百年 |
| 15 | B8_N_glyph_fade_out | 新镜 | 收尾金字淡去 |

### 第二波（8 单·接力，wave1 结束后自动开）
| # | ID | 类型 | 用途 |
|---|---|---|---|
| 16 | A8_C01v3_carver_alt | 重烧 | 换 C01@jayredo（同脸第二处）|
| 17 | A9_C01v4_carver_wide | 重烧 | 换 C01_v5（换景别）|
| 18 | A10_D01v2_carver_alt | 重烧 | 换 D01@jayredo |
| 19 | A11_B02v2_far_home | 重烧 | 换 B02@jayredo |
| 20 | N9_N_her_back_glow | 新镜 | 桥段·她在柜前背影 |
| 21 | N10_N_fire_embers_close | 新镜 | 火盆余烬特写 |
| 22 | N11_N_hand_chisel_close | 新镜 | 手与凿微距 |
| 23 | N12_N_dust_light_hall | 新镜 | 尘埃光柱空镜 |

## 三、烧制参数（实测）
- 工作流 `wf_h3_i2v_768p_int8.json`：UNET `minimax_h3_fl2va_pruned_int8_convrot` / LoRA `fl2v_turbo_4step_768p` / CLIP `qwen3vl_32b_nvfp4_awq` / VAE `video_vae_fp16`
- 分辨率 1344×768 · 141 帧（≈5.2s）· 24fps · **无音轨**（音轨禁令）
- 实测单耗：**499s / 2.0MB**（A1）；显存峰 15.7GB/16.4GB；GPU util 100%
- 预计：wave1 ≈ 2.1h，wave2 ≈ 1.1h

## 四、自动接力（已挂后台）
1. `chain_burn_v3.py`：wave1 完成 → wave2 出 KF → wave2 烧制；
2. `chain_assemble_v4.py`：23 单齐 → 生成 `.assembly-plan-v4.json`（109 镜·每镜唯一）→ 装配 `release/AXYQ-FINAL-v3-768p.mp4`。

## 五、验收线（烧完逐条执行）
- 逐镜：时长差 ≤0.12s / YAVG ≥26 / 零冻结（freezedetect）。
- 身份：新男主镜与 A1 锚图比对（PuLID/多模态），判 SAME 才可入片。
- 重复：全片 framemd5 窗口查重 = 0；素材唯一性 = 镜数。
- 导演席抽帧复核 + 编剧席复看叙事缺口是否补上。

---
署名：编剧席 / 导演席 / bm-c 传家宝席 · 2026-11-27
