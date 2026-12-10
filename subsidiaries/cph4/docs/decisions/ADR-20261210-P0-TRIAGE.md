# ADR-20261210 · 硅基宇宙三条 P0 的裁定

> 依据：CEO 2026-12-10「你快点自己科学决策」= 全自动化裁决权（可由判例/台账推导者直接执行）。
> 本件每条都写「事实 → 选项 → 判据 → 裁定 → 落地 → 回滚」。

## ADR-1　engine 定性 = 主仓子目录（不建独立仓）

- **事实**：`silicon-earth/engine` 无 `.git`；1975 文件已由主仓跟踪；`Assets/_External` 有 Reference 137921 件 / Vendor 53665 件，全部不进库；团结编辑器物理单实例（只有一台机器能开）。
- **选项**：A 保持主仓子目录（现状）｜B `git subtree split` 拆独立仓、恢复 SILICONVERSE 在役。
- **判据**：①冲突面积 ②体积 ③迁移成本与可逆性 ④并行收益。
- **裁定 B 否决**：单实例约束下独立仓不产生任何并行收益；拆分要重写历史 + 全仓引用 + 十闸与 hook 改造，且恢复远程仓属「对外动作」（CEO 2026-09-19 令：建远程仓须走既有自动化机制）；体积问题已由 `engine/.gitignore`（Library/Temp/_External）解决。
- **落地**：`GIT-GOVERNANCE-v1.json` 增 `engine` 块（`independent_repo: false`）；SILICONVERSE 改 `archived: true`；新增闸 `silicon-earth/tools/engine_state_check.py`（E1：engine 出现 `.git` 即 FAIL）。
- **回滚**：删掉 governance 的 engine 块与该闸即可；磁盘无迁移动作。

## ADR-2　vendor = 付费资产零入库，Cozy 适配层移入可选区

- **事实**：唯一持有第三方类型的程序集是 `SiliconEarth.Weather.Cozy`（2 个文件），它引 `DistantLands.Cozy.Runtime`；`SiliconEarth.Weather.Runtime` 与 `SiliconAtmosphereHost` 零第三方依赖（只读 `CZY_*` 全局 shader 变量）。
- **选项**：A 把 Cozy Runtime 133 个 `.cs` 入库 ｜ B 适配层与 Cozy 同放 `Assets/_External`（可选区），主工程零硬依赖 ｜ C asmdef 用 `versionDefines` 条件编译。
- **判据**：①许可 ②新机 clone 能否编译 ③改动面积。
- **裁定 B**，A/C 否决：
  - A 违反「付费资产不得再分发」——主仓是公开仓（4 个公开仓），DistantLands Cozy / Synty POLYGON 属付费许可，入库即再分发，触发版权与账号风险（CEO 2026-10-14 账号安全令）。
  - C 不可行：`versionDefines` 的 expression 只认 UPM 包版本，Cozy 落在 `Assets/` 下不是 UPM 包。
  - B 的效果：新机 clone **不编译** Cozy 程序集、主工程照常编译；有素材的机器把适配层放回即恢复全部功能。
- **落地**：`Assets/SiliconWeather/Integrations/Cozy` → `Assets/_External/Provided/Integrations/Cozy`（`git rm --cached` + 磁盘移动）；`silicon-earth/docs/EXTERNAL-ASSETS-v1.md` 写恢复步骤。
- **回滚**：移动回来 + 重新 `git add`。

## ADR-3　tracked 资产的缺失引用 = 自研占位 + GUID 重指向

- **事实**：191 个 `.mat`（243 处）、`Hero_Toon.prefab`（732 处）、2 个场景引用了被 ignore 的外部资产。
- **选项**：A 把被引用的那一小部分入库 ｜ B 换自研资产 ｜ C 保留原 GUID 的空占位 ｜ D 自研占位 + 把引用改指新 GUID。
- **裁定 D**，A/B/C 否决：A 仍是付费资产入库；B 是美术重做，成本与本次目标不符；C 会在「有 _External 的美术机」上产生**同 GUID 双份**（Unity 随机取一个并报重复）。
- **落地**：`silicon-earth/tools/stub_external_refs.py`（`--check` 干跑 / `--apply` 落地，确定性新 GUID = `md5(旧 guid)[:32]`），占位资产落 `engine/Assets/SiliconEarth/Art/Placeholders/<Kind>/`；支持 Texture2D / Sprite / Material 三类，Shader 与 Audio 只报不改（列债）。
- **判据**：`--check` 报 0 缺失；`engine_state_check.py` E4 连续为绿；编辑器 Reimport 后无 missing 贴图。
- **回滚**：`git checkout -- <改过的 YAML>` + 删占位目录。

## ADR-4　UGC 产线（v1.1 解锁条件之一）

- **事实**：`world/ugc` 1498 件素材；`engine/Assets/StreamingAssets` 仅 2 项；`Assets/UGC` 有运行时与样例 bundle 目录。
- **裁定**：源清单（Python）→ AssetBundle（编辑器批处理）→ `StreamingAssets/ugc/<id>/<version>/` → `receipt.json`；`ugc_receipt_check.py` 校验哈希，**无 rc=0 回执不许进包**。
- **状态**：工具链本轮落地；首个包需编辑器实跑（不作为本 ADR 的完成判据）。

## 本轮不做（明确列债）

1. 付费资产的许可文本（`_External/SOURCES.md` 五项待补）。
2. 占位之间的视觉质量（占位是 4×4 纯色，仅保证引用自洽与不粉红）。
3. 引擎首包构建（需编辑器，见 v1.1 验收）。
