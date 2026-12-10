# 团结引擎 · 锁视角 · 低成本 · 全球化大世界 —— 调研报告 v1

> 日期：2026-12-01
> 前提变更：**three.js 参观端的技术约束全部作废，底层按团结引擎重构。**本报告不继承 ART-VFX-SPEC 的任何实现约束（五色律、后处理链等），只继承"硅基未来世界"的题材与"成本低/锁视角/全球化/无复杂动作特效"的产品要求。
> 标注约定：**[实测]** = 本机或 GitHub API 直接取数；**[文档]** = 官方/仓库 README 明写；**[推断]** = 工程经验判断，未经本项目验证；**[待核实]** = 无法取证。

---

## 一、结论（TL;DR）

1. **团结引擎自带大世界流式加载**（`cn.tuanjie.streamer-system`，分扇区 + HLOD + APS 光照按需加载）。这是自建通常要数月的模块，**[实测]** 本机已装，直接省掉。
2. **程序化建筑有成熟现成件**：`ProceduralToolkit` **2925★ MIT，2026-11-23 仍在更新**，自带 `BuildingGenerator` + 立面/屋顶策略。**[实测]**
3. **城市布局拼接用 WFC**：`DeBroglie` **536★ MIT**，支持 2D tile / hex / 3D voxel + 完整回溯。**[文档]**
4. **城市级布局生成开源生态极弱**（最高 130★ 且 2018 停更），**布局层必须自建**，但只需要几百行确定性规则。**[实测]**
5. **全球化低模资产有免费 CC0 来源**：Kenney（kenney.nl）、`kayquer/kit-cidade-lowpoly`（129 件 CC0 低模城市，2026-11-19 更新）。**[实测]**
6. **锁视角的最大省钱点不在渲染，在"只建看得见的面"**：正交 + 固定机位 → 背面不必存在，三角数减半，美术不做背面。**[推断]**

**推荐架构一句话**：团结 streamer-system 分扇区 ∥ DeBroglie 拼布局 ∥ ProceduralToolkit 长楼 ∥ CC0 低模做资产底座 ∥ URP 正交相机 + 静态烘焙渲染。

---

## 二、团结引擎能力边界（[实测] 本机 2022.3.62t15）

| 项 | 结论 | 证据 |
|---|---|---|
| 版本线 | 2022.3.62t15（另有 2022.3.62t13 并存） | Hub `editors-v2.json` |
| Unity 基座 | Unity 2022.3 LTS 分支 | 版本号 + 内置包 `[2022.3]` |
| URP | **14.2.0-t1** 已内置 | 内置包 package.json |
| HDRP | 已内置（本项目不用） | 内置包目录 |
| 发布平台 | **WebGL + 微信小游戏 + Windows 独立** | `PlaybackEngines` 实测 |
| 流式加载 | `cn.tuanjie.streamer-system` v1.0.0 | 见 §三 |
| 资源自动流式 | `com.unity.modules.autostreaming`、`instantasset` | 内置模块 |
| 粒子 | `cn.tuanjie.infinity` v1.5.1（Job+Burst+BatchRendererGroup） | package.json |
| 动画图 | `cn.tuanjie.animgraph`、`cn.tuanjie.riggraph` | 内置包 |
| 微信小游戏文档 | 模块 `Documentation` 目录为空，限制数字 **需实测/查微信官方** | [待核实] |

**能力边界判断**：2022.3 基座没有 Unity 6 的 GPU Resident Drawer / STP，但有 SRP Batcher + Static Batching + GPU Instancing。**锁视角下这些够用**——因为可见面本来就少。

---

## 三、现成轮子矩阵（[实测] GitHub API，2026-12-01 取数）

### 3.1 推荐采用

