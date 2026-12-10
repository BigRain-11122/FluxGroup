> ⚠️ **方法边界（2026-12-06 夜补注）**：本件记录的是早期单镜实证，后续批次证明「低 denoise 锁脸会冻构图、高 denoise 丢身份、六角锚是六个人」。现行判决见 `CASTLOCK-METHOD-VERDICT-20261206.md`；本件仅作历史证据与负控数据。

# CAST-LOCK 锁脸实证（2026-12-06）

> 令源：CEO 观察「开场几个镜头的 jay 写作挺好，后面就崩了，女主也是」+「该用云端就用，但主要还是本地」。
> 结论：**开场好脸锚 + img2img 低 denoise = 解决"后面崩"的本地正法**，不必等 14 小时 LoRA 训练。

## 一、实证

- 锚图：`subsidiaries/media/mv-album-001-jay/cast-anchors/jay_writing_t7.0.png`（从 v1-master 7s 抽帧——正是用户说的"开场 jay 写作镜"，侧脸/台灯单光/拿照片/钝感脸像年轻原创男声）。
- 生成：`subsidiaries/media/mv-album-001-jay/v12/castlock/HER_STELE.png`——用 Krea2 + 锚图 VAEEncode + denoise 0.38，提示词只换"博物馆看碑/玻璃展柜"。
- **目视**：同一张脸（钝感、厚唇、睡不醒眼、侧脸角度、台灯位置全锁），只把手中照片换成展柜碑块——正是"构图/脸锁住，只换场景"。
- **机械**：SFace(antelopev2) cos 锚↔生成 = **0.3784**（旧跨底模脸 0.176，闸线 0.40 六角中位）。

## 二、方法（本地，脚本可复用）

`K:\Fluxgroup\FluxGroup\.codely-cli\tmp\castlock_img2img.py`：
- 工作流：UNETLoader(krea2_turbo_fp8_scaled) + CLIPLoader(qwen3vl_4b_fp8_scaled) + VAELoader(qwen_image_vae)
- LoadImage(锚图) → VAEEncode → KSampler latent（替代 EmptyLatentImage）
- denoise 0.35–0.38（脸/构图锁住，动作/场景可换）
- 每张 ~64s（本机 3070 16GB，Krea2 8 步）

## 三、为什么这比 LoRA 重训更对路

1. **定位准**：用户说的是"开场好、后面崩"——资产里已有好脸，问题是后续镜没锁锚；CAST-LOCK 直接锁，LoRA 重训是重造（14 小时 + 16GB 卡换页 66s/步）。
2. **同底模**：Krea2 工作流出的图就是产线质感，无跨底模问题。
3. **角度闸互补**：cos 0.3784 略低于 0.40（换角度后微漂）——按 CAST-LOCK-ANGLE-GATE.md，给每个角度建锚板（A0-A5），每个镜用最近角度锚，就能把 cos 推过 0.40。

## 四、下一步

1. 六角度锚板：从已签资产板（asset-build-p2 him-front/3q/profile + 开场写作镜 A5）补齐 A0-A5。
2. 批量 CAST-LOCK 生成 v12 的 8 个新镜（SING/GAZE/TOUCH/WIDE），每镜用对应角度锚 + denoise 0.35。
3. 跨镜 face_cos ≥0.40 闸验证，不过换锚角度重生成。
4. 云端补充：本地出图稳定后用云端做交叉验证/灵感对照（用户「该用云端就用，主要本地」），但正式资产走本地 Krea2。

## 五、门状态

CAST-LOCK 方向已验证（0.3784 vs 0.176）；G0 仍 FAIL 待六角锚板+批量镜过闸；不进分镜/KF 直到 P0 清零。

---

署：导演席（主会话，负全责）｜ 依据 CEO 观察 + 本地实证
