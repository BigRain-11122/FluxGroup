# 本机（bm-a）工具坑与验证台判例（PowerShell/GBK、Chrome/CDP、git 中文与分支、Unity meta/batchmode、计划任务提权）

> 来源：D:\FluxGroup\.codely-cli\memory.md（bm-a 项目记忆）2026-12-03 手动瘦身移出；条目**原文未改一字**，按原分区归档，时间顺序保留。
> 状态：规则本体跨项目有效，按需检索；查事仍以盘上正典为准。
> 现役认知入口：同族旧档 `topics/tool-pitfalls.md`；源码改动一律 read_file+replace/write_file，禁 PS 内联
> 回滚：原记忆面快照已按 CEO 令清退，历史即回滚——`git restore --source=e2d825d1f -- .codely-cli/memory/cleanup-2026-12-03-manual/memory-pre.md`（2026-12-03 同日清退作废线归档与旧快照）。

## Feedback

- [2026-11-27 14:46:25] [2026-11-27] 多 AI 协作的五条新判例（本轮六席实证，跨项目复用）：①**worktree 隔离目录的同时也隔离了锁**——`engine.lock`/`TASKS.lock` 是各自工作区里的本地文件，两份副本同时 claim 与推演全部成功，合并才炸；要并行必须把租约放到双方都看得见的远端（push refs/leases + force-with-lease），本地文件锁只能防同一目录。②**身份靠自报的自检不是门禁**——`guard --agent 总控` 可放行一切，等于没有检查；真门禁要挂 pre-commit/pre-push 且身份来自远端。③**只校验结构不校验内容的检查会漏掉手改**——validate 只看 day 和区域数量，把 state 全改成 9999/"面壁" 仍绿；派生数据必须"从源头重算再比对"。④**git status 的路径以仓库根为基准**，与子目录相对路径直接比对会造成"普通 agent 恒红、总控恒绿"，需用 `rev-parse --show-prefix` 归一。⑤**"一任务一 worktree"这类优雅设计，在锁不跨目录时是负资产**——先证明锁能跨，再谈并行。

- [2026-11-27 15:10:59] [2026-11-27] 交付门禁的六条判例（本轮实弹，跨项目复用）：①**`git status` 没有 `--relative`**——那是 `git diff` 的选项，误用会 rc=129 且输出为空，导致"改动永远算零"、交付全被拒；相对路径要用 `rev-parse --show-prefix` 归一或改从 `agent_ops.changed_paths` 取。②**只比对工作区差异会造成"先 commit 就零改动"死循环**——正确做法是按 `claimed_at` 时刻把"领取以来的提交"一并计入（`git log --since=@epoch --name-only`）。③**`__pycache__` 不忽略会污染越界判定**——跑过任何工具后，guard 会把 .pyc 当成未授权写入。④**快照测试必须取已提交内容**（`git archive HEAD`），否则测的是旧代码；本轮三次出现"改了但没提交→测试测旧版"的假失败。⑤**一个仓库里子项目要按子树过滤**，否则 `guard` 会把兄弟业务线的改动全算越界，结果"普通 agent 恒红、总控恒绿"，只能靠绕过。⑥**不是一个逻辑问题的修复不要硬修**：把生成型数据移出版本控制会连带改变"什么算工作量"，那是设计变更，半改比不改更坏。

- [2026-11-27 16:53:43] [2026-11-27] 排障纪律再确认（本机 two 次实证）：①"东西看不见"先查**剔除/包围体**，不要先怀疑几何没建——InstancedMesh 的 boundingSphere 不随实例更新，整片草被当原点小球剔掉，表现和"没建出来"一模一样；②代理/报告给的根因必须**亲自复算**：本轮"ramp 被当线性读致抬灰"经 node 实算 Color.setHex 已转线性而证伪，真因是 bloom 排在色调映射之前（threshold 只剔低于阈值的像素，拦不住 HDR 8~9 的天空）。Why：两条都差点让我改错地方。

- [2026-11-27 22:04:25] [2026-11-27 21:3x] 渲染度量判例（本轮被自己的判据抓出，跨项目通用）：**不能用 `renderer.info.render.calls` 判断"场景画了没有"**——在 EffectComposer / 多 pass 渲染链里，info 每次 render 自动重置，读到的只是**最后一个全屏 pass**（恒为 1 dc / 1 tri）。以此作判据会让"1 也算通过"的橡皮章跑绿。正法：①判"是否真画出来"用**截图亮度标准差**（实测本案四机位 32–42，阈值 8）；②要真实 dc 必须 `info.autoReset=false` 后跨 pass 累加并按帧手动 reset，或从渲染器外部计数。连带教训：收紧判据后测试**变红不代表代码坏了**，先确认度量本身是否成立，再改代码。

