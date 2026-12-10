---
name: city-3d-lighting
description: 硅基生命城市 3D 线·灯光专家技能：URP 日夜色轮（真实北京时间驱动·旋转+曲线+环境光三件套）、五色律 emission 窗灯改造（AD-022 自带 Emissive_01~05 贴图直供）、bloom 后处理（官方默认值与性能序）、渲染判例（雾距判例族/夜黑场三连乘/光池埋没/夜材质可逆换装）、烘焙策略（只烘 AO+Light Probes）、shadowDistance 高机位坑、WebGL 灯预算（9 灯帽/16 保守）。当在 City3D 做灯光施工、窗灯/霓虹发光改造、昼夜循环、夜景调试或后处理时使用。总控=`lowpoly-city-3d`；参数=`subsidiaries/cph4/docs/lowpoly3d-implementation-params.md`。
---

# City 3D 灯光专家

## 基线（R-04 落稿精化+P3D spike 实测并入·2026-09-28）
- 斜定向光+**只烘 AO**（R-04 判例：**烘焙 GI 与动态太阳冲突**——城市有真实北京时间日夜循环，禁全城烘焙 GI；动态物接 **Light Probes**）；渐变天空盒+环境光取天空盒色（转主光即得晨昏）。
- **日夜循环三件套**（社区四源同构）：①主定向光锁 URP Sun Source 槽+按钟旋转 ②强度/色温曲线驱动（**colorTemperature 须开 useColorTemperature**）③环境光建议 Source=Color 直写曲线（WebGL 天空盒回读未采证=M 级·保底走 Color 直写）。
- **shadowDistance 高机位坑（P3D spike 实测）**：URP 管线资产 shadowDistance 默认 50——**俯视高机位（L0 320m）必丢影**；程序化建管线时公有 setter 调大（Phase 0 定标·建议随相机带≥600）。
- **昼夜色轮硬需求**：真实北京时间驱动（clock 探针同源）——黄昏档=暖紫金·夜档=深夜蓝黑+电光青；紫粉只做环境色禁入功能光。

## Bloom 后处理（官方默认值·防线二直验✓）
- Threshold **0.9**（默认）·Intensity **默认 0=禁用·须显式开**（0-1）·Scatter **0.7**·Max Iterations 默认 6。
- **性能排查序**（官方原文）：关 High Quality Filtering（大幅提速·低端尤甚）→ Downscale=Quarter → 降 Max Iterations。
- 色轮保真→tonemapping 选 **Neutral**；MSAA×后处理交互=待证（M·样区实测）。

## 灯预算（WebGL 参观端）
- **每物体 9 灯硬帽**（1 主+8 Additional·默认逐像素；R-04 四源同构·直验页未达·样区复核）。
- 每相机：桌面 256/移动 32/GLES3 16——**WebGL 未归类→按 16 保守**。
- 低端正法：Additional Lights=Per Vertex 或 Baked Lit（官方律）。城市策略=窗灯靠 emission 材质（零实光）+少量动态点光（爆闪/警灯）≤16。

## 五色律 emission 规范（DESIGN 光色归属延续）
| 功能 | 色 | 参照 hex（Synty 天然契合） |
|---|---|---|
| 数据流 | 青 | ≈#4FE3DC（AD-018 霓虹青） |
| 资金流 | 金 | ≈#EFCF3F（琥珀黄） |
| 流量 | 品红 | ≈#EA56C8 |
| 警示 | 红 | ≈#EF6F76 珊瑚/警示红 |
| CEO 令光 | 纯白 | #FFFFFF（塔顶专属） |
超体蓝=脑塔+实验区（与纯白 CEO 光分层）。

## 窗灯 emission 改造 SOP（短板+现成解在库）
1. **优先用包内现成件**：AD-022 自带 **Emissive_01~05 窗灯贴图**（P3D spike 实测）——直接挂 emission map 即得夜景窗。
2. 无贴图覆盖的件→复制材质开 Emission 色块变体，按城分配五色律色（Game 城=数据青为主·QUANT=金·MEDIA=品红）。
3. 夜档验证：主光转夜档→窗灯/霓虹自发光可见即过（不需要实光）。
4. **批量改造走材质资产级**（禁逐楼改·同名材质一次改全局）。

## 渲染判例（2026-09-29 两城实战定谳·查例先于调试·同案禁二次求解）
- **雾距判例族**：官方 demo 雾参数=街景近距标定，直搬 320m 俯视机位=灾难（AD-022 官方 0.004 漂白帧/AD-018 官方 0.005 红幕布吞 80% 画幅）——俯视档 exp² 密度定谳 **0.0015**（主城 v6）/**0.0006**（赛博 v2）；改雾距必过 L0 判据帧再定，禁抄官方值。
- **夜黑场三连乘律**：近黑地面×低月光×冷雾=连乘衰减「参数都在动画面不动」——正法=中暗地面 #202228+月光 0.6+暗面保有 Flat 0.07-0.13+天色 #1A2438（楼-天 ≥2-3 档明度差，剪影才存在）。
- **光池埋没律**：地面光池 quad y=0.13 埋路件顶面之下=夜帧全灭（主城 v8「120 个只见 1」+赛博 v3 同案同根因）——正法 y=0.3 抬出路面；夜帧调试先查光池 y 与楼-天明度差。
- **夜材质可逆换装律**：夜窗 emission=材质资产级批量换装+日帧可逆回原生（换装/回原双对账·159 渲染器实证）——禁逐楼改材质；Emissive_01~05 直供不变。

## 派工模板（后台专家智能体·按需复制即派）
「你是 City3D 灯光专家智能体。工程=subsidiaries\gaming\FluxVerse\City3D（URP）。任务：[灯光任务]。基线=city-3d-lighting 技能 v4（三件套日夜循环·只烘 AO+Probes·shadowDistance 高机位坑·bloom 官方默认值与性能序·渲染判例[雾距族/夜黑场三连乘/光池 y 律/夜换装]·9 灯帽/16 保守·AD-022 Emissive_01~05 贴图直供）。证据件=subsidiaries/cph4/research/R-20260928-lowpoly3d-04-lighting.md。收口=日夜双档截图（远/近双轨·窗灯自发光可见）+定向提交+JPEG q88。」
