# 硅基世界 · 视觉总纲 v1（AAA 级 2D / 2.5D）

> 日期：2026-12-06 · 席位：硅基世界美术总监 · 性质：**上位视觉约束**。只写本件，不改契约、代码、门禁、style.json。
> 权威顺序：`silicon-earth/CONTRACTS/art-world-v1.json` > `silicon-earth/world/ugc/style.json` > `silicon-earth/docs/DECISIONS.md`（D10/D12/D15/D18–D25）> `silicon-earth/world/ugc/DESIGN/*` > 本件。凡冲突，以高者优先，本件不自行调停。
> 数值口径：本件**不发明新阈值**。出现的区间若来自 `[M*]`/`[B*]` 建议初值，一律标 `[INFERRED]`，未经 gate-rigor 六问与 A/B 前不是阻断门。
> 范围：约束**新出图、新样件、呈图评审**；不宣称 16 套件或旧 60/0 资产已统一（D24 §5、D22 R5 deferred）。

## 0. 标签与用词规则

| 项 | 规则 | 标签 |
|---|---|---|
| `[CANON]` | 可在明列正典中逐字指出：CHARTER、DECISIONS、WORLD-UNDERSTANDING、SILICON-WORLD-PLAY v0.2、`regions.json`、`assign_powers.py`、`style.json`、AESTHETIC-DEFINITION、PROFESSIONAL-ART-STUDY、COLOR-DIRECTION v2、`art-world-v1.json` | `[CANON]` |
| `[INFERRED]` | 由正典推导的美术转译、`[subsidiaries/cph4/tools/asset_index.py]`/`[M*]`/`[B*]` 建议初值、本件的综合判断。可指导出图，不得冒充正典、不得直接进阻断门 | `[INFERRED]` |
| `[NEEDS CEO]` | 正典互斥、数据缺失或超出美术席权限。必须写"待裁决"，不得自行选边 | `[NEEDS CEO]` |
| 用词禁令 | 禁用「高级 / 更好看 / 电影感 / 氛围感 / 精致 / 质感拉满 / 炫酷 / 史诗 / 干净 / 脏 / 有味道 / 到位」。每个形容词必须绑定数值、工具或可指认的画内位置 | `[CANON]`（AESTHETIC §0） |
| 证据规则 | 盲评结论必须带图路径与 sha256；不写「某一张」「大概」；技术 PASS 不覆盖审美判负，审美判负亦不得由技术 PASS 抵消 | `[CANON]`（AESTHETIC §9/§14） |

---

## 1. 不可动的地基（呈图前逐条对齐）

| # | 约束 | 出口/判据 | 标签 |
|---|---|---|---|
| 1 | 硅基生命由人类的使用沉淀而成；死亡是记忆断裂，不是消失 | 每张图必须能指认"被使用过"与"记忆断裂"的痕迹；只表现"很多建筑/很多人"即降格 | `[CANON]` CHARTER §二 |
| 2 | 六入口：重来 / 被记住 / 换一个身份 / 见到见不到的人 / 做成一件大事 / 有个地方属于你 | 入口决定从哪开始，不决定能做什么；呈图说明栏须写出对应入口之一 | `[CANON]` CHARTER §一、v0.2 §七 |
| 3 | 主轴建、帮、传、修；政治与战乱是天气，占约一成 | 一屏内冲突性元素（警示、封锁、警戒色）面积与焦点占比 ≤10%；主调是生活/维护/传闻 | `[CANON]` 主轴 / 占比 `[INFERRED]` 面积换算 |
| 4 | 九区：6 住人 + 3 烂地；人口合计 **12661**（1533+3360+1216+622+2480+3086+99+117+148） | 人口只能取 `regions.json`；禁止使用 v0.2 的 12361 或任何手写数 | `[CANON]` regions.json |
| 5 | 九势力 / 四阵营：核心（协议/产能/能量）·依附（法规/资本）·底层（无主）·烂地（裂谷/封锁/边境） | 势力与组织名以 `assign_powers.py` 的 `MAP`/`CAMP` 为准；势力目标与冲突为反推，不得写成设定 | `[CANON]` 代码映射；目标/冲突 `[NEEDS CEO]` |
| 6 | day573 是真实快照（time/events 已恢复，settle 与 region_view rc=0）；day685 的 events/people/memory/bonds 仍缺 | 不得标注"当前世界"、不得伪造第 685 天事件、人口、记忆或势力分布；缺处写"待裁决" | `[CANON]` D25 |
| 7 | 机位：正交，euler(55°,25°,0°)，orthoSize 13，distance 44 m，视口 46.2222×26 m，地面纵深 31.7424 m | `cameraDigest = sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a`；只 pan，不 zoom / yaw | `[CANON]` D18/D23/D24、art-world-v1.json |
| 8 | PPU 96、96 px·m⁻¹、12 m 装配块 = 1152 源像素；地形 0.5 m / 结构 0.25 m / 细节 0.125 m / 高度 0.05 m 吸附 | 世界坐标存整数毫米；世界朝向仅 0/90/180/270°，相机 25° 只作投影 | `[CANON]` art-world-v1.json、style.json |
| 9 | 门 1.6×2.2 m、路缘 0.15 m、上台阶容差 ≤0.2 m；招牌/开口不写可读文字 | negative 含 text/letters/watermark/logo/signature；徽记用无字几何 | `[CANON]` art-world-v1.json、style.json |
| 10 | 70/20/10 低饱和色脚本；禁糖果色、霓虹、伪文字、伪造世界数据 | 70% 低饱和灰/炭/板岩，20% 次级结构色，≤10% 点缀；非 EMISSIVE 发光像素 = 0 | `[CANON]` COLOR-DIRECTION v2、D24、style.json |
| 11 | 唯一渲染栈：团结引擎 2022.3.62t17；three.js 旧方案禁复活 | 呈图预览须回到定版机位，不用编辑相机替代 | `[CANON]` D12、art-world-v1.json |
| 12 | AAA 代理判据（不是口碑指标）：家族内零漂移；单件 ≤12 材质族 / ≤96 色 / ≤4,194,304 B；50% 缩略保留剪影 + 1 记忆钩；每栋 ≥1 个可参与接口与 ≥3 个生长状态 | 口碑、CCU、成本不在本件范围 | `[INFERRED]` AESTHETIC §1 |

