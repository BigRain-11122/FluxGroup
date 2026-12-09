# 水体净室移植 + 团结单实例锁判例（2026-12-09 夜）

## 一、团结/Unity 工程单实例锁（最耽误时间的坑）
症状：batchmode 启动即退出，exit code **1073741845**（0x40000015 = STATUS_FATAL_APP_EXIT），log 里没有任何 `error CS`。
日志栈明写：`HandleProjectAlreadyOpenInAnotherInstance` → `Application::InitializeProject` → `WinMain`。
诊断：
1. `Get-CimInstance Win32_Process -Filter "Name='Tuanjie.exe'" | ?{$_.CommandLine -like '*<proj>*'}`
2. 看 `Temp/UnityLockfile` 是否存在（GUI 实例持有时可能不落此文件，别只靠它判断）
3. GUI 实例命令行含 `-useHub -hubIPC`；AssetImportWorker 是其子进程（`-adb2 -batchMode -name AssetImportWorker*`）
解决：对持锁进程 `CloseMainWindow()` 优雅关闭（不要 Stop-Process 强杀，会丢未保存改动），确认 `REMAINING=0` 后再起批。

## 二、Shader 属性「双声明」铁律（两个方向都踩过）
- 只在 `Properties` 声明、**不在 uniform/CBUFFER 块里再声明** → 编译报 `undeclared identifier '_X'`（折射第一版）。
- 只写 uniform、**不在 Properties 声明** → `mat.SetTexture/SetFloat` 静默不生效，材质 .mat 里查不到该槽（法线贴图那次）。
→ 正解：新参数必须**两处都加**；验收：编译零错 + `rg _X 材质.mat` 命中。

## 三、StylizedWater2 净室移植边界（法务与工程同时成立）
**不可复制**：13 张核心贴图（4 法线/6 泡沫/2 焦散/IntersectionNoise）、全量 71 张、4 个 watermesh/fbx、15 个 .mat、5 个 demo 场景；
命名 `Stylized Water 2/*`、`sc.stylizedwater2.*`、`WaterObject/WaveInfo`、`_ShallowColor/_HorizonColor`、GUID、PDF 正文。
**可自研（算法不受版权保护）**：Gerstner 色散 ω=√(gk)、Beer-Lambert 吸收、Snell、Schlick 菲涅尔、GGX、焦散聚焦统计；
以及所有风格化技巧（三色 ramp、泡沫阈值+噪声、双层法线反向滚动、闪光 step、色散、Curvature Mask、坡度泡沫、decal 位移）。

## 四、我们水体现状（逐项核实，不是印象）
| 能力 | 状态 | 证据 |
|---|---|---|
| 深浅色阶 | ✅ 真实现 | `SampleSceneDepth`+`LinearEyeDepth`+3 色 ramp |
| 岸边泡沫 | ✅ 真实现 | `SiliconWaterFoam(depthDiff,noise,width,bands)` |
| 菲涅尔/太阳闪光 | ✅ 基础版 | `SiliconWaterFresnel`/`SiliconWaterSunGlint` |
| 平面反射 | ⚠ 有管线缺质量 | 用 CopyFrom+镜像 Transform，**无 oblique 斜裁剪**（水下几何会被镜像进倒影），无法线扰动/模糊 |
| 折射 | ✅ 今晚新增 | URP `_CameraOpaqueTexture`，法线 xz 偏移，**前景拒绝**（重采深度比较后回退 UV） |
| 河流模式 | ✅ | `_SiRiverFlow` |
| 双层法线滚动 | ❌ | 只有解析波法线 |
| SSS 逆光 | ❌ | — |
| 水下雾/焦散 | ❌ 无效 | `SiUnderwater` 只写全局，工程内**没有任何自研 RendererFeature** |
| 交互 trail | ❌ | 只有雨纹 |

## 五、关键前提（已核实）
`Assets/Settings/URP/PC_Medium.asset`：`m_RequireDepthTexture: 1`、`m_RequireOpaqueTexture: 1` → 折射与深度雾都可做，无需改管线。

## 六、教训（流程）
1. 改 shader 前**必须先读 frag 与 Varyings**：我盲改折射时引用 `waveNormal`/`screenUV`，两个字段都不存在，直接导致 shader 编译失败。
2. 出「图」不代表 shader 正常：`SiMapShot` 只判 `File.Exists`，shader 报错照样 `wrote=2`。必须同时 grep `Shader error`。
3. 崩溃先看栈再怀疑自己的改动：那次 exit 1073741845 与我改的折射无关，是工程锁。