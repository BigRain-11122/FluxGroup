# Wav2Lip 本地口型链落地记录（2026-12-07）

> 令源：CEO「原创男声 LoRA 还是训得不好……口型对歌词做得很烂，灯光、成品调色也不行」。
> 结论：**口型不再靠提示词猜，改为原曲音频驱动的 Wav2Lip，羽化融合后入片**；仍不用任何 AI 生成音频。

## 一、选型（GitHub 现成轮子优先）

- `Rudrabha/Wav2Lip` **13.3k★**，ACM MM2020 音频驱动唇形；许可=**仅个人/研究/非商用**（商用需 Sync Labs 授权）。本项目当前为内部研发使用，商业化前必须换授权方案。
- 权重：`Nekochu/Wav2Lip` HF 镜像 `wav2lip_gan.pth` 435,801,865 字节，经 `hf-mirror.com` 下载到 `K:\Fluxgroup\.tools\Wav2Lip\checkpoints\`。
- 未采用云端 Seedance 对口型：1324 积分超 500 闸且内容安全审核拒绝（失败未扣费）。

## 二、本机补丁（均在 `K:\Fluxgroup\.tools\Wav2Lip\`，不在 git 内）

1. `_run.py`：ComfyUI 嵌入式 Python 的 `._pth` 固定 sys.path，不认 cwd/PYTHONPATH；runner 先 `sys.path.insert(0, HERE)` 再 `runpy.run_path('inference.py')`。
2. `inference.py::face_detect()`：用 insightface antelopev2 替代 S3FD（后者权重在 Google Drive，链路不稳）；返回同名 `rect=[x1,y1,x2,y2]`，坐标强制 int。
3. `audio.py::_build_mel_basis()`：librosa 1.0 的 `filters.mel()` 改为关键字参数。
4. ComfyUI python 追加 `--no-deps` 包：`decorator / joblib / cloudpickle / msgpack / soxr / pooch / platformdirs / soundfile`（未升级任何已有包）。

## 三、生产命令

```powershell
python subsidiaries/cph4/tools/stone_lyric_align.py                 # 原曲逐字时间轴（faster-whisper-small）
python subsidiaries/cph4/tools/stone_wav2lip_batch.py               # 4 个演唱镜按各自歌曲时间取音频→Wav2Lip→羽化→静音
python subsidiaries/cph4/tools/wav2lip_blend.py <orig> <w2l> <out> [weight]  # 融合权重 S2 用 0.5，其余 1.0
python subsidiaries/cph4/tools/stone_lipsync_qc.py <video> <song_start>       # 106 点唇部开合 vs 歌词起点
```

## 四、验收

- 探针 S1：带声盲审 **8/10，可入片**——口型随唱词开合、羽化后无水平接缝、身份 cos 0.4784；未羽化版 7/10（下颌接缝明显）。
- 四条演唱镜全部过逐条 QC；S2 因 Wav2Lip 姿态侧脸身份漂到 0.24–0.28，融合权重降到 0.5 后回到 0.33–0.43 并过闸。
- 机械对齐率口径受 whisper 时间码误差影响，当前以「带声盲审 + 106 点唇开合曲线」双证据为准。

## 五、门

- 音轨唯一来源仍是原曲；Wav2Lip 输出自带音轨一律 `ffmpeg -an` 剥掉。
- 商用发行前必须解决 Wav2Lip 非商用许可（换授权或替换为自有/商用模型）。

---

署：导演席（主会话，负全责）｜ 证据：lipsync-probe/batch.log、lyric-words.json、qc-report.json
