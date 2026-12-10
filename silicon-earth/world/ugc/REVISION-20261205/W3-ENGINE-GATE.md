# W3 引擎席落地门报告（2026-12-06，job 15 授权）

> 口径：证据原则=「agent 报告不算证据；NOT ASSESSED 不算通过；BLOCK 不得报 PASS」。
> 本文件只记录本席实际写入的文件与实跑命令输出。**T 门仍为 BLOCK**，本次推进的是
> 骨架内可静态验证的纯逻辑，不是引擎装载、不是实机截图。

## 一 本轮写入（权限内）

| 文件 | 动作 |
|---|---|
| `silicon-earth/modules/m-a4-engine/project/Assets/Scripts/SiliconCameraRig.cs` | 改：定版常量保持 art-world-v1；新增 `CameraSnapshot`（只读快照）、canonical JSON + SHA-256 digest 重算、`PinnedCameraRig`（pan/像素吸附/校验） |
| `.../UgcPackageLoader.cs` | 改：禁字段递归词法扫描、候选内容 digest、相机/版本/单位规则、不可变快照装载器（解析与 IO 仍 fail-closed） |
| `.../PlacementComposer.cs` | 改：五类几何→四类占用映射、3D 毫米格占用、跨块单实例登记、事务回滚、净空被占禁用能力并定位 blocker、块键 floor 除法与吸附 |
| `.../EngineContractSupport.cs` | 新增：纯 C# canonical JSON 读写、SHA-256 包装、floor/snap 整数运算；无任何 `UnityEngine`/URP 符号 |
| `silicon-earth/world/ugc/REVISION-20261205/W3-ENGINE-GATE.md` | 新增（本文件） |

未写：任何 `.meta`、`DECISIONS.md`、`silicon-earth/world/ugc/tools/`、`test/`、场景、schema、`module.json`；未执行 `git add`/`git commit`。
新 `.cs` 无 `.meta`，导入器是否生成 NOT ASSESSED。

## 二 已实现的最小逻辑（可静态验证部分）

1. **定版机位**：正交、Euler 55/25/0、`orthographicSize=13`、`distance=44`、PPU/pxPerM=96、
   1152px/12m 块、48m 域、毫米存储、四档世界朝向；25° 仅投影。`CameraSnapshot.FromContract()`
   只读，无 setter、无可变数组。
2. **digest 校验**：`CanonicalCameraJson()` 用固定数字字面量重建 art-world-v1 的 camera block
   （`sort_keys` + 紧凑分隔符 + `ensure_ascii=false`），`Sha256Hex` 算 `sha256:` 前缀摘要，
   与 `ExpectedCameraDigest` **逐字节 Ordinal 比较**。实算结果 = `sha256:db601ffa…36053a`，与
   `art_world_check.py` 的 `sha(camera)` 完全一致（见第五节）。
3. **包规则**：`effects`/`affects` 递归扫描（含字符串内嵌 JSON）、通道四/八口径分离、
   候选内容 digest（覆盖 workId/version/role/params.values/通道哈希）、相机漂移拒绝、
   `requires.units` 校验、版本可满足性恒 NOT ASSESSED。`review.status` 不等于 adopted。
4. **五类几何 / 四类占用**：`Solid/Walkable/Install/Clearance/Anchor` → `solid/walkable/install/clearance`，
   `Anchor` 无体积不产生占用；碰撞只取 Solid+Install，行走面另取 Walkable，禁用 sprite-alpha 推导。
   占用用 250mm 三维格：同一 XZ 不同 Y 不互撞（墙牌共面不同高），雨棚上方占用、下方可走。
5. **跨块单实例**：`WallPlacementComposer` 单一实例注册表 + 12m 块只存 instanceId 索引；
   一个跨两块的墙实例 = 1 个 `PlacedInstance` / 2 个 `BlockIndexEntry`；重复 instanceId 整批回滚。
6. **净空禁用能力**：`GetCapabilityStatus` 对 Clearance 盒逐格查 Solid/Install；
   命中返回 `Enabled=false` + `DisabledReason=clearance.occupied` + **blocker instanceId + 格位毫米坐标**，
   不自放行；实例自身的实体不算 blocker；无净空/能力缺失也返回带定位的禁用态。
