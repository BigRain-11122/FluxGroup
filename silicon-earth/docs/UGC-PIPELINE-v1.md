# UGC 产线 v1（源 → AssetBundle → StreamingAssets → 回执）

> P0-4 · 2026-12-10 · 对象：`silicon-earth/world/ugc/` → `silicon-earth/engine/Assets/StreamingAssets/ugc/`
> 三件套：`tools/ugc_manifest.py`（清单）→ `Assets/UGC/Editor/UgcBundleBuilder.cs`（打包）→ `tools/ugc_receipt_check.py`（出口闸）。

## 1. 源格式要求

```
silicon-earth/world/ugc/<任意层>/<包目录>/
├── package.json        # 契约 CONTRACTS/ugc-package.schema.json v1.1（id/version/type/entry/deps/sandbox/moderation 必填）
└── ...                 # 包内资产，原样保留相对路径；不许有代码
```

- 识别规则：**只认 `package.json`**。目录里没有就不算包（`world/ugc/assets`、`tuanjie`、`tmp` 等素材目录不是包）。
- 校验：`package.json` 必过 `tools/ugc_package_check.py` 的规则（含 deps 跨检、region 枚举 R01–R09）。不合格的包不进清单，逐条报原因。
- `entry` 必须指向包内真实存在的 `.prefab / .png / .asset / .json`。缺文件 = 打不出包（构建会 rc=1）。
- 清单里的 `files` = 包目录内全部普通文件（跳过 `.` 开头与 `*.meta`）。

## 2. 生成清单（仓库侧，不需要引擎）

```powershell
cd D:\FluxGroup\silicon-earth
python tools\ugc_manifest.py
```

产出 `world/build/ugc-manifest.json`（api=`ugc-manifest/v1`，每包 `content_hash` + 逐文件 `sha256/bytes`）。rc=0 才继续。

漂移检查（改了包源码没重生成清单，会红）：

```powershell
cd D:\FluxGroup\silicon-earth
python tools\ugc_manifest.py --check
```

| rc | 含义 |
|----|------|
| 0 | 全合格、清单与磁盘一致 |
| 1 | 有不合格包，或清单漂移 |
| 2 | 参数/环境错误（`--root` 不存在、`world/ugc` 不存在、契约缺失、一个包都没有） |

## 3. 编辑器批处理（需要团结引擎）

```powershell
& "D:\Tuanjie\Editors\2022.3.62t19\Editor\Tuanjie.exe" -batchmode -quit `
  -projectPath "D:\FluxGroup\silicon-earth\engine" `
  -executeMethod SiliconEarth.Ugc.Editor.UgcBundleBuilder.BuildFromArgs `
  -ugcManifest "D:\FluxGroup\silicon-earth\world\build\ugc-manifest.json" `
  -ugcOut "Assets/StreamingAssets/ugc" `
  -logFile "D:\FluxGroup\silicon-earth\world\build\ugc-build.log"
Write-Output "EDITOR_RC=$LASTEXITCODE"
```

- `-ugcOut` 可省，默认 `Assets/StreamingAssets/ugc`（相对 `engine/`）。
- 无头起不来时加 `-force-d3d11`（本工程既有实测写法）。
- 产物：`<out>/<id>/<version>/<id>`（运行时约定，见 `UgcPackageLoader.DefaultBundlePath`）+ 同目录 `receipt.json`。
- 包源在工程外，构建时先拷到 `Assets/UGC/Staging/<id>/<version>/`，**打完自动删**（别提交这个目录）。
- 所有包**一次** `BuildAssetBundles` 打完；包外依赖会被复制进本包。
- 回执字段：`package_id / version / content_hash / unity_version / built_at_utc / bundles[{file,bytes,sha256}] / rc`（失败时多一个 `error`）。

## 4. 回执校验（出口闸）

```powershell
cd D:\FluxGroup\silicon-earth
python tools\ugc_receipt_check.py --check
```

逐包一行：`OK|MISSING|MISMATCH id version 细节`。

| rc | 含义 |
|----|------|
| 0 | 全过 |
| 1 | 有缺包 / 回执 rc≠0 / bundle 哈希不符 / content_hash 与清单不符 |
| 2 | 无回执目录，或找不到 `ugc-manifest.json` |

## 5. 判据：无 rc=0 回执，不许进包

1. `python tools/ugc_manifest.py --check` → **rc=0**；
2. 编辑器批处理 → **rc=0**，且每包 `receipt.json` 的 `rc=0`；
3. `python tools/ugc_receipt_check.py --check` → **rc=0**。

三条任一不满足 = 不许进 `StreamingAssets`、不许出包。回执里的 `content_hash` 必须与清单同包一致（改过源没重打，这里会红）。
`unity_version` 换了编辑器版本也要重打。

## 6. 已知限制

- **本机未跑编辑器**：第 3 步需要团结 2022.3.62t19，仓库侧只交付到「清单 + 闸」。
- `world/ugc` 当前只有 1 个包 `samples/ugc-tool-wrench-001`，且 `entry` 指向的 prefab 不在包目录里（它是契约样例，不带资产）——现在跑构建会 rc=1 并写失败回执。真实包必须自带 `entry` 资产。
- 清单不可读时没有包可写回执，只能退 1（不会产出回执文件）。
- 包 id 不能等于输出目录名 `ugc`（会盖掉 `BuildAssetBundles` 的总清单），构建前会拦。
- 不做 Addressables、不加密、不签名；包外依赖在多个包之间会各存一份（无共享 bundle 去重）。
- `content_hash` 不含 `*.meta` 与 `.` 开头文件；`region` 只透传，不参与哈希。
- `ugc_manifest.py` 的 `--root` 只影响扫描与路径，契约始终取 `silicon-earth/CONTRACTS/ugc-package.schema.json`。
