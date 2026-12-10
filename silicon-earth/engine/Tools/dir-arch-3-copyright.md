# 版权隔离架构（dir-arch-3）

> 只读分析席 · 2026-12-08 · 工程 `D:\FluxGroup\silicon-earth\engine` · 未改工程、未跑引擎
> 标记：【实测】= 本次在盘上/仓里核过；【推断】= 依 Unity/UPM 行为推断，未在本工程验证

## 0. 现状（方案顺此而下）
- 仓根是 `D:/FluxGroup`（monorepo），engine 只是 `silicon-earth/engine/` 子目录【实测】。
- git 只跟踪 165 个 Assets 文件（VoxelForge 96 / UGC 35 / RegionView 15 / Editor 5 / Art 3 / Scenes 2 / StreamingAssets 2）；`Assets/MK`、`Assets/StylizedWater2`、`Assets/_External/Vendor/ThirdParty`、`Assets/SiliconToon`、`Assets/SiliconWeather` **全部未被跟踪，也没被 .gitignore 忽略**【实测】。
  → 现状不是"已隔离"，是"还没 add"；一次 `git add -A` 就把 7.4GB 商业资产写进历史【实测+推断】。
- 体量：ThirdParty 7250.3MB / 190916 文件；StylizedWater2 88.2MB / 491；MK 1.3MB / 134；Art 124.4MB；Probe3D 66.7MB；SiliconToon 1.7MB【实测】。
- 双份 MK：`Assets/MK`（134 文件，含 `.cs.bak` 手工补丁）与 `Assets/_External/Vendor/ThirdParty/Shader/MISC-060/MK`，同名文件 37 个【实测】。
- COZY 已是 UPM 布局（`ThirdParty/VFX/MISC-049/Packages/com.distantlands.cozy.core`，含 `Samples~`、Runtime/Editor asmdef）【实测】。
- **好消息**：自研侧 79 个 .unity/.prefab/.mat/.asset/.cs/.shader 文件里，对 MK+SW2 的 337 个 GUID **零引用**，对 MKToon/StylizedWater/Cozy/Polygon/Layer Lab 字样 **零命中**【实测】→ 今天做物理隔离，几乎不产生引用修复量。

## 1. 四种隔离形态
| 形态 | 适用条件 | 优点 | 缺点 | 对 GUID 的影响 |
|---|---|---|---|---|
| a 本地 UPM 嵌入包 `Packages/com.silicon.reference-polygon` | 资产可排成 UPM 布局；希望 manifest 一行开关 | Unity 一等公民；`Samples~` 不自动编译；删包=改 manifest 一行 | POLYGON 48 包是散装 Assets 布局，要重排且必须保 meta；7.4GB 仍在工程盘；手改 packages-lock | .meta 原样搬即保 GUID；包内路径一变，`AssetReference`/Resources 字符串断【推断】 |
| b Git submodule / 独立仓 + 挂载 | 多人多机、要版本化与"谁动了第三方"审计 | 版权边界=仓库边界，最硬；clone 干净工程不含商业资产 | 7.4GB 二进制必须 LFS；monorepo 内嵌套仓要 `--recursive`；挂在 Assets 下照样被打进构建 | 仓内 .meta 原样→GUID 稳定且跨机一致 |
| c 工程外独立目录（`D:\FluxGroup-store\reference-assets`）+ 符号链接 | 本机为主、盘要分开、零字节进仓 | 仓里零字节；断链=资产消失，天然满足"发布干净" | Windows 建链需开发者模式/管理员；链接不进备份、不受 `git clean` 管；易漏迁移 | 目标内 .meta 不变→GUID 不变；真身与链接**只能挂一处**，否则同 GUID 双份 |
| d 留 Assets + asmdef + 目录前缀 | 过渡期、最小改动 | 零移动，GUID 100% 安全；asmdef 可挡自研程序集直接依赖第三方 | **不是版权隔离**，只是代码依赖隔离；shader/贴图/meta 仍在仓树；7.4GB 仍在盘上 | 完全不变（唯一"零风险"方案） |

