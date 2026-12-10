# V12 批次断点状态（2026-12-06 21:00）

> 用途：CLI/会话中断后直接续工，勿重新调研。产物均在 gitignored `subsidiaries/media/`，文档与脚本在仓内。

## 一、已完成

1. **六角锚 CAST-LOCK 证伪**：锚间 cos 0.02–0.47（A0↔A5 仅 0.1205），六个锚是六张不同的脸；旧闸 0.40 无负控标定。判决=`CASTLOCK-METHOD-VERDICT-20261206.md`，作废件=`CAST-LOCK-ANGLE-GATE.md`（commit `0d37c5f19`）。
2. **本地三路锁脸矩阵**：Krea2 低 denoise 冻构图 / 高 denoise 丢身份（0.17、0.01）；PuLID 全帧双头（cos 0.47 但 nfaces=2）、紧脸单脸但身份 0.06–0.22。结论：本机无单路同时满足「单脸+换构图+保身份」。
3. **云端参考补位成功**：以用户认可开场帧 `subsidiaries/media/mv-album-001-jay/cast-anchors/jay_writing_t7.0.png` 上传 CDN 作参考，Seedream 5.5 出 8 镜；双闸（单脸/双人/无脸分类 + max cos 对五张认可帧）**8/8 PASS**，cos 0.4678–0.6185。TOUCH 首版碑文可读，已重出并隔离 `_rejected/TOUCH_readable_inscription.png`。
4. **16:9 转换**：竖幅 KF 按脸位置裁切至 1344×768，8/8 目视无切头；`subsidiaries/media/mv-album-001-jay/v12/kf-169/`（`kf-sheet-169.jpg` 拼板）。
5. **i2v runner 修复**：旧模糊解析把 UNET 误命中 `krea2_turbo_int8_convrot`；新增 `--unet` 显式指定并跳过解析（commit `4366dc1aa`）。
6. **首条 i2v 验收通过**：`V12_S1_SING.mp4` = 107 帧 / 24fps / 4.458s / 仅视频流（CEO 音轨禁令合规）；t=2s 抽帧 cos 0.5019，nfaces=1。

## 二、在飞

- **2026-12-07 更新**：12 镜扩展版已装配 `STONE-v12-EXTENDED-REEL.mp4`（52.667s），逐条 QC 12/12 PASS；4 真叠化 + 7 硬切；统一 G 档调色；4 演唱镜换 Wav2Lip 口型（羽化、剥音轨）；绿色出口灯局部修复。
- 最终导演件：`DIRECTOR-REVIEW-V12-EXTENDED-20261207.md`——扩展集锦技术 PASS，正式全片 REVISE；P0 残项=走开/走回位移弱、展柜冷白光、234s 全片未重装配、Wav2Lip 非商用许可、R-07 闸口径。
- 口型工具链正本：`WAV2LIP-SETUP-20261207.md`；歌词逐字时间=`lyric-words.json`；回归=`_reel_ext/reel-regression.json`（仅 R-07 FAIL）。
- 旧 8 镜集锦与看门狗已收口；下一轮从扩展导演件 §三 P0 起步，勿重扫已验讫的 KF/i2v/口型/装配。

## 三、下一步（严格顺序）

1. 等 8 条 clips 齐；逐条抽帧跑 `check_cos.py`（`nfaces` 与 cos 双闸），双人镜 GAZE_HIM 用任一脸匹配。
2. 装配：**不要复用** `build_v12.py` 的 tpad 同源尾延 xfade（已证伪空转）；按 `preflight_gate.py::xfade_mad()` 正负例闸重写真混合装配。
3. 音乐/音轨：从 `v11/STONE-v11-768p.mp4` 复制原曲（不重生成、不加 AI 环境声）。
4. 十席前置复评 + 导演/制监双签；无 `DIRECTOR-REVIEW-v12*.md` PASS 不出交付地址。
5. G0 仍 FAIL：本批全部为候选素材，正式 D1/D2 须待前置闸复验通过。

## 四、关键路径

- 认可脸参考：`subsidiaries/media/mv-album-001-jay/cast-anchors/jay_writing_t7.0.png`
- CDN 参考 URL：`https://tuanjie-ai-prd.tos-cn-shanghai.volces.com/mcp-upload/54d57cfbbaa65f4b17866aa65ec1d134/jay_writing_t7.0.png`
- 云端验收：`subsidiaries/media/mv-album-001-jay/v12/cloud-probes/cloud-verdict.json`
- 关键帧：`subsidiaries/media/mv-album-001-jay/v12/kf-169/`
- 片段：`subsidiaries/media/mv-album-001-jay/v12/clips-cloudkf/`

---

署：导演席（主会话，负全责）｜ 云模型=Seedream 5.5（doubao-seedream-5-5-261028）
