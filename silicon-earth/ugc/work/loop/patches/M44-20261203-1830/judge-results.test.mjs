#!/usr/bin/env node
/**
 * M44 判据通道回归（L1 unit）
 *
 * 锁的是「judge 只读 test/.results.json」这条链路本身：
 *   1. 结果结构：用例计数 / 用例名 / 组数自洽，同输入两次构造字节一致；
 *   2. 读写：tmp→rename 原子写、缺失 / 坏 JSON / 错 schema / 半截结构各有独立码；
 *   3. 判据：全绿 PASS；失败 / level 不符 / 结果自相矛盾 / 删一条单测 / 删一条用例 必红；
 *   4. 现盘地板：test/suite-baseline.json 与 test/unit/ 文件清单、manifest 用例名逐条一致
 *      ——这就是任务单验收「删一条用例后 judge 必红」的静态形态；
 *   5. 活接线：run-all 写结果通道、judge 只读结果通道，两边都不再解析中文汇总。
 *
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  RESULTS_SCHEMA, SUITE_SCHEMA, RESULTS_REL, BASELINE_REL,
  caseCount, caseNames, buildResults, writeResults, readResults, readBaseline, checkResults,
} from '../../tools/judge-results.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');

let pass = 0;
const failures = [];
function ok(cond, msg) { if (cond) pass++; else failures.push(msg); }
function eq(actual, expected, msg) {
  if (Object.is(actual, expected)) pass++;
  else failures.push(`${msg}（实际 ${String(actual)}，期望 ${String(expected)}）`);
}

const manifestPath = path.join(ROOT, 'test', 'cases', 'manifest.json');
const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
const names = caseNames(manifest);

/* ── 组 1：结果结构与计数 ─────────────────────── */
eq(caseCount(manifest), 45, '现盘 manifest 有 45 条用例');
eq(names.length, 45, '用例名数量与用例数一致');
ok(names.includes('demo-export'), '用例名含 demo-export（非规则用例也算）');
eq(caseCount(null), 0, '缺清单按 0 条');
eq(caseCount({ cases: 'x' }), 0, '清单 cases 不是数组按 0 条');
eq(caseCount({ cases: [{ name: 'a' }, {}, null, { name: '' }] }), 1, '缺 name / 空 name 不算用例');

const sample = [
  { kind: 'rules', label: 'L1 规则回归', file: 'test/run-tests.mjs', ok: true, code: 0, ms: 5 },
  { kind: 'unit', label: 'L1 a', file: 'test\\unit\\a.mjs', ok: true, code: 0, ms: 3 },
  { kind: 'unit', label: 'L1 b', file: 'test/unit/b.mjs', ok: false, code: 1, ms: 2, out: 'boom' },
];
const built = buildResults({ level: 'unit', groups: sample, cases: { manifest: 45, names } });
eq(built.schema, RESULTS_SCHEMA, '结果 schema 是 ugc.results/1');
eq(built.level, 'unit', '结果记下 level');
eq(built.total, 3, '总组数 = 3');
eq(built.pass, 2, '通过组数 = 2');
eq(built.fail, 1, '失败组数 = 1');
eq(built.unitGroups, 3, 'L1 组数含规则回归（rules + unit）');
eq(built.groups[1].file, 'test/unit/a.mjs', '文件路径统一成正斜杠');
eq(built.groups[2].out, 'boom', '失败组保留输出尾部');
eq(built.groups[0].out, undefined, '通过组不写输出（结果文件不膨胀）');
eq(built.cases.manifest, 45, '结果带用例数');
eq(built.cases.names.length, 45, '结果带用例名（按名判删用例）');
eq(built.cases.count, 45, '兼容字段 count 与 manifest 一致');
eq(JSON.stringify(buildResults({ level: 'unit', groups: sample, cases: { manifest: 45, names } })),
  JSON.stringify(built), '同输入两次构造字节一致（无时间戳）');

/* ── 组 2：原子读写与坏件分型 ─────────────────── */
const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'ugc-results-'));
const resultsFile = path.join(tmpDir, 'nested', '.results.json');
writeResults(resultsFile, built);
ok(fs.existsSync(resultsFile), '结果文件已写出');
ok(!fs.existsSync(resultsFile + '.tmp'), '原子写不残留 .tmp');