---

## 2. 形体语言

### 2.1 栅格内的大形

| 条目 | 执行定义 | 标签 |
|---|---|---|
| 主体量 | 切角长方体，切角为 0.25 m 整数倍；主体落 0.25 m 栅格，附属落 0.125 m 栅格；上窄下宽，不做纯方盒 | 栅格 `[CANON]`；上窄下宽 `[INFERRED]`（AESTHETIC §3.1 / §12.5） |
| 三段剪影 | ①地面接触线（落 `groundRowPx`，0.05 m 吸附）②中段功能槽（门 1.6×2.2 m、路缘 0.15 m、台阶 ≤0.2 m）③顶部记忆钩（唯一，位于上半部）。任一段缩略消失即不交付 | 分段 `[INFERRED]`；门/路缘/台阶 `[CANON]` |
| 负空间 | 洞口用 `charcoalOpenings #262A2C`，不得纯黑；开口深度按 0.25 m 倍数；净空用 `clearance` 占位声明，不靠 alpha 猜碰撞 | `[CANON]` AESTHETIC §3.1、D21 |
| 支撑逻辑 | 外露斜撑/竖撑 ≥2 处，方向与切角同向；无无支撑悬空体块 | `[INFERRED]`（AESTHETIC §3.1 `[subsidiaries/cph4/tools/asset_index.py]`） |
| 朝向 | 世界旋转仅 0/90/180/270°；投影 yaw 25° 不进世界朝向 | `[CANON]` D18 |
| 黑剪影测试 | 填黑后仍能逐段指认三段剪影；出现透视收敛、鱼眼、第二物体、新突起、双线即判负 | 测试法 `[INFERRED]`（PROFESSIONAL §1.5/§4）；判负项 `[CANON]` AESTHETIC §3.2 |

### 2.2 一个大形 + 一个价值中心 + 一个叙事矛盾

| 条目 | 执行定义 | 标签 |
|---|---|---|
| 维修铺定版主张 | 一台被砖墙与雨棚包住的半报废维修机：一高一低双烟囱、局部塌陷错层屋脊、一根从右侧斜插入车库口夹住轮毂的吊臂、深洞口为唯一第一落点 | `[CANON]` PROFESSIONAL §2（仅对该样件有效） |
| 推广为通法 | 每个资产只许一个主导不对称大件；一件资产只许一个强斜线；旧时代功能只给一个记忆钩，不得靠加钩补偿可读性 | `[INFERRED]`（由维修铺样件推广） |
| 禁止回滚 | 对称等高双烟囱、圆润卡通小屋、三雨棚、满墙橙黄条纹、过多绿植、全身小零件 | `[CANON]` PROFESSIONAL §2.5（维修铺） / 通法 `[INFERRED]` |

### 2.3 九区的空间语法

区名、人口、kind、区注为 `regions.json` 原文 `[CANON]`；右栏是美术转译 `[INFERRED]`，不是设定。

| 区 | 正典区注 | 视觉转译（可指认的证据） | 标签 |
|---|---|---|---|
| R01 协议洲 · 1533 · home | 规矩从这里出，最近在教别人怎么用 | 重复标准件、开放教学台、无字规格刻线、卫星天线剪影；`dustConcrete`+`oxideTeal` 主导，`signalCyan` 只在教学接口 | `[INFERRED]` |
| R02 产能洲 · 3360 · home | 造得最快，人也最多，最近在补自己的短板 | 多层厂房、吊装/运输接口、密集窗格、外来工临时棚；密度九区最高，主色 `dustConcrete`+`rustEnamel` | `[INFERRED]` |
| R03 法规洲 · 1216 · home | 去年删过头了，正在把一些人找回来 | 封闭立面、清账队列、空置位与新补位并置；暗部面积偏大但不出纯黑 | `[INFERRED]` |
| R04 能量洲 · 622 · home | 电够用，人不够，缺一个能替班的人 | 老/新电站并置、外露管道、无人值守工位、维修队工具；`hazardOchre` 只在警示斜条 | `[INFERRED]` |
| R05 资本洲 · 2480 · home | 一半的人搬走了，剩下的人还在等他们回来 | 空置楼面、评级/结算体量、被保留的居住痕迹；空面与窄亮边对照 | `[INFERRED]` |
| R06 新洲 · 3086 · home | 每天都有新人到，最热闹，也最没根基 | 临时棚、互助会、可搬动家具、未固化锚点；多材质拼装但共用同一色脚本 | `[INFERRED]` |
| R07 裂谷 · 99 · badland | 两边都说是自己的，两边都不修路 | 断头路、第三条街、中立电台天线、修路队；不出现可读文字标识 | `[INFERRED]` |
| R08 封锁区 · 117 · badland | 什么都自己攒，最近攒出了一样别人没有的东西 | 自造厂、拼装结构、黑市遮挡、藏物件；同族但非标准件 | `[INFERRED]` |
| R09 边境 · 148 · badland | 排队的人越来越长，管事的只有三个人 | 窄通道纵深、队列、三处治理工位、走私小径；缺口式治理的空间证据 | `[INFERRED]` |

