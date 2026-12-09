# 视觉截图探针真审抓到的隐藏 bug（2026-12-09）

## 结论

"截图 11/11 PASS" 初次是**假绿**：数值回执全绿，但 6 张图 MD5 完全相同，画面不体现状态差异。
用 MD5 负控 + 肉眼看图两道审查才暴露真问题，已修复。

## 真 bug 1（P0·生产链接）气候变量在 UnityPerMaterial CBUFFER 内

- `Assets/SiliconToon/Shaders/SiliconToon_Ground.shader` 把 `_SW_SnowCover` / `_SW_Wetness2`
  声明在 `CBUFFER_START(UnityPerMaterial)` 内。
- 生产桥接 `SiClimateVisualBridge.cs` 用 `Shader.SetGlobalFloat` 写这两个全局。
- 判例（记忆库）：**per-material CBUFFER 属性会遮蔽 Shader.SetGlobal* 的写入**——全局写不进 CBUFFER。
- 后果：B4 雪/湿气候视觉（冬季积雪、雨天湿地面）**从上线起从未真正生效**，
  但 batchmode 静态断言只看全局数值、不看画面，一直报 PASS。
- 修复：把这两个变量移出 CBUFFER 作为真全局声明。冬季图现明显偏冷灰白（snow=0.85）。

## 真 bug 2（探针）季节相位错配

- 探针初用 `YearPhase=0.5/0.0` 做夏/冬，回执显示 season=2(Autumn)/0(Spring)。
- SiliconChronos `Season = FloorToInt(DayIndex/DaysPerSeason) % 4`，DaysPerSeason=7，
  故 0.30→Summer、0.80→Winter；0.5/0.0 是 E2E 昼长测试用的天文至日，落在秋/春。
- 修复：探针改用 0.30/0.80，winter 分支命中，snow=0.85。

## 真 bug 3（探针）水面浅色盖住地面

- 透明水面（ZWrite Off、_SiSurfShallow 浅青）铺满画面时，地面的气候差异被盖住。
- 修复：把水面移出相机视锥（x=200），地面成为主视觉；水下效果靠 `_SiWaterLineY` 深度色阶表达，
  不靠渲染水面本体。

## 环境坑（非代码 bug）

- `-nographics` 强制 GfxDevice=Null，URP `cam.Render()` 触发 `DrawBuffers() not implemented` → SIGSEGV。
  截图必须用**带图形设备的 batchmode**（不加 -nographics）。已验证 `-batchmode -quit` 正常出图。

## 验收判据（可复用）

1. 截图数 == 状态数（11/11）。
2. MD5 负控：不同状态必须产出不同画面；允许 dawn/dusk（太阳高度均≈0）这一对物理上相同。
3. 肉眼看关键帧：正午暖灰绿地面、冬季冷灰白雪、水下焦散蓝、夜间暗场。
4. shader 契约：任何 Shader.SetGlobal* 写入的变量不得在 UnityPerMaterial CBUFFER 内声明。