const plain = readResults(resultsFile);
ok(plain.ok, '写出的结果可读回');
eq(plain.results.total, 3, '读回的总组数一致');

eq(readResults(path.join(tmpDir, 'missing.json')).problems[0], 'results-missing',
  '结果缺失 = results-missing');
fs.writeFileSync(path.join(tmpDir, 'corrupt.json'), '{oops', 'utf8');
eq(readResults(path.join(tmpDir, 'corrupt.json')).problems[0], 'results-corrupt',
  '坏 JSON = results-corrupt');
fs.writeFileSync(path.join(tmpDir, 'schema.json'), JSON.stringify({ schema: 'x', groups: [] }), 'utf8');
eq(readResults(path.join(tmpDir, 'schema.json')).problems[0], 'results-schema',
  'schema 不符 = results-schema');
fs.writeFileSync(path.join(tmpDir, 'groups.json'), JSON.stringify({ schema: RESULTS_SCHEMA }), 'utf8');
eq(readResults(path.join(tmpDir, 'groups.json')).problems[0], 'results-groups',
  '缺 groups = results-groups（半截结果不许当绿）');

const baselineFile = path.join(ROOT, BASELINE_REL);
const diskBaseline = readBaseline(baselineFile);
ok(diskBaseline.ok, '现盘地板文件可读');
eq(diskBaseline.baseline.schema, SUITE_SCHEMA, '地板 schema 是 ugc.suite/1');
ok(diskBaseline.baseline.units.length > 0, '地板含单测文件清单');
ok(diskBaseline.baseline.cases.length > 0, '地板含规则用例清单');
eq(readBaseline(path.join(tmpDir, 'none.json')).problems[0], 'baseline-missing',
  '地板缺失 = baseline-missing');
fs.writeFileSync(path.join(tmpDir, 'bl-corrupt.json'), '{', 'utf8');
eq(readBaseline(path.join(tmpDir, 'bl-corrupt.json')).problems[0], 'baseline-corrupt',
  '地板坏 JSON = baseline-corrupt');
fs.writeFileSync(path.join(tmpDir, 'bl-units.json'),
  JSON.stringify({ schema: SUITE_SCHEMA, units: 'x' }), 'utf8');
eq(readBaseline(path.join(tmpDir, 'bl-units.json')).problems[0], 'baseline-units',
  '地板 units 不是数组 = baseline-units');

/* ── 组 3：判据矩阵 ───────────────────────────── */
const greenBuilt = buildResults({
  level: 'unit',
  groups: sample.map(g => ({ ...g, ok: true })),
  cases: { manifest: 45, names },
});
const floor = {
  schema: SUITE_SCHEMA,
  units: ['test/unit/a.mjs', 'test/unit/b.mjs'],
  cases: names,
  unitCount: 3,
  caseCount: 45,
};

const cGreen = checkResults(greenBuilt, { level: 'unit', baseline: floor, requireBaseline: true });
eq(cGreen.ok, true, '全绿 + 覆盖地板满足 = PASS');
eq(cGreen.fail, 0, 'PASS 时失败组为 0');
eq(cGreen.failing.length, 0, 'PASS 时失败清单为空');

const redBuilt = buildResults({ level: 'unit', groups: sample, cases: { manifest: 45, names } });
const cRed = checkResults(redBuilt, { level: 'unit', baseline: floor, requireBaseline: true });
eq(cRed.ok, false, '有失败组 = FAIL');
ok(cRed.problems.includes('tests-failed'), '失败组的码是 tests-failed');
eq(cRed.failing.length, 1, '失败清单点名一组');

ok(checkResults(greenBuilt, { level: 'block', baseline: floor }).problems.includes('level-mismatch'),
  'level 不符 = level-mismatch');
const forged = { ...greenBuilt, pass: 1 };
ok(checkResults(forged, { level: 'unit', baseline: floor }).problems.includes('results-inconsistent'),
  '结果自相矛盾 = results-inconsistent（手改 .results.json 骗不过）');
