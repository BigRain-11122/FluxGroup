# 硅基世界自有版权保障方案（SiliconToon / SiliconWeather）

- 2026-12-08｜工程 `D:\FluxGroup\silicon-earth\engine`｜本文件为唯一交付文档；调研只读，不改资产。
- 硬约束：用户令「务必保证我的自有版权不出问题」。写法＝可证事实 + 可执行核验 + 硬闸；不臆测已购授权，未核实一律标 **待 CEO 确认购买凭证**。
- 结论：自研 SiliconToon 与自研天气系统（下称 SiliconWeather：24h 昼夜／天气状态机／云雨雪雾）替代第三方；验收通过前不删第三方文件，商用化前第三方依赖清零。

## 一、三层边界（先划清，再写代码）

| 层 | 内容 | 处理 |
|---|---|---|
| A 安全：官方框架 | Unity/团结 URP 官方 API、ShaderLibrary、C# API、文档示例；本机实证 `Library/PackageCache/com.unity.render-pipelines.universal@14.2.0-t1/Shaders/`（`Assets/SiliconToon/README.md`） | 按引擎 EULA 使用；只读参考，不整段搬入自有资产 |
| B 可学：技术思路 | 卡通 shader 的 ramp／色阶／描边／rim／夜景分档；天气包的 24h 昼夜、状态机、云雨雪雾参数组织与 pass 注入方式 | 学「解决什么问题、有何取舍」，自己写实现；来源只记名称／版本／日期／思路摘要 |
| C 禁止：表达与素材 | 第三方 HLSL/ShaderLab/C# 代码文本、注释、变量名组合、include、Profile／预设／材质／prefab／贴图／音频／噪声纹理、GUID、`.meta` | 一律不入库；改名、转格式、调参后复用仍属复制，不因变形而合规 |

## 二、授权事实盘点（只列可核验事实）

### MK Toon（MISC-060）

| 项 | 事实 | 证据 |
|---|---|---|
| 包 | `MK Toon - Stylized Shader 3.4.2B`，130,912,504 B，源包在 staging | `subsidiaries/cph4/tools/asset_import_list.tsv:62` |
| 结构 | 220 members；无 license/eula/copyright/terms 路径成员；`Assets/MK/MKToon/Read Me.pdf`（抽取本 36 PAGE）；末页邮箱 `support@michaelkremmel.de` | 只读 scan；`subsidiaries/cph4/tools/MK_Toon_ReadMe.txt:10562` |
| 授权 | 包内无独立 LICENSE；渠道按 Asset Store EULA（背景说明）；范围／席位／再分发权 → **待 CEO 确认购买凭证** | 只读扫描 |
| 作者姓名 | 仅邮箱可核；姓名 → **待 CEO 确认购买凭证** | 同上 |
| 网络页面 | 抓取页 ID 与包对不上 → 不作依据、不引用 | 用户给定 |
| 工程内 | `Assets/MK/MKToon/Shader/URP` 15 shader、`Shader/Lib` 37 HLSL；`Assets/_External/Vendor/ThirdParty/Shader/MISC-060/MK/` 残留 | 目录只读计数 |
| 判例 | MISC-061（Toony Colors Pro 2 v2.9.21）2026-12-08 删除工程内文件、源包留 staging、目录留痕 | `subsidiaries/cph4/tools/asset_catalog.md:70` |

### COZY Stylized Weather 3（MISC-049）

| 项 | 事实 | 证据 |
|---|---|---|
| 包 | `COZY Stylized Weather 3 v3.6.23 .unitypackage`（文件名含尾空格），381,162,324 B，992 members | 只读 scan |
| 作者 | Distant Lands（用户给定；包名 `com.distantlands.cozy.core` 佐证） | 同上 |
| 许可实读 | 包内**存在** `Packages/com.distantlands.cozy.core/LICENSE.md`（558 B），写明按 Unity Asset Store EULA 授权，另注音频来自 mixkit.co 并按其 license；与「包内无独立 LICENSE」的口头说法不一致，**以包内实读为准** | 只读 scan |
| Read Me.pdf | 用户给定 36 页；本轮包内未见任何 PDF 成员（仅 README.md／README.txt）→ **待 CEO 确认购买凭证／源包核验** | 同上 |
| 授权范围 | EULA 版本／购买主体／席位／再分发权 → **待 CEO 确认购买凭证**；不臆测已购授权 | 同上 |
| 工程内 | `Assets/_External/Vendor/ThirdParty/VFX/MISC-049/Packages/com.distantlands.cozy.core` | 目录只读 |

口径提醒：`asset_catalog.md` 抬头「48 包转售无商业授权」限定 AD-NNN POLYGON 包，不得据此推断 MISC-060／MISC-049 的授权范围；本文件也不对其作未证实的授权断言。

## 三、原创性核验：发布前硬闸

