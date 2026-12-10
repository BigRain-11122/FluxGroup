# m-a4-engine · 团结工程基座

> 本文件由 `silicon-earth/tools/gen_module_canon.py` 从同目录 `module.json` 生成，**禁手改**。
> 改内容：先改 `module.json`，再跑 `python silicon-earth/tools/gen_module_canon.py`。

## 一、我是谁

团结引擎 2022.3.62t19 工程基座（独立单元 silicon-earth/engine/）：正交相机固定俯视、2D 渲染设置、Windows 构建；作为集成席拉取各机器的功能文件夹分支并过闸接入

层 **L4 · 世界装配**　域 表现　状态 **building**　owner **引擎席（本机主责·D16/D17）**

## 二、我能改哪些目录（写集，硬边界）

- `modules/m-a4-engine/`
- `engine/Assets/Scripts/`
- `engine/Assets/Scenes/`
- `engine/Assets/Editor/`
- `engine/Assets/RegionView/`
- `engine/Assets/Settings/`
- `engine/Assets/SiliconToon/`
- `engine/Assets/SiliconWeather/`
- `engine/Assets/StreamingAssets/`
- `engine/Assets/UGC/`
- `engine/Assets/UGC.meta`
- `engine/Assets/_TerrainAutoUpgrade/`
- `engine/Packages/`
- `engine/ProjectSettings/`
- `engine/OWNERS.json`
- `engine/README.md`
- `engine/.gitignore`
- `engine/.gitattributes`
- `modules/m-a4-engine/docs/`

未列出的目录一律不许改；要改先领租约，或开 worktree 后交集成席合。

## 三、我读谁的

- `modules/m-a1-tile/data/`
- `modules/m-w1-regions/data/regions.json`

## 四、产出与验收

- 产出：engine/（Assets/Packages/ProjectSettings，所有权见 engine/OWNERS.json）与本地 Windows 验收包
- 跑法：`Tuanjie.exe -batchmode -nographics -quit -projectPath engine -executeMethod FirstStreetBuild.BuildWindows`
- 验收：`python modules/m-a4-engine/docs/verify_region_view.py（跑已构建包的无头自检，rc=0）`

## 五、依赖的契约（改契约先改 L0）

- `CONTRACTS/world.schema.json`
- `CONTRACTS/module.schema.json`
- `CONTRACTS/ugc-package.schema.json`

## 六、禁做

不得修改其他模块目录；不得私改契约；Library/Temp/Logs/obj/Build 不入 git；不得引入第二个渲染栈；功能文件夹归各 owner，集成席只改 shared 段

## 七、下一步

首街第 2 步订单可结算的客户端读取；把 RegionView 拆独立 asmdef+测试；接入第一条 feat/* 分支跑通三闸

## 八、提交规矩

1. 按路径提交：只 add 本模块 writes 里的路径；禁裸 git add -A。
2. 一分支一推送者；不同时开两个 engine 实例。
3. 推前跑闸：module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check。
4. 推后验 rev-list 左右计数必须 0 0。