- [2026-11-28 04:46:42] [2026-11-28] 布局判例：给浮层预留的宽度只在浮层真打开时参与排版（用 body.popen 之类状态门控，别写死 right:calc(...) 常驻），否则关闭态文字被压到最短档（568×320 实测药丸 220px/需 268）。配套三条：①"按可用宽度挑文案档位"的函数必须在开/关/缩放三处都重算，只在渲染那一次算会留下陈旧档位（1600→568 实测 cw220/sw268 被省略号吞）；②量可用宽度前先看 computed display——被 CSS 藏起来的元素量到 0 宽，会一路掉到最短档；③档位挑选要跳过隐藏元素并保留原文字，等它重新可见再补算。Why：同一句 bug 的两个面，一次修完才不复发。

- [2026-11-28 04:46:49] [2026-11-28] 验真三条判例（本轮实证）：①无头 Chrome 的 `--screenshot --virtual-time-budget` 会按自己的 zoom/DSF 排版，宽度敏感的文案档位看起来掉级，而 `Emulation.setDeviceMetricsOverride` 量出来是全量——判定"文字被吞"一律以 CDP 精确视口为准，截图只用于看观感；②PowerShell 控制台按 GBK 解码 git 输出，中文提交信息显示成乱码但字节其实是对的（`git log -1 --format=%s` 原始字节 = 正确 UTF-8）——先 `python -c` 读 repr 再判断，别据乱码去 amend 或重写提交；③临时测试脚本不要用 `-replace` 打补丁（本轮把 900×400 与 568 两态混成一个，测量结果自相矛盾），宁可重写一份干净脚本。Why：三条都会让人去"修"根本没坏的代码。

- [2026-11-28 07:00:29] [2026-11-28] 同工作树多执行体的判活与让路（本轮实弹）：开工时 `git status` 干净**不能**证明没有并行线——它在 40 秒后就被另一条线改了同一文件。判活正法=①查进程树 `Get-CimInstance Win32_Process` 找 `codely.exe -p ...`（含其子进程命令行里的临时脚本路径，如 `%TEMP%\g30\assert.js`）②轮询文件 mtime/行数（连续 2–3 分钟不动才判定收工）。他线在飞时禁重复动手（会互相覆盖），改为：等它提交 → `git log` 取 sha → 重建产物比对逐字节 → 用自己的尺独立复量它宣称修好的缺陷 → 再取它移交的下一项。Why：本轮待办被自动线第 16 轮抢先执行，独立复核证实其结论成立（320×568 九区余量 7–16px），避免了双写与重复轮次。

- [2026-11-28 07:00:35] [2026-11-28] `position:sticky;bottom:0` 的语义判例（本轮回弹实弹）：它只在元素的自然位置落到滚动区可视下沿之外时才钉住；一旦用 CSS order 把它前移到内容中部（内容比可视区短），它就不再钉住——于是「条下一条缝」重现：紧接的下一块在视口边缘露出半行（568×320 露出「他记得」半行/标签圆角）。三种正解：①条后留白（≥ 最坏剩余量，本轮 30px）；②把条移出滚动容器做真页脚（覆盖问题消失，但正文少 45–55px，须复量最长段落是否仍完整）；③改回普通流（会把按钮顶出屏外，已两次证伪）。代价须一并写进记录：前移后滚到列表底部时按钮会随内容滚出视口（568×320 实测 acts −33.2…21.5）。Why：连续几轮都是"贴底条压字 ↔ 条下残字"的来回，根因是条在滚动容器里的位置，不是像素。

- [2026-11-28 10:00:39] [2026-11-28] PowerShell 变量插值又一坑（实弹）：`"$u?r=R06&still=1"` 里 `$u?r` 被整段当成变量名（PS 允许 `?` 进变量名），结果 URL 变成 `=R06&still=1`，Chrome 报 `ERR_NAME_NOT_RESOLVED`——排查前先怀疑拼接。正法＝`"${u}?r=..."` 用花括号定界。同族已录：`命令 > 文件` 对原生 exe stdout 做 UTF-16LE 转码（导出 HEAD 产物要用 python 写字节，`git cat-file blob` ＋ `[IO.File]::WriteAllBytes`）。

