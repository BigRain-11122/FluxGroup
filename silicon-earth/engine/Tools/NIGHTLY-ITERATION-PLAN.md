# 硅基世界 · 夜间自动化迭代计划（2026-12-08）

> 目标：每晚无人值守运行测试 → 发现问题 → 修复 → 重测 → 写回执；逐步完善已有模块。
> 纪律：静态检查不算闭环；每轮必须 batchmode 真跑；失败归零重跑；不删用户/其他会话的改动。

## 1. 每晚固定流程（按序，不跳步）

1. **快照**：记录当前 git 状态、测试基线、上一晚回执到 `subsidiaries/cph4/tools/closure-reports/nightly-<date>/`。
2. **编译真验**：`Tuanjie 2022.3.62t19 -batchmode -executeMethod SiliconBatchTest.Run`（已验证命令）。
3. **E2E 整链断言**：batchmode 内跑 3 轮 `SiliconE2EProbe`（27 项：场景接线/桥接全局/相机 UI/水体/设置）。
4. **版权闸**：`python subsidiaries/cph4/tools/check_ip_originality.py` 必须 PASS。
5. **差异审查**：对比今日与昨日回执，列出新 FAIL / 退化项。
6. **修复循环**：每个 FAIL 生成一条修复记录（问题→修法→验收判据），修复后重跑 batchmode；连续 3 次 PASS 才算闭环。
7. **模块迭代**：每晚只挑 1 个已有模块深化（不铺开），优先级见 §3。
8. **报告**：写 `subsidiaries/cph4/tools/closure-reports/nightly-<date>/summary.md`，含通过/失败/修复/仍未决。

## 2. 测试用例集（必须保留并扩展）

### 已落地用例（SiliconE2EProbe.cs）
- 场景接线：MainCamera / CameraRig / CozyBridge / EventSystem。
- 桥接输出：17 个 `_SW_*`/`_Si*` 全局有限、LIGHT_NOT_ZERO。
- 相机/UI：HFOV≤120、Canvas、UIScaleAdapter。
- 水体：SW2 Toon 材质挂载。
- 设置：分辨率持久化。

### 待补用例（按风险排序，每晚补 1-2 条）
1. 四时刻（0/6/12/18）→ 光强 0.14→1.2、环境托底 0.22→0.06、星点夜 0.9/昼 0。
2. 四季（Spring→Winter）→ `_SW_Snow` 冬=1 其余=0、四组全局互不相同、无 NaN。
3. 天气 Rain → `_SW_WeatherRain`>0、`_SW_Wetness`>0、云覆盖上升、水面涟漪/波高>0。
4. 天气 Snow → 雪粒子 emission>0、`_SW_Snow`=1。
5. 天气 Fog → `_SW_FogDensity`>0，同机位水面像素与晴天不同。
6. 场景 Play→退出→重进 → 桥接宿主仅 1 个、无重复挂载。
7. PC 四档切换 → Tier 匹配、无报错、设置经 3 次重启保持。
8. 性能基线 → 1080p/1440p/4K 固定机位各 3 次，平均/1% low/显存取中位。

## 3. 模块迭代队列（每晚选 1 个）

1. **设置页**（UX 席 P0）：切换真正调 Apply；Rollback 恢复四项；倒计时禁 Esc 隐藏；首启确认/关闭都写 done。
2. **相机**（UX 席 P0）：切档 tween；aspect>2.1 默认 clampHorizontal；停止写全局阴影距离。
3. **美术一致性**（美术席 P0）：统一色板权威；修环境双重计入；描边屏幕等宽；Sky 吃雾；四时段 Volume。
4. **合规**（合规席 P0）：EULA 全文、购买凭证、AI 披露实填、POLYGON/MK Toon 构建闸。
5. **闭环器**（QA 席 P0）：Runner 独立回执、源码哈希 streak、补 Editor.log 门禁。

## 4. 自动化脚本

- `subsidiaries/cph4/tools/nightly-iteration.ps1`：参数 `-Project`、`-MaxRounds`（默认 3）、`-ReportDir`。
- 调用方式：由定时作业在晚上执行；也可手动 `powershell -File subsidiaries/cph4/tools/nightly-iteration.ps1`。
- 脚本只跑测试与写回执；修复由 AI 会话在下一轮根据回执执行（不自动改代码，避免盲改）。

## 5. 边界

- 不修改用户/其他会话的既有改动（git status 中 MV/social/evidence 等非本线文件）。
- 商业资产只按 EULA 使用；不复制源码进自研代码库。
- POLYGON 不进交付链。