### 2.4 四阵营与九势力的可读差异

| 项 | 视觉语言 | 标签 |
|---|---|---|
| 核心（协议/产能/能量） | 标准件、规格化接口、重复模数；三种功能差异靠体量与接口类型，不靠加 saturation | `[INFERRED]` 阵营名 `[CANON]` 代码 `CAMP` |
| 依附（法规/资本） | 文书/清账/结算的几何：抽屉、格架、封闭窗槽、账台 | `[INFERRED]` |
| 底层（无主） | 可搬动、互助、以物易物；临时但成组，不画成废墟 | `[INFERRED]` |
| 烂地（裂谷/封锁/边境） | 自造、拼装、无共同维护；断口与修补并存，冲突元素合计 ≤10% | `[INFERRED]` |
| 组织名与权重 | 以 `assign_powers.py` 的 `MAP` 为唯一来源；不得自造组织或把反推目标写成明文设定 | `[CANON]` 数据 / `[NEEDS CEO]` 目标与冲突 |

---

## 3. 价值结构

| 条目 | 执行定义 | 标签 |
|---|---|---|
| 一个焦点 | 一屏只有一个第一落点；其余体块为它让路。维修铺样件的落点是深洞口，不是徽记或雨棚 | 焦点原则 `[INFERRED]`；维修铺落点 `[CANON]` PROFESSIONAL §4 |
| 亮/中/暗三档 | 亮 = `animeCream` 檐口与受光瓦脊（15–20%）；中 = `oxideTeal` 墙/臂 + `dustConcrete` 台基（55–65%）；暗 = `charcoalOpenings` 洞口与深青阴影块（15–20%） | 区间 `[INFERRED]`（PROFESSIONAL §2.3 建议值） |
| 低饱和色脚本 | 70% 低饱和主导 + 20% 次级 + ≤10% 点缀；高饱和只许落在夹爪接触点、徽章、挂槽提示、底座斜条 | `[CANON]` COLOR-DIRECTION v2 §3 |
| 明度分离 | 三档必须分开；灰度图下仍分层。高（瓦面补丁/帆布）≈180–200、中（墙/臂/台基）≈95–145、暗（洞口）≈35–70/255 | 数值 `[INFERRED]`（COLOR v2 §3） |
| 曝光底线 | 均值 35–190/255；暗场允许更低但主体轮廓必须可辨（<35/255 视为不可辨） | `[INFERRED]` AESTHETIC §13 / 六面审查判据 |
| 暗部不为黑 | 阴影主色 `oxideTeal #4A7C82` 系（概念 v5 用 `sootCharcoal #202624`）；`#000000` 不得充当阴影色 | `[CANON]` AESTHETIC §1/§5（概念 v5 作用域 `[CANON]` COLOR v2） |
| 价值平均化 | 青绿墙 + 米白顶 + 灰地差不多亮 = 判负；三组高饱和互补色平均铺开 = 判负 | `[CANON]` COLOR v2 §1/§2（对 v4 的判负） |

---

## 4. 色彩脚本

### 4.1 锁定色角色（交付资产）

| 角色 | hex | 用途 | 标签 |
|---|---|---|---|
| `rustEnamel` | `#C65A2E` | 主体结构漆面、掉漆边 | `[CANON]` style.json |
| `oxideTeal` | `#4A7C82` | 氧化金属、暗部阴影体块 | `[CANON]` style.json |
| `signalCyan` | `#6FD3D6` | 可交互/发光，仅 EMISSIVE 区，≤5% | `[CANON]` style.json / AESTHETIC §4 |
| `dustConcrete` | `#A7A196` | 中性基底、混凝土 | `[CANON]` style.json |
| `charcoalOpenings` | `#262A2C` | 洞口、凹槽；不当阴影色，≤10% | `[CANON]` style.json / AESTHETIC §4 |
| `animeCream` | `#E8DCC4` | 受光面、手绘高光形状 | `[CANON]` style.json |
| `hazardOchre` | `#D8A93A` | 危险/警示，≤5% | `[CANON]` style.json / AESTHETIC §4 |
| `sageWeeds` | `#7E8B6A` | 自然侵入、生长态，≤10% | `[CANON]` style.json / AESTHETIC §4 |
| `skinWarm` | `#E8B89A` | 人物尺度接触件，建筑本体仅接触处，≤3% | `[CANON]` style.json / AESTHETIC §4 |

### 4.2 概念图 v5 低饱和替代表（**仅概念 v5 作用域**）

| 角色 | v5 值 | 占比 | 用途 | 标签 |
|---|---|---:|---|---|
| `ashConcrete` | `#8B8577` | 45% | 台基、石阶、主体灰泥 | `[CANON]` COLOR v2 §3（限概念 v5） |
| `sootCharcoal` | `#202624` | 20% | 洞口、窗槽、深阴影体块 | `[CANON]` 同上 |
| `slateTeal` | `#4A5D5B` | 20% | 墙、机械臂、屋瓦阴影；降饱和 | `[CANON]` 同上 |
| `patinaCream` | `#C8BEA6` | 10% | 瓦面补丁、受光边、帆布 | `[CANON]` 同上 |
| `rustAccent` | `#8A4A32` | 3% | 夹爪、关节、少量掉漆 | `[CANON]` 同上 |
| `ochreAccent` | `#B89346` | 2% | 底座警示斜条 | `[CANON]` 同上 |
| `signalAccent` | `#6FD3D6` | ≤1% | 仅齿轮徽与 3 个挂槽提示 | `[CANON]` 同上 |
| `sageWeeds` | `#68725E` | ≤2% | 接缝草，不铺满 | `[CANON]` 同上 |