| 轮子 | 星 | 许可 | 最近更新 | 用途 | 判定 |
|---|---|---|---|---|---|
| `Syomus/ProceduralToolkit` | **2925** | MIT | 2026-11-23 | 建筑生成（立面/屋顶/几何） | **核心** |
| `BorisTheBrave/DeBroglie` | 536 | MIT | 2025-12-21 | WFC 布局拼接（2D/hex/3D） | **核心** |
| 团结 `cn.tuanjie.streamer-system` | — | 引擎内置 | v1.0.0 | 分扇区 + HLOD + 光照流式 | **核心** |
| `kayquer/kit-cidade-lowpoly` | 5 | **CC0** | 2026-11-19 | 129 件低模城市资产 | 资产底座 |
| `shorepine/kenney` | 18 | Kenney CC0 | 2026-08-30 | Kenney 3D glTF 资产树镜像 | 资产底座 |
| `oculus-samples/Unity-AssetStreaming` | 185 | MIT | 2026-01-24 | Meta 官方流式参考实现 | 参考 |
| `bababuyyy/unity-isometric-pixel-pipeline` | 338 | MIT | 2026-05-16 | 等距管线参考 | 参考 |

### 3.2 备选/参考

| 轮子 | 星 | 许可 | 更新 | 备注 |
|---|---|---|---|---|
| `mxgmn/WaveFunctionCollapse` | 25587 | 未声明 | 2026-10-15 | WFC 原版，算法权威，C# 可参考 |
| `Eldemarkki/Marching-Cubes-Terrain` | 602 | MIT | 2026-02-10 | 体素地形（若做自然域） |
| `renanbomtempo/polygon-wind` | 179 | Apache-2.0 | 2026-09-09 | 低多边形植被风动风格 |
| `keijiro/NeoLowMan` | 100 | Unlicense | 2026-02-10 | 低模角色（本项目可不用） |
| `aidan-clyens/TerrainGenerator` | 143 | **GPL-3.0** | 2026-10-10 | GPL 传染，慎用 |
| `cmilr/DeadSimple-Pixel-Perfect-Camera` | 240 | MIT | 2021 | 2D 像素相机（若走 2D） |

### 3.3 已确认不可用的方向

| 方向 | 实况 |
|---|---|
| Unity 程序化城市生成开源 | 最高 `pboechat/ProceduralCity` 130★，**2018 停更**；`Szuszi/CityGenerator-Unity` 93★ 2022 停更 |
| Townscaper 开源实现 | 最高 74★，Townscaper 本体闭源 |
| 体素分块 Unity | 最高 12★，教学级 |
| Unity Asset Store 检索 | 页面 JS 渲染，抓取失败 → **付费件（MapMagic 2 / Gaia Pro / MicroVerse）价格必须人工在商店核实**，本报告不给价格 |

---

## 四、推荐技术架构

```
[配置层]  seed + 世界规则 JSON（确定性，可重算）
    ↓
[布局层]  DeBroglie WFC 拼地块/道路/建筑落位      ← 自建规则，几百行
    ↓
[建筑层]  ProceduralToolkit BuildingGenerator      ← 立面/屋顶策略可配
           （FacadePlanner / FacadeConstructor / RoofPlanner / RoofConstructor）
    ↓
[资产层]  CC0 低模底座（kit-cidade / Kenney）+ 参数化变形 + 调色板换肤
    ↓
[分区层]  团结 streamer-system：sector 划分 + HLOD + APS 光照按需
    ↓
[渲染层]  URP 14.2 + 正交相机(35.26°,45°) + Static Batching + 全烘焙
```

### 4.1 锁视角的关键工程点（[推断]，需实测验证）

1. **正交相机**：`Camera.orthographic = true`，`orthographicSize` 决定视野；rotation 取 `(35.264°, 45°, 0)` 为真等距，或 `(30°, 45°, 0)` 更"沙盘"。
2. **只建可见面**：固定机位后，建筑只需生成朝向相机的 2~3 个立面 + 顶面；背面/底面在生成期删除。**三角减约 50%**。
3. **全烘焙光照**：URP Progressive Lightmapper(GPU) → 光照贴图；零实时阴影、零阴影级联。
4. **静态合批**：所有静态构件的 GameObject 标 Static；材质开 GPU Instancing。
5. **APS 光照**：streamer-system 支持"按 sector 加载光照数据"，正好匹配分块烘焙——**这是与流式分区天然配对的能力**。

### 4.2 性能预算（沿用工程常识，[推断]）

- draw call ≤ 300 / 三角 ≤ 1.5M / 1080p ≥ 30fps（PC），小游戏另设。
- 锁视角下这几个目标属于"轻松达标"档，不是挑战档。

---

## 五、成本模型

