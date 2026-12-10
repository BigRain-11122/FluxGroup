# CAST-LOCK 方法判决（2026-12-06 夜·全实测）

> 令源：CEO「给我全面开工」+「开场 jay 写作挺好，后面就崩」。
> 结论：**六角锚 CAST-LOCK v1 被实证推翻，禁作现行正典**；本地三条锁脸路线各有硬边界，云端参考补位探针在飞。

## 一、推翻六角锚的机械证据

`subsidiaries/media/mv-album-001-jay/v12/castlock-batch/gate-calibration.json` 实测锚间 SFace cos：

| 对 | cos | 判读 |
|---|---|---|
| A0↔A5（用户认可开场写作脸） | 0.1205 | **不是同一人** |
| A1↔A2 | 0.4732 | 同一批板里最强的也仅 0.47 |
| A3↔A4 | 0.0662 | 完全不同人 |
| A4↔A5 | 0.0199 | 完全不同人 |
| A0↔A1 | 0.3059 | 低于所谓「同角色」应有水平 |

六张所谓「同角色角度锚」实际来自不同批次资产生成（`asset-build-p2` 的古代/现代/画廊款），是六个身份。visual 拼板 `calib-sheet.jpg` 亦可见：A0 亚麻衫白墙、A2 牛仔外套画廊、A5 台灯写作侧脸，三张脸结构不同。

**连带后果**：`CAST-LOCK-ANGLE-GATE.md` 的 0.40/0.45 闸从未标定——锚间自己都只有 0.02–0.47，闸线必然误杀/误放。已作废。

## 二、批量出图失败记录（旧脚本已停）

`batch_castlock_v12.py` 用伪锚 + denoise 0.38 出 8 镜：
- S1_SING cos 0.2907 REVISE，S2_SING cos 0.1510 REVISE；两张几乎把锚板原样复刻（脸微漂、画面不动）。
- 进程 PID 38948 已停；产物留 `v12/castlock-batch/` 作负例证据，不进正片。

## 三、本地三路矩阵（全部实测）

| 路线 | 设置 | 结果 | 判读 |
|---|---|---|---|
| Krea2 img2img（CAST-LOCK） | denoise 0.38 | cos 0.3784（早期实证）/ 0.29、0.15（伪锚批） | 脸构图一起冻，几乎静帧 |
| Krea2 img2img | denoise 0.50 / 0.65 | cos 0.1716 / 0.0098，单脸 | 身份彻底丢失，禁用于换镜 |
| PuLID 全帧参考 | weight 0.9 / 0.6 / style 0.9 | cos 0.4728–0.545，但 **nfaces=2，悬空复制第二颗头** | 技术分绿、语义坏，闸必须加单脸断言 |
| PuLID 紧脸参考 | 512² 侧脸裁图 | nfaces=1，对五张认可帧 cos 0.057–0.222 | 双头消失但身份丢失（侧脸检出失败） |

**硬边界**：本机没有一条本地链同时做到「单脸 + 换构图 + 保身份」。低 denoise 保脸冻构图、高 denoise 换构图丢脸；PuLID 全帧双头、紧脸丢身份。

## 四、闸的修正（已落到脚本）

`subsidiaries/cph4/tools/selfsubsidiaries/media/castlock.py`/`.codely-cli/tmp/pulid_v12_batch.py` 增加：
1. `nfaces == 1` 语义闸——双头伪影首例（2026-12-06 20:2x）必须拒绝，即使 cos 0.545。
2. 身份闸阈值不再写死 0.40；先用异脸负控标定（A0↔A5 0.12、旧 S2↔A5 0.12），同脸须显著高于负控且过目视。
3. 每张生成记录 `reject_reason`（MULTI_FACE / LOW_COS），废帧移 `_rejected/`，不静默 PASS。

## 五、当前进行

- 云端探针：上传认可帧至 CDN 并作参考图生成 S1_SING（task-cf1e0783），验证云端模型能否跨姿势保身份；结果落地后按同一双闸验收。
- G0 仍 FAIL；未过闸不进 D1/D2，不呈 CEO。

---

署：导演席（主会话，负全责）｜ 证据：gate-calibration.json / probe-matrix.jpg / krea-probes / pulid-shots
