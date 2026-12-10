# 硅基世界 · 科学实施计划与闭环标准（2026-12-08）

## 0. 闭环定义（硬标准）

1. 闭环 = **同一阶段、同一组判据、连续 3 次全部通过**。
2. 任一次失败 → 连续计数归零；修复后从 0 重新累计，不许“补一次算通过”。
3. 每次执行必须落盘回执（JSON：时间/阶段/判据/结果/证据路径），没有回执不算测过。
4. 静态检查与运行时检查**分别计数**；静态 3 次不能替代运行时 3 次。
5. 测试顺序固定：静态 → 编辑器内 → 运行时 → 场景 → 性能 → 发行；前一阶段未闭环，不进入下一阶段。

## 1. 分期计划

| Phase | 名称 | 判据（每轮都必须全过） | 闭环次数 | 状态 |
|---|---|---|---:|---|
| 0 | 编译与导入 | 脚本无 CS 错误；shader `ShaderUtil.ShaderHasError=false`；关键配置回读正确 | 静态 3 + 编辑器 3 | 静态已闭环 3/3；编辑器待跑 |
| 1 | 24h/天气状态机 | `SiliconWeatherProbe` PASS=11/FAIL=0；四时刻全局值符合预期；无 NaN | 3 | 未开始 |
| 2 | 天气可见联动 | 切 3 轮天气：雨雪粒子启停、云覆盖变化、水面涟漪/波高变化、雾色变化 | 3 | 未开始 |
| 3 | PC 分档 | Low/Medium/High/Ultra 各切 3 轮；无报错；帧率与显存达标；设置持久化 | 3 | 未开始 |
| 4 | 场景接线 | 主场景挂天气宿主与水面材质；启动→Play→退出→重进 | 3 | 未开始 |
| 5 | 性能基线 | 1080p/1440p/4K 固定机位各跑 3 次，记录平均/1% low/显存，取中位 | 3 | 未开始 |
| 6 | Steam 发行 | 干净账号安装、成就、云存档、Deck 验证各 3 次 | 3 | 未开始 |

## 2. 每阶段判据细化

### Phase 0 · 编译与导入
- 静态：Roslyn `/nostdlib` 语法检查无 CS1xxx；关键配置值回读正确；关键 shader 修改存在。
- 编辑器：`MonoScript.GetClass()!=null`（编译成功）；`ShaderUtil.ShaderHasError=false` 真验；Editor.log 无 error CS。
- 回执：`subsidiaries/cph4/tools/closure-reports/phase0-static.json`、`phase0-editor.json`。

### Phase 1 · 24h/状态机
- 无头探针 `[SIWEATHER-PROBE] PASS=11 FAIL=0 VERDICT=PASS`。
- 四时刻（0/6/12/18）：`_SW_LightColor` 强度 0.14→1.2；`_SW_AmbientMin` 0.22→0.06；`_SiStarStrength` 夜 0.9/昼 0。

### Phase 2 · 天气可见联动
- 切雨：粒子 emission >0、水面 ripple 生效、`_SiCloudCover` 上升。
- 切雪：雪粒子 emission >0、`_SW_Snow`=1。
- 切雾：`_SW_FogDensity`>0 且水面雾混合可见。
- 每次切天气后等过渡完成再断言。

### Phase 3 · PC 分档
- 四档连续切换，控制台 `[PCQuality] Tier=...` 与期望一致。
- 每档 60 秒：平均 ≥60（Low 可 30）、1% low ≥50、>33ms 卡顿 ≤3、每帧 GC 0B。
- 窗口/分辨率/VSync 设置经 3 次重启仍持久化。

### Phase 4 · 场景接线
- 场景有天气宿主 + 水面材质；进 Play 后 `_SW_*` 全局非 0；退出再进无重复挂载。

### Phase 5/6 · 性能与发行
- 性能：每档 3 次取中位，写回 `subsidiaries/cph4/docs/STEAM-STORE-CONFIG.md`。
- 发行：3 次干净安装均成功，成就/云存档无丢失。

## 3. 当前进度

- Phase 0 静态：**已闭环**（3/3 PASS，回执 `subsidiaries/cph4/tools/closure-reports/phase0-static.json`）。
- Phase 0 编辑器：待在团结内执行 `subsidiaries/cph4/tools/Closure/Run Phase 0`（连续 3 次）；脚本 `Assets/Editor/SiliconClosureRunner.cs` 已写好，会自动累计连续次数并写回执。
- Phase 1–6：未开始。

## 4. 回执格式

```json
{
  "phase": "0",
  "mode": "static|editor|runtime",
  "run": 1,
  "time": "YYYY-MM-DD HH:mm:ss",
  "criteria": [ { "name": "...", "result": "PASS|FAIL", "evidence": "..." } ],
  "verdict": "PASS|FAIL",
  "streak": 1
}
```
