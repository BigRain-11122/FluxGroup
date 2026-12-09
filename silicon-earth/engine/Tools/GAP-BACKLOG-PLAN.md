# 硅基世界 · 缺口/待补全清单与推进计划（2026-12-09）

> 用户令：列清没做好/需补充的，一步步自研推进；前提学习已有资产 + GitHub 开源，不闭门造车、不重复造轮子，把握度。
> 原则：**复用 > 借鉴 > 自研**。商业资产 EULA 授权可直接用；高星 MIT/BSD 可借鉴；只有“商业资产没有、开源没好轮子、且是我们的差异化”才自研。

## 0. 现状快照（已做，勿重复）

| 项 | 状态 | 证据 |
|---|---|---|
| C1 时序内核 SiliconChronos | CLOSED | batchmode 3/3 + 版权闸 PASS + 10 单测 |
| 水体波浪状态层 SiliconWaveState/Field/Sample | CLOSED | 版权闸 PASS + batchmode 3/3 |
| 商业资产正式移植 SW2/COZY | DONE | ThirdParty/Water + ThirdParty/VFX |
| 桥接 CozySiliconBridge | DONE | 读 CZY_* 写 _SW_*/_Si* |
| 五席审查 | DONE | REVIEW-SUMMARY.md |
| 版权/安全底线 | DONE | IP-AND-STEAM-SAFETY.md |
| 夜间自动化 | DONE | 每晚 22:00 schedule + nightly-iteration.ps1 |

## 1. 没做好/待补（按风险排序）

### P0 · 功能真缺陷（五席审查拖累）
1. **DisplaySettings 切换不生效**：四个切换只改标签不调 Apply；Confirm 只存不应用；Rollback 半回滚；首启标记只在 Confirm 写。文件 `Assets/Scripts/Settings/DisplaySettings.cs`。
2. **相机切档瞬移 + 超宽视野**：`TopDownCameraRig.cs` 无 tween；32:9 水平 FOV≈112° 与“限制最大水平 FOV”文档相反；每档写全局阴影距离覆盖画质档。
3. **Sky 不吃雾**：`SiliconToon_Sky.shader` 无 fog 变体，与地面 MixFog 断带；`_SW_FogDensity/_SW_FogColor` 是死全局（除水面外）。
4. **环境双重计入**：Core PBR 已出 ambient，Ground/Building/Character 又叠 SampleSH（美术席/卡通席证据）。
5. **色板三套默认**：Ground/Building/Character 各自写死，无唯一权威。
6. **描边不统一**：Building/Character 自算 `0.0015*max(1,dist)`，Simple 走 Core helper，正交下变粗。
7. **合规件未收口**：EULA 全文、购买凭证、AI 披露实填、POLYGON/MK Toon 构建闸。
8. **BLOCK：材质迁移**：0/2260 材质用 SiliconToon；POLYGON 共用 atlas 导致迁移证伪，需 material→role 映射与透明护栏。

### P1 · 差异化能力（别人有、我们要有或更好）
9. **C2 天气内核**：SiliconAtmosphere（profile + weighted chance + forecast + seed + 通道级过渡 + 气候链）。
10. **C3 水体渲染**：SiliconWaterSurface（深浅/泡沫/菲涅尔/高光 + 吃 `_SW_*` + CPU/GPU 单波场）。
11. **C4 天空/降水/雾**：程序云 + 雨雪粒子 + 高度雾（或优先复用 COZY 视觉层，不自造）。
12. **四时段 Volume**：修 5 个 null component + 加权切换 + Bloom 阈值避开描边。
13. **性能基线实测**：1080p/1440p/4K 各 3 次固定机位，反推商店配置。

### P2 · 工程化
14. **E2E 断言扩展**：四时刻、四季、Rain/Snow/Fog、Play→退出→重进、PC 四档、性能。
15. **闭环器硬化**：Runner 独立回执、源码哈希 streak、Editor.log CS 门禁。
16. **GUI Play 视觉验收**：四时段/四季截图 CEO 眼判。

## 2. 度的把握（学习/借鉴/自研的判定）

| 需求 | 决策 | 理由 |
|---|---|---|
| 24h 时钟 | 已自研（C1） | 商业资产不可回放/无纬度，是真差异化 |
| 天气状态机 | 自研 C2，但先读 COZY 功能契约 + GitHub 开源状态机思路 | 不闭门；商业资产写法不抄 |
| 水面渲染 | **先复用 SW2 视觉层**；自研只做差异化（色阶语言 + `_SW_*` 天气 + CPU/GPU 单波场） | 不重复造轮子；SW2 已很成熟 |
| 云/雨雪粒子 | **优先复用 COZY 视觉层**；自研只做统一全局契约 | COZY 有完整粒子/云，自造性价比低 |
| 卡通 PBR | 深化已有 SiliconToon（用户明令自研），借鉴 MK Toon 功能点与 GitHub 高星算法 | 已投入且是用户要求 |
| 显示设置/相机 | 纯自研修 bug（没有可复用轮子） | 无外部依赖 |
| 合规 | 复制/填写模板（无自研空间） | 法规要求 |

## 3. 推进顺序（一步步，不铺开）

1. **第 1 步（已完成 2026-12-09）**：修 P0-1 显示设置页——四个切换真调 Apply、Confirm 真应用、Rollback 恢复四项（分辨率/模式/VSync/帧率）+ 刷标签、首启任何关闭都写 done、倒计时禁 Esc 隐藏、回滚基线只在首次 pending 记录。batchmode 3/3 PASS（Logs/batch-display-fix.log）。单测待补。
2. **第 2 步**：修 P0-2 相机（tween + 超宽 clamp + 停写全局阴影），同样闭环。
3. **第 3 步（进行中）**：Sky 吃雾 + 环境不双计（Ground/Building/Character 删 SampleSH）已改，batchmode 3/3 PASS（Logs/batch-art-fix.log）；剩余统一色板 + 描边统一 + 四时段截图。
4. **第 4 步**：C2 天气内核（先 GitHub 调研状态机轮子，再 clean-room 实现）。
5. **第 5 步**：C3 水体差异化（复用 SW2 视觉 + 自研状态桥），不重写已有水面。
6. **第 6 步**：合规收口（EULA/披露/构建闸）。
7. **第 7 步**：夜间 E2E 扩展 + 性能基线。

## 4. 完成标准（每步都适用）

1. batchmode `-executeMethod SiliconBatchTest.Run` 3/3 PASS + 版权闸 PASS。
2. 失败归零重跑；静态不算闭环。
3. 若新代码：原创头 + clean-room 声明；无商业符号。
4. 若复用商业资产：只在 EULA 范围内，注明授权，不复制源码。
