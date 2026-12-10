# 地形低配性能与美术：采样预算 / 通道打包 / 自动分档（2026-12-09）

> 用户令：「务必做到低配电脑也能有非常好的性能和美术效果，不要打折扣」+
> 「贴图/噪声/算法能拿他们的就拿，不要自己搞」。

## 一、先量化（改前）

- shader `SiTerrain_Terrain` 每像素 **25 次纹理采样**：
  control 1 + albedo 8（4 层 ×2 双尺度）+ normal 4 + **AO/Rough/Height 各 4 = 12**。
- `Assets/Art/StylizedTerrain/PBR`：**24 套 × 7 通道 = 168 张 PNG / 123.8MB**，
  全部 1024²，通道齐全（BaseColor / Normal / Height / AO / Roughness / MetallicRoughness / AO_rough）。
- 实际只用了 4 层：`01_grass_flower / 03_cracked_earth / 04_cobblestone / 12_beige_sandstone`；
  且改造前**只接了 BaseColor + Normal**。

结论：素材不缺，**接线缺**。地面平、边界像贴纸，不是"没素材"，是 Roughness/AO/Height 全闲置。

## 二、`_AO_rough.png` 不能当打包遮罩（实测）

- 该文件是 **L 模式单通道灰度**（1024²），不是 RGB 打包图。
- 相关性实测：`corr(R, AO) = 0.9909`；`corr(G, Roughness) = -0.6423`；`mean R=G=B=185.3`。
- 判例：**不要按文件名推断通道语义**，先测相关性。

## 三、真省采样的做法：自己打包 RGB

把每层的 AO/Roughness/Height 三张 L 图合成一张 `<layer>_SiMask.png`：
`R=AO, G=Roughness, B=Height`。round-trip 校验 R/G/B 与源图逐像素 **100% 一致**（4/4 层）。
脚本：`%TEMP%\si_pack_mask.py`（PIL；`optimize=True`，单张 0.8–1.2MB）。

## 四、采样预算（每像素）

| 档 | control | albedo | normal | mask | 合计 |
|---|---|---|---|---|---|
| HIGH | 1 | 8（双尺度） | 4 | 4 | **17** |
| MED | 1 | 4 | 4 | 4 | **13** |
| LOW | 1 | 4 | 2（复用前两层） | 4 | **11** |

分档机制：`#pragma multi_compile _ _SI_Q_MED _SI_Q_LOW`，默认（无 keyword）= HIGH。
- MED 关双尺度 albedo（省 4），用顶点色宏噪声调制亮度。
- LOW 再关 height blend（省重加权）+ 法线只采 2 层。

## 五、自动降档（纯函数，可机检）

`SiTerrainQuality.PickTier(vramMB, cores, mobile)`：
- 移动端/WebGL：封顶 MED（≥4GB 显存且 ≥8 核 → MED，否则 LOW）
- 桌面：<2GB 或 <4 核 → LOW；<6GB 或 <8 核 → MED；否则 HIGH
提供 `ApplyAutoToScene()` 在启动时给所有 `SiliconToon/Terrain` 材质打 keyword。

## 六、显存

- 新增工具 `SiTerrainTexImport.Run`：4 层 × 3 主贴图统一
  `maxTextureSize=1024 + mipmap + CompressedHQ`（桌面 BC7 / 移动 ASTC，由 Unity 按平台选），
  法线用 `TextureImporterType.NormalMap`（BC5/ASTC 两通道）。
- 判据 `TEX-BUDGET` **核对 importer 实测设置**（不是只看估算——估算版曾差点变成假绿）。

## 七、闸门

地形验收从 37 条增到 **40 条**（本轮新增 MAT-PBR / MAT-PACK / TEX-BUDGET / TIER-PICK）。

已验证（log `%TEMP%\si-terrain-tier1.log`）：`ITEMS n=40 pass=40 fail=0`，`GATE_EXIT=0`，`error CS=0`：
- `MAT-PBR declared=16/16`（4 层 × Rough/AO/Height/Mask）
- `MAT-PACK direct=0 packed=4 tiers=True`（旧的逐通道采样已归零）
- `TEX-BUDGET textures=12 estMB=16.1`

**待验**（本文写作时正在跑）：严格版 `TEX-BUDGET`（核对 importer 的 maxSize/mipmap/CompressedHQ）
与 `TIER-PICK`（4 组固定样例）——尚未拿到最终数字，未绿灯前不得当作已交付。

## 七之二、美术眼见为实（2026-12-09 首张探针图）

证据：`subsidiaries/cph4/tools/closure-reports/map-shots/verify/{wide,detail}.png`（1600×900），
stat：wide mean=111.2 std=30.7 edge=0.103 / detail mean=103.0 std=18.0 edge=0.092。

**看到的好**：草/土/路面三套材质有真实细节与层次，不是纯色板；街道网格与斑块边界比"只接 BaseColor"时期明显更有信息量。

**看到的差（3 条，已记账）**：
1. 水体是**硬边蓝色斑块**，没有岸线过渡。
2. 土色斑块（beige sandstone）面积偏大、边缘偏硬。
3. 整体偏灰、饱和度略低（去塑料感调过头）。

**重要保留**：本图由 `cam.Render()` 手动出图。而水体 shader 实际**已经**有
`SampleSceneDepth` + 深度色阶 + 岸线泡沫（`SiliconToon_Water.shader` L172-194）。
手动 Render 通常拿不到 URP 的 `_CameraDepthTexture`/`_CameraOpaqueTexture`，
所以**第 1 条很可能是探针伪影，不是游戏内真实观感**。
判定方式：用 Play 模式或正式 URP 管线出图复验后再下结论——在此之前不得据此改水体。

## 八、未做（不打折清单里的下一批）

1. 陡坡 Triplanar（`SiliconToonTriplanarUV` 仍零调用）——公式可用 bgolus `Unlicense`。
2. 顶点 LOD / 视锥分块（当前 278,784 顶点单网格、1 draw call，低配顶点吞吐仍是压力）。
3. 地形投影（无 ShadowCaster pass）。
4. 三级尺度层次（0.5m / 4–8m / 30–60m）。