7. **失败关闭**：JSON→DTO 解析、目录 IO、Prefab/碰撞/导航、SHA-256 运行时可用性全部 NOT ASSESSED，
   不构造虚假 PASS；版本 API 一律 NOT ASSESSED。

## 三 T 门现状

| 门 | 判据 | 当前结果 |
|---|---|---|
| **T 团结装载** | `UgcPackageLoader`/`PlacementComposer` 在团结实机加载 2 件、fallback=0、有截图 | **BLOCK（未变）**。本轮无引擎编译、无场景绑定、无实机运行、无截图；`VERSION.md` 缺失；L2 权威运行时数据仍 BLOCK。纯 .NET 逻辑通过不等于引擎装载通过 |
| W 世界坐标 | `art_world_check.py` | **PASS**：`ok=true` / `passes=16` / `failures=[]` / rc=0 |
| A 资产底座 | `asset-check.mjs samples/repair-shop/assets.json` | **PASS**：`ok=true` / `passes=33` / `failures=[]` / rc=0 |
| G0 判据可信 | `verify-pin.mjs` + `judge.mjs --json --level unit` | **FAIL（本轮实跑，先于本文件存在）**：`verify-pin` rc=1 `CHANGED tools/silicon_channels.py`；judge `verdict=FAIL / pinOk=false / testOk=false / failed=1 / testCode=tests-failed / run-all-exit:1 / total=63 / unitGroups=63 / cases=45 / contractOk=true / added=7 条 plot.schema.json 键`。本席未改 tools/test；不得 `--update` 重钉 |
| 纯 .NET 语法/逻辑 | 仓库外临时 console（net9.0）放入 4 份 `.cs` 后 `dotnet build` + harness | **PASS**：0 error / 100 warning（全为反序列化 DTO 可空性 CS8618/CS8600/CS8601/CS8602/CS8625）；harness **16/16 PASS**。**仅证明语法与纯逻辑自洽，引擎编译仍 NOT ASSESSED** |

T 门从 BLOCK 转 PASS 仍需：引擎版本钉死 → 编译通过 → 场景按定版机位重建 → 装载 2 件 →
fallback=0 → 实机截图 → A1–A10 回执。缺任一环均不得报 PASS。

## 四 场景 YAML 静态核对（本轮实跑，结果=漂移，不是修复）

| 场景文件 | orthographic | ortho size | 相机 Transform（fileID 对应） | 换算 Euler | 与 art-world-v1 差异 |
|---|---|---|---|---|---|
| `silicon-earth/modules/m-a4-engine/project/Assets/Scenes/FirstStreet.unity` | 1 | **8** | `&1289113204` rot `(0,0,0,1)`, pos `(12,6,-10)` | **0°/0°/0°** | ortho 8≠13；pitch 0≠55；yaw 0≠25；dist≠44 |
| `silicon-earth/world/ugc/tuanjie/FluxStreet/Assets/Scenes/FluxStreet.unity` | 1 | **7.4** | `&21435745` rot `(0.5,0,0,0.8660254)`, pos `(2.5,21.520508,-10)` | **60°/0°/0°** | ortho 7.4≠13；pitch 60≠55；yaw 0≠25；dist≠44 |

PPU 不在这两份场景 YAML 内：`ENGINE-INTERFACE.md` 记录 A4=PPU32、FluxStreet=PPU192，均≠96（文档证据，非 YAML 实测）。
两场景都未改；重建场景属 R5/T 门工作，本轮只核对并记账。

## 五 静态验证命令与实跑输出（可复现）

在 `K:\Fluxgroup\FluxGroup` 下：

```powershell
python silicon-earth\tools\art_world_check.py --json --params silicon-earth\CONTRACTS\art-world-v1.json
# {"cameraDigest":"sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a","passes":16,"failures":[],"ok":true}  rc=0

cd world\ugc
node tools\asset-check.mjs samples\repair-shop\assets.json
# {"schema":"flux.asset-check/1","passes":33,"failures":[],"ok":true}  rc=0

node tools\verify-pin.mjs
# CHANGED tools/silicon_channels.py ; [pin] 判据被改动 ; rc=1
node tools\judge.mjs --json --level unit
# {"verdict":"FAIL","level":"unit","pinOk":false,"testOk":false,"failed":1,"testCode":"tests-failed", ... "contractOk":true, ...}  rc=1
```

