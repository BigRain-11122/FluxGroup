# 合规/版权审查结论（2026-12-08）

> 独立审查席输出，只读审查，未改文件。简称：N=THIRD-PARTY-NOTICES.md，R=REUSE-FIRST-PLAN.md，F=FULL-MIGRATION-PLAN.md，T=NOTICE.md，S=STEAM-AI-DISCLOSURE.md，L=thirdparty.lock.json。

## 1 根本性口径冲突
- F:L3 “版权正规化，完全属于我的”，但 F:L61-64/N:L3/L9-11 承认 SW2/COZY/MK Toon 仅按 Asset Store EULA（单实体）**授权使用**；EULA 不转移所有权，“完全属于我的”对商业资产不成立，对外如此声明即虚假权属陈述。
- 自研水体叙事互斥：T:L29-34 主张自研水体原创、未复制 SW2、0 段雷同；R:L16/L21、F:L50/L56 却撤销自研水移植 SW2；N:L9 记“已移植 491 文件”。两套口径不能同时用于发布。
- 状态互斥：N/L9-10 已移植 vs R/L30 空目录 COZY 只剩 _Reference vs F/L70-71 Phase A 未开始。实测两目录均存在，文档状态不可信。

## 2 POLYGON L1 与交付链
- 原则一致：N:L12、F:L13/L21/L64 均为淘宝转售无商业授权、不进交付链。
- 不一致：R:L12/L47-52 版权段不提 POLYGON；S:L19 留“待 CEO 裁”为回流入包开口；F:L13 引“见 §5”但全文只到 §4。
- 交付链实证风险：L 声明 release 排除、商业资产不得进干净仓 git，但 SHA256 全“待回填”、reference_root 与工程内实际副本脱节；.gitignore 忽略 ThirdParty/_Reference，git ls-files 命中 0 → 干净仓无移植资产，发布依赖未记录未校验的带外挂载。
- MK Toon 同类：均称不进交付链，实体却在 Assets/_External/Vendor/ThirdParty/Shader/MISC-060 会被 Unity 导入编译，无构建级排除规则。

## 3 Steam 发布仍缺
- AI 披露未填实（S:L7 按实际勾选、S:L32 要求项无一条实填）。
- 署名漏项：S:L20-21 点名 Steamworks.NET/Facepunch/steam-deploy 与 Kenney/Quaternius/Kaykit，N:L25-30 MIT 表未收录。
- 许可全文：仅 4 份 MIT txt 存在；SW2/COZY/MK Toon 的 EULA 全文全仓无文件。
- S:L27 “显式 AI 字样按 CEO 令不加”与 AIGC 标识硬法冲突；内部令不能豁免法定显著标识。

## 4 最高优先级
1. “完全属于我的”限定为自研代码；SW2/COZY 补购买凭证与 EULA 全文，对外改称“授权使用、非所有权”。
2. POLYGON/MK Toon 排除从文字升级为构建闸（打包脚本+gitignore+lock 校验），回填 SHA256、修 §5 引用、删“待 CEO 裁”。
3. 填实 AI 披露、补 EULA 全文与 MIT/CC0 署名、解决显式标识冲突、统一“自研水体 vs SW2”对外口径。
