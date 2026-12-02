# three.js 实测判例集（r187 · 2026-11-27 江畔一角 + 风格实验室）

> 全部来自本机实跑与源码实读，不是文档转述。消费方：CityWeb / style-lab 及后续 three 项目。

## 一、后处理顺序（最重要的一条）

**bloom 必须排在色调映射/分级之后。**

- `UnrealBloomPass` 的高通只剔除**低于** `threshold` 的像素；高于阈值的一律全能量通过。
  天空原始 HDR 亮度约 8~9，所以 threshold 设 1.08 还是 4.0 **画面完全一样**（实测两图逐像素级一致）。
- 症状：整屏发白、雾状、亮斑满屏；叠加 half-float + ACES 输入矩阵时还会把过曝值推到 `Inf×0 = NaN` → 黑屏。
- 正解：`RenderPass → grade(ACES/gamma) → bloom → SMAA`，并在 0~1 值域重标定
  （本机取 `strength 0.22 / radius 0.40 / threshold 0.95`）。
- 副作用：之前"B 模式黄昏黑屏"的旧补丁（黄昏回退 A 材质）因此可以撤掉，B 在黄昏正常。

## 二、InstancedMesh / BatchedMesh 的剔除陷阱

- `InstancedMesh` 的 `boundingSphere` **不会按实例自动更新**：默认按几何体在物体原点的小球做视锥判定，
  于是整片草（15000 实例、目标在画面外）被**整体剔除**，表现为"花草根本没建出来"。
  正解：填完实例后 `computeBoundingSphere()`，或直接 `frustumCulled = false`（单对象代价可忽略）。
- `BatchedMesh` 同理：源码里 `boundingSphere` 初始为 `null`，只有 `computeBoundingSphere()` 会赋值，
  `setGeometryAt/deleteGeometry/optimize` 都不会置空重算；逐物件剔除走 `perObjectFrustumCulled`（默认 true），
  用的是每个几何体自己的球并缓存，所以坏的是"整批被误剔"这一层。
- 教训：任何实例化/合批对象的"看不见"，先查包围体，再怀疑几何。

## 三、three r187 具体 API 坑

| 坑 | 事实 | 来源 |
|---|---|---|
| `Water` 的 `size` | 是 **float**（不是 Vector2），`.value.set()` 直接抛 `not a function` | 运行时报错实锚 |
| three npm 包不含 `examples/textures/waternormals.jpg` | 需要自备；本项目改为程序化生成可无缝平铺法线（整数波数正弦叠加，天然周期） | 本地实查 |
| `Sky.js` 硬截止 | `cutoffAngle = π/1.95 ≈ 1.61107 rad`，太阳仰角 < **−2.31°** 时 `vSunE` 被 `max(0,…)` 归零，天空阶跃变黑 | 源码实读 |
| `Color.setHex` | 默认已做 sRGB→linear（`0x5a5050` → `0.1022`）。所谓"ramp 被当线性读导致抬灰"**不成立** | node 内实算 |
| `CSM`（examples/jsm/csm） | `setupMaterial` 直接覆盖 `material.onBeforeCompile`，会杀掉自定义立面/stylize 着色器 → 与自定义材质不兼容 | 源码 + 代理复核 |

## 四、立面着色器（一栋楼一个 Mesh）的两个必踩点

1. `fwidth` 必须钳制（≤0.11）。掠射角下导数爆掉，窗掩膜被糊平 → 近处整面墙没有窗。
2. 退台体量的 `uYOff` 必须传**该段的世界中心高度**（不是段底高度），否则 `uGround` 判据把整段窗户吃掉。

## 五、file:// 单页的硬约束（决定技术选型）

- `fetch/XHR/module import` 全禁，唯一通道是 `<script src>`；**能 npm 装 + esbuild 打成一个 IIFE** 才可用。
- 在线瓦片、CDN 运行时、需 dev server 的方案一律判死，不论 star 多高。
- wasm 并非不可用：rapier/jolt/recast 的 **`-compat` 构建把 wasm 以 base64 内嵌**，零网络请求可用；
  但**多线程 wasm 不可用**（SharedArrayBuffer 需 COOP/COEP 响应头）。
- 城市这类数据应在**构建期算完、序列化成常量数组打进 bundle**，运行时不产生任何加载。


## 七、水体选型与接入（2026-11-27）

选型：achrefelouafi/OceanThreejs（MIT, 71★, 2026-06 仍活跃）= 当前公开 three.js 最强水体。
组成：Tessendorf FFT（GPU 计算位移/斜率，三级联消重复）+ JONSWAP/Phillips/PM 三种谱 + Gerstner 长涌 + 雅可比折叠泡沫 + PBR 菲涅尔/折射/消光/色散。

接入时必须做的三件事（都踩过）：
1. 拆掉它自带的 aces() + pow(1/2.2)。它在着色器里自己色调映射，和外层 grade/tonemap 叠加 = 二次映射（水发灰发白）。改为输出线性 HDR。
2. 补环境反射：它靠 HDRI，我们没有且 file:// 不能拉。做法 = CubeCamera 把天空+对岸烘成立方图，再用全屏 shader（uv→方向）转等距柱状图喂 uEnvMap，uHasEnv=1。
3. 折射用程序化河床贴图代替它的 sand floor 渲染目标，省一个 pass。
参数按江面调：patchSize 30 / waveAmplitude 0.22 / windSpeed 6.5 / swell 0.30 / foam.threshold 0.78。
落地位置：style-lab/src/ocean/（vendor）+ RiverSurface.ts（适配层）。

