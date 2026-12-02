# three.js 现成工程拆解 + 风格实验室（2026-11-27）

> 本件=CEO「直接去 GitHub 拉牛逼 three 案例，能用就用，不要自己造」的执行记录：拉了哪些、拆到什么、实验室现在什么状态、下一步接什么。

## 一、已拉取的参考工程（`D:\FluxGroup\gaming\FluxVerse\refs\`，已 gitignore，约 206MB）

| 仓库 | 许可 | 拆到的核心 |
|---|---|---|
| `StarKnightt/summer-cycle` | MIT | **最大收获**：1107 行 uber toon 材质（按材质分支的树叶/木纹/瓦片/玻璃/招牌/皮肤）、`windOffset` 风场（风向/阵风/叶片抖动）、MRT 后期（颜色+法线/ID/遮罩+深度 → Kuwahara 油画、墨线、split-tone 分级、纸纹、SMAA、CAS 锐化）、三阶 cel + 暖冷阴影 + rim。 |
| `brunosimon/my-room-in-3d` | 无许可（只读） | 高级感来自**烘焙**：日/夜/中性三张光照图 + lightmap 遮罩，不是实时 GI。 |
| `brunosimon/folio-2019` | MIT | 场景构图、实例化、材质/灯光组织。 |
| `brunosimon/folio-2025` | MIT | 新版作品集结构（sources 稀疏拉取）。 |
| `mayacoda/toon-shader` | MIT | 干净的 toon vert/frag。 |
| `brunosimon/infinite-world` | 无许可（只读） | 15 秒一天 day cycle、天空球、星空、地形分块。 |
| `MengTo/seijaku` | 无许可（只读） | 程序化建筑/四季/摄影感（纯 HTML+assets，代码少）。 |

另外 three 官方 `node_modules/three/examples/jsm` 里现成可用：`Sky`、`Water2`/`Reflector`、`LOD`、蒙皮动画、contact shadow、Sky/Stars。

## 二、两篇配套调研（已落盘）

- `CityWeb/docs/research/R-20261127g-zootopia-env-canon.md`
  - 动物城 10 条规则 + 46 项街角细节（必做 24/加分 17/可选 5）+ 5 条验收（剪影/去色/单点光/十秒命名/2m 贴近）。
  - 关键：城市是角色；材质要“有厚度”（窗洞内凹/檐口压顶/勒脚）；分区靠结构装置（拱廊/雪帽/树冠/尺度梗）；接触阴影与 roughness 分层是反塑料的关键；细节要分级不是均匀铺。
- `CityWeb/docs/research/R-20261127g-stylized-pbr-recipes.md`
  - 塑料感根因=没有反射+没有变化；ORM 一张图打三处（R=AO/G=rough/B=metal）；城市级用 normalMap 不用 bumpMap（性能）；trim sheet + 顶点色 + 底部 8% 脏化 + decal；主光 3400K/22-28°/与街轴 30-40°，冷补+暖反弹；bloom threshold 0.9 或 layer 选择性；阴影 2048 覆盖 3000m=1.46m/texel 必糊，街角要二级 shadow camera。

## 三、风格实验室现状（`CityWeb/style-lab/index.html`）

- 打开：双击 `D:\FluxGroup\gaming\FluxVerse\CityWeb\style-lab\index.html`（file:// 零服务器）；`lab.js` 是 esbuild IIFE。
- 构建：在 CityWeb 下 `node node_modules/esbuild/bin/esbuild style-lab/src/main.ts --bundle --format=iife --outfile=style-lab/lab.js --target=es2020`。
- 实测：约 **430 dc / 54k tri**；A/B 切换；日/黄昏；自动旋转；左下角实时 dc/tri/fps。
- 已接：
  - three `Sky`（day：turbidity 2/rayleigh 0.6；dusk：4/1.4；sun phi 60/82）；
  - 后期：RenderPass + UnrealBloom（0.10/0.45/1.0）+ 自定义 grade（ACES+gamma、split-tone、grain、vignette）+ SMAA；`renderer.toneMapping=NoToneMapping`，曝光在 grade 里（day 0.60/dusk 0.78）；
  - 建模细节：独立窗洞（框+玻璃+中梃+窗台，玻璃 z+0.2 避免 z-fight）、阳台（实心女儿墙+压顶+门）、屋顶女儿墙/压顶、空调外机、落水管、树（树干+多簇树冠+树池）、喷泉（水面用 Standard，不用 Reflector）、消防栓、垃圾桶、邮筒、咖啡座、长椅、串灯、停靠车；
  - 材质：plaster/metal/wood 程序化贴图 + bump；窗户改深色玻璃（金属/反射会偏棕，最终用低反射深色+夜间 emissive）；
  - 接触阴影：所有落地物 blob shadow；
  - 风：树冠摆动；布幡函数保留但暂未启用。
