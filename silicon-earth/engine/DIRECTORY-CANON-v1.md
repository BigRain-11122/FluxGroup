# 硅基世界 · 工程目录与模块化正典 v1（工程定稿·2026-12-08 CEO 令「这里以后就是硅基世界的工程定稿，往这个方向去做」）

> 上位：ENGINE-BASE-v1.md（世界层宪法）、OWNERS.json（所有权表）、README.md（D17 协作）。
> 本页解决三件事：①参考文献与干净版权工程物理分离 ②目录模块化（每模块一个 asmdef+Tests）③多机并行可持续开发。
> 原则：本正典是对 D16/D17 现有『一个文件夹一个机器』骨架的扩展，不是另造一套。

## 一 两区分离（核心裁决）
- 干净版权工程 = D:\FluxGroup\silicon-earth\engine\ ：入库 git，只含 自研代码+必要基座+自研美术资产。不得含任何商业资产（MK Toon / StylizedWater2 / COZY / POLYGON）。
- 参考资产区 = D:\FluxGroup-store\reference-assets\silicon-earth\ （独立盘/独立仓，不进干净工程 git）：放 POLYGON 48 套、MK Toon、StylizedWater2、COZY 等拉来的参考包。
- 开发期引用（细节以席3为准）：参考资产用 本地 UPM 嵌入包（Packages/com.silicon.reference-*）或 符号链接 挂入，仅在 dev/staging 存在；发布干净包前这些引用路径必须为空。
- 判定『干净』：Assets/ 与 Packages/ 下不得出现商业资产文件；check_ip_originality.py 第三方比对源路径随参考区移动而更新。

## 二 目标目录树（engine/Assets）
    Assets/
      _Core/          集成席独占：启动/组合根/快照读取/全局服务/事件总线/跨模块契约接口
      SiliconToon/    渲染模块 owner：自研卡通 PBR + 水体 + 描边（自带 asmdef + Tests）
      SiliconWeather/ 天气模块 owner：24h 时钟 + 六态 + _SW_* 全局（自带 asmdef + Tests）
      City3D/         城市装配模块（未来）
      Characters/     角色/居民渲染与蒙皮（未来）
      Gameplay/       交互/玩法（未来）
      RegionView/     区域视图（现有，待拆独立 asmdef）
      UGC/            UGC 包闸/目录/采用视图（现有）
      Art/            自研美术资产，按 owner 子目录 + manifest
      Scenes/         主场景（只加载，功能走附加场景，集成席独占）
      Editor/         构建/导出/探针（集成席独占）
    Packages/         集成席独占（manifest 只由集成席改）
    ProjectSettings/  集成席独占

## 三 模块化硬规则
1. 一模块一 asmdef：Xxx/Xxx.Runtime.asmdef 与 Xxx/Tests/Xxx.Tests.asmdef（Editor 另 Xxx.Editor.asmdef）。
2. 单向依赖：依赖指向 _Core 契约；禁止模块间直接引用内部类型，跨模块只走 _Core 的接口/事件总线/数据驱动 SO。禁止循环依赖。
3. Core 最底：_Core 不依赖任何功能模块；所有模块依赖 _Core。
4. 新模块准入：先 OWNERS.json 登记（path/owner/module/scene 类型）→ 再建目录+asmdef+Tests/ → 才写代码。engine_guard.py 按表判越界。
5. 不塞单一大 shader：渲染按 T3/T2/T1/T0 分档（见 SiliconToon/ARCHITECTURE.md），扩功能加档不加 keyword。

## 四 多机并行规则（扩展 D17）
1. 基线分支 engine-baseline；功能分支 feat/<文件夹>；不直接提交基线。
2. 每台机器一个 worktree（D:\FluxGroup-store\worktrees\...），主人分支只写自己的 Assets/<Folder>/。
3. 按模块目录 claim（配合机队模块锁）：一个模块同一时刻一个工位写，减少 YAML/asmdef 合并冲突。
4. 大文件红线：Library/、参考资产、单件 >20MB 不入干净工程；>95MB 绝对禁入 git；LFS 需 CEO 批。
5. 场景/prefab 冲突走团结 YAML 合并器（merge=union 兜底），解不了退回分支。
6. meta 必随资产提交，禁止删 Library 以外任何 meta 再生。

## 五 体素线遗留
Assets/VoxelForge/（体素线已停）+ 相关 asmdef（VoxelForge.*）+ _TerrainAutoUpgrade 等：归档移出干净工程（D:\FluxGroup-store\_archive\voxel-line-20261208\），保留 git history，不删代码仓历史。归档后干净工程 asmdef 不再含 VoxelForge.*。

