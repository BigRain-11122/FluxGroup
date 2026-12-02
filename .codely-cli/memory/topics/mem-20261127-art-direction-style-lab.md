# 美术方向与风格实验室（2026-11-27）

> 本件=燧寰美术方向的定调过程、已建成的可浏览实验室、three.js 材质能力边界。供后续会话接续。

## 一、已拍板的美术方向

- **视觉方向 B：构造主义**（强剪影、平色块、几何切面、少贴图；地标局部 PBR/发光）。
- **主参考：疯狂动物城 / 皮克斯**（CEO 原话「我很喜欢疯狂动物城 皮克斯这些风格」「就疯狂动物城吧」）。
- **读法**：Pixar 的原则、独立团队的成本——圆润形体、柔主光+冷补光+暖反弹、烘焙 AO、色彩脚本、强剪影、**城市不描边**；不做 Genshin 硬 Toon。
- **上海母城：全城保留换皮**（保留 3,581 栋 OSM 足迹/路网/江岸，换材质/街面/屋顶/招牌/灯光，改名铸序）。
- **Unity：默认只做铸造厂**（kit 拼装、烘焙、LOD、导出 GLB+manifest），运行时仍是 three.js；此条未获 CEO 明令，按默认执行。
- **角色策略**：不做毛绒动物（three 无毛发/SSS），做硬表面硅基体——圆润外壳、LED 大眼、3 色封顶、剪影优先；参考 Wall-E / Baymax，而非 Zootopia 的皮毛。

## 二、已建成的风格实验室（可直接浏览）

- 入口：`D:\FluxGroup\gaming\FluxVerse\CityWeb\style-lab\index.html`
- 打开方式：双击 / `file:///D:/FluxGroup/gaming/FluxVerse/CityWeb/style-lab/index.html`；零服务器、零外部资产。
- 内容：一个街道转角（左暖右冷分区）+ 两间小店（橱窗/灯箱/花箱）+ 咖啡座/长椅/邮筒/路灯/串灯 + 一个硅基居民（LED 眼、待机微动）+ 远景体块/雾/云。
- 交互：**A 纯 PBR ↔ B 动物城读法**；**白天/黄昏**；自动旋转；拖拽/滚轮；左下角 dc/tri/fps。
- 当前实测：约 239 dc / 55k tri（SwiftShader 无头截图；真机 GPU 更高）。
- 源码：`style-lab/src/main.ts`；构建：在 CityWeb 下 `node node_modules/esbuild/bin/esbuild style-lab/src/main.ts --bundle --format=iife --outfile=style-lab/lab.js --target=es2020`。
- 截图：`style-lab/shot-A-day.png`、`shot-B-day.png`、`shot-B-dusk.png`。

### B 模式做了什么

- 8 阶暖色 ramp：阴影暖灰 → 中调金 → 高光米白；
- 环境色塑形：`uAmbientTint` 暖反弹；
- 边缘光 rim：`pow(1-NdotV, 1.8) * 0.75`；
- 通过 `MeshStandardMaterial.onBeforeCompile` 注入 `lights_physical_pars_fragment`（替换 `dotNL`/`irradiance`），保留 PBR 的金属/粗糙/环境反射；
- `customProgramCacheKey='stylized-v1'`；
- 城市不描边；`OutlineEffect` 只留给角色（本实验室暂未用）。

## 三、three.js 材质能力边界（r187 实读）

- `MeshPhysicalMaterial` 支持：clearcoat、anisotropy(+map/rotation)、iridescence、sheen、transmission、thickness/attenuation/ior、dispersion、retroreflectivity、diffuseRoughness。
- **transmission 代价**：`WebGLRenderer.renderTransmissionPass` 会创建半浮点 MSAA 渲染目标并**再次渲染不透明场景**；`transmissionResolutionScale` 默认 1.0。城市级大量玻璃=帧率灾难；只给 hero。
- `MeshToonMaterial` 只有 color/map/gradientMap/lightMap/aoMap/emissive/normal 等，**没有金属度/粗糙度/envMap**，不能做城市金属。
- 后期通道齐全：Bloom、LUT、SMAA/FXAA、GTAO/SSAO/SSR/TAA、Outline、Bokeh；但全屏多 pass 只适合截图/hero。
- 无实时 GI/路径追踪/真实 SSS/毛发/体积雾；需要就自定义或只做参照。
- B1 五材质配方：清水混凝土（metal 0 / rough 0.82–0.92）、拉丝金属（metal 1 / rough 0.28–0.42 / anisotropy 0.6–0.9）、磨砂玻璃（城市级用 Standard transparent + envMap，不用 transmission）、暖复合材料（rough 0.45–0.6 / sheen 0.1–0.2 / clearcoat 0.15）、数据发光脉（emissiveMap + bloom 阈值 0.9）。
- 预算：唯一材质 ≤24、trim sheet 3–4 张（2K）、HDRI 1 张、贴图 ≤256MB、1080p 60fps、dc ≤600（城市级）、透射对象 ≤5、全屏后期 pass ≤2。

## 四、待 CEO 反馈 / 下一步

- 看实验室后需要三点反馈：**B 是否是要的味道、居民够不够讨喜、建筑剪影是否一眼认出**。
- 当前 B 模式刻意克制（无 bloom/透射/GI），A/B 差异偏 subtle；若 CEO 要更强的动物城感，可加：更强色彩脚本、更强 rim、选择性 bloom、更丰富的街面道具/屋顶。
- 实验室只是风格切片，**不改生产城市 `dist/`**；风格确认后再扩到核心 2km² 与全城换皮。

## 五、与既有约束的关系

- 承 2026-11-27「先基座后建设」：本实验室是基座的美术验证，不是城市建设。
- 承「现实约束关」：个人+机队算力、three 单页交付、file:// 零服务器是硬边界；风格必须在这三条内成立。
- 承「硅基世界不是游戏」：实验室只验证视觉语言，不引入玩法/关卡/胜负。
