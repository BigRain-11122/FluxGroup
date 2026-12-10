# 硅基世界 · 工程目录正典 v2（2026-12-08 末·已验证状态）

> 取代 v1。v1 里标「未来/待建」的多项已成事实，本版只写**盘上可核验**的状态，不写愿景当现状。
> 上位：ENGINE-BASE-v1.md（世界层宪法）· OWNERS.json（Unity 模块所有权）· ../OWNERS-world.json（世界模块所有权，权威树在 silicon-earth/ 根）· STATUS.md（运行态总账）。
> 权威判据：本机自检 `run_checks.ps1`；任何宣称以输出为准，不靠印象。

## 一 这套工程是什么（一句话）
`D:\FluxGroup\silicon-earth\engine\` = 硅基世界**唯一工程定稿**：Unity 客户端（渲染/交互）+ 世界权威（SiliconEarth Python）+ 自研 shader/天气 + 全套正典。
远程干净仓：`git@github.com:BigRain-11122/SILICONVERSE.git`（main），只含自研，不含商业素材。

## 二 目录树（盘上实测，非愿景）
    engine/
      Assets/                     Unity 树
        _Reference/               [未建] 参考资产位（当前商业素材仍在 Assets/MK、StylizedWater2、ThirdParty，已 .gitignore 不入库）
        _Archive/                 体素遗留归档位（gitignored）
        SiliconToon/               自研卡通 PBR/水体/描边 + Includes（纯 shader，无 asmdef，合理）
        SiliconWeather/            24h 时钟/六态/_SW_* + Runtime.asmdef + Tests
        RegionView / UGC           各自 asmdef + Tests（已真拆）
        Editor / Scripts / Scenes / Art / Settings / StreamingAssets
      （SiliconEarth/ 已于 2026-12-09 整体删除：世界树权威位置是 D:\FluxGroup\silicon-earth\ 根——
        modules/ ×19 · CONTRACTS/ · tools/ · subsidiaries/cph4/docs/ · OWNERS-world.json · PLAN.json 都在那里；
        任何仍引用 engine/SiliconEarth/ 旧路径的工具与文档一律按根树改写）
      Docs/external/               全仓精选 145 份硅基世界文档（4.6MB，带 _INDEX.md）
      subsidiaries/cph4/tools/                       check_ip_originality.py / engine_module_health.py / verify_clean_build.py(干净构建闸) / gameplay_gate.py(玩法闭环闸) / trace_gate.py(三处留痕闸) / gameplay_loop.py(玩法状态机) / gameplay_autodrive.py(24h自驱适配) / 调研件
      run_checks.ps1               一键自检（IP + 干净构建 + 模块 + 居民全量闸）
      SiliconEarth/DESIGN/radar/   雷达调研候选报告（开放世界/手游小游戏/老游戏/影视动画，未过委员会裁决不得落地）
      DIRECTORY-CANON-v2.md / MULTI-MODULE-PARALLEL-DESIGN.md / STATUS.md / README.md
      Build/Windows/SiliconEarth.exe  StrictMode 出包产物（可运行，含 region-view.json 快照）

## 三 模块化真实进度（诚实，不吹）
- **已真拆 asmdef（6 个）**：RegionView / SiliconWeather / UGC 各含 Runtime + Tests；三者互相隔离、单向依赖。
- **未拆**：`Assets/Scripts`（质量秒选等，仍在默认 Assembly-CSharp）、`Assets/Editor`（探针/构建脚本，仍在默认 Assembly-CSharp-Editor）。`_Core/` 目录尚未建（公共基座/契约尚未落地为独立程序集）。
- **SiliconToon 已不是纯 shader**：2026-12-09 实测 `Assets/SiliconToon/Runtime/` 有 8 个 `.cs`（SiliconWaveState / SiliconWaveField / SiliconWaterSample / SiVolumeDriver / SiWaveSelfCheck / SiUnderwater / SiPlanarReflection / SiFoliageInteractor），**无 asmdef** → 落默认 Assembly-CSharp，`engine_module_health.py` 判硬缺口（rc=1）。补 asmdef 必须开引擎做「加 asmdef → 编译验证 → 红则修引用」闭环。
- 世界树 19 个模块天然按目录分，配合 `OWNERS-world.json` 一模块一 owner；跨模块只走 `CONTRACTS/` 契约，禁 import 内部实现。
- 拆 Scripts/Editor/建 _Core 会动程序集边界，**必须开引擎做「加 asmdef → 编译验证 → 红则修引用」闭环**，不得盲改把绿包搞崩。

## 四 版权与分离（硬边界）
- 干净工程 git 只含自研；商业资产（MK Toon / StylizedWater2 / COZY / POLYGON 约 7G）在 `Assets/MK`、`Assets/StylizedWater2`、`Assets/_External/Vendor/ThirdParty`、`Assets/_External/Reference/_Reference`，全部 .gitignore，不入库。
- `check_ip_originality.py`：比对源含 _Reference/MK-Toon、ThirdParty/VFX/COZY、ThirdParty/Shader/MISC-060、ThirdParty/Water/StylizedWater2；源缺失即 rc=2 硬失败（防假绿）；`SILICON_REF_ROOT` 可重定向。新增 .cs 首行须带「硅基世界原创」声明头。
- `verify_clean_build.py`（2026-12-09 版权席 FAIL 后补）：三闸 G1 git 索引无 POLYGON 渲染图/_Reference、G2 构建路径无商业 shader 特征、G3 产物无第三方 DLL；带负控自测；已接入 run_checks.ps1 硬闸。此前 4 张 `Showcase/Polygon/polygon_*.png` 已 git rm --cached + .gitignore，POLYGONToon 原型材质与旧 Build 商业 DLL 移隔离区。
- 发布干净包前确认上述路径为空；参考资产仅在 dev/staging 挂入；SILICONVERSE 远程可用(HEAD faacedd9d)但当前 upload-ready=0（无闭环玩法项），按「闭环一个上传一个」不空推。

## 五 多机并行规则（D17 扩展）
- 远程：FluxGroup 只留 main；SILICONVERSE 为干净基线仓。
- 本地：3 分支（main / silicon-earth / codex/silicon-earth-main-20261207）；18 个旧分支已打 `archive/<名>` tag 后删。
- 每台机器一 worktree，只写自己 owner 的模块目录；共享段（CONTRACTS/tools/正典）只集成席改。
- 大文件红线：>20MB 单件不入库、>95MB 绝对禁入、LFS 需 CEO 批；生成物（Library/Temp/Logs/.codely-cli）不入库。

## 六 验收判据（当前全绿，均已实测）
| 闸 | 结果 |
|---|---|
| IP 原创闸 | PASS（0 雷同、0 缺声明头） |
| 模块健康闸 | **FAIL（硬缺口 1）**：SiliconToon 有 8 个 Runtime `.cs` 却无 asmdef；软提示 3（m-a1-tile / m-a4-engine / m-f5-onboard 缺 tests）。2026-12-09 修好脚本后实测——此前记的「硬缺口 0」是脚本崩溃（世界树路径已失效）造成的假绿 |
| 居民智能体 run_all | 11 层全 PASS（selftest 38/38，真值 13977 人/day885） |
| 玩家构建 | PASS（StrictMode，Build/Windows/SiliconEarth.exe + SiliconEarth_Data + region-view.json） |
| 干净构建闸 | `verify_clean_build.py` → PASS（G1/G2/G3 全 0 命中，负控 PASS） |
| 玩法闭环闸 | `gameplay_gate.py` → PASS=13 FAIL=0（48 套全覆盖/规格自洽/负控 7/7） |
| 三处留痕闸 | `trace_gate.py` → `--self-test`=PASS（正样本1+负控5，删任一处判红）；真实数据 `283/283` help 事件三处齐全（事件流+memory.json kept+state.json 区数值），PATH-MISSING 负控 rc=2 拒假绿（2026-12-09 夜间硬化实测） |
| 一键总闸 | `run_checks.ps1` → **CHECKS=FAIL**（MODULE_RC=1，见上一行）；IP / CLEAN / RESIDENT 三闸本轮未复跑 |
| 三切片渲染 | 链路 PASS（实例化35/换材质143/蒙皮80），但**取景缺陷 PNG 9-12KB 肉眼空背景→标 blocked，非验收 artifact**（见 subsidiaries/cph4/tools/slice-asset-manifest.md 顶部） |
- 环境限制（非工程问题）：本机 `-runTests` 因 licensing abort 无 XML，测试代码在仓需 licensed CI runner；batchmode 必须带 `-quit`；RenderTexture 出图**禁 `-nographics`**（全灰假绿）；PowerShell `& GUI.exe` 不等待，用 `Start-Process -Wait`；清编辑器进程前必验归属（误杀过 CEO 会话）。

## 七 真值口径（禁写死快照）
- 人数 13977（读 people.json）、公共日 885（读 time.json）；宣传口径「389 个被记住的人」。
- 材质 URP/Lit 2021（迁移器 dry-run 值）；shader 7 支（含水体）。
- 断言一律从真值文件读，数据演进后测试必须仍绿。

## 八 下一步（按优先级，未做的不写成已做）
1. 拆 `Assets/Scripts` 与 `Assets/Editor` 的 asmdef + 建 `_Core`（需引擎编译验证闭环）。
2. 参考资产从 Assets 挪到 _Reference 并建本地包/软链（当前已 gitignore，不入库已达标；挪动需重挂 POLYGON 探针）。
3. 3 个软提示模块补 tests（m-a1-tile / m-a4-engine / m-f5-onboard）。
4. 世界数据 → Unity 呈现（只读快照 → 场景摆居民占位），CEO 已指示「之后处理」，未开始。

## 九 目录归属（2026-12-09 收编）

`engine/OWNERS.json` 三段：**features**（功能模块）/ **shared**（只集成席）/ **frozen**（谁都不许，含集成席）。

- 2026-12-09 收编进 shared（此前无主）：`engine/subsidiaries/cph4/tools/`（177 件）、`engine/subsidiaries/cph4/docs/`（149 件）、`engine/run_checks.ps1`、根级正典（`DIRECTORY-CANON-v1/v2`、`MULTI-MODULE-PARALLEL-DESIGN`、`ENGINE-BASE-v1`、`ART-DIRECTION`、`STATUS`、`THIRD-PARTY-NOTICES`）、`engine/Assets/UniversalRenderPipelineGlobalSettings.asset`。
- 2026-12-09 收编进 shared（Assets 内，原无主）：`Settings/`、`StreamingAssets/`、`_TerrainAutoUpgrade/`；`Scripts/` 取代原写的 `_Core/`（盘上不存在）。
- frozen：`_Archive` / `_Reference` / `ThirdParty` / `Probe3D`——`engine_guard.py` 优先拦截，集成席也拦。
- 世界树归属看 `../OWNERS-world.json`（`python tools/module_map.py --write` 派生，禁手改）与 `python tools/module_map.py --coverage`（无主入库路径报告）。
