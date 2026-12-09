# Animal City Animation 制作技术：只读研究 v1

> 日期：2026-12-06 · 范围：Animal City Animation(2016)、Animal City Animation+(2022)、Animal City Animation 2(2025) 的制作与管线技术。
> 标签：[FACT]=可核对事实；[INFERENCE]=本工程抽象规则；[DO NOT COPY]=禁止照搬。
> 用途：只迁移分层、预算、预览、配置化、复用的思想；具体算法、数据源、资产与实现禁止照搬。

## 1. 毛发/皮肤与角色规模

- [FACT] 2016 Hyperion 新增毛发 BSDF，目标为艺术可控性、物理合理性、渲染效率平衡；同年首次部署 flesh simulation。URL: https://blog.yiningkarlli.com/2016/02/zootopia.html
- [FACT] 皮肤/肉质模拟扩展到二三次角色，加入自碰撞、体积保持、抖动，大体型角色获得重量感。URL: https://www.disneyanimation.com/publications/flesh-flab-and-fascia-simulation-on-zootopia
- [FACT] Z2 保留 Chiang 毛发模型，改 ray-curve 求交精度与性能；多次散射观感需与 LookDev 反复迭代。URL: https://blog.yiningkarlli.com/2025/12/zootopia-2.html
- [FACT] 2016：64 物种、约 80 万角色模型；Judy/Nick 各约 250 万毛、长颈鹿 900 万、沙鼠 48 万；iGroom 复活并控制梳理方向、涡流、粗糙度、簇；Nitro GPU 近实时 playblast 可按镜头切换 10%–100% 毛发密度。URL: https://www.fxguide.com/fxfeatured/the-fur-reaching-tech-of-zootopia ；https://www.engadget.com/2016-03-04-fur-technology-makes-zootopias-bunnies-believable.html
- [FACT] Hyperion 单镜头最多 5000 角色，典型 200–1000 万毛，平均每毛 9 段曲线。URL: https://www.yiningkarlli.com/projects/hyperiondesign/hyperiondesign.pdf
- [FACT] 毛发 LOD：过程化、时间连贯、按真实镜头做 wedge 预览，显著降低内存与场景生成时间。URL: https://www.disneyanimation.com/publications/artist-friendly-level-of-detail-in-a-fur-filled-world
- [FACT] Z2：Nibbles 57 万毛、长颈鹿每只 960 万毛、Gary 3010 片鳞；鳍足类新增湿毛流程。URL: https://www.laughingplace.com/disney-entertainment/siggraph-zootopia-2

## 2. 眼睛与表演

- [FACT] 主创：眼睛永远最重要，必要时略大于真人比例，但保留动物习性。URL: https://www.youtube.com/watch?v=pZLKjK3NKwQ
- [FACT] Gary 无眼睑，靠夸张眉毛表演（二手 SIGGRAPH 笔记）。URL: https://www.linkedin.com/posts/harsita-rajendren_had-an-amazing-siggraph-2026-session-on-disneys-activity-7485796981009772544-pnlF
- [INFERENCE] T1：眼神可读性优先，按屏幕像素占比校准；1080p 与手机缩略各验一帧。

## 3. 人群与城市

- [FACT] Crowd Pipeline：动画按 cycle 打标签，Crowd Animation Picker 筛选，Skeleton Library 消费烘焙 FK 动画。URL: https://disneyanimation.com/publications/zootopia-crowd-pipeline
- [FACT] Z2 沙漠节：多尺度人群——环境驱动大范围移动、自动摆放编排群演、过程化角色动画；UsdSkelPointInstancer 用 packed arrays + 共享原型降内存。URL: https://www.disneyanimation.com/events/siggraph-2026
- [FACT] Bonsai 程序化植被，六栖息地、156 套景，测试镜头超 770 万棵树；叶片环境噪声让背景活起来。URL: https://media.disneyanimation.com/uploads/production/publication_asset/135/asset/vegetation2016_v9.pdf
- [FACT] CityEngine 快速搭全城，每街区独立生态系统，地标周围密度梯度。URL: https://www.youtube.com/watch?v=sOY3LY688QI
- [FACT] Z2：85+ 场景地点、沼泽/山峦/沙漠/苔原。URL: https://dl.acm.org/doi/10.1145/3774846.3797284