- [2026-11-28 11:44:59] 无障碍/键盘可用性的验证口径（2026-11-28 第 48 轮实测，跨项目复用）：①本机 `require('playwright')` 已不可用（MODULE_NOT_FOUND），验页面一律用 Chrome CDP + Node 内置 WebSocket/fetch（Node 26 自带，不装依赖）；②`Accessibility.getFullAXTree` 里 `aria-pressed` 是 tristate 节点、value 是字符串 `"true"/"false"/"mixed"`，按布尔 `=== true` 断言会得到「0 颗」的假失败；③`aria-current` 在本机 Chrome 158 不进 AX 树，读屏真正消费的当前态必须写在 `aria-pressed`（aria-current 只作规范语义保留）；④无头 Chrome 默认 `document.hasFocus()=false`，不先开 `Emulation.setFocusEmulationEnabled` 就验 `focusin`，测到的是吸附逻辑而不是焦点逻辑（假绿）；⑤键盘 Enter 触发 button 的 click 需带 `text:'\r'`。另：PS 的 `Get-Content -Raw | Set-Content -Encoding UTF8` 回写带中文的 .js 会写成 GBK 乱码（本轮把正则写成「绗?澶?」），改脚本一律 write_file 整份重写——与「PS 内联 python 必坏」同族。

- [2026-11-28 13:43:35] 界面补无障碍三条判例（第 55 轮，跨项目复用）：①div+onclick 改成按钮后必须补 `font:inherit`——表单控件不继承 body 的 font/line-height，否则药丸矮一截、字形换掉；改完要与旧产物逐值对 rect/字号/行高才算无回归。②键盘激活后控件若会被 CSS 隐藏（如 `body.popen .recall{display:none}`），必须手动把焦点交给新视图，否则焦点掉回 body、窄屏读者要从头 Tab 十几下。③键鼠分道用 `e.detail===0`（读屏/回车触发的 click 为 0，鼠标≥1），别用"有没有焦点"去猜。

- [2026-11-28 22:17:41] [2026-11-28] 本机前端验证工具判例（bm-a）：①`chrome --headless --screenshot` 直连反复**零文件**（本轮两次、各自独立 user-data-dir、1600 与 500 窗口均无 png），截图一律走 Playwright `channel="chrome"`，别再按"截图命令失效"去查；②CDP 断言 AX 树要先 `Accessibility.enable` 再 `getFullAXTree` 过滤 role——未 enable 时 `getPartialAXTree` 返回的首节点可能是祖先 `generic`，会把正确的 `role=dialog` 误判成丢失；③`aria-labelledby` 指向 `display:none` 的元素会读出**空名字**（本例步进器桌面隐藏），要区名就用 openRegion 里动态 `aria-label`；④PS 不支持 heredoc（`python - <<'EOF'` 直接语法错），内联 python 一律落临时 `.py` 再 `python x.py`。

- [2026-11-29 00:13:22] PowerShell 回显会把 git 的 UTF-8 输出按 GBK 误解码，`git log` 显示中文提交信息乱码 ≠ 提交真的存坏了——`Out-File -Encoding utf8` 还是二次编码，只会更乱。判定正法：python subprocess capture_output 拿原始字节，按 utf-8 解码；或直接查 raw bytes 里有没有 CJK 的 UTF-8 序列。2026-11-29 本轮差点因此把一条正确的中文 commit 无谓 amend 两次（真实提交信息一直是好的）。

- [2026-11-29 11:46:23] 无头截图取证的两个 PowerShell 坑（2026-11-29 本机实测）：①PowerShell 里 `& chrome.exe ...` 是 GUI 子系统，既不等待也不设 $LASTEXITCODE，命令「成功返回」却一张图都没出——必须 `Start-Process -FilePath chrome.exe -ArgumentList ... -Wait`；②本机无头 Chrome 在 320/390 这类小宽度会按 ~500 排版再裁图，图右侧内容被切，看着像产品横向溢出——窄屏结论一律用 Playwright 真实视口（viewport={width,height}）截图 + 量 rect，不能拿 --window-size 截图判版式。

- [2026-11-29 17:09:10] [2026-11-29 验证台判例·跨项目] ①新旧产物对比必须各用独立 browser context：同一 context 先跑新版会写 localStorage（本线是「册子」），旧版随后进另一分支，文案与行高全不同＝假差异（本轮差点被当成真回归）。②本机 Chrome 158 的旧 `--headless` rc=0 但零文件，必须 `--headless=new`；`--screenshot=` 路径用正斜杠。③`Get-ChildItem -LiteralPath <dir> -Filter *.png` 本会话再假空，列目录走 python os.listdir。