## 六 迁移分步（可回滚，每步带验证）
> 铁律：移动第三方/POLYGON 资产会破坏场景/prefab 的 GUID 引用——必须走 Unity AssetDatabase.MoveAsset（保 GUID），或移动后校验引用；纯代码/文档用 git mv。执行前先打备份 tag + 场景/材质快照。
1. 零风险先行：落地本正典 + 扩展 OWNERS.json（登记 SiliconToon/SiliconWeather/Scripts + 参考资产区规则）+ 建空地骨架目录。验证：引擎能打开、编译绿。
2. 归档体素遗留：git mv 到 _archive（或 MoveAsset）+ 移除 VoxelForge asmdef 登记。验证：编译绿、无 Missing Script。
3. 参考资产抽离：把 MK/SW2/ThirdParty(POLYGON+COZY) 用 AssetDatabase.MoveAsset 移到工程外参考区 + 建 local package/软链回挂；同步改 SiToonPolygonProof/场景引用路径。验证：POLYGON 测试场景仍能渲染、无 Missing 引用。
4. 自研模块补 asmdef+Tests：SiliconToon/SiliconWeather 各自补 .asmdef 与 Tests/，再拆 Scripts/ 散件入各自模块。验证：EditMode 测试跑通。
5. 对齐 owner 目录：把 RegionView/UGC/Art/Scenes 归位到 OWNERS 表目录。验证：engine_guard 越界=0。

## 七 待专家复核点（四席）
- 参考资产隔离形态（local package vs submodule vs 软链）取哪个 —— 席3。
- git 拓扑：engine 是否脱出 D:\FluxGroup 大仓成独立子仓/独立仓 —— 席4（现况：非独立仓、处旧分叉分支 silicon-earth）。
- 模块依赖图细节与新模块拆分边界 —— 席2。
- 现状清点与『必须留/应移出/应归档』三清单 —— 席1。

> 状态：草案。四席方案（subsidiaries/cph4/tools/dir-arch-1..4）到齐后合并定稿，再按 §六 分步执行（高风险步先备份）。

## 八 专家席3/4 定稿修正（2026-12-08，覆盖前文草案的隔离形态与迁移顺序）
- git 实况（席4）：engine 非独立仓，toplevel= D:\FluxGroup，分支 silicon-earth，对 origin/main 领先743/落后392；origin/main 中 silicon-earth/engine 跟踪=0；origin/engine-baseline 分支不存在。engine 仅跟踪 202 路径/27.6MB；磁盘 Assets 7560MB/192392 文件（ThirdParty 7250MB/190916 文件 0 跟踪）；.git 5.2GB、LFS 0MB 从未用。
- IP 实况（席3）：MK/SW2/ThirdParty 以及自研 SiliconToon/SiliconWeather 全未跟踪且未被 .gitignore 忽略——一次 git add -A 会把 7.4GB 商业资产写进史，自研 IP 也没保护。已加 engine/.gitignore 防护（忽略商业目录，保留自研可入库）。
- 定稿形态：独立 git 仓(b)定版权边界 + 物理落盘 D:\FluxGroup-store\reference-assets\silicon-earth(c) + COZY 走本地包(a)；干净主仓只跟踪自研，参考资产零字节进仓。engine 可用 git subtree split --prefix=silicon-earth/engine -b engine-baseline 脱离（零审批、产物~27MB），终局独立仓（建远程仓属 CEO 保留面，需批）。
- 版权闸假绿已修：check_ip_originality.py 支持 SILICON_REF_ROOT 重定向 + 第三方比对源缺失时 rc=2 硬失败（否则搬完静默 PASS 撒谎）。
- 迁移顺序（席4）：0 封存 tag → 1 subtree 切基线 → 2 首机 worktree 跑机械验证 → 3 结构提交 → 4 内容提交 → 5 可选独立仓；每步带判据与回滚。
- 现状：Assets/MK、StylizedWater2、ThirdParty、_Reference、_Archive 已入 .gitignore；自研 SiliconToon/SiliconWeather 保持可入库。

> 状态 v1 + 席1清点/席3隔离/席4git 已并入；席2 模块调研若返回再补依赖图。物理搬迁/独立仓为高风险步，待 CEO 点头后按 §八 顺序执行（先封存 tag）。

## 九 模块依赖图（席2 stalled，主控自出，补齐 §三 落地）
- 层级（下→上，禁止反向依赖）：
  L0 _Core            无依赖：服务/组合根/事件总线/跨模块契约接口
  L1 SiliconToon      →_Core：渲染基础（卡通 PBR/水体/描边），产出能力供他人用
  L1 SiliconWeather   →_Core：写 _SW_* 全局，被 SiliconToon 消费（单向）
  L1 RegionView       →_Core
  L1 UGC              →_Core
  L2 City3D / Characters →_Core + SiliconToon
  L3 Gameplay         →_Core + Characters + City3D
  Assets/Art、Scenes、StreamingAssets = 数据资产，无 asmdef
- asmdef 三件套：Xxx.Runtime / Xxx.Editor / Xxx.Tests；只允许按上表方向引用，禁止循环。
- 现有需补 asmdef：Assets/SiliconToon（暂缺）、Assets/Scripts/Quality 散件（并入 Gameplay 或 _Core）；已具备：SiliconWeather、RegionView、UGC。
- 跨模块唯一通道 = _Core 的接口/事件总线/ScriptableObject；禁止直接引用他模块内部类型。

