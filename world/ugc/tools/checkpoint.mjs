#!/usr/bin/env node
/**
 * 收口闸（Checkpoint Gate）
 *   node tools/checkpoint.mjs            全量快闸：语法 + DOM 对账 + 24 组测试
 *   node tools/checkpoint.mjs --fast     只跑语法 + DOM 对账（约 2 秒）
 *
 * 为什么要有：以前"改完 → 忘了跑 → 会话断了 → 下次从头查"，或者"跑了一半被新任务打断"。
 * 这条命令是**提交前的唯一闸门**：全绿才允许 commit，红了立刻知道红在哪，不必重新回忆上下文。
 *
 * 退出码：0 全绿；1 有失败
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(here, '..');
const FAST = process.argv.includes('--fast');

const run = (args, opts = {}) => {
  try {
    const out = execFileSync('node', args, { cwd: ROOT, encoding: 'utf8', timeout: opts.timeout || 120000, stdio: ['ignore', 'pipe', 'pipe'] });
    return { ok: true, out };
  } catch (e) {
    return { ok: false, out: String((e.stdout || '') + (e.stderr || '')) };
  }
};

const steps = [];

/* 1. 语法：所有会被 node 执行的脚本 */
const jsFiles = [];
for (const dir of ['demo/js', 'tools', 'rules', 'test', 'test/unit']) {
  const abs = path.join(ROOT, dir);
  if (!fs.existsSync(abs)) continue;
  for (const f of fs.readdirSync(abs)) {
    if (/\.(m?js)$/.test(f)) jsFiles.push(path.join(dir, f));
  }
}
for (const rel of ['validate-plot.mjs']) if (fs.existsSync(path.join(ROOT, rel))) jsFiles.push(rel);

let syntaxBad = [];
for (const rel of jsFiles) {
  const r = run(['--check', rel]);
  if (!r.ok) syntaxBad.push(rel + '：' + (r.out.split('\n').find(l => l.trim()) || '语法错误'));
}
steps.push({ name: `语法检查（${jsFiles.length} 个文件）`, ok: syntaxBad.length === 0, detail: syntaxBad.join('\n') });

/* 2. DOM 对账：重排布局最容易漏 id */
const ids = run([path.join('tools', 'check-html-ids.mjs')]);
steps.push({
  name: 'DOM id 对账',
  ok: ids.ok,
  detail: (ids.out.split('\n').filter(Boolean).pop() || '').trim()
});

/* 3. 判据完整性：judge/规则/用例/基线有没有被悄悄改（三份审计的共同结论） */
const pin = run([path.join('tools', 'verify-pin.mjs')]);
steps.push({
  name: '判据钉死',
  ok: pin.ok,
  detail: (pin.out.split('\n').filter(Boolean).pop() || '').trim()
});

/* 4. 测试（默认全量） */
if (!FAST) {
  const t = run([path.join('test', 'run-all.mjs'), '--quiet'], { timeout: 300000 });
  const last = (t.out.split('\n').filter(l => /组|failed|通过/.test(l)).pop() || '').trim();
  steps.push({ name: '单测全量', ok: t.ok, detail: last });
}

/* 汇总 */
let bad = 0;
for (const s of steps) {
  console.log(`${s.ok ? '✓' : '✗'} ${s.name}${s.detail ? ' · ' + s.detail : ''}`);
  if (!s.ok) {
    bad++;
    if (s.detail) console.log(String(s.detail).split('\n').map(l => '    ' + l).join('\n'));
  }
}
if (bad) {
  console.log(`\n[checkpoint] 不过 · ${bad} 项失败 · 修完再提交`);
  process.exit(1);
}
console.log('\n[checkpoint] 全绿 · 可以提交');
