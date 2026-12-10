# W5 3D/PBR 席 · repair-shop GLB 归一化与五图 PBR 整理（Job 17 授权）

> 日期：2026-12-06（Asia/Shanghai） · 席位：W5 3D/PBR · 工具：本机 Blender 5.1.1（`C:\Program Files\Blender Foundation\Blender 5.1\blender.exe`）无头
> 脚本：`silicon-earth/world/ugc/tools/blender_normalize.py`（本次唯一新增脚本；未改 m-a4-engine、DECISIONS 或 tools 内其他脚本）
> 产物目录：`silicon-earth/world/ugc/subsidiaries/media/silicon-art/hy3d-normalized/`

## 〇 授权与边界

本次只做「几何归一化 + PBR 通道整理 + normalized GLB 导出」三件事。报告中的 PASS 仅指**本机自洽检查**，**不代表 G3/G4 通过，不代表引擎导入通过，不代表可交付/生产就绪**。

## 一 输入实测

| 项 | 值 |
|---|---|
| GLB | `K:\Fluxgroup\.codely-cli\tmp\hy3d-test\repair-shop.glb`，17,282,028 B，sha256 `b8160a7523bae6c99c740786cedcc8734f18e1396c72eb64d624598fc961d1ca` |
| 结构 | glTF 2.0 / 1 mesh / 1 node / 1 material / 1 image（4096² baseColor），4,328 顶点、3,998 三角面 |
| 原始 bounds（Blender Z-up，米） | min `(-0.397381, -0.432822, 0)` / max `(0.397378, 0.337535, 0.565675)` → dims `0.794759 × 0.770357 × 0.565675` |
| PBR 贴图 | `blender-test/wall-{albedo,normal,roughness,ao}.png`，均 1024²；内容是一套**可平铺墙板材质样本**（albedo 深色面板/分缝、normal 近乎全平 `(128,128,255)`、roughness 中灰、AO 按缝白黑） |

## 二 几何归一化

口径取自 `world.units.json`：1 单位 = 1 米、`voxel.structure = 0.25 m`；footprint 意图取概念契约的 4 m × 4 m 基座模块。

1. `transform_apply` 把导入的 TRS 烘进网格，物体变换归零；
2. 统一基准缩放 `s = 4.0 / max(dx, dy) = 5.032972`，先把较长水平轴放到 4 m；
3. 三轴尺寸按 0.25 m 吸附：目标 `(4.0, 4.0, 2.75)`，逐轴系数 `(5.032972, 5.192397, 4.861448)`（Y 相对基准拉伸 3.2%、Z 压缩 3.4%，为栅格吸附的代价，已如实记录）；
4. 平移使包围盒最小角落到 `(0,0,0)`，pivot 位于**底面角**；场景单位 `METRIC / scale_length=1.0`。

| 项 | 归一化前 | 归一化后 |
|---|---|---|
| dims（Blender Z-up, m） | `0.794759 × 0.770357 × 0.565675` | **`4.0 × 4.0 × 2.75`** |
| min（Blender Z-up, m） | `(-0.397381, -0.432822, 0)` | **`(0, 0, 0)`** |
| max（Blender Z-up, m） | `(0.397378, 0.337535, 0.565675)` | **`(4, 4, 2.75)`** |
| 三角面 | 3,998 | 3,998（未变） |
| mesh 数 | 1 | 1 |

导出 GLB 内 POSITION accessor（glTF Y-up，已烘焙进顶点、node 无旋转缩放）：min `[0, 0, -4]` / max `[3.9999995, 2.7499998, 0]`；即 glTF 口径 X=4 m 宽、Y=2.75 m 高、Z=-4..0 m 深，底面角仍在原点。顶点数 4,343（UV 缝拆分，正常），索引 11,994 = 3,998 triangles。

## 三 PBR 五图

输出目录下五图齐全，均已接入材质：