- 比对对象：自有 `Assets/SiliconToon/**` 与 SiliconWeather 目录 vs `Assets/MK/**`、`Assets/_External/Vendor/ThirdParty/Shader/MISC-060/**`、`Assets/_External/Vendor/ThirdParty/VFX/MISC-049/**`；覆盖 `.shader/.hlsl/.cginc/.cs/.asset/.meta/.md`。
- 文本：去注释空行后按 40 行滑窗算 `difflib.SequenceMatcher(None,a,b).ratio()`，并统计连续相同行。内部闸值（本方案自定、须实测校准）：连续 ≥20 行雷同或任一滑窗 ≥0.80 → FAIL；要求无大段雷同。
- 资源：`.png/.psd/.wav/.ogg/.asset/.prefab` 做 SHA-256 与字节比对，GUID 集合求交；命中任一完全相同 → FAIL。
- 处置：FAIL 禁止发布／提审，重写后复跑；PASS 把命令、日期、commit hash 附在本文件「核验记录」处。
- 时点：每次交付构建前自查；商业化触发后升为发布硬门，缺 PASS 记录不得呈报。

## 四、原创性声明口径（填写前逐项核实，不实不签）

```
# SiliconToon 原创性声明
- 作者/权利人：硅基世界｜版本/日期：v0.1 / 2026-__-__（填实际落地日）
- 参考来源（仅技术思路）：通用卡通渲染原理；内部 P-13/P-14 调研（commit 21b02e631）；
  MK Toon 3.4.2B 的 Read Me 仅用于理解功能分类。URP 官方框架按引擎 EULA 使用。
- 声明：HLSL/ShaderLab 独立编写，未复制第三方代码文本、include、注释、属性名组合、贴图。
# SiliconWeather 原创性声明
- 作者/权利人：硅基世界｜作品：24h 昼夜／天气状态机／云雨雪雾系统
- 参考来源（仅技术思路）：通用昼夜循环与天气状态机原理；COZY Stylized Weather 3 v3.6.23
  （Distant Lands）仅作为功能与表现问题的参考，不作代码或资源来源。
- 声明：不复制任何 COZY 代码、shader、贴图、音频、Profile／预设／材质／prefab 或 GUID；
  全部实现与素材由硅基世界原创或有明确授权台账。
```

## 五、版权留痕清单（逐件资产一行）

| 字段 | 要求 |
|---|---|
| 创作日期／作者 | 实际编写日；作者一律「硅基世界」，多人写明贡献者 |
| 参考来源 | 仅列技术思路名称／版本／日期；禁止登记为素材来源 |
| 素材来源 | 自产或有授权台账；勾选「未使用第三方素材」 |
| 核验记录 | 相似度闸与资源哈希 PASS 的日期、命令、commit hash |
| 提交留痕 | 自有资产首次入库 commit、后续重大改写 commit |

## 六、移除第三方包的时机与步骤

- **时机**：自研对应能力落地并验收通过后才移除——SiliconToon 需 URP 编译通过、材质替换后视觉验收通过、MK 引用扫描为 0；SiliconWeather 需 24h／状态机／云雨雪雾全部接管、COZY 引用扫描为 0。验收前不删，避免无实现可用。
- **原则**：「不用的就移除」，照 MISC-061 判例：删工程内文件、源包留 staging、目录留痕；不销毁购买凭证。
- **步骤**：①扫 `MK/Toon|MKToon|MK_Toon|MISC-060` 与 `Cozy|cozy|MISC-049`，含材质、renderer feature、asmdef、脚本与 `.meta` GUID；②确认自研已接管（含 outline／天气表现）；③先删 MISC-060/MISC-049 第三方目录，再删 `Assets/MK/MKToon/`；④在 `subsidiaries/cph4/tools/asset_catalog.md`、`asset_import_list.tsv` 记「已移除：自研替代，日期，源包留 staging」；⑤复跑编译与引用扫描，commit 写明判据；⑥源包／抽取文档留 staging 作证据，不随构建分发，最终处置 **待 CEO 确认购买凭证**。

## 七、商用化触发点前检查项

- [ ] 授权凭证：MK Toon／COZY 订单号、购买账号、EULA 版本 **待 CEO 确认购买凭证**；确认前不得视为可商用依赖。
- [ ] 三层边界复核：代码评审逐文件确认无 C 层内容（含改名／转格式素材）。
- [ ] 相似度闸 PASS：文本无大段雷同、资源哈希与 GUID 无命中，记录附档。
- [ ] 资产来源留痕：交付资产逐件登记；MISC-060／MISC-061／MISC-049 记「已移除 + 源包留 staging」。
- [ ] 第三方依赖清零：工程内 MK／Toony／Cozy 字符串、GUID、include 引用为 0；官方包列白名单。
- [ ] 原创性声明签署：SiliconToon 与 SiliconWeather 两节字段填实。
- [ ] AIGC 标识：《人工智能生成合成内容标识办法》（2025-09-01 施行）；成片／截图显著标识 + 平台勾选 + 文案声明。
- [ ] 触发点：CEO 宣布上线／变现／提审／接广告任一，合规席转全检硬门；检查单未过不发布（发布决定权归 CEO）。

## 未决项

- 购买凭证、EULA 版本、作者姓名、COZY Read Me.pdf 页数 → **待 CEO 确认购买凭证／源包核验**。
- 网络 Asset Store 页面 ID 对不上 → 不作为任何结论依据。
- 核验记录：尚未执行（自研天气未落地，SiliconToon 仅 README + `SiliconToonCore.hlsl` 在库）。
