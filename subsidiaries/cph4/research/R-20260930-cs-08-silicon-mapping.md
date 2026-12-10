# R-20260930-cs-08-silicon-mapping — 都市天际线→硅基城施工映射（cs-city 波综合件）
> 溯源：CEO 令 2026-09-30 三连「全面调研都市天际线等，硅基城市的建设，按照他们的技术和逻辑等开展，利用我的polygon资源」+「还要调研unity如何实现…如何搭配好的灯光…程序化快速搭建…github有什么工具」+「必须做到都市天际线的那种程度，并行开工」·消费方=City3D 重构主线 R0-R6+功能城市方案 V1.1+CEO 决策面·判据预注册=Q1 CS 建城与技术逻辑核心链定谳/Q2 POLYGON 落地映射施工律（逐条绑 AD-NNN+判据）/Q3 判负面与我方独有面
> 验证声明：本件=R-20260930-cs-01~07 七件综合（防线二主会话抽验：①分区 4 格深 8×8m=cslmodding.info/scale 直读 ✓②RoadArchitect 基线 2020.3=README raw 直读 ✓③WebGL 单线程句=docs slug 死链未直验·M·05 件内 A 级 Manual 引用）+施工实弹（试点街坊三断言全绿·3152 实例·4 B_ 帧）·外部承重全带 R- 件指针

## 一、CS 核心逻辑链定谳（Q1·源=cs-01/02/03）
- **建城链**：路网先行·分区只在路侧 4 格（=32m·A+C 双源）·建筑前脸紧邻道路·贴线零退线·密度分轨（R 低/高密·C 密度级）·需求链 R→C→I（1 商岗:8 民=零商业需求·A）·服务覆盖=沿道路距离非直线半径（A）·地价梯度（服务+公园抬·污染降）·CS2 增量=mixed-use+签名建筑抬周边地价（B 双源）
- **活性链**：CS 例程=**预定路径一次算定+活动枚举（时刻表驱动·非实时智能体）**；昼夜双态「look–behave differently」；夜生活聚集（日毕涌向夜店）；交通=易读的城设问题指示器——**我方三锚点（家/工位/社交）行为投影范式获 A+B 双源背书**（引擎零行为模拟照数据演出=正法）
- **技术链**：两代皆 Unity（B 双源）；CS1=65k agent 硬帽+局部模拟（每 tick 视锥 ~1024 全模拟·屏外降级）+LOD 运行时并单图集+夜窗=illumination 通道非实灯；CS2=ECS+Burst（C 级源码共识·A 级官方表述待证）+寻路按路程/成本/舒适/偏好；**性能闸先行律**（CS2 官方承认未达基准仍发布=反例教训）

## 二、Unity 实现与灯光搭配定谳（源=cs-05/06）
- **WebGL 主路径**：单 C# 线程（官方原句）→Job 并行升档无收益·升档第一优先=算法降频/事件驱动（CullingGroup onStateChanged 屏外降频=官方通道）——已入功能城市方案 V1.1 修正
- **渲染**：SRP Batcher 主径×GPU instancing 官方互斥；静态合批关（内存开销×WebGL 红线）；512m=单场景+chunk prefab（>2km 才 additive）；LOD=相机三档天然·仅地标超预算才挂 LODGroup；Occlusion L0 俯视判负·L2 条件实测
- **灯光搭配序（夜）**：①环境光压暗→②月光=主光复用→③emission 窗灯→④bloom→⑤雾末位（CS2 反编译=emissive 驱动全城夜灯佐证）；**室内配方**=Light Layers 隔离室内外（定向光永入不了室）+灯板 emission 主导+≤3 实光补（L2 档才开·16 灯帽内）+禁烘焙 GI；SSAO 五件套（WebGL 实测 subsidiaries/cph4/tools/asset_index.py 待证）

