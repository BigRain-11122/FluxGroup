# QA 与闭环审查结论（2026-12-08）

> 独立审查席输出，只读审查完成，未改任何文件。证据集=5 份回执 + 计划 + 2 份状态文档 + Runner 源码。

## 1. 不满足“连续 3 次”
- 5 份回执的 mode 分别为 static / static / static+structure / static+structure / static+content，**无一份 runtime 或 editor**；`phase0-editor.json` 不存在。
- 结构冒充功能：phaseC 8 条全是 "... present"；phaseD-final 10 条是 "... closed/present"；phaseD-bridge 10 条只是变量名字符串和 "public bool Apply()" 文本，均未读运行时全局值。
- “CLOSED”自相矛盾：ITERATION-STATUS 五项全标 CLOSED 3/3，但回执自己写明 runtime/Play 3 次仍需做，CLOSURE-PLAN §3 称 Phase1–6 未开始。
- 3 次不可核验：phase0-static 三次 time 均 "2026-12-08" 且内容逐字相同；其余回执无 run 级时刻、无 evidence 字段；phaseC.note 承认首轮 3 次全 FAIL，失败回执未留存。
- Runner 缺陷：streak 存 PlayerPrefs（跨会话残留）；每轮覆盖同一回执文件；只查 GetClass()/ShaderHasError/3 项配置，不进 Play、不读 `_SW_*`、不查 Editor.log；仍检查撤销清单里的自研件却不查 SW2/COZY shader。

## 2. 无落地回执覆盖（风险降序）
①四季；②水体随天气/雾联动；③天气状态机与粒子；④24h 四时刻全局值/NaN；⑤主场景接线 Play→退出→重进；⑥PC 四档/持久化/性能基线/Steam 发行；⑦可玩性（输入/相机/UI）。

## 3. 待补用例（输入→断言）
1. 四季 Spring→Summer→Autumn→Winter 各 60s → 四组 `_SW_LightColor/_SiCloudCover/_SW_Wetness/_SW_Snow` 互不相同，冬 `_SW_Snow`=1。
2. COZY Rain → 雨粒子 emission>0、`_SW_WeatherRain`>0、`_SW_Wetness`>0、云覆盖上升、SW2 ripple/波高>0。
3. Snow → 雪粒子 emission>0 且 `_SW_Snow`=1。
4. Fog → `_SW_FogDensity`>0，同机位水面像素与晴天不同。
5. 0/6/12/18 → 光强 0.14→1.2、环境托底 0.22→0.06、星点夜 0.9/昼 0，探针 11/0。
6. Build Main Scene→Play→移动/相机/UI 1080p/4K → 位移、`_SW_*` 非 0、UI 无裁切、Console error=0；退出重进桥接宿主仅 1 个。
7. Low→Medium→High→Ultra 各 60s 且重启 3 次 → Tier 匹配、帧率/卡顿/GC 达标、设置保持。
8. 固定机位 1080p/1440p/4K×3 → 平均/1% low/显存取中位并写回商店配置。

## 4. 最高优先级建议
1. 立即把 ITERATION-STATUS 五项 CLOSED 改标“静态/结构 PASS、runtime MISSING”，按 §0.5 禁止进入 Phase3+。
2. 修 Runner：每轮独立回执（时间/判据/结果/证据路径）、streak 绑资产哈希并清 PlayerPrefs、补 Editor.log CS 与 `_SW_*`/粒子断言，连续 3 次产出 `phase0-editor.json`。
3. 补四季/水体/天气/场景可观测断言并做 3 次运行时全绿，再谈性能与发行；FAIL 从 0 重计。
