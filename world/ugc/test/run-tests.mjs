#!/usr/bin/env node
// 回归测试：跑 manifest 里全部用例，断言错误码
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { validatePlot, loadRegistry, loadPlugins } from '../validate-plot.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CASES = path.join(__dirname, 'cases');
const manifest = JSON.parse(fs.readFileSync(path.join(CASES, 'manifest.json'), 'utf8'));

const registry = loadRegistry();
const plugins = await loadPlugins();

if (!registry) { console.error('✗ 未找到 assets.registry.json'); process.exit(1); }
console.log(`注册表 ${registry.size} 个资产 · 规则插件 ${plugins.length} 个\n`);

let pass = 0, fail = 0;
const rows = [];

for (const c of manifest.cases) {
  const label = c.name || c.file;
  let plot, neighbor = null;
  try {
    plot = JSON.parse(fs.readFileSync(path.join(CASES, c.file), 'utf8'));
    if (c.neighbor) neighbor = JSON.parse(fs.readFileSync(path.join(CASES, c.neighbor), 'utf8'));
  } catch (e) {
    rows.push({ label, ok: false, msg: '读取失败: ' + e.message, codes: [] });
    fail++;
    continue;
  }

  const r = await validatePlot(plot, { registry, plugins, neighbor });
  const codes = r.issues.map(i => i.code);

  const problems = [];
  if (c.expectOk != null && r.ok !== c.expectOk) problems.push(`ok=${r.ok} 期望 ${c.expectOk}`);
  if (c.expectErrors != null && r.errors.length !== c.expectErrors) problems.push(`错误数 ${r.errors.length} 期望 ${c.expectErrors}`);
  for (const code of c.expect || []) if (!codes.includes(code)) problems.push(`缺少 ${code}`);
  for (const code of c.forbid || []) if (codes.includes(code)) problems.push(`不应出现 ${code}`);

  const ok = problems.length === 0;
  if (ok) pass++; else fail++;
  rows.push({ label, ok, msg: ok ? (r.errors.length ? `errors=${r.errors.length}` : 'clean') : problems.join('；'), codes });
}

for (const row of rows) {
  const mark = row.ok ? '✓' : '✗';
  console.log(`${mark} ${row.label.padEnd(18)} ${row.msg}`);
}

const total = rows.length;
console.log(`\n${pass} passed · ${fail} failed · ${total} total`);
if (fail) {
  console.log('\n失败详情：');
  for (const r of rows.filter(x => !x.ok)) console.log(`  ${r.label}: ${r.msg}  实际码=[${r.codes.join(',')}]`);
}
process.exitCode = fail ? 1 : 0;