- [2026-11-29 18:27:35] [2026-11-29] 判断「下沿淡出带把末行洗灰」前必须先量带在内容区的实际重叠：`--bfade` 是按面板盒算的高度，其中面板下内边距那一截落在内容区之外，内容底沿处的渐变 alpha 实测只有 ~0.35——第 114/115 轮把 24.5px 带当成整行覆盖，真因其实是容器硬裁 6.5px 在切字，差点改错地方（第 116 轮实测更正）。配套结论：定高滚动容器同时有上下沿时，上沿对齐优先（第 109 轮 snapTop），余量由下沿吸收；想避免切字只能「尾部块折成一行 + 仍跨下沿就整块推出」两条腿，靠滚动去露它会把上沿正文切成 35–53px 残条（R09 实测顶块侵入 53.3px）。Why：两次判读错误都源于拿配置值（带高）代替实测几何；而「滚一点就能露出来」在上下沿冲突时是伪解。

- [2026-11-30 19:42:05] [2026-11-30] 启动流程失控的结构性根因（CEO 批「启动流程一塌糊涂」）：屏自己调 `GameStateMachine.Set` 决定去哪，每加一条件就多一个分叉。定法=**屏只报事件，路由唯一拥有者=组合根**（此项目即 `Bootstrap.OnHealthNoticeClosed`）。同批实证：`ScreenRouter.ApplyState(Boot)` 只在 GameStateChanged 里执行，启动时状态本就是 Boot、不发事件，唯一兜底被 `#if UNITY_EDITOR` 包着 → 玩家包世界在跑但忠告/菜单全不出现；修法=`ApplyCurrentState()` + 装配末尾调用。Why：编辑器正常掩盖了玩家包致命缺陷，同类「只在编辑器生效的兜底」要专项搜。

- [2026-12-01 11:12:03] [2026-11-30] CEO 令「不要重复犯错」——本轮同类错三连（①新加 `var ver` 与旧变量重复 → CS0128；②编造 `UIRoot.Ink70` → CS0117；③盲改 UI 不验证就交付）。硬律（此后每次改代码必执行）：①改任何方法前先**完整读该方法起止**，禁止拿片段拼新版本；②只用已存在的 API，动手前 grep 常量名/方法签名（UIRoot 只有 Cream/White/Ink/InkSoft/Coral/CoralSoft/CoralDeep/Lilac/LilacDeep/Gold/Backdrop/ResultVeil）；③每次 C# 改动后**先跑一次批处理编译**（`family_line.py --sync-only` + `HeadlessRunner.RunAll`，看 `error CS` 计数）再回话，禁止「应该能编译」；④一屏一改，改完等一句反馈再动下一屏；⑤交付时显式写验证状态（编译/测试/实帧），未验证就写「未验证」。Why：三次都不是能力问题，是片段拼接＋口头自信。

- [2026-12-02 11:38:46] [2026-12-02] git 深分叉处置判例（bm-a 本机实弹）：本地 HEAD 265 提交 vs origin/main 16,027 提交、分叉点 2026-10-21（本地＝bm-a 美术线，远端＝bm-m 每几分钟的 `state: 队列/回执同步`）。正法＝①先建备份分支 `backup/bm-a-art-20261201`；②`git stash push`（只存已跟踪，绝不 `-u`，否则 16GB 的 build/archive 也进 stash）；③`git reset --hard origin/main`；④`git stash pop`；⑤冲突一律 `git checkout --ours`（=远端）——冲突文件全是 orders/agenda/DISPATCH-LOG 这类状态件。**关键坑：`stash pop` 之后索引里会残留旧树文件，紧接着 `git add` 两三个文件再 commit，会把整棵旧树（本次 165 文件 / 53 万行）一起夹带推上去**——正法＝pop 后先 `git reset`（混合，清索引）再确认 `git status` 只剩预期改动才提交。另：提交前 `git show --stat --oneline HEAD` 自查文件数，是发现夹带的最快手段。

