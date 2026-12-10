# 20-ASSETS —《石刻之约》资产库

> 政策：**资产先行**。未签名资产不得进镜头表；镜头只引用资产 id。
> 工作流全文：`subsidiaries/cph4/fleet/mv-album-001-original/ASSET-FIRST-WORKFLOW-v1.md`（A0–A6 七步）。
> 机读源：`subsidiaries/cph4/fleet/mv-album-001-original/ASSET-CANON/registry.json`（29 个已签名，2026-12-04 08:50）。
> 规格源：`subsidiaries/cph4/fleet/mv-album-001-original/ASSET-SPECS.json` / `ASSET-SPECS-v2.json`。
> 定稿图：`ASSET-CANON/plates/<id>-v<n>.jpg`。

---

## 一、29 个已签名资产

### 角色（2）

| id | 版本 | 用途 |
|---|---|---|
| `char-him` | v3 | 刻字人 / 现代男主；LoRA `jman_v4` |
| `char-her` | v3 | 看碑人 / 现代女主；LoRA `ljher_v1` |

### 场景（7）

| id | 版本 |
|---|---|
| `loc-museum-hall` 展厅长廊 | v2 |
| `loc-restoration-table` 修复台 | v1 |
| `loc-scribe-desk` 书吏案头 | v3 |
| `loc-scribe-shed` 书吏棚屋 | v2 |
| `loc-cuneiform-wall` 楔形文字墙 | v3 |
| `loc-relief-interior` 浮雕内厅 | v2 |
| `loc-river-night` 河面夜色 | v1 |

### 道具（10）

| id | 版本 | 备注 |
|---|---|---|
| `prop-stele-black` 黑玄武岩碑 | v3 | 全片主物 |
| `prop-stele-face` 碑面 | v1 | 特写用 |
| `prop-tablet-clay` 湿泥板 | v4 | 打稿 |
| `prop-chisel` 铜凿 | v4 | 刻 |
| `prop-oil-lamp` 陶油灯 | v1 | 唯一光源 |
| `prop-glass-case` 玻璃展柜 | v2 | 现代侧 |
| `prop-fire-bowl` 火盆 | v3 | 古代火光 |
| `prop-brush` 刷子 | v2 | 出土 |
| `prop-silver-hoop-earring` 银圈耳环 | v2 | 唯一跨时空物证 |
| `prop-goddess-statue` 女神像 | — | 现代展厅 |

### 场次 / 场景镜（10）

`sc01-stele-king-carving` · `sc02-showcase-crowd-wish` · `sc03-river` · `sc04-cuneiform-wall` ·
`sc05-carve-and-bury` · `sc06-unearth` · `sc07-last-chisel` · `sc08-weather-and-replay` ·
`sc09-night-fatigue` · `sc10-tail-words-remain`

## 二、角色权重（生产用）

| 角色 | 权重 | 路径 |
|---|---|---|
| 男主 | `jman_v4.safetensors`（step 200/400/600/800 备版） | `D:\ComfyUI\ComfyUI\models\loras\` |
| 女主 | `ljher_v1.safetensors`（step 200–800 备版） | 同上 |
| 历史版本 | `jman_lora_v2/v3` | `subsidiaries/media/mv-album-001-jay/lora-out/`（1GB，留档） |

**红线**：权重只在 D 盘 ComfyUI 目录参与生产；仓库内的是备份，不得直接改。

## 三、资产生命周期（四步，缺一不算签名）

1. **提议**：在 `ASSET-SPECS*.json` 写 `id/type/engine/seed/w/h/light/palette/props/prompt`。
2. **出板**：`python subsidiaries/cph4/tools/selfsubsidiaries/media/asset_build.py --only <id>`（需 ComfyUI 8188 在线）。
   产物落 `ASSET-CANON/plates/<id>-v<n>.png`，同时在 `characters|locations|props|scenes/` 写卡。
3. **过闸**：六维打分（构图/光/色/材质/表演/叙事）+ KF 机械阈（见 `40-GATES.md` 第三节，尺=`kf-gate-thresholds.stone.json`）。
4. **签名**：在资产卡与 `registry.json` 写 `version` / `signed_by: director` / `signed_at` / `plate`。
   **签名后不可原地改**；要改就升版本（v3→v4），旧版留档。

## 四、引用规则（写镜头提示词时）

- 场景：只写 `at <location-id>`，**禁止**重新描述墙砖/器物/光位。
- 人物：只写 `<char-id> wearing <costume-id>`，**禁止**重新描述脸/发型。
- 道具：只写 `with <prop-id>`，特写镜以该道具板做 img2img。
- 跨场借景 = 制片闸直接打回。

## 五、当前缺口

- 服装板（costume 资产）尚未独立成 id：目前服装写在角色提示词里，属"待补资产"。
- `prop-goddess-statue` 无版本号（registry 里 v 缺省），下次修订补。