| 通道 | 文件 | 尺寸 | 来源 |
|---|---|---|---|
| albedo | `repair-shop-albedo.png` | 4096² | 从 GLB 内嵌 baseColor **逐字节抠出**，与模型 UV 对齐；17,117,849 B |
| normal | `repair-shop-normal.png` | 1024² | `blender-test/wall-normal.png` 逐字节复制 |
| roughness | `repair-shop-roughness.png` | 1024² | `blender-test/wall-roughness.png` 逐字节复制 |
| metallic | `repair-shop-metallic.png` | 1024² | **生成**的常数 0.0 占位图（未提供金属度实测，保守全介质） |
| AO | `repair-shop-ao.png` | 1024² | `blender-test/wall-ao.png` 逐字节复制 |

关于 albedo 的取舍：输入里另有一张 `wall-albedo.png`，但它是**可平铺墙板样本**，与本 diorama 的 UV 不对齐，接上会把整车铺成墙板。因此材质里接的是 GLB 自带的 baseColor；该墙板 albedo 以 `wall-albedo-source-unused.png` 原样留档（未接入），需要换时替换一行贴图即可。

**限制**：normal / roughness / AO 三张是墙板材质样本，不是针对本模型实测的通道；metallic 是占位。它们证明"五图能整理成一套并正确接进 glTF"，不等于材质已经美术正确。

## 四 导出 GLB 与通道核验

`repair-shop-normalized.glb`：17,659,400 B，sha256 `62b778e434e396e12e5b01dc5df369062c44668e89ef5b33ebe7f1664cce3ecd`，glTF 2.0（generator `Khronos glTF Blender I/O v5.1.19`），1 mesh / 1 material / 3 张内嵌 PNG。

材质 `W5_Normalized_PBR` 的四条 glTF 通道全部存在：`baseColorTexture` ✓、`metallicRoughnessTexture` ✓、`normalTexture` ✓、`occlusionTexture` ✓。Blender 5.1 的 Principled BSDF 没有 Occlusion 插口，AO 通过 `glTF Material Output` 节点组的 `Occlusion` 输入写出，故导出器给出「multiple tex image for a texture」警告——这是 ORM 合包的预期提示，不是失败。

逐通道比对（从导出 GLB 的 BIN 里取回内嵌图验证）：

- glTF ORM 合包 = 1 张 1024² PNG，同时供 `occlusionTexture` 与 `metallicRoughnessTexture`；
- R = AO：均值 106.62，与 `wall-ao.png` 抽样绝对差 **0**；
- G = roughness：均值 129.40，与 `wall-roughness.png` 抽样绝对差 **0**；
- B = metallic：`(0,0)`，与占位值一致；
- normal texture 1024²，均值 `(128,128,255)`（OpenGL 切空间，平法线）；
- baseColor texture 4096²。

## 五 本地检查

`repair-shop-normalize.manifest.json`（schema `flux.w5-pbr-normalize/1`）记录的六项检查全 PASS：单 mesh ✓ / 3,998 三角面保持 ✓ / 三维尺寸 0.25 m 对齐 ✓ / pivot 在底面角 ✓ / 五图齐全 ✓ / GLB 四通道齐全 ✓。已实跑两次：导出 GLB 的 sha256 两次相同（`62b778e4…`），几何与贴图产物可复现；manifest 的 `createdAt` 每次运行会更新。

## 六 未做 / 不成立

- **未声称 G3/G4 通过**；未跑任何 G3/G4 门禁。
- **未做引擎导入验证**；未把 GLB 导入团结/Unity，未验 PPU、相机 55/25、cameraDigest 或 collider。
- 未改概念图、未改 `assets.registry.json`、未改 m-a4-engine / DECISIONS / tools 内其他脚本。
- 材质通道虽结构正确，但 normal/roughness/AO 来自墙板样本、metallic 为占位，**不是美术定稿**。
- 17 MiB 的 4096² baseColor 与 G4 单件 ≤4 MB 体积要求的关系未裁决（本席位不改门禁、不下结论）。

## 七 复跑

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" --background --factory-startup `
    --python "K:\Fluxgroup\FluxGroup\world\ugc\tools\blender_normalize.py"
```

支持 `-- --src <glb> --tex-dir <dir> --out-dir <dir>` 覆盖路径。
