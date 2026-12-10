# engine · 硅基地球客户端工程（团结 2022.3.62t19）

> 独立工程单元，直接挂在 `silicon-earth/` 根下（CEO 令 2026-12-03「工程独立放出来」）。基座裁决=`../DECISIONS.md` D16，协作机制=D17。

## 一句话
一个文件夹一个机器；我（公司生产力机·集成席）每隔一段时间拉取功能分支，过三闸后接入基线；红就退回，不进基线。
**为什么存在、服从什么**（公理→工程约束、势力格局→画面读法、三次跃迁→要留的口子）见 `engine/ENGINE-BASE-v1.md`；地基体检 `python modules/m-a4-engine/subsidiaries/cph4/docs/engine_base_check.py`。

## 目录与所有权（正身 `OWNERS.json`）
```
engine/
├── Assets/_Core/      集成席：启动/组合根/快照读取/全局服务
├── Assets/Scenes/     集成席：主场景（只加载，功能走附加场景）
├── Assets/Editor/     集成席：构建与导出（FirstStreetBuild.BuildWindows）
├── Assets/<Feature>/  一个功能文件夹一个 owner（RegionView / Art / WorldScene / Interaction …）
├── Packages/          集成席独占
├── ProjectSettings/   集成席独占
└── OWNERS.json        集成席独占
```
`python tools/engine_guard.py --base origin/engine-baseline --head <分支>`：改动路径不在该分支功能目录内即 rc=1（越界当场红）。

## 功能机器怎么干活
1. `git switch -c feat/<文件夹> origin/engine-baseline`
2. 只写自己的 `Assets/<文件夹>/`（含 `.asmdef` 与 `Tests/`），不动别人的目录、不动 shared 段。
3. 自验：`Tuanjie.exe -batchmode -nographics -quit -projectPath engine -runTests -testPlatform EditMode`（或本目录测试）
4. push 分支，等集成席接入；不进基线就不算完成。

## 集成席怎么接入（每一段时间的节律）
1. `git fetch` → 对每个 `feat/*`：`git merge --no-ff`，冲突用 Tuanjie YAML 合并器（`Editor/Data/subsidiaries/cph4/tools/UnityYAMLMerge.exe`）。
2. 三闸：`engine_guard`（所有权）→ 无头编译（`error CS` = 0）→ `-runTests` EditMode → `FirstStreetBuild.BuildWindows` 出包。
3. 全绿才推进 `engine-baseline`；任一红=退回该分支并留一行到 `REPORTS/ENGINE-INTEGRATION-<日期>.md`。

## 为什么这样分工（科学依据）
- 场景/预制件是 YAML，多人同改必冲突 → 所有权隔离 + 附加场景，主场景不被人碰。
- 功能之间编译隔离（`.asmdef`）→ 一处坏不拖垮全工程，测试按功能跑。
- 包清单与项目设置是全局开关 → 只许集成席改，避免"我这边能跑你那边不能"。
- 守卫机械判越界 → 不靠自觉；闸门决定进不进基线 → 不靠口头。

## 构建
```
"C:\Program Files\Tuanjie\Hub\Editor\2022.3.62t19\Editor\Tuanjie.exe" -batchmode -nographics -quit ^
  -projectPath D:\FluxGroup\silicon-earth\engine -executeMethod FirstStreetBuild.BuildWindows -logFile <log>
```
产物 `Build/Windows/SiliconEarth.exe`；验收 `python modules/m-a4-engine/subsidiaries/cph4/docs/verify_region_view.py`。