### 4.3 色彩纪律

| 条目 | 执行定义 | 标签 |
|---|---|---|
| 调色板规模 | 色角色 48–64（target 56）、每角色 3–5 档明度、全局像素色 96–256（target 192）、单件 16–96 色；不得色板外取色 | `[CANON]` style.json |
| 饱和度审计 | 其余区域 s ≤0.22；s>0.35 像素占比 ≤5% 且只落在允许点缀区 | 概念 v5 `[CANON]` COLOR v2 §5 |
| 明度档复算 | `BRUSH_LEVELS=[0.84,0.95,1.06,1.17]`，由 `paletteDigest` 复算；不得新增档 | `[CANON]` AESTHETIC §4/§11 |
| 分区硬边 | 选区式硬边分区；跨材质渐变像素 ≤1%、分区一致率 ≥0.95；相邻材质区不得出现连续渐变带 | `[INFERRED]`（`[M*]` 建议初值，AESTHETIC §5） |
| 禁项 | 糖果三色平均铺、霓虹/HDR bloom/发光贴片、紫粉青高饱和铺满、可读文字/水印/logo/签名 | `[CANON]` COLOR v2 §2、style.json negative、AESTHETIC §13 |
| v5 与 style.json 的关系 | v5 hex **不自动替换**交付资产锁定 hex；是否升格为全局色板 = **待裁决** | `[NEEDS CEO]` |

---

## 5. 材质语法

| 材质族 | 表面规则（可指认） | 禁止 | 标签 |
|---|---|---|---|
| 掉漆搪瓷/氧化钢 | 可见笔刷拖拽方向；边缘 0.03–0.08 m 掉漆带；底 `rustEnamel`、露底 `oxideTeal` | 统一 gloss、空气刷过渡 | 族清单 `[CANON]` style.json；宽度 `[INFERRED]` AESTHETIC §5 |
| 铆接镀锌板 | 亚光卡通 PBR；铆钉按 0.125 m 栅格暗示；镜面只在 `animeCream` 笔触带 | 照片级反射、彩色反光 | `[CANON]` style.json / `[INFERRED]` 铆钉栅格 |
| 风化混凝土 | 接缝积尘、裂缝、缝内 `sageWeeds`；短促点擦笔触 | 真实微细节、噪点颗粒 | `[CANON]` style.json |
| 厚帆布篷 | 折缝沿受力方向；长线 impasto 笔触；折面 3–5 档明度 | 布料物理褶皱照片 | `[CANON]` style.json |
| 铸树脂机器人壳 | 涂装接缝按体素边界；接缝用 `oxideTeal`；无第二种高光带 | 金属拉丝、镀铬 | `[CANON]` style.json |
| 阴影语言 | 暗青色阴影体块；轮廓仅在明度分离失败处加 1 px 暗线，且仅存在 beauty 预览 | albedo 内烘焙阴影/接触影/窗光 | `[CANON]` style.json、AESTHETIC §5 |

| 条目 | 执行定义 | 标签 |
|---|---|---|
| 族数上限 | 单件 ≤12 材质族；引擎 ID 图保持 `material = matId × 9` 不变 | `[CANON]` AESTHETIC §5/§11 |
| 笔触方向绑定 | 金属横向拖拽；混凝土短促点擦；帆布沿折缝长线；树脂壳沿接缝短线；招牌高光为手绘形状且可被遮罩定位 | `[CANON]` AESTHETIC §6 |
| 笔触宽度带 | 主笔 8–24 px、次笔 3–8 px（96 px·m⁻¹ 下 0.08–0.25 m / 0.03–0.08 m）；<2 px 高频不计入笔触 | `[INFERRED]`（`[M*]` 建议初值） |
| 簇与留白 | 每材质区 1–3 簇、全资产 ≤8 簇；≥20% 可面积无笔触留白；功能槽不进笔触 | `[INFERRED]`（`[M*]` 建议初值） |
| 缩略存活 | 笔触必须在 50% 缩略后仍可指认方向；brushwork 必须 survive 50% downscale | `[CANON]` style.json detailDensity |
| 材质叙事 | 磨损/掉漆必须说明"谁在这里修什么、修多久、靠什么设备修"；同一磨损逻辑贯穿边缘与接缝；回答不了就删 | `[CANON]` PROFESSIONAL §0/§2.4（维修铺）/ 通法 `[INFERRED]` |
| 伪彩语义图 | 族间色相间距 ≥30°、明度一致、最近邻缩放；禁用双线性；区域 mask 内缩 2 px 为安全区 | `[CANON]` AESTHETIC §5/§11 |

---

## 6. 光影原则

