# 记忆面编辑判例集（2026-12-09 实测·跨会话复用）

来源：2026-12-09 记忆清理全过程（patch1~patch6 + patch-global），每条均有实锚与脚本证据。
脚本位置：`D:\FluxGroup\.codely-cli\memory\curator\`（recheck/fix/audit-final/audit-global/patch2~6/patch-global/slim-classify/slim-long）
口径正身：`memory-md-governance-20261209.md`（memory.md 定位与预算）

## 一、瞬时计数禁令（最重要）
- 现象：条目里写「288 条」，10 秒后被另一会话 append 推翻为 289。写进去即过时。
- 正法：记忆面**只写量级**（约 270KB / 近 290 条），精确值交给审计脚本现场算（`pointer-audit-20261209.py`）。
- Why：CEO 设计上并行跑多会话，memory.md 会被并发写，行数/条数/字节数都是移动靶。

## 二、锚点必须取到「prepatch 内唯一」
- 现象：后检 `gone` 用短锚点 `- [2026-12-04 11:51:28]`（width=22）撞上保留条目 L305，报假红。
- 根因：同一时间戳可对应多条（`[2026-12-04 11:51:28]` 两条、`[2026-12-08 17:08:39]` 两条）。
- 正法：写 fix 脚本从 prepatch 快照**自动求唯一宽度**（本例 width=60）；锚点预检一次性报全部撞车，`FAILURES` 非空则拒绝落盘（fail-closed）。

## 三、切行只用 `raw.split("\n")`
- `splitlines()` 会在 `\u2028` / `\x0c` / `\x85` 额外断行 → 行号漂移、锚点错位。
- 读写一律 `io.open(..., newline="")`，避免换行被改写。

## 四、`.codely-cli` 被 gitignore → 搜索工具静默空
- `search_file_content` / `glob` 对 `.codely-cli/` 下的 memory.md 与 topics/ 返回 No matches，**不代表文件不存在**。
- 正法：用 `read_file` 或 Python（`os.path.exists` / `os.listdir`）核验。

## 五、PowerShell `Select-String` 对反斜杠路径零命中
- 判「指针是否有效」不能只信 `Select-String`（实测零命中），必须用 Python 兜底。

## 六、并发写检测法
- 判据：复核与落盘之间出现**行号漂移**（Feedback 分区从 L234 移到 L236）+ 快照 delta 与预期替换净增一致（本例 +19B）→ 判定并发 append 且**无丢失**。
- 正法：每次补丁前快照；后检用双向断言「应消失仍存在 / 应保留却丢失」必须同时为空。

## 七、闸 `--help` 不是只读
- `python Tools/memory-budget-gate.py --help` 实测 rc=0 且**实跑检查**（输出 `GATE-OK within budget`）。
- skill 文档里记的「rc=1 / Traceback」已过期，**skill 自查段待更正**。

## 八、S4U 注册在非提权会话会被降级
- `Tools\task-register.ps1` 在 unelevated 会话返回 `WARN: S4U denied (unelevated UAC) - registered InteractiveToken`；任务仍 fire 成功（result=0）但**违反 S4U 铁律**（注销即死、登录时才跑）。
- 脚本已自动 QUEUED 到 `Tools\task-s4u-backlog.md`。正法＝管理员会话重注册；会话内不自行提权（弹 UAC 违反静默纪律）。

## 九、memory.md 不在四层预算表内
- 闸（`Tools/memory-budget-gate.py`）**只治 CODELY.md**；memory.md 是平台工具面（append/update/read_memory 的落点），不进注入、无正典预算。
- 因此「memory.md 超 L1 预算 6 倍」这类表述是口径错误（已由 patch4 修正）。

## 附：闸分类口径（复用自 memory-budget-gate.py）
- `KEEP_RULES` 白名单元组（所有子串须全中）；`LAW_MARKERS`＝原话/长期律/长期法/长期硬门/常设/铁律/红线/硬门/硬规则/最高优先；`LAW_MAX_BYTES = 1500`。
- `classify()` 优先级：skip → User 区 → is_law → fresh_days 内 → move。2026-12-09 实测 move=0（224 fresh + 65 law）。