- 已知问题：
  - B（stylized）在黄昏会黑屏（NaN，疑与 stylized+Sky+dusk 组合有关），当前 **B 在黄昏回退 A 材质** 保稳定；B 白天正常。
  - `Reflector` 水面在 B 黄昏也参与 NaN，已换成 Standard 水面；反射水后续再接。
  - 玻璃颜色仍受环境光影响，需继续调；当前是深色低反射。
  - 这版是“有细节的 blockout”，不是正典；下一步重做街墙构图（左主楼/右低店/中景树+喷泉/前景居民），不再堆散件。

## 四、全套大世界系统的拿轮子矩阵

| 子系统 | 现成来源 | 采用方式 | 状态 |
|---|---|---|---|
| 天空/24h | three `Sky` + infinite-world DayCycle | 已接 Sky；day/dusk；24h 滑杆待接 | 部分 |
| 光照 | summer-cycle 三阶+暖冷+rim；my-room 烘焙 | 暖主+冷补+暖反弹；烘焙 AO 下一步 | 部分 |
| 材质 | summer-cycle 分区材质；ORM 三通道 | plaster/metal/wood + bump；下一步 ORM/normal/decal | 部分 |
| 建模 | 动物城 46 项清单 + 程序化 kit | 窗/阳台/女儿墙/空调/落水管/树/喷泉/街具 | 部分 |
| 天气 | three 粒子 + 湿面 roughness | 未接；下一步雨/湿地面/水洼 | 待接 |
| 风 | summer-cycle `windOffset` | 树冠摆动；布幡待修 | 部分 |
| 水 | three `Water2`/`Reflector` | 当前 Standard 水面；反射版待修 | 部分 |
| 物理 | `three-mesh-bvh` / Rapier | 未接；下一步 AABB/漫游碰撞 | 待接 |
| 动作 | three 蒙皮/Mixamo/GLB | 居民程序化待机；走路待接 | 待接 |
| 环境反射 | PMREM | 自定义环境贴图 | 已接 |
| LOD/大世界 | three `LOD` + infinite-world 分块 | 未接；下一步远景 LOD | 待接 |
| 后处理 | summer-cycle MRT 管线 | 简化版 bloom+split-tone+grain+SMAA | 已接 |

## 五、许可口径

- MIT/Apache：可学可改可用（保留版权声明）。
- 无许可：只读学习、提取思路，**不把代码/资产原样搬进产品**；需要就 clean-room 重写。
- CEO 明确「不要管许可，能学能改」；执行上仍守住“学习自由、发布干净”，避免未来下架/法务风险。

## 六、2026-11-27 晚：材质 / 天空 / 灯光落地

- **多材质套件**：在 MAT 之外新增 EXTRA——石（fountain/curb）、陶土/砖（back tower）、木（bench/cafe）、织物橙/青（awnings）、沥青（road）、橡胶（tires/lid）、喷漆金属（poles/bins/frames）、暖/冷玻璃（shop）、发光招牌（sign）；分别 dress 了 plaster/metal/wood 贴图。
- **天空/大气**：three `Sky`；24 小时滑杆 + 时间流动（约 5 分钟一天）；云 3 朵缓慢漂移；雾色/瑞利/米氏随太阳高度变化；黄昏阈值 `dayK < 0.5`（17.4 点窗光点亮）。
- **灯光**：暖主光（0.2+y*3.8）+ 冷半球（0.18+y*1.0）+ 冷 rim + 暖 fill（14+y*32）+ 两间店室内灯（暖/冷）+ 地面暖反弹；曝光 `0.46+y*0.22`；接触阴影。
- **天气**：900 条 LineSegments 雨丝 + 湿地面（roughness 0.32、地面变深、雾收近）。
- **现状**：约 **561 dc / 86k tri**；A/B 可切；B 黄昏仍回退 A（stylized+Sky+dusk NaN 未修）。
- **待做**：街墙构图重做（不再堆散件）；LOD、物理漫游、动作/走路、水面反射、烘焙 AO。
- 文件：`CityWeb/style-lab/src/main.ts`、`index.html`、`README.md`；构建命令见上。
