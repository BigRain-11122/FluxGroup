# 体素材质分槽设计 v1（S07 缺口 · 待工艺调研确认参数后落地）

## 问题（已核实）

`VoxParser.cs` 已解析完整材质：
```csharp
enum VoxMaterialType { Diffuse, Metal, Glass, Emit }
struct VoxMaterial { type, metallic, roughness, emission, alpha, ior }
```
但断裂在两处：
1. `VoxelMeshBuilder` 只写顶点色 + UV + 法线，**没有把材质参数写进 Mesh**。
2. `VoxelLit.shader` 只有顶点色 + 单 `_Smoothness`，金属/玻璃/发光走同一条光照公式。

结果：MagicaVoxel 最核心的"材质感"（金属高光、玻璃透光、语义发光）在引擎里全部丢失，只剩平涂色块。这是当前样件 `flat_frac 0.75` 高居不下的根因之一——没有材质明暗层次，只有几何 AO。

## 真实数据模型（第一手核查纠错）

`.vox` v150 的 `XYZI` 每体素只有 `colorIndex`，**没有逐格材质 ID**。正确链路：
```
体素.colorIndex → 调色板槽 slot → materials[slot] (MATL 记录)
```
即材质是"逐槽"不是"逐格"。同一槽的所有体素共享一套 BSDF 参数。

## 落地方案（三选一，按 URP 约束）

### 方案 A：顶点色 RGBA 的 A 通道编码材质类型（推荐先做）
- 顶点色 `Color32` 的 alpha 当前固定 255，可用来编码 4 类材质索引（0=Diffuse,1=Metal,2=Glass,3=Emit）。
- MeshBuilder 写色时：`a = (byte)materials[colorIndex].type`。
- Shader 用 `input.color.a` 分支选光照模型：
  - Diffuse：现有 Lambert + SH。
  - Metal：GGX 高光（`metallic` 从顶点色亮度近似或加第二个 UV 通道）。
  - Glass：Fresnel + alpha 混合（需单独 transparent pass 或 dither）。
  - Emit：`emission` 直接加到最终色，**不吃 AO**（调研硬约束：发光面乘 AO 是禁止项）。
- 优点：零新增纹理、零顶点属性、SRP Batcher 友好。缺点：alpha 被占用，`metallic/roughness` 精度有限。

### 方案 B：新增顶点属性 `TEXCOORD1` 存材质参数
- `Vector4(matType, metallic, roughness, emission)` 走 TEXCOORD1。
- Shader 可读完整参数。缺点：多一个顶点流，SRP Batcher 仍兼容但内存增加。

### 方案 C：材质参数纹理（UV 查表）
- 采样一张 256×1 的材质 LUT，UV.x = colorIndex/256。
- 优点：参数全精度、不动顶点布局。缺点：多一次纹理采样，路径追踪烘焙 UV 已被占用（UV0 是 GI 图），需用 UV1。

## 建议顺序

1. **先做方案 A 的 Emit + Metal 两类**（最高收益）：
   - Emit 只读 type，发光面不吃 AO、不投影——这是调研明确的语义发光硬约束，也是当前样件缺失的质感层。
   - Metal 用 GGX 近似，让屋顶金属件/机械臂有高光。
2. 玻璃（Glass）留到最后，透明排序在体素俯视里风险高，先用不透明 Fresnel 近似。
3. 参数标定等 4.2 高精度工艺调研回填（Froxel 的 `_rough/_metal/_ior/_flux` 数值范围已由本地调研给出：roughness/metallic 0–1、emission 0–100、power 1–5、ior=1+字段值）。

## 验收判据

- 同机位渲染，Emit 槽体素在 `Bloom threshold 0.85` 下命中 bloom，Diffuse 槽不命中。
- Metal 槽在高光方向出现方向性亮斑，Diffuse 槽无。
- 材质分槽后 `flat_frac` 应下降（当前 0.753，标杆 0.311），edge_density 应上升（当前 0.147，标杆 0.270）。
- 不破坏现有五道闸门 + 62 项测试。

## 状态
待 4.2 工艺调研回填 → 选方案 → 实施 → 重跑生产管线 + benchmark 对比。