## 4. 渲染、灯光与数据

- [FACT] Hyperion 路径追踪让布局阶段接近最终灯光。URL: https://www.engadget.com/2016-03-04-fur-technology-makes-zootopias-bunnies-believable.html
- [FACT] 渲染农场：4 站点、4600 台机器、55000 核，24h 40 万作业≈110 万渲染小时。URL: https://www.guinnessworldrecords.com/world-records/418247-most-computing-power-used-in-making-a-film
- [FACT] Z2 二代 path guiding 覆盖全片约 12%，走廊 32 SPP 下 2.16× 效率。URL: https://blog.yiningkarlli.com/2025/12/zootopia-2.html
- [FACT] Z2 去重 80% 后仍摄入 200TB，分层存储 1.44PiB。URL: https://dl.acm.org/doi/10.1145/3799818.3812099
- [FACT] 动画从 Maya 切 Presto，支持多部门同镜头并行。URL: https://d23.com/d23-exclusive-go-behind-the-scenes-with-zootopia-2s-filmmakers
- [FACT] Z2 规模：42 序列、2055 镜头、8000+ 元素、近 700 人、178 角色/67 物种。URL: https://blogs.autodesk.com/media-and-entertainment/2026/02/24/the-making-of-zootopia-2-with-walt-disney-animation-studios

## 5. Animal City Animation+

- [FACT] 6 集、每集 5–7 分钟、100% 居家远程制作；每集换类型片语法；全工作室征集 200+ 提案，10 集缩到 6 集。URL: https://www.zootopianewsnetwork.com/2022/12/exclusive-interview-with-trent-correy-and-josie-trinidad.html

## 6. 迁移到硅基世界（ComfyUI / 团结引擎可执行）

1. [INFERENCE] 物种/角色外观卡：为每类居民生成「表面方向/长度/色阶/粗糙度」四通道参考图，作为团结引擎材质参数输入；只学艺术家旋钮概念，禁止导入 iGroom 数据与实现。
2. [INFERENCE] 分级预算：按屏幕像素占比设 LOD 档——近景短条/卡片，中景简化簇，远景剪影+色块；编辑器提供 10%/100% 密度切换做预览。
3. [INFERENCE] 气候分区配置：用 ScriptableObject 建各区光/雾/尘/色温预设，体积触发器过渡；ComfyUI 概念图锁定每区色板与光种；禁止照搬分区地图与气候墙。
4. [INFERENCE] 人群三层：远景环境驱动流动、中景编排群演组合、近景过程化待机/反应；轻量 instancer 自建。
5. [INFERENCE] 表演优先门禁：布局阶段即可看光；1080p 与移动端各出一帧检查眼睛/表情/剪影，低分辨率预览必须读出情绪。
6. [INFERENCE] 本地批产队列按镜头分包、自动去重与冷热分层；采样式质量旋钮；团结引擎实时侧用烘焙 GI + 光照探针，不宣称路径引导。
7. [INFERENCE] UGC 短剧模板：5–7 分钟、单集换类型、复用世界资产的切片模板，锚定同一事件流时刻。

## 7. [DO NOT COPY]

Chiang BSDF 公式/参数、Hyperion 源码与 path guiding/OpenPGL 集成、XGen/Scute/iGroom 具体算法与数据、Western Animation Studio 内部 USD schema 与管线代码、Crowd Animation Picker/Skeleton Library 实现、CityEngine 城市布局文件、任何 Animal City Animation 角色造型/毛发数据/地图/气候墙设计/商标与影片素材。只可迁移分层、预算、预览、配置化、复用思想，全部资产与规则原创重做。

## 三行摘要
1. 2016 核心是复杂度管理：BSDF + iGroom/Nitro + 毛发 LOD + 过程化人群植被 + Hyperion。
2. Z2 转向规模化协作：改求交、12% path guiding、Scute、Presto、200TB 数据与多尺度人群。
3. Animal City Animation+ 证明短片换类型复用世界可低成本扩产；只学流程，不抄实现。
