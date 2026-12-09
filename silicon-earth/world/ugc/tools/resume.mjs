#!/usr/bin/env node
/**
 * 续跑卡（Resume Card）
 *   node tools/resume.mjs          生成/刷新 work/loop/RESUME.md
 *
 * 为什么要有：之前的失败模式不是"做不出来"，是**会话一断，下一步、验证命令、已知坑全丢**，
 * 下一次要么重新调研（烧预算），要么接着错的方向做（烧更多）。
 * 这张卡把这些全部落在磁盘上，任何新会话/新 worker 的**第一件事**就是读它。
 *
 * 只读现有事实（QUEUE/STATE/HEARTBEAT/git/ALERT/NEED-PLANNING），不产生新的判断。
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(here, '..');
const LOOP = path.join(ROOT, 'work/loop');
const readIf = (p) => (fs.existsSync(p) ? fs.readFileSync(p, 'utf8') : '');
const readJson = (p, dflt) => { try { return JSON.parse(readIf(p)); } catch { return dflt; } };
const git = (args) => {
  try { return execFileSync('git', args, { cwd: ROOT, encoding: 'utf8' }).trim(); } catch { return ''; }
};

const state = readJson(path.join(LOOP, 'STATE.json'), {});
const hb = readJson(path.join(LOOP, 'HEARTBEAT.json'), {});
const queue = readIf(path.join(LOOP, 'QUEUE.md'));

// 解析状态表：| ID | 模块 | 依赖 | 状态 | 验收 |
const rows = [...queue.matchAll(/^\|\s*(M[\w-]+)\s*\|\s*([^|]+?)\s*\|([^|]*)\|\s*(done|todo|doing|blocked)\s*\|\s*([^|]*)\|/gm)]
  .map(m => ({ id: m[1], title: m[2].trim(), dep: m[3].trim(), status: m[4], accept: m[5].trim() }));
const done = rows.filter(r => r.status === 'done');
const todo = rows.filter(r => r.status === 'todo');
const blocked = rows.filter(r => r.status === 'blocked');
const doing = rows.filter(r => r.status === 'doing');

const current = state.current || (doing[0] && doing[0].id) || (todo[0] && todo[0].id) || '—';
const currentRow = rows.find(r => r.id === current) || doing[0] || todo[0] || null;

const alert = readIf(path.join(LOOP, 'ALERT.md')).trim();
const needPlanning = readIf(path.join(LOOP, 'NEED-PLANNING.md')).trim();
const lastCommits = git(['log', '--oneline', '-5']);

const next3 = todo.slice(0, 3).map((r, i) => `${i + 1}. **${r.id} ${r.title}** ｜ 验收：${r.accept || '见 QUEUE'}`);

const stamp = new Date().toISOString().replace('T', ' ').slice(0, 16) + 'Z';

const md = `# 续跑卡（自动生成，勿手改）

> 生成时间：${stamp} ｜ 由 \`node tools/resume.mjs\` 写入
> **新会话/新 worker 的第一件事：读这张卡，然后跑 §开工必跑。**

## 一句话状态

模块 **${done.length}/${rows.length} done** · 轮次 **${state.round ?? hb.round ?? '—'}** · 当前 **${current}**${currentRow ? '（' + currentRow.title + '）' : ''} · 上次测试 ${state.lastTestOk === false ? '**失败**' : '通过'}

${alert ? `## ⚠ 有告警（work/loop/ALERT.md）\n\n\`\`\`\n${alert.split('\n').slice(0, 8).join('\n')}\n\`\`\`\n` : ''}${needPlanning ? `## ⚠ 池子干了（NEED-PLANNING.md）：需要人补任务单，别让 worker 空转\n` : ''}
## 下一步（按 QUEUE 顺序）

${next3.length ? next3.join('\n') : '- 队列已空：先补 QUEUE.md（模块拆到 ≤3 文件、≤5 断言）'}

${blocked.length ? `## 阻塞\n\n${blocked.map(r => `- ${r.id} ${r.title}：${r.accept || ''}`).join('\n')}\n` : ''}
## 开工必跑（顺序固定）

\`\`\`bash
cd E:\\Flux\\world\\ugc
node tools/resume.mjs          # 刷新本卡
node tools/checkpoint.mjs      # 语法 + DOM 对账 + 24 组测试（约 20 秒）
\`\`\`

## 收工必做（这是"烧完就停"的根治）

1. \`node tools/checkpoint.mjs\` 全绿
2. \`git add -A && git commit\`（**先提交，再启用自动循环**，否则 worker 回滚会覆盖未提交改动）
3. \`node tools/resume.mjs\` 刷新本卡

## 最近提交

\`\`\`
${lastCommits || '(无)'}
\`\`\`

## 已知坑（踩过的，别再踩）

- **自动循环会回滚未提交改动**：动 demo 前 disable 三个任务（Guard→Worker→DevLoop），改完 commit 后再 enable。
- **禁 PowerShell 相对路径 + 空值写文件**：\`[IO.File]::WriteAllText\` 配合 \`ReadAllText\` 抛错时会把文件写成 0 字节。
- **canvas 必须显式 \`width/height:100%\`**：否则 DPR≠1 时画面放大裁切、点击错位。
- **机检等级是 \`err\` 不是 \`error\`**：汇总统计要同时认两种。
- **注册表缺失 = 必须 fail-closed**：否则 A301/A302/A304/A305 全部静默跳过。
- 正典：\`UGC-UI-CANON-v1.md\`（界面）/ \`UGC-THREAT-MODEL-v1.md\`（安全与信任边界）/ \`work/loop/QUEUE.md\`（进度唯一真源）
`;

fs.writeFileSync(path.join(LOOP, 'RESUME.md'), md, 'utf8');
console.log('[resume] 已写入 work/loop/RESUME.md');
console.log(`[resume] ${done.length}/${rows.length} done · 当前 ${current} · 下一步 ${todo[0] ? todo[0].id : '（队列空）'}`);