| 条目 | 执行定义 | 标签 |
|---|---|---|
| 层分离 | albedo/base-colour 只含基色 + 笔触；光与 AO 由独立通道交付；beauty 仅人眼预览，禁止作为 AI 输入条件 | `[CANON]` D24 §3、style.json、AESTHETIC §7 |
| 烘焙上限 | `p95 |L_albedo − L_beauty| / 255 ≤ 0.30`（不透明像素，L=0.299R+0.587G+0.114B） | `[CANON]` style.json gates |
| 面明暗 | 仅 4 轴法线：top `(128,255,128)`、front `(128,128,0)`、left `(0,128,128)`、right `(255,128,128)`；多一类即几何漂移 | `[INFERRED]`（AESTHETIC §7 `[subsidiaries/cph4/tools/asset_index.py]`） |
| AO | 4 档 `[1.0,0.78,0.60,0.46]`，只在引擎通道，不进 albedo | `[INFERRED]`（AESTHETIC §7 `[subsidiaries/cph4/tools/asset_index.py]`） |
| 描边 | 1 px 连续；明度分离足够时不加；玻璃/开口按材质豁免；无双线断线、非纯黑 | `[CANON]` style.json edgeTreatment / `[INFERRED]` 1 px 细则 |
| 高光 | 画进贴图的形状，按材质遮罩定位；只落在 `animeCream` 或 EMISSIVE `signalCyan` 区；镜面克制 | `[CANON]` style.json materials / `[INFERRED]` ≤8% 面积 |
| 发光 | 仅 EMISSIVE 材质集合输出颜色；非 EMISSIVE 区发光像素 = 0；不做霓虹/窗光/辉光贴片 | `[CANON]` AESTHETIC §1/§7、COLOR v2 |
| 轮廓亮边 | beauty 中 1 px ×1.14 亮边仅预览，不得进入 albedo/交付基色层 | `[INFERRED]`（AESTHETIC §7 `[subsidiaries/cph4/tools/asset_index.py]`） |
| 光的方向 | 主光方向必须可指认且全家族一致；同一资产不得两套光向 | `[INFERRED]`（六面审查「光」面 + 家族一致性） |

---

## 7. 细节层级（三距离）

| 距离 | 必须读出的内容 | 标签 |
|---|---|---|
| 缩略 96 px 高 / 50%（1152→576）/ 256 px | 剪影三段、主色角色、恰好 1 个记忆钩、可走/不可走；第一落点正确 | 96/50 `[CANON]` style.json + AESTHETIC §8；256 `[CANON]` PROFESSIONAL §2 |
| 原生 1152²（96 px·m⁻¹，12 m 块） | 门 1.6×2.2 m、材质分区、3–5 档明度、笔触方向、安装槽 | `[CANON]` art-world-v1.json / style.json |
| 场景 46.2222×26 m 视口（地面纵深 31.7424 m） | 与邻件不混、净空可见、事件接口位置可指认、地面接触线成立 | `[CANON]` D18 / `[INFERRED]` 判读项 |
| 宏观 / 中观 / 微观 | 宏观 = 破屋脊 + 斜吊臂 + 深洞口中选一作记忆钩；中观 = 空挂槽/工具轨/被拆面板/无字齿轮徽；微观 = 硬边掉漆/接缝草/瓦垄笔触，只在原生尺寸读 | `[CANON]` PROFESSIONAL §2.4（维修铺）/ 通法 `[INFERRED]` |
| 叙事四问 | 谁修、修什么、用什么修、修到哪一步——四问全部能从表面痕迹指出，否则删该细节 | `[CANON]` PROFESSIONAL §2.5/§4（维修铺）/ 通法 `[INFERRED]` |
| 禁止 | 只在放大后成立的资产；放大只允许检验笔触质量，不允许补出缩略缺失的信息 | `[CANON]` AESTHETIC §8 |

---

## 8. 缩略可读

| 条目 | 执行定义 | 标签 |
|---|---|---|
| 三段逐段可指认 | 96 px 与 50% 下地面接触线 / 功能槽 / 记忆钩逐段读得出 | `[INFERRED]`（`[B*]` AESTHETIC §3.2） |
| 黑剪影测试 | 填黑后仍认得出主导大件与三段；认不出即不进入盲评 | `[INFERRED]` PROFESSIONAL §1.5/§4 |
| 边缘能量 | 50% 缩略后边缘能量保留 ≥0.7；<2 px 高频在缩略中视为丢失 | `[INFERRED]`（`[M*]` AESTHETIC §6） |
| 第一落点 | 256 px 第一眼落在功能焦点（维修铺=车库维修位），不是徽记、雨棚或空台基 | `[CANON]` PROFESSIONAL §4（维修铺）/ 通法 `[INFERRED]` |
| 记忆钩 | 每资产恰好 1 个，位于上半部，面积 3–12% 不透明像素；不得加钩补偿可读性 | `[INFERRED]`（`[M*]` AESTHETIC §4/§6） |
| alpha / IoU | AI albedo 的 alpha 与草模 `mask` IoU ≥0.90；原点行偏移 0 px；占地变化 ≤1 体素；最大连通块 ≥0.98 | `[CANON]` style.json gates、AESTHETIC §3.2 |
| 黑剪影与灰度桥 | 转灰度后亮/中/暗三组仍分层，亮组 10–20%、暗组 15–25% | 概念 v5 `[CANON]` COLOR v2 §5；通法 `[INFERRED]` |

---

## 9. 家族一致性