| 成本项 | 传统做法 | 本方案 | 省在哪 |
|---|---|---|---|
| 建筑美术 | 手做 N 栋，每栋独立模型 | 程序化生成 + 策略配置 | 从"做资产"变"调参数" |
| 城市布局 | 手工摆 | WFC 规则 + seed | 一次规则，无限城市 |
| 美术总量 | 全向资产 | **只做朝向机位的面** | 约 ÷2（面）~ ÷4（含背面细节） |
| 渲染 | 全向 + 实时阴影 | 正交 + 烘焙 + 合批 | 零实时阴影开销 |
| 内存 | 全量加载 | streamer-system 分扇区 | 只有眼前 sector 在内存 |
| 资产采购 | 付费包 | CC0 低模打底 | 0 元起步 |

**最大隐藏成本**：程序化生成物"像原型不像作品"。**风格化改造（调色板 + 比例 + 剪影）是必须单独投入的一笔**，不能指望工具直接出成品。这是本方案的最大风险，见 §七。

---

## 六、全球化美术

### 6.1 资产源

- **Kenney**（kenney.nl，CC0）：低多边形/卡通，全球开发者通用，天然无文化指认。
- **kit-cidade-lowpoly**（CC0，129 件）：含建筑/道路/载具/街道家具。
- 二者都需要**重做配色与比例**，否则"Kenney 味"过重、辨识度低（大量独立游戏在用同一套）。

### 6.2 五条硬规则（继承此前判断，与 three.js 无关）

1. 禁文化指认物：飞檐、鸟居、哥特尖顶、汉字招牌。
2. 有限调色板 + 低饱和：跨文化安全区。
3. 几何化形体，靠剪影和比例说话。
4. 招牌用抽象 glyph，不写真实文字（顺带省本地化）。
5. 参照锚点：Mini Metro / Monument Valley / Townscaper / Dorfromantik / Bad North。

### 6.3 风格验证法

灰度剪影测试：去掉颜色，主楼/载具/设施仍能认出 → 形体合格；认不出 → 先改形，别加细节。

---

## 七、风险与翻案条件

| 风险 | 等级 | 对策 |
|---|---|---|
| 团结 2022.3 网上教程少，多数资料是 Unity 的 | 中 | 通用能力（URP/合批/烘焙）照 Unity 文档走；独有件读源码 |
| streamer-system 无公开教程 | 中 | 读包内 Editor/Baking 源码（SectorCreator / StreamManagerAddressableBakeOperations） |
| 微信小游戏包体/内存限制未知 | 高 | Documentation 目录为空 → **建项目后实测首包/总包/内存** |
| 程序化产物"像原型" | **高** | 预留风格化专项：调色板 + 比例 + 剪影重做 |
| ProceduralToolkit 生成的是通用现代建筑 | 中 | 用 FacadePlanner/RoofPlanner 策略注入"硅基未来"形制 |
| CC0 资产同质化 | 中 | 只做底座，形制与配色必须二次设计 |

**翻案条件（改成别的方案）**：
- 若目标只有 PC 单机展示 → 不需要 streamer-system，单场景更简单。
- 若必须微信小游戏且实测包体卡死 → 降级为"预渲染 2D 分层视差"，成本再降一档。
- 若程序化风格化投入 > 手做资产 → 回到"手工低模 + 小范围"。

---

## 八、下一步（建议顺序）

1. **建空项目**：团结 2022.3 + URP，确认 OpenUPM 装 ProceduralToolkit / DeBroglie 通不通。
2. **摸 streamer-system**：读 `Editor/Baking/*.cs`，跑通一个 sector 的烘焙+流式。
3. **最小样张**：一个正交锁视角的静态街区（1 个 sector，10~20 栋楼），出灰度剪影图 + 一张彩色判据帧。
4. **实测微信小游戏包体**：拿到真实限制数字后，再决定要不要分更多 sector。

---

## 附：一手证据位置

- 团结安装：`C:\Program Files\Tuanjie\Hub\Editor\2022.3.62t15`
- streamer-system：`...\BuiltInPackages\cn.tuanjie.streamer-system\`（含 `Editor\Baking\`、`Editor\HLOD\`）
- 微信模块：`...\PlaybackEngines\WeixinMiniGameSupport\`（Bee/Buildsubsidiaries/cph4/tools/Documentation）
- URP：`...\BuiltInPackages\com.unity.render-pipelines.universal\package.json` → v14.2.0-t1
