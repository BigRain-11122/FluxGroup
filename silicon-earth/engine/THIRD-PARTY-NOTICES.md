# 硅基世界 · 第三方资产与版权正规化清单（2026-12-08）

> 用途：Steam 发布前版权合规面。用户已下载/拥有下列 Asset Store 资产；按其 EULA 使用于本项目，不复制源码到自研代码库当原创。

## 1. 商业资产（Asset Store EULA）

| 资产 | 版本 | 作者/发布者 | 来源 | 许可 | 本项目用途 | 状态 |
|---|---|---|---|---|---|---|
| Stylized Water 2 | 1.7.1（2026-05） | Staggart Creations | Unity Asset Store | Asset Store EULA（单实体） | 水体（替换自研水） | 已移植 `ThirdParty/Water/StylizedWater2`（491 文件） |
| COZY: Stylized Weather 3 | 3.6.23 | Distant Lands | Unity Asset Store | Asset Store EULA（单实体） | 24h 昼夜、天气、云雨雪雾风、四季 | 已移植 `ThirdParty/VFX/COZY`（1852 文件） |
| MK Toon | 3.4.2B | MCKaefer | Unity Asset Store | Asset Store EULA（单实体） | 功能对照基线；不进交付链 | `ThirdParty/Shader/MISC-060` |
| POLYGON 48 包 | AD-001~048 | Synty Studios（淘宝转售） | 非正规渠道 | **L1 红线：无商业授权** | 仅原型/参考，**不进交付链** | `_Reference/POLYGON` |

### 使用纪律

1. 商业资产本身可用于用户项目，但**不得**把其 Shader/脚本/贴图/Profile 复制进自研代码库并声称原创。
2. 发布包保留第三方资产原始版权头；不移除任何 EULA 标识。
3. POLYGON 因来源为淘宝转售、无商业授权，禁止进入 Steam 交付包；若需商用必须由用户采购正版。
4. 若将来copies上游代码片段，按 MIT 要求保留原许可头与改动标记（见 `Assets/SiliconToon/ThirdPartyLicenses/NOTICE.md`）。

## 2. 开源参考（MIT / BSD）

| 项目 | 星数 | 许可 | 用途 |
|---|---:|---|---|
| ColinLeung-NiloCat/UnityURPToonLitShaderExample | 7895 | MIT | SiliconToon 算法参考（已署名） |
| ChiliMilk/URP_Toon | 1356 | MIT | 同上 |
| Delt06/urp-toon-shader | 473 | MIT | 同上 |
| simplestargame/SimpleURPToonLitOutlineExample | 185 | MIT | 同上 |
| MatrixRex/Uber-Stylized-Water | 552 | MIT | 水体参数组织思路参考，不复制代码 |
| jiaozi158/UnityVolumetricCloudsURP | 533 | MIT | 体积云参考，不复制代码 |

## 3. 自研资产（原创，版权归用户）

1. `Assets/SiliconToon/`：原创卡通 PBR shader 套件（Ground/Building/Character/Simple/Sky/Particle + Core/Input）。
2. `Assets/SiliconWeather/Runtime/SiliconClock.cs`、`SiliconWeatherState.cs`、`SiliconWeatherSystem.cs`：原创时钟/状态机/全局写入器。
3. `subsidiaries/cph4/tools/*.py` 与 `subsidiaries/cph4/tools/*.md`：原创工具与文档。

## 4. Steam AI 内容披露

- 见 `subsidiaries/cph4/docs/STEAM-AI-DISCLOSURE.md`：预生成/实时生成分轨勾选，与 `ship-ops` 双标识一致。
- 若自研 shader 有 AI 辅助生成，按披露模板勾选预生成；商业资产不混入 AI 披露（来源为人工资产）。

## 5. 发布前硬闸

1. `python subsidiaries/cph4/tools/check_ip_originality.py` → PASS（0 段 ≥8 行雷同）。
2. 本 NOTICE 文件在发布包内可访问。
3. POLYGON 目录不在发布包内。
