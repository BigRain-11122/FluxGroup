# 地形贴图来源与授权台账（2026-12-09 待确认）

> 为什么单独一份：`Assets/SiliconToon/ThirdPartyLicenses/NOTICE.md` 目前只登记了
> toon shader 与水体的第三方参考，**没有登记地形 PBR 贴图**。发布前必须补齐，
> 否则平台声明里勾「未使用第三方素材」就是虚假声明。

## 一、事实（2026-12-09 实测）

- 目录：`silicon-earth/engine/Assets/Art/StylizedTerrain/PBR/`
- 规模：**24 套 × 7 通道 = 168 张 PNG，123.8MB**，全部 **1024×1024**。
- 每套通道命名：`<NN_name>_{BaseColor, Normal, Height, AO, Roughness, MetallicRoughness, AO_rough}.png`
- 实际进材质的是 4 套：
  `01_grass_flower` / `03_cracked_earth` / `04_cobblestone` / `12_beige_sandstone`。
- 本轮新增派生件：每套一张 `<NN_name>_SiMask.png`（R=AO, G=Roughness, B=Height），
  **由同目录三张自有通道合成**，不引入新版权。

## 二、缺口

仓库内（含 `subsidiaries/cph4/docs/`、`subsidiaries/cph4/tools/`、`subsidiaries/cph4/`）**搜不到这 24 套贴图的来源/授权记录**；
`NOTICE.md` 未提及；文件本身无 license 文本。

## 三、必须由 CEO 确认的三态（任一）

| 态 | 需要凭证 | 处理 |
|---|---|---|
| A 自产（AI 生成/自制） | 生成记录、提示词、生成工具与日期 | 登记「自产」+ 记录路径 |
| B 购买/随包获得 | 订单号或 Asset Store 包名 + 许可条款 | 登记包名、许可类型、可否商用与再分发 |
| C 第三方 CC0 下载 | 来源 URL + 抓取日期 + 许可声明 | 登记 URL 与许可快照 |

**在确认之前：不得对外发布含这 24 套贴图的构建，也不得勾选「未使用第三方素材」。**

## 四、后续动作（本轮已做 / 待做）

- 已做：`TEX-BUDGET` 判据记录 4 套主贴图的 importer 设置（1024/mipmap/CompressedHQ），
  说明它们确实参与运行时渲染，不是死文件。
- 待做：确认三态后，在 `NOTICE.md` 追加「地形 PBR 贴图」小节并链接本文档；
  若为 C 态，附带来源 URL 与许可快照。