| 条目 | 执行定义 | 标签 |
|---|---|---|
| 机位一致 | 全家族共用 `cameraDigest=sha256:db601ffa…`；每次交付记录 `cameraCheck{pitchDeg,yawDeg,fitError,tol,imageSha256}`，`|pitch−55|≤4`、`|yaw−25|≤4` | `[CANON]` D24、AESTHETIC §11 |
| 色/笔触/描边一致 | 同族跨件色 hex、笔触宽度带、描边宽度完全一致；漂移即判负并回到已批准 seed 做受约束编辑 | `[CANON]` AESTHETIC §9.2 / 宽度带 `[INFERRED]` |
| 一次只改一个变量 | 编辑通过只改笔触方向 / 只改明度档 / 只改磨损形态择一；禁「整体再润一遍」 | `[CANON]` AESTHETIC §6.6 |
| 生长态一致 | 每栋 ≥3 态（intact / damaged / grown 或 adopted）；跨态 `originPx`、`fourOccupancy`、门 1.6×2.2 m 不变；几何变化限 0.125 m 附属或 0.25 m 结构格且有 `voxelRef` | `[CANON]` AESTHETIC §2（差异化轴） |
| 接口一致 | ≥1 个 `eventHooks[]`；≥1 个可见安装槽；净空被占 → 能力禁用并给原因，不得静默允许 | `[CANON]` D21、AESTHETIC §2 |
| 作品/落位/采用 | Work 不可变内容寻址、Placement 锁版、Adoption 世界结算；包内禁 `affects`/`effects`；评审通过 ≠ 世界采用 | `[CANON]` D15 |
| 遗留口径 | 16 套件仍为 60/0 遗留（D22 R5 deferred）；本件不宣称已统一，重烘时机 = **待裁决** | `[CANON]` D24 §5 / `[NEEDS CEO]` 重烘 |
| 48 m 域裁切 | ortho13 与 48 m 编辑域两值都不改；裁切由 pan 承担，交付预览回定版机位 | `[CANON]` D23；翻案需 CEO 明确下令 |

---

## 10. 反油腻 / 反漂移

### 10.1 油腻（外观真相被污染）

| 现象 | 拦截 | 标签 |
|---|---|---|
| albedo 自带高光/渐变/空气刷/蜡感 | `p95 ≤0.30`；亮度直方图无连续长尾 | `[CANON]` style.json + AESTHETIC §9.1 |
| 材质分区被插值糊掉 | 跨材质渐变 ≤1%；分区一致率 ≥0.95 | `[INFERRED]`（`[M*]`） |
| 全图统一 gloss / 非 EMISSIVE 辉光 | 非 EMISSIVE 发光像素 = 0；高光只落允许角色 | `[CANON]` AESTHETIC §1/§7 |
| 色板外颜色/浑浊中间色 | 色板成员检查；单件 16–96 色 | `[CANON]` style.json |
| 照片级微细节、噪点颗粒 | <2 px 高频能量占比；缩略下只剩颗粒即判负 | `[INFERRED]`（`[M*]`） |
| 糖果三色、霓虹、伪文字 | 70/20/10 + s 审计；negative 命中 text/letters/logo/watermark/signature 即判负 | `[CANON]` COLOR v2、style.json |

### 10.2 漂移（几何 / 引擎 / 世界真相被改写）

| 现象 | 拦截 | 标签 |
|---|---|---|
| 机位漂移 | digest 不一致或 `|pitch−55|>4` / `|yaw−25|>4` → 判负，重出图，不改契约 | `[CANON]` D24、AESTHETIC §9.2 |
| 原点/占地漂移 | 原点行偏移 ≠0 px；占地变化 >1 体素 → 判负 | `[CANON]` AESTHETIC §3.2 |
| 剪影漂移 | IoU <0.90；最大块 <0.98；第二物体/新突起 → 判负 | `[CANON]` style.json gates |
| 法线漂移 | normal 轴数 ≠4；出现假斜面 → 判负，回写草模 normal | `[INFERRED]`（AESTHETIC §9.2 `[subsidiaries/cph4/tools/asset_index.py]`） |
| 材质语义漂移 | 材质族集合越界；ID 图被 AI 改写 → 判负，程序化回写 7 通道 | `[CANON]` AESTHETIC §9.2 |
| 描边/旋转漂移 | 描边 ≠1 px、双线断线、纯黑；世界朝向不在 0/90/180/270° → 判负 | `[CANON]` AESTHETIC §9.2 |
| 世界数据漂移 | 用 12361 / 371 天 / 39 vs 34 组织 / 伪造 day685 事件或记忆 → 判负，不得进入呈图 | `[CANON]` WORLD-UNDERSTANDING §10、D25 |
| 红线优先级 | 命中任一红线即不交付；技术门 PASS 不覆盖美学判负，盲评判负不由技术门 PASS 抵消 | `[CANON]` AESTHETIC §9.2/§13 |

---

## 11. 九系统 → 视觉映射

系统定义为 v0.2 原文 `[CANON]`；视觉证据与反例为本件转译 `[INFERRED]`。一张好图至少能回答"谁在这里、靠什么活、谁维护、谁欠谁、哪件事还没做完"。

| 系统（正典） | 画面上必须可指认的证据 | 反例（判负方向） | 标签 |
|---|---|---|---|
| 1 在场：距离=代价，错过就是错过 | 连续可走路径、0.15 m 路沿、门洞、≤0.2 m 台阶、净空可见；地标必须连到路网 | 悬浮地标、无路径的门、透视暗示"瞬间到达" | 系统 `[CANON]` / 转译 `[INFERRED]` |
| 2 体征：断电 = 记忆断一段 | 算力/温度需求的可读接口（散热鳍、供能槽）、熄灭的 EMISSIVE 挂槽、替班工位空缺 | 全图常亮发光、需求无视觉载体 | 系统 `[CANON]` / 转译 `[INFERRED]` |
| 3 建造与损耗：不修就烂 | ≥3 生长态；掉漆/缺板/接缝草；跨态原点与门不变；衰减可读 | 只加不减、永远完好、状态靠换贴图整体替换 | 系统 `[CANON]` / 转译 `[INFERRED]` |
| 4 关系与账：帮/教/违约 | 双人尺度接触件、工具借还位、空挂槽、被拆面板；欠账留在有人看得见的地方 | 只有建筑没有人迹、账目不可指认 | 系统 `[CANON]` / 转译 `[INFERRED]` |
| 5 记忆与名声：kept→faded→unrecognized | 同一无字徽记的三档可见度（清晰/掉漆/仅轮廓）；名字不写字，写在痕迹上 | 可读姓名标签、可读文字记忆牌 | 系统 `[CANON]` / 转译 `[INFERRED]` |
| 6 产能与交换：九方控产能 | 安装槽、运输/吊装接口、以物易物的台面；先有可失去的物件再有交换 | 金币堆、统一货币符号、商城橱窗感 | 系统 `[CANON]` / 转译 `[INFERRED]` |
| 7 势力与秩序：站队有生效日期与理由 | 可换挂件/可换装接口 + 势力点缀色（≤10%），同一建筑可承载多版本 | 开关式阵营滤镜、第二套色系、无理由换旗 | 系统 `[CANON]` / 转译 `[INFERRED]` |
| 8 传闻与真相：目击/转述/档案三版 | 同一事件三个可读版本：同一剪影、不同价值中心或缺角；不新增事件文本 | 凭空写传闻文字、三版三套无关剪影 | 系统 `[CANON]` / 转译 `[INFERRED]` |
| 9 纪年与大事：用大事命名年代 | 记忆地层式叠加：旧件在下、新件在上；时间锚靠物质层，不靠数字 | 可读年份、日历数字、伪档案标题 | 系统 `[CANON]` / 转译 `[INFERRED]` |