ok(checkResults(greenBuilt, { level: 'unit', baseline: null, requireBaseline: true })
  .problems.includes('baseline-missing'), '没有地板 = baseline-missing');

const shrunkGroups = greenBuilt.groups.filter(g => g.file !== 'test/unit/b.mjs');
const shrunk = buildResults({ level: 'unit', groups: shrunkGroups, cases: { manifest: 45, names } });
const cShrunk = checkResults(shrunk, { level: 'unit', baseline: floor, requireBaseline: true });
eq(cShrunk.ok, false, '删一条单测 = FAIL');
ok(cShrunk.problems.includes('suite-shrunk'), '删一条单测的码是 suite-shrunk');
eq(cShrunk.fail, 0, '删测试但其余全绿也照样红（判的是覆盖，不是失败数）');

const fewer = names.slice(1);
const caseShrunk = buildResults({ level: 'unit', groups: greenBuilt.groups, cases: { manifest: fewer.length, names: fewer } });
const cCase = checkResults(caseShrunk, { level: 'unit', baseline: floor, requireBaseline: true });
eq(cCase.ok, false, '删一条规则用例 = FAIL');
ok(cCase.problems.includes('suite-cases'), '删一条规则用例的码是 suite-cases');

/* ── 组 4：现盘地板与真实清单逐条一致 ───────────── */
const diskUnits = fs.readdirSync(path.join(ROOT, 'test', 'unit'))
  .filter(f => f.endsWith('.mjs'))
  .map(f => 'test/unit/' + f)
  .sort();
eq(diskUnits.length, diskBaseline.baseline.units.length,
  `地板单测条数 = 盘上单测文件数（盘上 ${diskUnits.length}）`);
eq(diskBaseline.baseline.units.slice().sort().join('|'), diskUnits.join('|'),
  '地板单测清单与盘上文件逐一对应（新增单测要同步登记）');
eq(diskBaseline.baseline.cases.slice().sort().join('|'), names.slice().sort().join('|'),
  '地板用例清单与 manifest 用例名逐一对应');
ok(diskBaseline.baseline.units.includes('test/unit/judge-results.mjs'),
  '本轮新增单测已登记进地板');
eq(diskBaseline.baseline.unitCount, diskUnits.length + 1,
  `地板 unitCount = 单测文件数 + 1 组规则回归（实际 ${diskUnits.length}+1）`);

/* ── 组 5：活接线（读文件文本，不 spawn） ────────── */
const runAllSrc = fs.readFileSync(path.join(ROOT, 'test', 'run-all.mjs'), 'utf8');
const judgeSrc = fs.readFileSync(path.join(ROOT, 'tools', 'judge.mjs'), 'utf8');

ok(runAllSrc.includes('judge-results.mjs'), 'run-all 引入结果模块');
ok(runAllSrc.includes('writeResults('), 'run-all 写结果通道');
ok(runAllSrc.includes('caseNames('), 'run-all 写用例名（按名判删用例）');
ok(judgeSrc.includes('readResults('), 'judge 读结果通道');
ok(judgeSrc.includes('checkResults('), 'judge 走统一判据');
ok(judgeSrc.includes('results-missing'), 'judge 把结果缺失判 FAIL');
ok(judgeSrc.includes('suite-shrunk') || judgeSrc.includes('judge-results.mjs'),
  'judge 的覆盖地板来自结果模块');
ok(judgeSrc.indexOf('\\s*失败') < 0, 'judge 不再正则解析中文汇总行');
ok(judgeSrc.indexOf('spawnSync(\'node\', [\'test/run-all.mjs\'') >= 0,
  'judge 仍然亲自跑 run-all（劳动力，不是判据来源）');
ok(RESULTS_REL === 'test/.results.json', '结果文件固定在 test/.results.json');
ok(BASELINE_REL === 'test/suite-baseline.json', '地板文件固定在 test/suite-baseline.json');

/* ── 收尾 ─────────────────────────────────────── */
fs.rmSync(tmpDir, { recursive: true, force: true });
for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