**推荐组合：干净主仓 + 参考资产独立盘**
- 干净主仓 = 现 `silicon-earth/engine`，只跟踪自研：SiliconToon / SiliconWeather / RegionView / VoxelForge / UGC / Scripts / Art / Scenes。
- 参考资产真身 = `D:\FluxGroup-store\reference-assets\`（`polygon/`、`stylizedwater2/`、`mk/`、`cozy/`），**不是 git 仓**；需要版本化时单独建裸仓 + LFS。
- 开发档挂载 = 符号链接（c）为主、UPM 本地包（a）为备；COZY 因已是 UPM 布局，优先走 `Packages/` 本地包。
- 一句话：**形态 b 定版权边界，形态 c 定物理落盘，形态 a 只给必须被 manifest 管的 COZY**【推断，按本工程布局最优】。

## 2. 干净工程的硬边界
**绝不能进 git**：MK 全树（shader/Editor/asmdef）；StylizedWater2 全树（含 `_Demo` 5 场景、2 个 asmdef）；POLYGON 48 包（190916 文件、各包 `Demo_*.unity`）；Layer Lab 10 包（`DemoScene_*.unity`）；COZY core（`Windward Forest.unity` 79.8MB）。**这些目录的 .meta 也不能进**——GUID 是溯源指纹【实测：上述目录当前确实未跟踪】。
**可以进**：`Assets/SiliconToon/Shaders/**`（6 shader + 3 hlsl，带"硅基世界原创"头）、`Assets/SiliconWeather/**`（3 .cs + asmdef + Tests）、`subsidiaries/cph4/tools/*.md` 正典文档、`SiliconToon/ThirdPartyLicenses/MIT-*.txt` 4 份 + NOTICE.md【实测】。
**待定**：`SiliconToon/Showcase/Polygon/*.png` 是渲染 POLYGON 资产的截图，含第三方几何【推断】→ 建议移出仓或加 provenance 注记。

`.gitignore`（engine 级）追加：

```
/Assets/MK/
/Assets/StylizedWater2/
/Assets/_External/Vendor/ThirdParty/
/Packages/com.silicon.reference-*/
```

现有生成物规则一条不动。注意：**忽略≠隔离**，还必须靠"目录不在盘上" + 发布闸双重兜底（否则只是眼不见）。
`.gitattributes` 要点：保留现有 `*.meta whitespace=-blank-at-eol`（Tuanjie YAML 尾空格，实测已有）；对第三方显式 `-text -diff`，例 `/Assets/_External/Vendor/ThirdParty/** -text -diff`、`/Assets/StylizedWater2/** -text -diff`；场景可选 `*.unity merge=unityyamlmerge`；走 LFS 则 `Assets/_External/Vendor/ThirdParty/**/*.fbx filter=lfs diff=lfs merge=lfs -text`。

## 3. 开发/测试引用 vs 发布干净
- 只在 development/staging 挂载：`Packages/manifest.dev.json` 或 Editor 启动脚本读 `SILICON_REF_ASSETS` 环境变量；未设置（CI/发布机）不建链接、不加包。
- "干净包"判定（三条全绿才放行）：
  1. `git ls-files | rg '^(Assets/(MK|StylizedWater2|ThirdParty)|Packages/com\.silicon\.reference)'` 输出为空；
  2. 构建期 Assets 下 `MK/`、`StylizedWater2/`、`ThirdParty/` 不存在或为空；
  3. 编译产物无 `MK.Toon*` / `sc.stylizedwater2.*` / `DistantLands.Cozy.*` 程序集，shader 名无 `MK/Toon`、`StylizedWater*`。
- 建议新增 `subsidiaries/cph4/tools/verify_clean_build.py` 承载上述三条（本次只给口径，未创建文件）。

## 4. 与 `check_ip_originality.py` 的衔接（**最大反噬点**）
现状【实测】：`THIRD_PARTY` 硬编码 `Assets/MK`、`ThirdParty/VFX/MISC-049`、`ThirdParty/Shader/MISC-060`、`Assets/StylizedWater2`；而 `collect_code()` 对不存在的 root 直接 `continue` **不报警**。
→ 资产一搬走，比对源静默缩水，闸门照样 `VERDICT=PASS`，是假绿。必须配套改脚本（只改脚本、不动工程）：
1. 根变量化：`REF_ROOT = os.environ.get('SILICON_REF_ROOT', r'D:\FluxGroup-store\reference-assets')`，四源改为 `REF_ROOT/mk`、`/polygon`、`/cozy`、`/stylizedwater2`。
2. 加硬失败：任一第三方 root 缺失 → 打印 `THIRD_PARTY_MISSING=<path>`、`VERDICT=NOT_ASSESSED`、rc=2，禁止静默 PASS。
3. 加基线指纹：第三方文件数 + N-gram 总量写入 `subsidiaries/cph4/tools/.ip_baseline.json`，运行前比对，防"只比了一半也 PASS"。
4. 符号链接场景：`os.walk` 需 `followlinks=True`，否则开发机上比对源为空【推断，取决于链接方向】。
5. `THIRD_MARKERS` 扩到素材层：`PolygonCity`、`Layer Lab`、`Cozy` 等（现在只盯 shader/天气）。

## 5. GUID 风险与操作纪律
- 必须走 Unity API（`AssetDatabase.MoveAsset` / Editor 拖拽）：**任何仍留在 Assets 树内的移动或改名**——`Assets/MK` → `Packages/...`、`StylizedWater2/**` 重排、`ThirdParty/AD-*` 改名。MoveAsset 会重写引用并刷 AssetDatabase 的 path→GUID 缓存【推断，Unity 标准行为】。
- 可以安全 `git mv`：整目录搬出工程（本质=删除+外部留档，引用变 missing 属预期）；纯文档/脚本（`subsidiaries/cph4/tools/*.md`、`*.py`、NOTICE、MIT 全文）；`.gitignore`/`.gitattributes`/CI。
- 裸文件系统 move 的真实危害不在 .meta（跟着走 GUID 通常保得住），而在 **path 型引用**：`AssetReference`、`Resources.Load` 路径、`Shader.Find("MK/Toon/...")`、材质名字符串——断了不报错，只在运行时变粉【推断】。
- 双份 MK 是本次唯一硬雷：合并前必须核 GUID 映射表（`subsidiaries/cph4/tools/probe_cozy_guid_map.py` 有同款先例），不许裸 move。
- 执行顺序（爆炸半径由小到大）：① 上 `SILICON_REF_ROOT` + `.gitignore` 规则；② 搬资产（先归一 MK 双份，再 SW2，再 ThirdParty）；③ 跑 `check_ip_originality.py` 与 `rg 'guid: <third-guid>'`（应为 0）；④ 才动场景/构建脚本。
- 依本次实测（零引用），②③ 预期不产生任何引用修复工作量。
