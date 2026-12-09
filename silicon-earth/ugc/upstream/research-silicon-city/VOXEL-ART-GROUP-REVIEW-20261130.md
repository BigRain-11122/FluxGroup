# 体素美术管线 · 专家团群审报告

> 日期：2026-11-30 · 对象：`E:\Flux\demo-voxel-art\`（v1.2）+ 正典 `VOXEL-ART-PIPELINE-v1.md`
> 程序：五席独立代理并行审代码 → 导演席汇总判分 → 当窗整改 P0/P1 → 机检复核。
> 口径：所有问题带证据（path:line）；只读评审不改文件；整改由导演席统一落。

---

## 一、专家团构成

| 席位 | 角色 | 依据 |
|---|---|---|
| 渲染管线席 | three.js 正确性 / 网格 / AO / 后处理 | 独立代理，读 5 个核心文件 + 机检报告 |
| 性能规模席 | 预算 / 合批 / GC / 阴影 / 放大 10 倍 | 独立代理，复算 draw 结构 + 跑 smoke |
| 程序化生成席 | 确定性 / 限色板 / 极端参数 / 同质化 | 独立代理，跑 smoke + 极端参数实测 |
| 特效物理席 | 物理积分 / 生命周期 / 交互误触 | 独立代理，静态审查 + 数值模拟 |
| 工程化许可席 | 离线 / 许可 / 依赖锁定 / 自证 | 独立代理（context-min） |
| 技能面 | 资产管线（create-game-assets）+ 着色器（shader-programming） | 已激活并用于评审口径 |
| 导演席 | 视觉终审 / 判分 / 整改裁决 | 本会话 |

---

## 二、各席结论

### 2.1 渲染管线席：REVISE（无阻断）

已核通过：面方向/缠绕/法线一致；mask 键含「色 + 四角 AO + dir」不会误合并；越界取样落 padding；空网格安全；`renderPass.camera` 切换有效；调色板 sRGB→linear 正确。

P1：
1. **五色律只对青/金/白成立**：红/品红亮度恒低于 bloom 阈值（`litRed` lum×1.9 = 0.59 < 0.85），警示灯无辉光；且 emissive 被顶点 AO 压暗（凹窗 AO=0.52 时青灯也熄灭）。
2. bloom 强度与 TOD 解绑：按 `N` 切夜景后强度不变。
3. 三条发光路径增益不一致：体素 ×1.9 / 碎片 ×1.35 / 数据流与冲击波 ×1.0。

P2：`toneMapped:false` 在 NoToneMapping 链里是死参数；`EffectPass` 相机不随正交切换；`Uint8Array` 存色索引（>255 色会串色）；`del()` 不回收 bounds；玻璃仍投影；颗粒在 FXAA 前会被抹平。

### 2.2 性能规模席：REVISE

当前合规（259 draw / 76.5k 渲染三角），但**draw 随资产线性、无上界**：
- 现状：角色 71 draw（30%）、道具 64（27%）、载具 34、楼 28、树 26。
- ×10 资产 ≈ 2.25k draw，超 300 约 7.5×；**LOD 只削三角，救不了 draw**。
- 解法：每材质类 BatchedMesh（r187 内置）+ 同名变体 InstancedMesh + 楼群按 32m 分块冻结（预估 150–180 draw）。
- 其它：`preserveDrawingBuffer` 常开、dpr≤2 + HalfFloat 带宽；爆破整栋重网格 15–19ms（合批后 130k 一次 = 111ms + 27MB 垃圾）；每帧无谓上传（0 粒子仍传）；meshGrid 每面 5 个数组（≈207B/体素）；阴影全开但阴影相机 ±34 覆盖不到远端楼；point size 180 → 过绘；bloom levels=8 → 16 pass。

### 2.3 程序化生成席：REVISE

P0（已整改）：
- **限色板 53 色 > 正典 44**，且 `litWarm/litCool` 非五色律、却占窗光权重 11/14。
- **极端参数穿地/越界**：`floors=1` 时体块段反向（minY=-6）；`w=8` 时塔楼 `tx=-1` 悬挑；`w<13` 时板缝落到楼外。

P1（多数已整改）：
- 薄体块（d=2）开窗写到对面墙；霓虹未按楼高收口会浮空；**树冠循环中心未含 ox/oz，单侧被削平**；锥筒实为锤形；载具四类尺寸硬编码（同 kind 同构）。

P2：板缝与窗列重叠；长椅靠背孤立柱；角色材质集不一致（citizen 含 glossy）；地面 4 层实心占 49% 体素；`cfg` 参数存在即消耗 rnd。

### 2.4 特效物理席：REVISE（P0 无）

P1（已整改）：
1. 落地摩擦按帧而非按 dt（同初速滑行距离 30/60/144fps 差 4.7×）。
2. 落地基准写死 1.0，车行道面仅 0.5 → 碎片悬浮；淡出期 half 用常量 s 会抬升。
3. `pointerup` 不判 button、无 pointercancel、canvas 无 touch-action → 右键爆破/触摸卡死。
4. `keydown` 无 repeat/isComposing/修饰键守卫 → 长按连续爆破。
5. 统计不复算：carve/rebuild 后 HUD 与机检仍报初始体素数。
6. 每次爆破全量重建 voxCache + 整栋重网格（30–50ms 卡顿）。
7. 加性火花 + 180px 点上限的过绘风险。

P2：点大小不随深度衰减；burst 有放回抽样（同位碎片 z-fighting）；shock 池满抢正在播放的环；setRate 延后一帧；`?feed=` 仅识别 `'0'`；`__voxelQA.burst(越界)` 抛错；demo interval 无清理。

### 2.5 工程化许可席：REVISE

- 离线：**通过**（importmap 全指 `./vendor/*`，无 CDN/fetch）。
- 许可：**缺口**（vendor 只有行内 SPDX，无 LICENSE 文件；`pass.js` 无头）。
- 依赖：**无 package.json/锁**，three 版本不可知。
- 机检：checks 全 true、errors 0，但有一条 `PCFSoftShadowMap has been removed` 告警 → 版本漂移已实际发生。

---

## 三、当窗整改（已完成，可复核）

| # | 整改 | 证据 |
|---|---|---|
| 1 | 色板收敛到 **44 色**；删除非五色律的 litWarm/litCool，窗光改用金/白/青 | `src/palette.js`（计数 44） |
| 2 | 发光面**不再乘 AO**；发光类按颜色自适应 HDR 增益（红/品红也能过 bloom） | `src/voxel.js`、`src/voxel-three.js` |
| 3 | bloom 强度随 TOD 切换（日 0.4 / 昏 0.6 / 夜 0.82）；数据流 ×1.6、冲击波 ×2.0 | `main.js`、`src/fx/trails.js`、`shock.js` |
| 4 | 建筑参数下限 + 塔楼/板缝 clamp + 霓虹按楼高收口 + 薄体块不开窗 | `src/gen/building.js` |
| 5 | 树冠循环中心对齐椭球中心（消除削平切面） | `src/gen/tree.js` |
| 6 | 锥筒改 3×3→2×2→1×1 阶梯收分；长椅座板留缝 | `src/gen/prop.js` |
| 7 | 载具尺寸按 seed 抖动成族（car/truck/bus/hover 各自 L/W 区间） | `src/gen/vehicle.js` |
| 8 | 碎片落地摩擦改为帧率无关；落地面按车行道/人行道 0.5/1.0m；淡出期 half 用当前缩放 | `src/fx/debris.js`、`main.js` |
| 9 | 指针只认左键 + pointercancel + touch-action:none + 右键菜单屏蔽；键盘守卫 repeat/IME/组合键 | `main.js`、`index.html` |
| 10 | 挖除/重建后同步 world.stats（HUD 与机检不再失真） | `main.js` |
| 11 | 玻璃/发光体不投影；点上限 180→96；0 粒子不再上传；背景板 follow 去掉每帧分配 | `src/voxel-three.js`、`dust.js`、`scene.js` |
| 12 | 后处理 FXAA 移到颗粒之前；EffectPass 相机随正交切换 | `main.js` |
| 13 | 阴影类型改 `PCFShadowMap`（r187 已移除 PCFSoft，告警消失） | `main.js` |
| 14 | 新增 `THIRD-PARTY-NOTICES.md`（three r187 MIT / postprocessing 6.39.6 Zlib / pass.js MIT）+ `package.json`（type/engines/vendor 版本/脚本） | 仓库根 |
| 15 | 修复一次批量替换导致的 UTF-8 注释损坏（9 个文件按算法重写，代码与整改全部保留） | 见 §六 过程记录 |

整改后机检：**12 项全绿**，7 视角 0 error；45° 全景 **238 draw / 75.4k 渲染三角 / 129.8k 体素 / 面体素比 0.142**。

---

## 四、判分（导演席，权重合计 100）

| 维度 | 权重 | 分数 | 依据 |
|---|---|---|---|
| 美术完成度 / 风格一致性 | 30 | 8.7 | 45° 沙盘成立；窗洞/霓虹/屋顶/轨道/行星形成统一语言；近景道具仍有进步空间 |
| 渲染与网格正确性 | 20 | 9.0 | 缠绕/法线/AO/色彩空间/相机切换均核通过；发光律修复后五色齐亮 |
| 性能与规模 | 15 | 8.0 | 当前尺度合规；×10 依赖 BatchedMesh（已给方案，未实施） |
| 程序化生成质量 | 15 | 8.0 | 参数下限/收口/尺寸族已修；建筑平面族与角色体型仍缺变体 |
| 特效 / 物理 / 交互 | 10 | 8.6 | 爆破解算力强；物理为视觉刚体；指针/键盘守卫已补齐 |
| 工程化 / 许可 / 可复现 | 10 | 8.8 | 离线自证、许可登记、依赖锁定、机检脚本齐备；无 CI |

**加权总分：8.5 / 10 · 结论：P1 通过（有条件）** —— 可呈 CEO 看效果、可作为参观端的美术基准；距离「可直接上线」还差三项 P1（合批、烘焙、资产变体）。

---

## 五、未整改项与下一步

| 优先级 | 事项 | 说明 |
|---|---|---|
| P1 | draw 合批 | 每材质类 BatchedMesh + 变体 InstancedMesh + 楼群分块冻结；目标 ×10 仍 ≤300 |
| P1 | 静态域烘焙 GLB | 分块烘焙、meshopt 压缩；避免运行时整栋重网格 |
| P1 | 建筑平面族 / 角色体型 | 转角楼、中庭、切角；角色身高/体型参数（当前恒 16 体素） |
| P2 | meshGrid 零分配 scratch | 当前 ≈207B/体素垃圾，130k 体素一次 27MB |
| P2 | 拾取用 BVH | 点击爆破当前全量 raycast |
| P2 | 碎片真碰撞 | 接 rapier（Apache-2.0，2026-11 活跃） |
| P2 | `.vox` / `.bbmodel` 双向 | 美术手改后重烘焙一致性 |

**翻案条件**：上表 P1 任一项落地后需重跑 `node qa/qa-run.mjs` 并更新本报告；若合批后 draw >300 或出现视觉回退（五色不亮/窗洞消失/轨道穿模），本结论作废重审。

---

## 六、过程记录（必留）

- 本次整改中，一次 PowerShell 批量替换把 9 个 UTF-8 文件的注释写坏（GBK 误读导致换行被吞、代码被注释吞掉），`node` 一度无法 link。
- 处置：先用「GB18030 反向转码」恢复语义，确认仍有静默丢行后，**按算法重写这 9 个文件**（保留全部整改），随后 smoke/QA 复跑通过。
- 教训（入本机纪律）：**批量文本替换一律走专用编辑工具或 Node（UTF-8 显式读写），禁用 PowerShell 的 Get-Content/Set-Content 处理中文源码。**
