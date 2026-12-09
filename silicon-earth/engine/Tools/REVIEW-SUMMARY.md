# 五席审查汇总（2026-12-08，技术席待回）

> 用户要求：拉齐专家团体一起审查（技术/QA/美术/UX/合规）。本件只汇总独立席结论，不冒充验证事实。

## 0. 共识：当前不是“闭环完成”

QA 席实证：5 份回执全是 static/structure/content，无一份 runtime/editor；`phase0-editor.json` 不存在。ITERATION-STATUS 原标 CLOSED 是自欺，已改为“静态/结构 PASS、runtime MISSING”。按 CLOSURE-PLAN §0.5，Phase1–6 未开始，禁止进入性能与发行。

## 1. 按风险排序的硬问题

### P0 · 功能真的不能用（UX 席）
1. 设置页无 EventSystem → 所有按钮点不动（DisplaySettings.cs:109-116；Builder:64-66）。
2. 四个“切换”只改标签不调 Apply；Confirm 只存不应用（DisplaySettings.cs:194-236）→ 改了设置画面不变。
3. Rollback 只还原分辨率/模式，不还原 VSync/帧率（:245-255）→ 半回滚；倒计时中 Esc 可隐藏面板致静默回滚。
4. 首启只写文本不 Apply（:52-58,266-283）→ 保存值重启后不生效、关闭每次重弹。
5. 相机切档瞬时跳位（TopDownCameraRig.cs:42,72）；32:9 水平 FOV 112° 超 90° 上限（:23,78-84）；每档写全局阴影距离覆盖画质档（:61-67）。

### P0 · 闭环造假（QA 席）
6. 静态/结构冒充运行时闭环；失败回执未留；Runner streak 存 PlayerPrefs 跨会话残留、每轮覆盖同一回执、不进 Play/不读 `_SW_*`。
7. 缺 8 类运行时用例：四季、水体天气联动、雨雪粒子、24h 四时刻、场景接线、PC 分档、性能基线、Steam 发行。

### P0 · 版权口径（合规席）
8. “完全属于我的”对商业资产不成立（EULA 不转移所有权），对外声明即虚假权属。
9. 自研水体叙事互斥：NOTICE 说原创未复制，迁移计划说撤销自研用 SW2，两套口径不能同时发。
10. POLYGON/MK Toon 排除只在文字，无构建闸；SHA256 未回填；干净仓 git ls-files 命中 0。
11. AI 披露仍是模板、EULA 全文缺失、显式标识冲突未解。

### P1 · 美术视觉（美术席）
12. 无唯一色板权威：Ground/Building/Sky 各自写死 tint（Gnd:35-38/Bld:31-43/Sky:9-16）。
13. 环境项双重计入（Core:174 + Gnd:208/Bld:165）→ 阴影被托平、缺接触感。
14. 描边按 dist 线性外扩而非屏幕等宽（Bld:226），与注释矛盾。
15. Sky 不算雾（Sky:43），Gnd/Bld 走 MixFog → 雨雾天地断带；太阳盘×2.2 + 无 Tonemapping → 正午削顶发白。
16. Window 灯上限 8 + nightWeight=1（Bld:40,172）→ 接 Bloom 会吞 0.9px 描边。
17. SW2 连续高光与卡通硬色阶相冲；COZY 双时钟/云层并存。

## 2. 修正顺序（不跳步）

1. **先修 P0 功能**：DisplaySettings Apply/EventSystem/Rollback/首启；相机切档 tween + 超宽默认 clamp + 停写全局阴影。
2. **再修闭环**：Runner 每轮独立回执、streak 绑资产哈希、补 runtime 断言；连续 3 次 editor + 3 次 Play 才算闭环。
3. **再修合规**：限定“完全属于我的”=自研代码；补 EULA/购买凭证/AI 披露；POLYGON/MK Toon 构建闸。
4. **最后美术**：统一色板、修环境双重计入、描边屏幕等宽、Sky 吃雾、四时段 Volume。

## 3. 技术席（已回，含两个 P0）

1. 编译风险不成立：团结 2022.3.62t19 反射确认 `Shader.GetGlobalVector→Vector4` 有隐式转换，`Vector4→Vector3`/`→Color` 合法。
2. **P0 桥接语义错（已修）**：`CZY_LightColor` 实为雾火炬光，真主光色是 `CZY_SunColor`（CozyWeather.cs:857）；已改读 `CZY_SunColor`，强度改由 day 推导，太阳大小接 `CZY_SunSize`。
3. **P0 雾量级错（已修）**：COZY 用 `0.003f*fogDensity`，桥接原样 Clamp01 差 300 倍；已乘 0.003 换算。
4. **P0 场景错（已修）**：水面材质原指 `Materials/Effects/`（粒子材质），已改 `Materials/StylizedWater2_Toon.mat` 确定性加载；补 COZY 缺失警告、`RenderSettings.sun = light`、`EventSystem`。
5. 闭环器不足：`MonoScript.GetClass()` 不能证编译、`ShaderUtil.ShaderHasError` 只看上次导入；streak 存 PlayerPrefs 无源码哈希。已新增 `SiliconE2EProbe` + `SiliconE2EDriver` 做 Play 整链 3 次运行时闭环。
6. 所有修正 Roslyn 语法 0 CS1xxx；4 个文件检查通过。