## 三、施工映射律（Q2·CS→POLYGON×判据·逐条接线状态）
| CS 逻辑/技术 | 我方落地（AD-NNN 实锚） | 判据 | 状态 |
|---|---|---|---|
| 路侧 32m 进深+贴线零退线 | R0 v3 贴线带+模块壳前缘=lot 前缘（**Synty pivot=角点律：偏移感知放置**） | r0-v3-check C1/C2+试点 A3=0/8 偏线 | ✓试点绿 |
| 密度分轨 | RES→AD-021/OFF→AD-035/SHOP→AD-002/CLUB→AD-008/PUB→AD-048 | blockShellHint 映射完备（车道A） | 接线中 |
| mixed-use（CS2 律13） | AD-002 首层商+AD-021 上层住（试点后排 4 lot 已装） | A1 seed·manifest 全等 315102 chars | ✓试点绿 |
| **门洞可通（走进建筑·我方独有）** | AD-002 Wall_Door=MeshCollider 物理真门洞 | A2 三高穿门 0 命中（墙落地后） | ✓试点绿 |
| 服务覆盖走路网 | CitySim 路网 Dijkstra 数据层预计算（沿路 120m） | C5 RES 块 100% 覆盖（车道A） | 接线中 |
| 时刻表投影+预定路径 | BigLife behavior→锚点摆放·禁运行时寻路 | R5 三时帧锚点人数对账 | 待 R5 |
| 夜窗 emission 非实灯 | 五色律+AD-022 Emissive_01~05 直供 | 夜帧窗灯带抽检 | 在册 |
| walker 沿路巡逻（Caesar III 法） | 服务建筑派行人沿路=最简覆盖可视化演出 | R3 演出定式帧 | 待批 |
| 按需数据揭层（SimCity/CS 两代共识） | 数据图层模式（覆盖/拥堵一触全城可视） | 揭层帧 | 待批 |
| 商配 8:1 | C≈R×12.5% 预配统计（假设注明） | C6 [10%,15%] 带 | 接线中 |

## 四、判负面与我方独有面（Q3）
- **判负**：全城 agent 粒度模拟（GlassBox 2km² 帽+上线灾难=WebGL 正撞）/NavMesh 城市交通（官方 walkable 定义佐证·车道图 A* 维持）/W&R 全链物流/Citybound（AGPL 传染+停摆 4 年零代码引入）/RoadArchitect（365★ MIT 但基线 2020.3 自认缓慢）/kitbash+交通仿真外部件（无 LICENSE×2+404×2+DCC 形态）/「大路分区 6 格深」社区传闻（零源）/impostor（Unity 6 版本域不可用）/CS1 Unity 大版本+instancing 用法+CS2 渲染管线（未获权威源·勿采信记忆）
- **提速件**：Unity Splines 2.8.4@2022.3 官方档（编辑期定线采样导车道图）·UnityMeshSimplifier（MIT·试用级·远景 LOD/减面）——均非产线依赖
- **我方独有（CS 没有）**：模块壳可进入+切墙视图+三锚点室内生活——试点已证物理门洞真实可穿（CS 全系列无室内·超越面）

## 五、结论应用表（research-protocol §二.1 强制·落点四选一）
| 结论 | 落点 | 状态 |
|---|---|---|
| CS→POLYGON 映射施工律 10 条（§三） | 任务单：重构总案 R0-R6 批次接线（每批起手即查本表） | 接线中 |
| 试点街坊三断言全绿+4 B_ 帧（3152 实例·CEO 令试点先行已落地） | 任务单：R2 试点=完成·全城推=待 R0 v3 收口 | ✓ |
| dress 层缺口=两帧眼闸唯一不过项（街面连续性：中段死墙+店招/橱窗/雨棚缺+地面路件缺） | 任务单：**R2-dress 批**（AD-002 Shop 面族 16 件+窗带加密+AD-022 路件地面） | 待派 |
| 灯光搭配序五步+室内配方+Light Layers 隔离 | 法文修改：city-3d-lighting 技能正典增补 | 待落 |
| WebGL Job 无收益+合批互斥+场景组织 | 法文修改：功能城市方案 V1.1（已落）+WebGL 坑律正典增补 | ✓已落 |
| 七件调研证据链（cs-01~07） | 档案：subsidiaries/cph4/research/（本波全部 ≤60 行·应用表在位） | ✓ |

- 更新记录：T0 骨架→T1 七件 R- 全收+试点街坊三跑两修（v1 品红假阴性→URP 过桥根治；v2 pivot 角点盲摆→偏移感知放置根治）→终稿。
- 防线二：见验证声明（两根直验过·一根 subsidiaries/cph4/tools/asset_index.py 留痕）；失败面=paradoxwikis/cs2 wiki/Unity 2022.3 WebGL 页三处 JS/slug 墙（各件内如实列）。
