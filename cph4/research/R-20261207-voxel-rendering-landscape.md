# R-20261207 · GitHub 游戏体素表现力调研

> 调研日期 2026-12-07（Asia/Shanghai）· 数据源 GitHub 公开 API（stars/许可/维护三查）· 为硅基世界体素线选型。
> 结论先行：**表现力最强 = Veloren（风格化全局光照）+ Cubyz（大视距/光照）+ Voxel Cone Tracing（GI 算法）；工程落地最近 = VRC Light Volumes（Unity 烘焙体素光照）。**
> 证据分级：A=GitHub API 实测字段（stars/pushed_at/license）· B=项目 README 自述 · C=架构判断（标注推断）。

## 一、顶级项目清单（topic:voxel, stars>500，按 stars 排序）

| 项目 | stars | 语言 | 许可 | 最近推送 | 定位 |
|---|---|---|---|---|---|
| luanti-org/luanti | 13941 | C++ | LGPL-2.1/MPL | 2026-12-06 | 老牌开源体素游戏平台（原 Minetest），mod 生态最大 |
| veloren/veloren | 7737 | Rust | GPL-3.0 | 2026-12-07 | 开放世界体素 RPG，**风格化美术最强** |
| MovingBlocks/Terasology | 3917 | Java | Apache-2.0 | 2026-12-03 | 模块化体素世界框架 |
| PixelGuys/Cubyz | 3783 | Zig | GPL-3.0 | 2026-12-06 | **大渲染距离 + 图形特效** |
| VoxelPlugin/VoxelPluginFreeLegacy | 1775 | C++ | 未标 | 2026-06-24 | UE 体素插件（旧版） |
| vengi-voxel/vengi | 1463 | C | 未标 | 2026-12-04 | 体素美术工具（编辑器/转换） |
| Friduric/voxel-cone-tracing | 959 | C++ | MIT | 2025-07-15 | **体素锥追踪 GI 参考实现** |
| NVlabs/svraster | 958 | Python | 许可见仓 | 2025-07-25 | 自适应稀疏体素光栅化（65536³ 网格） |
| REDSIM/VRCLightVolumes | 678 | C# | 见仓 | 2026-11-10 | **Unity/VRChat 体素光照方案** |

来源：GitHub search API `topic:voxel stars:>500`，2026-12-07 实测（A）。

## 二、表现力对比（回答「最好/最强」）

1. **风格化美术表现最强 — Veloren**（7737★，2026-12-07 仍活跃）：开放世界 voxel RPG，Rust 实现，画风为低多边形风格化而非像素方块，光影与角色表现是开源体素里的第一梯队（A+B）。注意是 GitLab 主仓的 GitHub 镜像。
2. **地形规模与光照最强 — Cubyz**（3783★，2026-12-06 活跃）：3D 区块无高度/深度限制，主打大渲染距离与图形特效，Zig 重写（A+B）。
3. **全局光照算法最强 — voxel-cone-tracing**（959★，MIT）：C++ + GLSL 实现体素锥追踪，做折射透明/漫反射与镜面反射/软阴影，NVIDIA GIVoxel 论文落地（A+B）。**算法参考，非游戏件**。
4. **前沿渲染 — NVlabs/svraster**（958★，2025-07）：稀疏体素光栅化，65536³ 分辨率、无神经网络、比 Gaussian splatting 快 10× 且无 popping；用于新视角合成（A+B）。**研究级，非游戏件**。
5. **最易落地到 Unity — VRC Light Volumes**（678★，2026-11 活跃）：体素化 + 解析光照，跨角色与移动道具的烘焙光照，有完整文档与 Shader 集成（A+B）。

## 三、对硅基世界的适配判断

硅基世界现行约束（来自 DECISIONS D12/D14/D21、CHARTER）：**固定俯视 2D + 预烘焙、不引第二渲染栈**；D21 采纳「体素→固定机位多通道→AI 上皮」，明确**不采纳 3A 高清/实时重打光天气/可破坏 3D 碎块**。

- **可直接借鉴**：VRC Light Volumes 的「预烘焙体素光照 + 多通道」与工程 8 通道渲染器（beauty/normal/ao/mask/emissive）同构 → 估值高（C）。
- **算法思想借鉴**：voxel-cone-tracing 的 AO/软阴影思路，用于离线烘焙阶段的质感增强，不进实时（C）。
- **美术参照**：Veloren 的风格化配色与 Cubyz 的远景层次，作为「疯狂动物城读法」之外的体素质感参照（C）。
- **不采纳**：svraster / Luanti / Terasology 的实时大规模动态渲染栈，与 D12/D21 冲突（C）。
- **许可证红线**：Veloren/Cubyz 是 GPL-3.0，**只学思想不拷代码**；VRC Light Volumes 许可需接入前再核（A/C）。

## 四、应用表（可执行下一步）

| 项 | 动作 | 判据 | 归属 |
|---|---|---|---|
| 预烘焙光照增强 | 读 VRC Light Volumes 文档，比对现有 8 通道 | 出一份差距清单，不引实时 | m-a2-bake |
| 风格参照 | 收 Veloren/Cubyz 截图 3–5 张入风格板 | 与疯狂动物城读法不冲突 | 美术线 |
| GI 算法 | 精读 voxel-cone-tracing README + NVIDIA 论文 | 判断能否用于离线烘焙 AO | m-a2-bake |
| 许可核查 | 逐仓确认 LICENSE 与商用条件 | 落一份可用/禁抄表 | 合规席 |

## 五、证据与局限

- 数据为 2026-12-07 单次 API 快照；stars 与 pushed_at 会变，引用前复测。
- 「表现最强」含主观判断，已拆成可核验维度（画风/视距/GI/落地性）分别给事实来源。
- 未下载/编译任何仓库，未验证可运行性；本调研为选型输入，不是接入承诺。