代价：FFT 版是环境贴图反射，没有平面镜像倒影；three 自带 Water.js 反过来（镜像漂亮、浪是假的）。二者可并存做 A/B。

## 八、后处理选型（2026-11-27）

选型：pmndrs/postprocessing（Zlib, 3002★, v6.39.6），替换 three addons 的 UnrealBloom/SMAA + 自写 gradePass。

- 链：RenderPass → ToneMapping(ACES_FILMIC) → Bloom(mipmapBlur) → Vignette → SMAA。
- 顺序结论第二次验证：bloom 若在 tone mapping 之前，Preetham 天空 HDR 8~9 全进高通 → 整屏淡紫发白；tone 提前、阈值改到显示域 0.90 后立刻干净。与第一节同源。
- BrightnessContrast / SSAO / GTAO / DepthOfField / Noise / ChromaticAberration 同包可用。
- 体积代价：单文件包 +184KB（1470 → 1654KB）。

## 九、地标复用与排障法（2026-11-27）

主仓已有可直接复用的程序化地标（不要重写）：
- src/city/landmarks-pearl-jinmao.ts -> buildOrientalPearl / buildJinmao（468m / 420.5m）
- src/city/landmarks-tower-swfc.ts -> buildShanghaiTower / buildSwfc（632m / 492m）
- src/city/landmarks-northbund.ts -> buildWhiteMagnolia / buildWaibaiduBridge（320m / 104m）
统一契约：{ root: Group, update(dt, elapsed) }，1 单位 = 1 米，原点在地面，north = -Z。
依赖闭包只有 three + ../palette(FLOW) + ../util(mulberry32/lerp/DEG)，可直接跨目录 import。
style-lab 场景 1 单位 = 10 米，所以 root.scale.setScalar(0.1)；摆位见 style-lab/src/district.ts。

排障判例（esbuild + file:// 的双盲区）：
1. esbuild 不做作用域检查：把 const district 写在块作用域里、在 animate 里使用，构建照过，
   运行时 ReferenceError；而 file:// 会把错误消息屏蔽成 "[?:0:0] Script error."。
2. 正法：把待查模块单独打一个 node 探针（esbuild --platform=node --format=cjs），
   在 Node 里构造并调用 update()，堆栈完整可见；浏览器侧再用 boot() 整体 try/catch 兜底。
3. 结论：跨作用域的运行时引用错误，靠构建器查不出来，只能靠 Node 探针或作用域提升。

当前 district 实测：498 draw call / 142k tri（6 个地标全在画面内）。

## 十、美术目标定谳：疯狂动物城的风格与质感（2026-11-27）

CEO 明确否掉「写实 3A」方向，目标是《疯狂动物城》的造型语言与质感：圆润、干净、暖色、软光、有性格。
落地的六条造型规则（已实现于 style-lab/src/zoo.ts）：
1. 比例 1 : 2.8~3.2（真人 1:7.5）：头大、手大、脚大、腿短，头约占身高 38%。
2. 一个物种一个剪影：狐狸=上宽下窄的楔形（大耳+环尾），绵羊=球团（多球叠羊毛）。
3. 所有转折倒圆：RoundedBoxGeometry / CapsuleGeometry，关节用胶囊过渡，禁止硬边方盒。
4. 全哑光：roughness >= 0.86、metalness ≈ 0，只有眼睛保留高光。
5. 表情三件套：眉毛 + 眼白 + 高光；嘴只做一条弧线，不做口型。
6. 道具按体型分号：同一件家具做 small/tall 两号（座高 0.3 / 0.62m），这是动物城最核心的城市语言。

配色脚本（本项目采用）：铺装暖奶油 #d9c9a6、漆面青绿 #3d7f78、木蜂蜜 #c08a52、点缀珊瑚 #d0644a、
植被 #5aa04c；夜景靠灯下暖色光池（PointLight 8.5/9m）而非全局提亮。

尺度判例（重要）：场景 1 单位 = 10 米时，250 米外一张长椅只有 0.7% 画面，永远做不出细节。
正法＝模块内部按「米」建模（如 120×60m 平台），整组 scale 0.1 进场景，相机压到人眼高度（y≈0.95~1.05 场景单位）
且 near plane 必须降到 0.02。

仍未达标的三项（下一轮只推这三件）：角色成为构图主体；空铺装用动物城式道具填满；背景楼群换成低饱和大色块的风格化体量。
## 六、产物

- `D:\FluxGroup\gaming\FluxVerse\CityWeb\style-lab\corner.html` — 东方明珠江畔一角（146 dc / 287k tri）
- `D:\FluxGroup\gaming\FluxVerse\CityWeb\style-lab\src\corner.ts` — 源码（程序化水法线/草花风场/轮船/塔）
- `D:\FluxGroup\gaming\FluxVerse\CityWeb\docs\BIG-WORLD-BUILD-PLAN-v1.md` — 大世界施工单
