# MV 线本地化铁律 v1（AI MV = 只用本地算力与本地模型）

> 令源：CEO 2026-11-30「AI MV 这条线只能走本地的算力和模型」
> 性质：**硬律**（不是建议）·适用于 MV 全线：剧本/关键帧/i2v/配音配乐/剪辑/调色/字幕/超分/插帧。
> 守卫：`subsidiaries/cph4/tools/selfsubsidiaries/media/local_only_guard.py`（可当闸跑，退出码 1 = 违规）

## 一、允许 / 禁止

| 面 | 允许（本地） | 禁止（云端） |
|---|---|---|
| 关键帧 | ComfyUI 本地（Qwen-Image-2512 / SDXL DreamShaper+LoRA） | 任何云端生图 API |
| i2v | ComfyUI 本地 H3 768P int8（`wf_h3_i2v_768p_int8.json`） | Seedance / Kling / Runway / Luma / Pika 等云端视频 |
| 角色一致性 | 本地 sd-scripts 训 LoRA（jman_v4 / ljher_v1） | 云端角色训练/换脸服务 |
| 超分 | 本地 Real-ESRGAN（ncnn-vulkan 或 bm-d 48G 跑 PyTorch） | 云端超分/放大会员接口 |
| 插帧 | 本地 ffmpeg minterpolate（mci/blend） | 云端补帧 |
| 配音/配乐 | 本地 TTS / 本地音源（原曲） | 云端 TTS/音乐生成 |
| 剪辑/调色/字幕 | 本地 ffmpeg + ASS | 云端剪辑服务 |
| **权重与代码获取** | **允许**（hf-mirror / modelscope / github / gh-proxy 只是下载通道） | — |
| 歌词等文本元数据 | 允许抓取（不参与画面生成） | — |

判据一句话：**除"下模型/取歌词"这类准备动作外，任何"生成画面或声音"的算力都必须在本机（或机队内网/尾网节点）**。

## 二、本片全链实测（v8·2026-11-30）

| 环节 | 工具 | 位置 | 证据 |
|---|---|---|---|
| 关键帧 | Qwen-Image-2512 2steps / SDXL DreamShaper+LoRA | `127.0.0.1:8188` | `kf-jobs-wave*.json` → `subsidiaries/media/.../v3-burn/kf/*.png` |
| i2v | H3 768P int8（141 帧/24fps/无音轨） | `127.0.0.1:8188` | `i2v-manifest-wave*.json` → `clips/*.mp4`（39 单零失败） |
| LoRA | sd-scripts `anima/sdxl_train_network` | 本机 `K:\Fluxgroup\.tools` | `jman_v4.safetensors` / `ljher_v1.safetensors` |
| 装配 | ffmpeg（逐镜运镜+relight+ASS+焦散） | 本机 CPU | `build_stone_final_v6.py` |
| 群审/闸 | 自写 python（运动量/重复/灯光/拍点） | 本机 CPU | `panel_review.py` / `delivery_gate.py` |
| 4K | ffmpeg lanczos+unsharp（真超分待 ncnn 本地版） | 本机 | `STONE-v8-2160p.mp4` |
| 60fps | ffmpeg minterpolate blend | 本机 CPU | `STONE-v8-2160p60.mp4` |

**审计结果：435 个产线文件 0 云端痕迹**（5 条例外均属"下权重/词表/歌词/守卫自身"，见下）。

## 三、已知例外（非推理，白名单）
| 文件 | 类别 | 理由 |
|---|---|---|
| `lyrics_fetch_163.py` | DATA | 抓歌词元数据，不参与画面生成 |
| `prompt_lexicon.py` ×2 | VOCAB | 词表里有多模型名称，用于兼容性描述，不发起调用 |
| `bmc_addon_r952.py` | VOCAB | 历史脚本的模型名词表 |
| `local_only_guard.py` | SELF | 守卫自身黑名单常量 |

## 四、执法方式
1. **交付前必跑**：`python subsidiaries/cph4/tools/selfsubsidiaries/media/local_only_guard.py` → 必须 `LOCAL-ONLY PASS`；
2. 已挂在 D8 交付闸链路上（与 delivery_gate / panel_review 同批）；
3. 新增任何脚本若引入云端推理（哪怕注释里出现厂商域名），守卫会红——要么删，要么走 CEO 书面例外；
4. 例外只有一种合法形态：**CEO 明确批准**并在本文件 §三 登记，禁止自行放行。

## 五、对 4K 的技术含义（必须本地解决）
- PyTorch 版 Real-ESRGAN 在本卡 10-14s/帧（16-22 小时）→ **不可行**；
- 正解 1=`realesrgan-ncnn-vulkan`（Vulkan，0.3-0.5s/帧，全片 30-45 分钟，纯本地）；
- 正解 2=bm-d（3×V100 48G）入网后跑 PyTorch 版批量；
- **禁**为了赶时间改用云端超分。

---
署名：bm-c 传家宝 · 2026-11-30