纯 .NET 静态检查（仓库外临时目录，本轮实跑；harness 覆盖 digest 重算、快照校验、像素吸附幂等、
禁字段扫描、块键负数 floor、吸附、碰撞分类、净空禁用/放行、跨块单实例、重复回滚、mask 冲突）：

```powershell
$d = "$env:TEMP\w3-engine-check-20261206"
dotnet new console --framework net9.0 -o $d
Copy-Item "K:\Fluxgroup\FluxGroup\silicon-earth\modules\m-a4-engine\project\Assets\Scripts\*.cs" $d -Force
Remove-Item "$d\RegionView.cs" -Force     # 不属于本次引擎席变更面
# 把验证用 Program.cs 放入 $d（本轮为临时文件，不入库）
cd $d; dotnet build --nologo -v:q; dotnet run --no-build
# 0 error / 100 warning；CANON 与 python sha(camera) 逐字相同；HARNESS PASS (0 failures)
```

digest 交叉验证（权威侧，同一 camera block）：

```powershell
python -c "import json,hashlib;p=json.load(open(r'silicon-earth\CONTRACTS\art-world-v1.json',encoding='utf-8'));s=json.dumps(p['camera'],ensure_ascii=False,sort_keys=True,separators=(',',':'));print('sha256:'+hashlib.sha256(s.encode('utf-8')).hexdigest())"
# sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a
```

T 门解锁后应执行的实机命令（**现在不可执行，NOT ASSESSED**）：团结工程按 55/25/ortho13/dist44/PPU96
重建两场景 → 导入 4 份 `.cs` → 用 `RuleBasedUgcPackageLoader.Load` 装载两份测试包 →
`WallPlacementComposer.Compose` 落位 → 截图 + fallback 计数 + A1–A10 回执。

## 六 缺件 / NOT ASSESSED 清单

1. `subsidiaries/cph4/docs/engine-reference/unity/VERSION.md` 缺失 → 引擎版本、SHA-256 运行时、JSON 解析器、Prefab/碰撞/导航 API 全部 **NOT ASSESSED**；不得声称在 2022.3.62t17 或团结 t15/t17 可编译。
2. L2 权威运行时数据（`time.json`/`events.jsonl`/`state.json`/`people.json`）本机零备份 → R5 仍 BLOCK；禁止手搓 day-1。
3. schema 冲突：`ugc-package.schema.json` 钉 `pitchDeg=60/yawDeg=0`，art-world-v1 钉 55/25；每份合 schema 的包都会被相机闸拒绝，这是正确行为，不得放宽；R5 重烘并重钉。
4. `cameraDigest` 在 `ugc-package.schema.json` 无字段位，现由调用方从 `style.json` 传入；正式归属待 R5 裁决。
5. 内容 digest 候选算法无生产者可对拍（仓内无 producer）→ 只作候选，**producer parity NOT ASSESSED**，不可当验收绿。
6. `params.values` 只保留 canonical 文本，强类型 `ParamDefinition[]` 待版本钉死解析器后补全。
7. `adoption.schema.json` 的世界结算运行时尚不存在：能力只做到状态判定，不做后果写入。
8. 两场景未重建；像素吸附的数学基与引擎实际投影是否等价 **NOT ASSESSED**。
9. 新 `.cs` 的 `.meta` 是否由导入器生成 **NOT ASSESSED**；未改/未建任何 `.meta`。
10. G0 判据漂移（verify-pin rc=1、judge FAIL）先于本任务存在，须按 G0 流程全绿 checkpoint → PROCESS-LEDGER 记行 → 重钉，禁止直接 `--update`。

## 七 结论

骨架已从「接口 + `NotImplementedException`」推进到「常量/快照/digest/五类几何/四类占用/跨块单实例/净空禁用」
的纯逻辑实现，并通过语法、类型、digest 逐字对齐与 16 项逻辑自检。
**T 门维持 BLOCK**；引擎编译、实机装载、截图与 G0 均不在本席可获得证据范围内，全部如实标注。
