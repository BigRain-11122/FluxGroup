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

## ADR-2（2026-12-10 当日勘正）vendor = 可入库暂存，硬红线只有「不进游戏包体」

- **勘正记录**：初版写成「付费资产零入库 / 适配层移入 ignore 区」，CEO 当日纠正——**「Public 仓里付费资产可以暂存啊大哥，只是不进我的自研游戏包体」**。本 ADR 以此为准，初版作废。
- **事实**：唯一持有第三方类型的程序集是 `SiliconEarth.Weather.Cozy`（2 个文件），它引 `DistantLands.Cozy.Runtime`；`SiliconEarth.Weather.Runtime` 与 `SiliconAtmosphereHost` 零第三方依赖（只读 `CZY_*` 全局 shader 变量）。体量：COZY 512.8MB/1852 件（`.cs` 133）、Water 88.2MB/492、Shader 125.7MB/404、GUI 2.46GB/50911。
- **三层裁定**：
  1. **存储层**：`Assets/_External` 允许存在、允许入库，不再一刀切 ignore；
  2. **入库层**：只提交「编译/运行必需的最小集」（`*.cs` / `*.asmdef` / 说明与许可）；素材与大件留盘，体积红线（单件 ≤20MB、单批 push ≤200MB、>95MB 禁入）不因此放宽；
  3. **发行层（唯一硬红线）**：付费资产不得进 `Build` / `Builds` / `Assets/StreamingAssets` 出货面。
- **落地**：`engine/.gitignore` 改「全忽略 + 白名单放行 Vendor 代码/说明」；Cozy 适配层回归自研树 `Assets/SiliconWeather/Integrations/Cozy`；本批实提交 **382 件 / 1.85MB**（COZY + Water + Shader + GUI 的 `.cs`/`.asmdef`）；新闸 `silicon-earth/tools/vendor_boundary_check.py`（B1 出货面零 `_External` / B2 入库白名单 / B3 来源登记）。
- **副产品**：`versionDefines` 仍不适用于 `Assets/` 下插件（只认 UPM 包），但最小集入库后新机 clone 直接可编译，不再需要条件编译。
- **回滚**：把白名单否定删掉即回到「整区不入库」。

## ADR-3　tracked 资产的缺失引用 = 自研占位 + GUID 重指向

- **事实**：191 个 `.mat`（243 处）、`Hero_Toon.prefab`（732 处）、2 个场景引用了被 ignore 的外部资产。
- **选项**：A 把被引用的那一小部分入库 ｜ B 换自研资产 ｜ C 保留原 GUID 的空占位 ｜ D 自研占位 + 把引用改指新 GUID。
- **裁定 D**，A/B/C 否决：A 无必要（付费资产现已允许入库，问题不是许可而是 GUID 双份）；B 是美术重做，成本与本次目标不符；C 会在「有 _External 的美术机」上产生**同 GUID 双份**（Unity 随机取一个并报重复）。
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
