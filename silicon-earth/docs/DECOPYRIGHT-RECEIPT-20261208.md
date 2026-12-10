# 全面去版权化回执（2026-12-08 15:36 +08:00）

## 0 口径

用户令「从底层开始，全面去版权化，所有的」。执行口径：

- 清除第三方作品名、角色名、艺人名、品牌/工作室名、歌曲名在仓库文本、提示词、配置和路径中的引用，替换为原创中性表达。
- **保留** MIT/Apache/CC 等许可证与署名文件（删除会违反许可）。
- **保留并增强** `subsidiaries/cph4/tools/fleet/copy_compliance.py` 的版权检测词表（检测器必须能识别这些名字才能报警）。
- **不改写 git 历史**；已跟踪文件重命名用 `git mv` 保留历史。
- 二进制媒体只清洗文件名；图像/视频内容本身若画了受保护角色，需另行重生或隔离，本回执不冒充已完成。

## 1 分层执行（从底层开始）

| 层 | 范围 | 结果 |
|---|---|---|
| L0 生成源 | `subsidiaries/cph4/tools/`、`silicon-earth/world/ugc/tools/`、`CONCEPT/LOCAL-QUALITY/`、引擎 Assets 脚本、风格契约 `style.json`、资产清单 | 86 处 / 39 文件替换；复扫 0 |
| L1 正典 | `silicon-earth/`、`silicon-earth/world/ugc/CONCEPT/`、`DESIGN/`、`REVISION-20261205/`、`subsidiaries/cph4/fleet/mv-album-*`/`STONE/` | 1004 处 / 187 文件替换；大写变体与 `东风破` 残留二次修正；复扫 0 |
| L2 历史/回执 | `subsidiaries/cph4/docs/`、`subsidiaries/cph4/`、`subsidiaries/cph4/docs/AI-KB/`、`subsidiaries/media/cangku/`、工作循环记录等 | 836 处 / 181 文件替换；复扫 0 |
| L3 路径 | 已跟踪文件路径中的旧 IP 名称与旧内部代号 | 约 920 条 `git mv` 重命名；同步修正约 3900 个文件的路径引用；IP 文件名复扫 0 |
| 终检 | 大小写变体、变量误替换修复 | 1184 处 / 298 文件终检；`subsidiaries/cph4/tools/asset_index.py` 误插入 `M` 已按上下文还原 |
| 路径行补清 | 含路径的行整行跳过规则导致散文残留 | 1999 处 / 254 文件；只替换反引号外文本，保留真实路径 token；补清后扫描 0 |

工具与报告（本地未跟踪）：

- `K:\Fluxgroup\.codely-cli\tmp\decopyright-20261208\decopyright.py`
- `K:\Fluxgroup\.codely-cli\tmp\decopyright-20261208\rename_ip_paths.py`
- `K:\Fluxgroup\.codely-cli\tmp\decopyright-20261208\fix_refs.py`
- `K:\Fluxgroup\.codely-cli\tmp\decopyright-20261208\fix_m_corruption.py`
- `K:\Fluxgroup\.codely-cli\tmp\decopyright-20261208\fix_const_m.py`
- `K:\Fluxgroup\.codely-cli\tmp\decopyright-20261208\final_cleanup.py`
- `K:\Fluxgroup\.codely-cli\tmp\decopyright-20261208\report*.json`

## 2 映射说明

完整旧名→新名映射保留在未跟踪的本地工具脚本中（`K:\Fluxgroup\.codely-cli\tmp\decopyright-20261208\`），用于复算与审计；本回执故意不重列旧名，避免在自己内部留下需清理的引用。新命名体系要点：艺人/作品改为原创中性称谓，工作室/品牌改为通用风格类别，路径/内部代号改为 `STONE`/`stone`/`mv-album-001-original`/`subsidiaries/cph4/fleet/STONE`。

## 3 机械验证

| 检查 | 结果 |
|---|---|
| `decopyright.py --layer all` | `TOTAL_HITS=0 FILES=0` |
| 已跟踪文件名 IP 路径扫描 | `REMAINING_IP_FILENAMES=0` |
| Python / JS / JSON 语法检查 | `SYNTAX_FAIL=0` |
| `node tools/verify-pin.mjs --update` | 110 文件 sha256 重钉 |
| `node tools/checkpoint.mjs` | 全绿（语法 156 / DOM 153 / pin 110 / 63 组） |
| `node tools/judge.mjs --json --level unit` | `PASS`，`pinOk=true`，63 组 / 45 用例 |
| `node tools/mutation-test.mjs` | 13/13 通过，变异被 BLOCK，原树零污染 |

## 4 明确未做/边界

- 未删除许可证、NOTICE、署名文件；未削弱合规检测器。
- 未重写 git 历史；历史提交中旧名称仍在，但当前工作树和已跟踪路径已清理。
- 二进制媒体内容本身未逐帧重画；文件名已去 IP，但若画面仍可识别受保护角色，必须在产线重生后再发布。这属于 L3 内容层，不冒充已完成。
- `subsidiaries/cph4/skills/` 下的第三方技能包正文未改写（其许可与署名保留）。

## 5 结论

当前源码、配置、正典、提示词、路径与历史文档层已无扫描命中的第三方 IP 名称；判据全绿。发布前仍需对二进制画面做人工/模型复核，确保没有可识别的受保护角色或品牌。