- [2026-12-02 17:02:42] 2026-12-02 Pillow 判例（做 tile 时连踩两次，可复用）：**在 RGB 图上画带 alpha 的笔画，alpha 会被忽略，直接落成实心色**——表现是"满屏白噪点""建筑一圈白边"，看着像美术问题，其实是模式问题。同理在 RGBA 底图上用 alpha 画，会写出半透明像素（在查看器里叠白底又变成白）。三条正法：①要混合就把笔画画在独立 RGBA 图层再 `Image.alpha_composite`（阴影、光池一律如此）；②要"淡淡的一点"就用 `mix(base, tint, t)` 预混成不透明色再画（噪点、高光、暗边）；③临时改代码别用 PowerShell 内联 python（引号/HTML/中文必崩），一律 write_file/replace。附带：机检脚本写"四边 1px 必须是地面色"能一次抓出"装饰物模糊后糊过边界"这类肉眼容易忽略的拼接缺陷——边界判据值得放进任何 tile/贴图产线的验收。

- [2026-12-02 17:38:06] 2026-12-02 门禁设计判例：**"禁止入库"的目录，门禁只能拦「新增」，不能拦「移动」**。我给 pre-commit 写 `_attic/_data 一律拒绝` 时用的是 `--diff-filter=ACMR`，结果把**自己的归档动作**拦死——`git mv 老文件进 _attic` 被当成"往仓里塞 300GB"，rc=1 提交失败。正法=路径检查用 ACRM（改名也要查非法字符），**所在目录检查只用 A**（`--diff-filter=A`）：新增文件拒入、已跟踪文件移入放行。实测两组对照：新增进 `_attic` → rc=1；git mv 进 `_attic` → rc=0。附带两条：①新增门禁后必须**当场用两个相反样例各测一次**（该拦的拦、该放的放），只测一边等于没测；②门禁必须保持 LF——每次改完用字节法数 CR（本次 CR=0 才算过），CRLF 会让所有 POSIX sh 钩子在 Windows 上静默失效。

## Project

- [2026-11-28 12:27:30] [2026-11-28] 本机无 playwright 时的验页正法：Node 26 自带全局 WebSocket，直连 chrome --headless=new --remote-debugging-port 做 Emulation.setDeviceMetricsOverride（精确视口）+ Runtime.evaluate（量矩形/命中 elementFromPoint）+ Page.captureScreenshot 带 clip/scale（放大看焦点环），零新依赖。配套两坑：① PS 的 `>` 重定向原生 exe stdout 仍转 UTF-16（CDP 结果写盘被毁，改脚本内 fs.writeFileSync）；② `node -e "…"` 里含 `&&`/`||` 会被 PowerShell 当语句分隔符报 ParserError，多行脚本先落 .js 再跑。

- [2026-11-28 15:14:43] [2026-11-28] 本机 Chrome（158）无头截图：旧的 `--headless` 档已不写 `--screenshot`（进程秒退、无文件、无报错），必须用 `--headless=new`；另实测把含 `?r=..&still=1` 的 file:// URL 用 PowerShell 双引号拼接会 ERR_NAME_NOT_RESOLVED，整体单引号传入即可。Why：验证脚本会"看起来跑了却没有任何图"，误判为页面白屏；截图命一律先确认 png 落盘再 read_image。

- [2026-11-28 19:49:31] [2026-11-28 玩法第 70 轮] 滚动容器顶沿淡出带（mask-image）的定标法：带宽必须按「被切残行的墨量 vs 紧随完整行的墨量」双向实测来取，不能凭观感加高——残行 p95 墨量从 114 降到 6（12px→20px 带）时，完整行只掉 11% 是可接受线；但写死 20px 会在浅滚（scrollTop=8）时把首行字形上半截一起冲淡，正解是带宽随 scrollTop 生长（`--tfade = clamp(6px, scrollTop, 20px)`，浅滚只淡真正滚掉的高度）。另：PowerShell 的 `-replace` 改 .py 脚本会连带毁编码与换行（本轮把 verify 脚本改坏成 IndentationError），改脚本一律 read_file+replace 或整файл重写。

- [2026-11-29 16:22:08] [2026-11-29] 本机（bm-a）核 git 提交信息编码的假阴性坑：`git log --format=… | python -c "…repr…"` 这一类「管道进 python」会把非 ASCII 变成 '?'，看着像提交信息被毁（本轮据此白 amend 了一次 commit）。正法=用 cmd 原生重定向保住字节：`cmd /c "git cat-file commit HEAD > out.txt"` 再 python 读 bytes 打 repr；直接看 `git log` 显示正常也说明数据没问题，乱码只发生在管道/控制台这一侧。
