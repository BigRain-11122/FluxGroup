#!/usr/bin/env node
/**
 * UGC 开发循环 · 调度器（高频 + 心跳）
 * 职责：选题 → 跑回归 → 生成任务单 → 写心跳/台账。**不改代码**。
 *   node tools/ugc-dev-loop.mjs [--quiet] [--dry]
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const LOOP = path.join(ROOT, 'work', 'loop');
const QUEUE = path.join(LOOP, 'QUEUE.md');
const STATE = path.join(LOOP, 'STATE.json');
const LOG = path.join(LOOP, 'LOG.jsonl');
const BRIEFS = path.join(LOOP, 'briefs');
const HEARTBEAT = path.join(LOOP, 'HEARTBEAT.json');

const QUIET = process.argv.includes('--quiet');
const DRY = process.argv.includes('--dry');
const say = (...a) => { if (!QUIET) console.log(...a); };

const read = (p, d = '') => { try { return fs.readFileSync(p, 'utf8'); } catch { return d; } };
const write = (p, c) => { if (DRY) return; fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, c); };

function parseQueue() {
  const md = read(QUEUE);
  const out = [];
  for (const raw of md.split('\n')) {
    const t = raw.trim();
    if (!t.startsWith('|')) continue;
    if (/^\|\s*-+/.test(t)) continue;
    const cells = t.split('|').slice(1, -1).map(s => s.trim());
    if (cells.length < 5) continue;
    if (cells[0] === 'ID') continue;
    out.push({ id: cells[0], name: cells[1], dep: cells[2], status: cells[3], accept: cells[4] });
  }
  return out;
}

function depOk(m, byId) {
  if (!m.dep || m.dep === '-') return true;
  return m.dep.split(/[,，]/).map(s => s.trim()).every(d => {
    const st = byId[d] ? byId[d].status : '';
    return st === 'done' || st === 'partial';
  });
}

function runTests() {
  try {
    const out = execFileSync('node', ['test/run-all.mjs', '--level', 'unit', '--quiet'],
      { cwd: ROOT, encoding: 'utf8', timeout: 180000 });
    const m = out.match(/(\d+)\s*失败/);
    return { ok: m ? Number(m[1]) === 0 : false, out };
  } catch (e) {
    return { ok: false, out: String((e.stdout || '') + (e.stderr || '') || e.message) };
  }
}

const queue = parseQueue();
const byId = Object.fromEntries(queue.map(m => [m.id, m]));
const doneCount = queue.filter(m => m.status === 'done').length;
const st = JSON.parse(read(STATE, '{"round":0}'));
const iso = new Date().toISOString();

function heartbeat(state, current, extra = {}) {
  write(HEARTBEAT, JSON.stringify({
    ts: iso, round: st.round || 0, state, current: current || null, doneCount, total: queue.length, ...extra
  }, null, 2));
}

// 防堆积
const pendingId = st.current;
const pend = pendingId && byId[pendingId] && (byId[pendingId].status === 'todo' || byId[pendingId].status === 'doing');
if (pend) {
  heartbeat('pending', pendingId);
  say(`[${iso}] 等待 ${pendingId} 归档（${byId[pendingId].status}）`);
  process.exit(0);
}

const next = queue.find(m => m.status === 'todo' && depOk(m, byId));
if (!next) {
  heartbeat('starved', null);
  say(`[${iso}] 无待办模块（done ${doneCount}/${queue.length}）`);
  write(LOG, read(LOG) + JSON.stringify({ ts: iso, event: 'starved', doneCount, total: queue.length }) + '\n');
  process.exit(0);
}

const round = (st.round || 0) + 1;
const test = runTests();
const tail = String(test.out || '').trim().split('\n').slice(-4).join('\n');
const briefName = `B-${iso.replace(/[-:T]/g, '').slice(0, 13)}-${next.id}.md`;

const brief = `# ${next.id} ${next.name} · 第 ${round} 轮任务单

- 生成时间：${iso}
- 依赖：${next.dep}（已满足）
- 验收：${next.accept}
- 回归状态：${test.ok ? '全绿' : '**失败**'}

## 回归尾部
\`\`\`
${tail}
\`\`\`

## 本轮七段
1. **设计**：接口 / 数据 / 边界 / 未来兼容
2. **实现**：代码（不得破坏既有契约）
3. **测试**：新增 ≥3 用例，回归全绿
4. **群审**：按议题路由出席（见 UGC-DECISION-COUNCIL-v2.md）
5. **辩论**：推进方 vs 质疑方，各 3 论点
6. **裁决**：PASS / REVISE / PARK
7. **归档**：写 rounds/R-<ts>.md，更新 QUEUE.md

## 质量门（任一不过即 REVISE）
- console error = 0
- 测试全绿 + 新增 ≥3 用例
- 群审有 P0/P1
- 不破坏 schema / 边缘契约 / 资产注册表（judge 会拦）

## 注意
- ${next.id === 'M4' ? 'M4 验收细则见 QUEUE.md「当前焦点」' : '详见 QUEUE.md'}
- 若本轮只写文档、无代码变更 → 判空转
`;

write(path.join(BRIEFS, briefName), brief);
write(STATE, JSON.stringify({ round, current: next.id, updatedAt: iso, lastTestOk: test.ok }, null, 2));
write(LOG, read(LOG) + JSON.stringify({ ts: iso, round, module: next.id, name: next.name, testOk: test.ok, brief: briefName }) + '\n');
heartbeat('active', next.id, { testOk: test.ok });

say(`[${iso}] 第 ${round} 轮 · ${next.id} ${next.name}`);
say(`  依赖 ${next.dep} 已满足 · 回归 ${test.ok ? '全绿' : '失败'}`);
say(`  任务单 work/loop/briefs/${briefName}`);
say(`  队列 done ${doneCount}/${queue.length}`);
if (DRY) say('  (--dry 未写文件)');
