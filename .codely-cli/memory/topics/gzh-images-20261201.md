# 公众号配图：只找真实图，不生成（2026-12-01）

> 起因：CEO 原话「你不能 ai 生图 去专业的网站找合适的图片，不要瞎搞，我说了不要乱出数据素材什么的」。
> 本文只留仍然有效的口径、做法与踩过的坑。

## 一、口径（覆盖 2026-11-27 那条窄规则）

旧规则只禁「用 AI 生图冒充车机界面截图」；现在扩大为：**这条线不做 AI 生图**。
配图两条路——
1. 去专业图库找授权明确的真实图片；
2. 找不到就留空，并写清"为什么空"。

"不要乱出数据素材"同样适用于图：不编图注、不编拍摄地点、不拿近似图当实测截图。

## 二、图源与闸（正身=Tools/fleet/gzh_images_fetch.py）

图源（都不需要 API key）：
- **Wikimedia Commons**：元数据里带 `LicenseShortName` / `Artist` / `Credit`，最好核。
- **Openverse**：聚合 CC 图库，返回 `license` / `license_version` / `creator` / 原页面。

三道闸，缺一留空：
1. **授权**：只收 CC0 / Public Domain / CC BY / CC BY-SA。
   拒：`All rights reserved`、NC（非商用）、ND（禁改）、未知/空。
   CC BY 系列**缺作者也拒**——署不了名就不能用。
2. **可追**：必须有原页面 URL；下载后记 sha256、字节数、宽高、下载时间。
3. **相关**：车语境（car/auto/vehicle/dashboard…）+ 材质词（paint/coat/polish/gloss/reflect…）
   + 部位词（roof/dashboard/screen…）三类都要对上；无关场景直接拉黑
   （铁路/场馆/建筑/教堂/菜谱/人像/雕像…）。

产物：`images/`（真图）+ `IMAGES-SOURCED.json`（原页面/直链/许可/作者/hash）
+ `CREDITS.md`（署名，CC BY 必须随文保留）。

## 三、踩过的四个坑

1. **Commons 搜索必须带 `gsrnamespace=6`**：不带只搜条目（百科正文），返回 `{"batchcomplete":""}` 空结果。
2. **`iiurlwidth` 返回的是缩略图**：尺寸要读 `thumbwidth/thumbheight`，原图常几 MB，
   直接用 `thumburl` 更稳（公众号 1000px 宽够用）。
3. **维基对短时间多次下载会 429**：每个图位之间 sleep 1.2s，429 后退避 4s 重试一次；
   Openverse 偶发超时，也要重试。
4. **关键词相关性有天花板，必须加语义层**：
   - 只判"含不含关键词"，会收进「Olympic Roof Munich」「铁路修车铺」「猫在车顶」；
   - 修正：材质词与物件词分开判（把 dashboard 当材质词会误杀「Car interior close-up with dashboard」），
     且只看标题前 100 字 + 标签（url 里带分类名，会把噪声带进来）。

## 四、当前能力边界（别指望它更多）

- Commons 缺"清漆高光特写"这类实拍，漆面/车顶题材大量图位会长期留空——这是正常的，不是故障。
- 要更丰富图源需 Unsplash / Pexels 的 API key（免费申请，需 CEO 给 key）。
- 判得出授权、尺寸、部位、材质；**判不出"这张好不好看、对不对题"**——发布前人过一眼。

## 五、接入位置

- 命令：`gzh.py images <稿件>`
- READY 阶段自动跑（出图位 → 找真实图 → 渲染；取图失败不阻断渲染）
- 名册里有"图源官"一席（执行体 `gzh_images_fetch.py`，证据 `IMAGES-SOURCED.json` / `CREDITS.md`）
- 全量 L1 有自检 11/11，含"铁路图必拒""真车漆图不误杀""留空必写原因"负控
