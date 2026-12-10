# 技术架构审查结论（2026-12-08）

> 独立审查席输出，含引擎 DLL 反射与 COZY 常量/写入点定点查证；未改文件。

1. 编译风险不成立：团结 2022.3.62t19 反射确认 Shader.GetGlobalVector 返回 Vector4，Vector4→Vector3/Color 隐式转换合法。
2. 全局名一致：CZY_SunDirection/LightColor/FogIntensity/ZenithColor/HorizonColor/CumulusCoverageMultiplier/NimbusMultiplier/SunSize 见 CozyShaderIDs.cs:147/152/158/166/167/187/188/193；写入见 CozyWeather.cs:779/817/818/839/840/856/928。
3. P0 语义错：CZY_LightColor 实为 fogFlareColor（CozyWeather.cs:791），真主光色 CZY_SunColor（:857）；原桥接写错。
4. P0 雾量级错：COZY 用 0.003f*fogDensity（CozyWeather.cs:913），原桥接直写差约 300 倍。
5. 次要：CID_SunSize/CID_WindTime 声明未用；色向量模长当强度不准；雨/雪仅由云量推导。
6. 场景 Builder：能建场景但不接 COZY；水面材质路径错（Effects 是粒子材质，真水体在 Materials 根）；Shader.Find 空静默跳过；RenderSettings.sun 未设；无 EventSystem。
7. ClosureRunner：MonoScript.GetClass() 不能证编译（旧 DLL 可让坏源码仍返回 class）；清单漏本次全部改动；ShaderUtil 只看上次导入；streak 无源码哈希。

## 已修（本轮）
- 桥接改读 CZY_SunColor；强度按 day 推导；雾乘 0.003；太阳大小接 CZY_SunSize。
- Builder 改用 StylizedWater2_Toon.mat 确定性加载；补 COZY 缺失警告、RenderSettings.sun、EventSystem；纯 ASCII 重写修复 PowerShell 造成的中文乱码。
- 新增 SiliconE2EProbe（Play 整链断言）+ SiliconE2EDriver（菜单 subsidiaries/cph4/tools/Closure/Run E2E x3），静态检查不再冒充闭环。
- 4 个修正文件 Roslyn 语法 0 CS1xxx。