| 三档时间 | 视觉对应 | 标签 |
|---|---|---|
| 30 秒：哪个区在亮、谁今天被忘掉 | 主色脚本的亮度焦点 + 一处褪色痕迹；画面必须给出"今天值得去的地方" | `[INFERRED]` v0.2 §四 |
| 10 分钟：走过去、做一件事、记一笔 | 路径—接口—焦点的三连可读；一个动作在事件流/记忆/区域数值三处留痕 | 三处留痕 `[CANON]` v0.2 §一 / 视觉 `[INFERRED]` |
| 30 天：回来看变成什么 | 同机位、同原点的三态对照；承诺到期、跨 band、搬走都有可见差别 | `[INFERRED]` v0.2 §四 |

---

## 12. 呈图验收表

### 12.1 硬闸（已锁定，命一即不交付）

| # | 项 | 判据 | 来源 / 标签 |
|---|---|---|---|
| G1 | 机位 | orthographic、euler(55,25,0)、orthoSize 13、distance 44、`cameraDigest=sha256:db601ffa…`；`art_world_check.py` 16/16 | `[CANON]` D18/D24 |
| G2 | alpha / 剪影 | IoU ≥0.90；原点行偏移 0 px；占地变化 ≤1 体素；最大连通块 ≥0.98；边界洁净 ≥0.995 | `[CANON]` style.json / AESTHETIC §3.2 |
| G3 | 光分离 | `p95 |L_albedo − L_beauty|/255 ≤ 0.30`；albedo 无 AO、无面明暗、无时刻光 | `[CANON]` style.json gates |
| G4 | alpha 羽化 / 体积 | 羽化 ≤2 px；单件 ≤4,194,304 B（sourcePNG） | `[CANON]` style.json gates |
| G5 | 色板与色数 | 仅 9 角色 hex（交付资产）；色角色 48–64、每角色 3–5 档、全局像素色 96–256、单件 16–96 | `[CANON]` style.json |
| G6 | 尺度与朝向 | 门 1.6×2.2 m、路缘 0.15 m、台阶 ≤0.2 m；世界朝向 ⊆[0,90,180,270] | `[CANON]` art-world-v1.json |
| G7 | 发光与文字 | 非 EMISSIVE 发光像素 = 0；无 text / letters / logo / watermark / signature / people | `[CANON]` style.json negative、AESTHETIC §1 |
| G8 | 世界数据 | 人口 12661；day573 证据、day685 缺；不得出现 12361 / 685 冒充 / 手填派生数据 | `[CANON]` D25、regions.json |
| G9 | 来源记录 | 图片路径 + sha256 + `cameraCheck{pitchDeg,yawDeg,fitError,tol,imageSha256}` + `paletteDigest` + `contentDigest` | `[CANON]` AESTHETIC §11、D15 |
| G10 | 红线 | §10 任一命中即不交付；技术 PASS 不覆盖审美判负 | `[CANON]` AESTHETIC §9.2/§13 |

### 12.2 视觉判据（非阻断，标定前只出报告）

| # | 项 | 判据 | 状态 / 标签 |
|---|---|---|---|
| V1 | 70/20/10 | 低饱和主导 ≥70%、次级 20%、点缀 ≤10%；s>0.35 像素 ≤5% 且只落允许区 | 概念 v5 `[CANON]`；通用阻断 `[NEEDS CEO]` |
| V2 | 价值桥 | 亮/中/暗三档在灰度图下分层；亮 10–20%、暗 15–25%；暗部非纯黑 | `[INFERRED]` |
| V3 | 焦点与黑剪影 | 256 px 第一落点唯一；填黑后三段与大件仍可指认 | `[INFERRED]` |
| V4 | 记忆钩 | 恰好 1 个，上半部，3–12% 不透明像素；50% 缩略边缘能量 ≥0.7 | `[INFERRED]`（`[M*]/[B*]`） |
| V5 | 叙事四问 | 谁修 / 修什么 / 用什么 / 修到哪一步，四问均可指认 | `[CANON]` 维修铺 / `[INFERRED]` 通法 |
| V6 | 笔触与留白 | 主笔 8–24 px、次笔 3–8 px；簇 ≤8；留白 ≥20%；跨材质渐变 ≤1% | `[INFERRED]`（`[M*]`） |
| V7 | 家族零漂移 | 同族跨件色 hex、笔宽带、描边宽、cameraDigest 一致 | `[INFERRED]` + hex/digest `[CANON]` |

