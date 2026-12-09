# 资产先行工作流 v1（Asset-First）— 2026-12-03 CEO 令

> 令源：「你以后要换正统的工作流，先把人物 角色 场景 道具等关键的东西烧出来定稿，还有场地 场次什么的，要不一致性必崩！」
> 一句话：**没有定稿资产，不许开拍镜头。** 镜头的每一条提示词都必须"引用已定稿资产"，而不是重新描述世界。

---

## 一、为什么必须这样（过去崩在哪）

| 过去做法 | 结果 |
|---|---|
| 每个镜头用**纯文字**描述人物/场景/道具 | 每次生成都重新"想象"一遍世界 → 脸变、服装变、房间变、碑形变（v1–v8 反复崩的根因） |
| 场景靠形容词（mud-brick chamber） | 同一房间在不同镜头里墙砖排布、光位、器物全不同 → 剪在一起像不同的地方 |
| 道具靠名词（stele / tablet / chisel） | 每镜形状语气都不同 → 观众感觉"换了块碑" |

**结论**：一致性不是靠"把提示词写细"，是靠**参考图 + 固定种子 + 锁定资产**。

---

## 二、要定稿的五类资产（缺一不开拍）

| 类 | 单位 | 定稿产物 | 用法 |
|---|---|---|---|
| **角色** | 男主 / 女主（+配角） | 定妆板 1 张（多角度拼）+ 正脸 REF 1 张 + LoRA | 人物镜用 PuLID/LoRA 以 REF 锁脸 |
| **服装** | 每角色每场一套 | 服装板（正/侧/背） | 同场同套，提示词只写"wearing <asset-id>" |
| **场景/场地** | 每个地点 | 场景主视觉板 1 张（含光位/色调/器物摆放） | 场景镜以该板做 img2img(denoise 0.35–0.5) |
| **道具** | 每件关键道具 | 道具板 1 张（正/侧/细节） | 特写镜以该板做参考 |
| **场次** | 每场（beat 分组） | 场次卡：地点 + 人物 + 道具 + 光位 + 时间 | 镜头表按场次派生，不许跨场借景 |

---

## 三、流程（替换掉旧的"直接写镜头"）

```
A0 立项
A1 剧本 12 拍
A2 场次表（每场：地点/人物/道具/时段/光位）      ← 新增，先定"在哪拍、谁在、用什么"
A3 资产定稿（本流程核心）
   A3.1 角色定妆板（多角度+服装）→ REF 卡
   A3.2 场景板（每地点一张主视觉，含光位）
   A3.3 道具板（关键道具正侧细）
   A3.4 资产闸：六维打分 + 机械体检 + 导演签字 → 写 ASSET-CANON/<id>.json（含 seed/模型/参考图路径）
A4 镜头表（每镜必须标注 asset_refs: 角色id/场景id/道具id）
A5 关键帧（**以参考图生成**：人物镜 PuLID + REF；场景镜 img2img 自场景板；道具特写 img2img 自道具板）
A6 首尾帧 → fl2va 烧片 → 逐镜 QC → 装配 → 群审 → 定版
```

**硬规则**
1. 镜头提示词里**禁止**用形容词重新描述已定稿资产（地点只写 `at <location-id>`，人物只写 `<char-id> wearing <costume-id>`）；
2. 任何资产的改动=新版本号（`loc-babylon-v2`），旧版保留，镜头表显式引用版本；
3. 未定稿资产出现在镜头表里 = 制片闸直接打回。

---

## 四、资产卡格式（机读·`ASSET-CANON/<类>/<id>.json`）

```json
{
  "id": "loc-babylon-chamber",
  "type": "location",
  "version": 1,
  "plate": "plates/loc-babylon-chamber-v1.png",
  "light": "one oil lamp at floor level, frame left; warm 1900K; 2/3 of frame in shadow",
  "palette": "black basalt, ochre brick, amber flame",
  "props": ["prop-stele-black", "prop-oil-lamp", "prop-chisel"],
  "gen": {"engine": "qwen-image-2512", "seed": 91001, "prompt": "..."},
  "gate": {"kf_gate": "PASS", "six_axis": {"composition": 8, "light": 9, "color": 8, "material": 9, "performance": null, "narrative": 8}},
  "signed_by": "director",
  "signed_at": "2026-12-03T16:xx+08:00"
}
```

---

## 五、第一步要烧的资产清单（本片）

| 类 | 清单 |
|---|---|
| 角色 | `char-him`（男主+2 套服装：古代麻衣/现代牛仔）、`char-her`（女主+2 套：古代白裙/现代奶白针织） |
| 场景 | `loc-babylon-chamber`（壁龛石室·油灯）、`loc-plain-night`（平原夜·远火）、`loc-museum-hall`（展柜长廊）、`loc-river-night`（河面夜色） |
| 道具 | `prop-stele-black`（黑玄武岩碑）、`prop-tablet-clay`（泥板）、`prop-chisel`（铜凿）、`prop-oil-lamp`（陶油灯）、`prop-glass-case`（玻璃展柜）、`prop-fire-bowl`（火盆） |
| 场次 | 6 场（古代室内/古代外景/现代展厅/现代案头/河岸/片尾空镜） |

---
署名：导演席 / 制片席 · bm-c 传家宝 · 2026-12-03
