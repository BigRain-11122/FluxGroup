# 工程目录现状清点（席1交付·2026-12-08·工具实测 ProjectReorgPlanner dry-run）

## 参考/遗留资产体量（Assets 相对路径 → 建议去向）
| 资产 | 文件数 | 体积 | 类别 | 建议 |
|---|---:|---:|---|---|
| Assets/_External/Vendor/ThirdParty/POLYGON | 137,744 | 4152.1 MB | 商业 | 移出干净 git → Assets/_External/Reference/_Reference/POLYGON（或独立区） |
| Assets/_External/Vendor/ThirdParty/VFX/MISC-049 (COZY) | 1,852 | 512.8 MB | 商业 | → Assets/_External/Reference/_Reference/COZY |
| Assets/StylizedWater2 | 491 | 88.2 MB | 商业 | → Assets/_External/Reference/_Reference/StylizedWater2 |
| Assets/MK (MK Toon) | 134 | 1.3 MB | 商业 | → Assets/_External/Reference/_Reference/MK-Toon |
| Assets/VoxelForge | 96 | 27.1 MB | 体素遗留(已停) | → Assets/_Archive/VoxelForge |

合计参考资产约 4.75 GB（POLYGON 4GB 占绝大多数）——远超任何仓库合理体量，**必须排除出干净 git**。

## 关键裁决
1. 干净版权工程（入库 git）**不得含**以上五类；它们是『参考/遗留』，不是硅基世界自研产物。
2. 移动方式：**AssetDatabase.MoveAsset（保 GUID）**——已写工具 `Assets/Editor/ProjectReorgPlanner.cs`（默认 DRY-RUN，Apply 才移动）。dry-run 实测 present=5 moved=0 VERDICT=PASS。
3. 移到 `Assets/_External/Reference/_Reference/`（参考）与 `Assets/_Archive/`（体素）后，**加入 .gitignore**，使干净 git checkout 不含它们；因 MoveAsset 保 GUID，场景/prefab 引用不失效、无需改场景。
4. 若坚持物理独立目录（工程外盘）：用本地 UPM 包或目录联接（junction）；Unity 对 junction 导入稳定性需实测，故首选 `Assets/_External/Reference/_Reference + gitignore`（同样实现『干净 git』，且 GUID 零风险）。

## 自研/基座（必留干净工程）
- Assets/SiliconToon、Assets/SiliconWeather、Assets/Scripts、Assets/RegionView、Assets/UGC、Assets/Scenes、Assets/Editor、Assets/Settings、Assets/Art(自研地形)、Packages、ProjectSettings。

## 待办（高风险步，需备份+用户点头）
- Apply 搬迁（4GB，MoveAsset 目录重命名+Library 重导入，分钟级，可回滚）+ .gitignore 登记 + 复验 POLYGON 测试场景仍渲染。
- 4 stalled 专家席（席2/3/4）若返回再并入：隔离形态终裁、git 拓扑解耦、模块依赖图。
