# V11-RUNBOOK — 可复用的 AI MV 生产流程（重构版）

> 立：2026-12-06 · 目标：把「CEO 说不满意 → 反复试错」改成「三席评审 → 机械闸 → 一次装配」的可复用管线。
> 这是流程重构的**执行件**；spec 见 V11-PLAN / V11-ASSEMBLY-SPEC / V11-GRADE。

## 一、流程总览（D0–D9 的实际落地）

```
D0 立项 ── CEO 令 + 版本对比（哪版好/哪版差）
   │
D1 诊断 ── shot_diag_v11.py（逐镜人脸/连排/副歌，出 JSON + flags）
   │           ↓ 数字定位问题（如 face 64.2% PASS / 2 处 R03 FAIL）
D2 评审 ── 三席独立评审（港台语法 / 叙事物质链 / 风格调色）
   │           ↓ 每席出 verdict + 能用/要改镜号 + 最小必修清单
D3 定案 ── V11-PLAN + V11-ASSEMBLY-SPEC + V11-GRADE（装配唯一依据）
   │
D4 补镜 ── burn_v11_kf.py（Krea2+LoRA 烧 P0 镜，机械闸 kf_gate_v11.py）
   │        → burn_v11_i2v.py（H3 int8 768P，≤4s 避长镜墙）
D5 装配 ── build_v11_final.py（段替换 + 段级调色 + 9 点 xfade + 字幕 + 音轨）
   │           ↓ 三重时长断言（base/final/offset==anchor）
D6 闸门 ── verify_v10.py 改 v11（技术闸）+ shot_diag（R01/R03/R04）+ 三席复评
   │
D7 双签 ── DIRECTOR-REVIEW-V11.md（导演席 + 制监席），PASS 才出地址
```

## 二、关键脚本（本机路径）

| 脚本 | 作用 | 状态 |
|---|---|---|
| `.codely-cli/tmp/shot_diag_v11.py` | 逐镜人脸/连排/副歌诊断 | ✅ 实测通过 |
| `.codely-cli/tmp/xfade_math_probe.py` | 9 点 xfade 时长守恒数学断言 | ✅ MATH OK |
| `.codely-cli/tmp/xfade_smoke.py` | 3 点 xfade 实渲染冒烟 | ✅ rc=0 时长守恒 |
| `.codely-cli/tmp/probe_segreplace.py` | 段替换时间线守恒断言 | ✅ base 234.25 delta 0 |
| `.codely-cli/tmp/kf_gate_v11.py` | 新烧 KF 机械闸（脸/亮度/对比/clip） | ✅ 5 张全过 |
| `.codely-cli/tmp/verify_v10.py` | 成片技术闸（framemd5/freezedetect/响度） | ✅ v10 PASS，改 v11 即用 |
| `.codely-cli/tmp/burn_v11_kf.py` | Krea2 新镜 KF 烧制 | 🔄 在跑 |
| `.codely-cli/tmp/burn_v11_i2v_direct.py` | H3 i2v 短镜烧制（直提交，**用此件**） | 🔄 在跑 |

### 坑：h3_i2v_album.py 模型模糊解析误命中（2026-12-06）

`resolve_option(UNETLoader, ['int8','convrot'])` 在本机 5 个候选里命中第一个 `krea2_turbo_int8_convrot.safetensors`（生图模型），而非 H3 视频模型 `minimax_h3_fl2va_pruned_int8_convrot`。结果 4 镜全败在 `SamplerCustomAdvanced`（node 11），GPU 只 5%（加载即错）。
**正法**：`burn_v11_i2v_direct.py` 写死正确四模型名（UNET=Lora=CLIP=VAE 见文件头），不经 runner 模糊解析；SaveVideo 输出兼容 `videos/images/gifs` 字段（mp4 常被 ComfyUI 放进 `images`）。另外 runner 依赖的 `assignment-album-v1.json` 在 12-04 清理中被误删，已最小重建。
| `subsidiaries/cph4/fleet/STONE/build_v11_final.py` | 总装 | ⏳ 待 clips |

## 三、三条不变量（违反即停）

1. **时长守恒**：任何装配步骤后必须 234.25±0.1s。已两次验证（段替换 base delta 0、xfade 数学 delta 0）。
2. **机械闸优先**：人脸/连排/亮度/复读用脚本判，不靠肉眼；多模态/缩略条只作初筛（10-14 机械审翻案判例）。
3. **双签才交付**：无 DIRECTOR-REVIEW-V11.md PASS + 导演席/制监席双签，禁出地址（00-CANON 铁律）。

## 四、可复用性

本管线不只服务《石刻之约》。下一支 MV 只需替换：
- `shot_diag` 的 CHORUS 区间（新歌副歌时间）
- `burn_*` 的镜设计（新歌分镜）+ LoRA（新角色）
- `build_*` 的 REPLACE 表（新歌要改的段）
- 三席评审正典沿用（港台语法/叙事/风格五层是通用尺）

流程骨架、闸门、数学断言零改动复用。