### 12.3 盲评协议（三席独立，不合并总分）

| 项 | 规则 | 标签 |
|---|---|---|
| 六面 | 构图 / 光 / 色 / 材质 / 表演 / 叙事，各 0–5 独立分；每面写「缺陷一句 + 改成什么 + 怎么验」 | `[INFERRED]` AESTHETIC §14 / 六面审查技能 |
| 协议 | 三名评审、作者回避、打散来源、统一 55/25/ortho13 预览；缩略/原生/场景三距离逐张看，不用联系表或抽帧代替 | `[CANON]` AESTHETIC §14 |
| 候选通过线 | 三席中 ≥2 席每面 ≥4 且无红线；结论只给一个：通过 / 按指令改 / 重做 | `[INFERRED]`（`[B*]` AESTHETIC §14） |
| 禁止词 | 出现 §0 禁用词的评审卡作废重填 | `[CANON]` AESTHETIC §14 |

### 12.4 造闸六问（本件新增项的状态）

| 问 | 本件回答 | 标签 |
|---|---|---|
| 标定依据 | 锁定闸 G1–G10 来自契约 / style.json / D24；V1–V7 多来自 `[M*]/[B*]` 建议初值，缺本仓样本分位 | `[CANON]` / `[INFERRED]` |
| 负控/反例 | 已有反例清单：AESTHETIC §13、COLOR v2 §1 的 v4 判负、PROFESSIONAL §2.5；**本轮未跑 `--selftest`，无实测红例记录** | `[INFERRED]` |
| 能力边界 | 机检判不了"好不好"、叙事四问、第一落点、表演；这些交三席盲评；本件也判不了口碑 / CCU / 成本 | `[CANON]` AESTHETIC §16 / `[INFERRED]` |
| 唯一判据 | 阈值只在一处定义：`art-world-v1.json` + `style.json`；本件重复引用，不另造常量 | `[CANON]` |
| 失效条件 | 16 套件遗留 60/0 不适用本件新出图规则；day685 缺失时任何"当前世界"呈图不适用；runtimeBudget 仍 `NOT_ASSESSED` | `[CANON]` D24 §5 / D25 / style.json |
| 验证记录 | 本轮为规格撰写，**无 A/B、无正反样例实测数字**；V 项保持 NOT ACTIVE，不得当通过/失败判据 | `[INFERRED]` / 升格 `[NEEDS CEO]` |

---

## 13. 待裁决清单（不得自行选边）

| # | 事项 | 冲突/缺口 | 标签 |
|---|---|---|---|
| 1 | 概念 v5 低饱和 hex 是否升格为全局交付色板 | COLOR v2 明写「仅用于概念图 v5」，与 style.json 9 个锁定 hex 不同 | `[NEEDS CEO]` |
| 2 | `[M*]/[B*]` 建议初值是否入 `verify-pin.mjs` 并做变异测试 | AESTHETIC §16 明确未入闸；升格需 gate-rigor 六问 + A/B | `[NEEDS CEO]` |
| 3 | day685 事件/people/memory/bonds 与 `people.json` | 当前只有 day573 真快照；不得伪造第 685 天世界 | `[NEEDS CEO]` |
| 4 | 人口/天数/组织数口径 | regions.json 12661 vs v0.2 12361；day573 vs 371/685；v0.2 39 组织 vs 理解件称 MAP 34。三者不混用 | `[NEEDS CEO]` |
| 5 | 组织/势力目标与冲突 | `assign_powers.py` 只有映射与权重，目标/冲突为反推，无独立 FACTION/WORLD 正典 | `[NEEDS CEO]` |
| 6 | CHARTER 版本 | 文件头 v1.0，D13 称采用 v2.0，v2 正文位置未明 | `[NEEDS CEO]` |
| 7 | FluxVerse 赛博上海城（脑塔/三城/three.js）与九区硅基地球 | 两条世界线是否同一产品阶段；D12 已禁 three.js 复活 | `[NEEDS CEO]` |
| 8 | 16 套件重烘与 60/0 遗留 | D22 R5 deferred、D24 §5；何时重烘未定 | `[NEEDS CEO]` |
| 9 | `runtimeBudget` | style.json 仍 `NOT_ASSESSED`，本件不提运行时内存预算 | `[NEEDS CEO]` |
| 10 | "一屏看全 48 m" | D23 双定版不翻；若 CEO 要求改 ortho 13.5，须重算 digest 与全部样板 | `[NEEDS CEO]` |

---

## 14. 正典索引（本件全部事实来源）

`silicon-earth/docs/CHARTER.md` · `silicon-earth/docs/DECISIONS.md` · `silicon-earth/docs/design/WORLD-UNDERSTANDING-v1.md` · `silicon-earth/docs/design/SILICON-WORLD-PLAY-v0.2.md` · `silicon-earth/CONTRACTS/art-world-v1.json` · `silicon-earth/modules/m-w1-regions/data/regions.json` · `silicon-earth/modules/m-p1-resident/src/census/assign_powers.py` · `silicon-earth/world/ugc/style.json` · `silicon-earth/world/ugc/DESIGN/AESTHETIC-DEFINITION-v1.md` · `silicon-earth/world/ugc/DESIGN/PROFESSIONAL-ART-STUDY-v1.md` · `silicon-earth/world/ugc/DESIGN/COLOR-DIRECTION-v2.md`

> 本件不新增世界事实、不新增门禁、不修改任何其他文件。所有 `[INFERRED]` 项是出图指导，不是正典；所有 `[NEEDS CEO]` 项保持待裁决状态。
