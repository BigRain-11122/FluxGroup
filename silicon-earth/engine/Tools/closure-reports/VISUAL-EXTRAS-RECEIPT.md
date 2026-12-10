# 视觉补拍回执与诚实分级（2026-12-09 01:3x）

脚本：`Assets/Editor/SiliconVisualExtras.cs`，入口 `SiliconVisualExtras.Run`，
带图形设备 batchmode 真跑，`written=5/5 verdict=PASS`，CS_ERRORS=0。
图在 `subsidiaries/cph4/tools/closure-reports/visual-20261209/extra_*.png`。

## 功能验证（机器可判）

| 图 | MD5 | 用于验证什么 | 结论 |
|---|---|---|---|
| `extra_river_flow` | 339CF150E580 | `_SiRiverFlow` w=1 + 单向流 shader 变体可编译渲染 | 功能过；静态图纯蓝，**看不到流向** |
| `extra_vertex_mask` | 9A8F6E14687E | `_SiUseVertexMask=1` + 顶点色 RGBA 采样 | 功能过；有内容 |
| `extra_foliage_calm` | CC64C3E7AC17 | 无风基准 | 功能过 |
| `extra_foliage_wind` | 70F422A8FE04 | `_SW_WeatherWind=1` 顶点风动 | 功能过；MD5 与 calm 不同=风真改了顶点 |
| `extra_planar_reflection` | 174A2175A540 | `_SI_PLANAR_REFLECTION` 变体 + `_SiReflectionTex` 采样 | 功能过；**棋盘反射在静态离屏下不明显** |

## 诚实分级（不假绿）

- **可用于 CEO 眼判**：`extra_foliage_calm` vs `extra_foliage_wind`（对比看草叶倾斜幅度）、
  `extra_vertex_mask`（看顶点色分区）。
- **不适合做眼判依据，仅证明功能链路通**：
  - `extra_river_flow`：静态单帧无参照物，看不出"单向流"；流向需 Play 动态观察。
  - `extra_planar_reflection`：离屏单次渲染 + 程序棋盘 RT，反射图案不清晰；
    真实反射需 CEO 在场景里 Play 看 `SiPlanarReflection` 组件（C7 已闭环其镜像相机链路）。
- 这两项不冒充"视觉已验收"，列为 GUI Play 动态眼判项。

## 静态截图固有局限

河流流向、植被摆动动画、反射实时更新都是**时间相关**效果，单帧 PNG 只能证明
"功能契约生效/画面有差异"，不能证明"动起来观感正确"。这类必须 GUI Play 动态看。
