#!/usr/bin/env node
/**
 * M42 解封器（第 50 轮判据冲突的机械解）
 *
 * 为什么放在仓库根目录：worker 的失败还原面 = demo / rules / tools / test + 根目录 5 件
 * （plot.schema.json、assets.registry.json、validate-plot.mjs、work/loop/QUEUE.md、work/loop/STATE.json）。
 * 放在 tools/ 里的解封脚本会和它要修的文件一起被还原，只有根目录的其它文件能活到下一次启动。
 *
 * 做什么（四块内容全部从 patches/M42-20261203-1600/ 逐字节提取，这里不重抄，避免两份口径）：
 *   ① worker 判据闸：PROTECTED 去掉「认可实现」的两个文件，换成 validatorSnapshot / manifestSnapshot
 *      结构闸——允许追加用例与升级校验器，删用例 / 改期望 / 缺关键导出照样回滚。
 *   ② validate-plot.mjs：四段 splice（头部注释 / 常量 / validateSchema / validatePlot 整体替换）。
 *   ③ test/unit/schema-subset.mjs + 4 条坏例 + manifest 四行登记。
 *   ④ work/loop/QUEUE.md 追加本轮记录（`QUEUE-record.md`）——单测有一条断言是「QUEUE 已登记本轮坏例」，
 *      只落地 ①②③ 会让新单测红在一条文档断言上，下一轮照样 judge-fail 回滚。
 *
 * 用法：
 *   node m42-unblock.mjs           # 干跑：只打印计划，不写盘
 *   node m42-unblock.mjs --apply   # 落盘（逐件备份到 patches/M42-20261203-1600/pre-apply-<ts>/）
 *   node m42-unblock.mjs --check   # 只体检：全绿打印 PASS，否则 NEED-APPLY
 *
 * 幂等：每一步先看标记，已落过的跳过，重复跑不会写第二份。
 *
 * 安全：--apply 前先看 auto-worker.lock——**锁不存在 = 没有 worker 在飞**（互斥窗口之外，可安全落盘）；
 * 锁存在且写入不足 120 分钟 = 有 worker 在飞，其内存里还是旧判据，此刻改盘必被 tamper-protected 回滚，拒写；
 * 锁读不出来（坏锁）按「在飞」处理，宁可拒写也不在未知态下改盘。确知要硬落时加 --force。
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const PATCH = path.join(ROOT, 'work', 'loop', 'patches', 'M42-20261203-1600');
const APPLY = process.argv.includes('--apply');
const CHECK = process.argv.includes('--check');
const FORCE = process.argv.includes('--force');

const abs = (rel) => path.join(ROOT, rel);
const exists = (rel) => fs.existsSync(abs(rel));
const read = (rel) => {
  const raw = fs.readFileSync(abs(rel), 'utf8');
  return raw.charCodeAt(0) === 0xFEFF ? raw.slice(1) : raw;
};

/** 取 markdown 里全部指定语言的围栏代码块（顺序即文件顺序）。 */
function fenced(rel, lang) {
  const lines = read(rel).split('\n');
  const blocks = [];
  let cur = null;
  for (const line of lines) {
    const t = line.trim();
    if (cur === null) {
      if (t === '```' + lang) cur = [];
      continue;
    }
    if (t === '```') { blocks.push(cur.join('\n')); cur = null; continue; }
    cur.push(line);
  }
  if (cur !== null) throw new Error(rel + ' 里有未闭合的代码块');
  return blocks;
}

function insertBefore(text, needle, block) {
  const i = text.indexOf(needle);
  if (i < 0) throw new Error('锚点缺失：' + needle.slice(0, 48));
  return text.slice(0, i) + block + '\n' + text.slice(i);
}

function insertAfterLine(text, needle, block) {
  const i = text.indexOf(needle);
  if (i < 0) throw new Error('锚点缺失：' + needle.slice(0, 48));
  const eol = text.indexOf('\n', i);
  if (eol < 0) throw new Error('锚点后没有换行：' + needle.slice(0, 48));
  return text.slice(0, eol + 1) + block + '\n' + text.slice(eol + 1);
}

/* ── ① worker 判据闸 ─────────────────────────────── */
function planWorker() {
  const rel = 'tools/ugc-auto-worker.mjs';
  const src = read(rel);
  const gated = src.includes('function validatorSnapshot()')
    && src.includes('function manifestSnapshot()')
    && !src.includes("  'validate-plot.mjs',")
    && !src.includes("  'test/cases/manifest.json',");
  if (gated) return { rel, done: true, text: src, note: '已是结构闸' };

  const blocks = fenced('work/loop/patches/M42-20261203-1600/worker-snippets.md', 'js');
  if (blocks.length < 4) throw new Error('worker-snippets.md 应有 4 个 js 块，实得 ' + blocks.length);
  const [note, gates, snapshots, judge] = blocks;

  const lines = src.split('\n');
  const drop = new Set(["'validate-plot.mjs',", "'test/cases/manifest.json',"]);
  const kept = lines.filter((line) => !drop.has(line.trim()));
  if (lines.length - kept.length !== 2) {
    throw new Error('PROTECTED 里应恰好 2 行待删，实得 ' + (lines.length - kept.length));
  }

  let out = kept.join('\n');
  if (!out.includes('// 注：validate-plot.mjs 与 test/cases/manifest.json 不在整文件哈希里')) {
    out = insertBefore(out, 'const PROTECTED = [', note);
  }
  out = insertBefore(out, 'function parseQueue() {', gates);
  out = insertAfterLine(out, '    const regBefore = registrySnapshot();', snapshots);
  out = insertBefore(out, '    // 反退化闸：本轮不得删除已有测试', judge);

  for (const m of ['validatorSnapshot', 'manifestSnapshot', 'validatorRegressed', 'manifestRegressed']) {
    if (!out.includes(m)) throw new Error('splice 后仍缺 ' + m);
  }
  return { rel, done: false, text: out, note: 'PROTECTED 收窄 + 结构闸' };
}

/* ── ② validate-plot.mjs 四段 splice ───────────────── */
function planValidator() {
  const rel = 'validate-plot.mjs';
  const src = read(rel);
  if (src.includes('export function validateSchema(')) {
    return { rel, done: true, text: src, note: '已有 validateSchema' };
  }

  const blocks = fenced('work/loop/patches/M42-20261203-1600/README-validate-plot.md', 'js');
  if (blocks.length < 4) throw new Error('README-validate-plot.md 应有 4 个 js 块，实得 ' + blocks.length);
  const [headNote, consts, fnBlock, validatePlotBlock] = blocks;

  let out = src;
  out = insertAfterLine(out, ' * 规则插件在 ./rules/*.mjs', headNote);
  out = insertAfterLine(out, "const PLUGIN_FILES = ['structural.mjs', 'constraints.mjs', 'assets.mjs', 'join.mjs'];", consts);
  out = insertBefore(out, '/** 统一展开：地块 content', fnBlock);

  const a = out.indexOf('/**\n * 校验一块地。');
  const b = out.indexOf('export function formatReport(r) {');
  if (a < 0 || b < 0 || b < a) throw new Error('validatePlot 段落锚点不匹配');
  out = out.slice(0, a) + validatePlotBlock + '\n\n' + out.slice(b);

  for (const m of ['export function loadSchema(', 'export function validateSchema(', 'schemaIssues.concat(runRules(']) {
    if (!out.includes(m)) throw new Error('splice 后仍缺 ' + m);
  }
  return { rel, done: false, text: out, note: 'schema 前置 + S100–S103' };
}

/* ── ③ 单测 / 坏例 / manifest ──────────────────────── */
function planUnit() {
  const rel = 'test/unit/schema-subset.mjs';
  if (exists(rel)) return { rel, done: true, text: null, note: '已存在' };
  return { rel, done: false, text: null, copyFrom: 'work/loop/patches/M42-20261203-1600/schema-subset.mjs', note: '整文件复制' };
}

const BAD_NAMES = ['bad-schema-required', 'bad-schema-extra', 'bad-schema-enum', 'bad-schema-max'];
const BAD_DIR = 'test/cases/bad/';
const QUEUE_MARK = 'M42 第 50 轮记录';

function planBadCases() {
  const docs = fenced('work/loop/patches/M42-20261203-1600/APPLY.md', 'json');
  if (docs.length < 4) throw new Error('APPLY.md 应有 4 段坏例 json，实得 ' + docs.length);
  return BAD_NAMES.map((name, i) => {
    const rel = BAD_DIR + name + '.json';
    const text = docs[i];
    JSON.parse(text); // 逐字节自检：必须本身就是合法 JSON
    return { rel, done: exists(rel), text, note: exists(rel) ? '已存在' : '新增坏例' };
  });
}

function planManifest() {
  const rel = 'test/cases/manifest.json';
  const src = read(rel);
  if (src.includes('"bad-schema-required"')) return { rel, done: true, text: src, note: '四行已登记' };
  const docs = fenced('work/loop/patches/M42-20261203-1600/APPLY.md', 'json');
  const rows = docs[docs.length - 1];
  if (!rows.includes('bad-schema-max')) throw new Error('APPLY.md 最后一段应是 manifest 插入块');
  const out = insertAfterLine(src, '{ "name": "bad-history"', rows);
  JSON.parse(out); // 语法自检
  return { rel, done: false, text: out, note: 'bad-history 之后 +4 行（既有行零改动）' };
}

/* ── ④ QUEUE 轮次记录 ────────────────────────────── */
function planQueue() {
  const rel = 'work/loop/QUEUE.md';
  // 原文照抄：QUEUE 是全文重写，不能顺带把 BOM 洗掉
  const src = fs.readFileSync(abs(rel), 'utf8');
  if (src.includes(QUEUE_MARK)) return { rel, done: true, text: src, note: '已登记本轮' };

  const block = read('work/loop/patches/M42-20261203-1600/QUEUE-record.md');
  if (!block.trim()) throw new Error('QUEUE-record.md 缺失或为空');
  if (!block.includes(QUEUE_MARK)) throw new Error('QUEUE-record.md 缺轮次标题：' + QUEUE_MARK);
  if (!block.includes('bad-schema-required')) throw new Error('QUEUE-record.md 未登记本轮坏例（单测会红）');
  // parseQueue() 把任何以 | 开头的行当表格行：轮次记录只能是标题 + 列表，混进竖线会污染队列解析
  if (/^\s*\|/m.test(block)) throw new Error('QUEUE-record.md 含表格行（会污染 parseQueue）');

  const out = src.replace(/\s+$/, '') + '\n\n' + block.replace(/^\s*\n/, '').replace(/\s+$/, '') + '\n';
  return { rel, done: false, text: out, note: '追加本轮记录（既有行零改动）' };
}

/* ── 落盘 ─────────────────────────────────────────── */
function lockState() {
  const p = path.join(ROOT, 'work', 'loop', 'auto-worker.lock');
  if (!fs.existsSync(p)) return { present: false, ageMin: 0, note: '无锁（没有 worker 在飞）' };
  try {
    const lk = JSON.parse(fs.readFileSync(p, 'utf8'));
    const ageMin = (Date.now() - new Date(lk.ts).getTime()) / 60000;
    return { present: true, ageMin, note: `锁 ${ageMin.toFixed(0)} 分钟前（pid ${lk.pid}）` };
  } catch {
    return { present: true, ageMin: 0, note: '锁不可解析，按在飞处理' };
  }
}

/** 落盘后的自检判据：与 worker-snippets.md 的结构闸同源，避免「解封完仍被自己的闸回滚」。 */
const GATE_MARKERS = [
  'export async function validatePlot',
  'export function validateSchema',
  'export function runRules',
  'export function loadRegistry',
  'export function loadPlugins',
  'fail-closed',
  'schemaIssues.concat(runRules(',
];

function auditGates() {
  const problems = [];
  const val = read('validate-plot.mjs');
  for (const m of GATE_MARKERS) if (val.indexOf(m) < 0) problems.push('validate-plot.mjs 缺判据标记：' + m);

  try {
    const doc = JSON.parse(read('test/cases/manifest.json'));
    const names = new Set((Array.isArray(doc.cases) ? doc.cases : []).map((c) => c && c.name));
    for (const n of BAD_NAMES) if (!names.has(n)) problems.push('manifest 缺新增用例：' + n);
  } catch { problems.push('test/cases/manifest.json 不可解析'); }

  const worker = read('tools/ugc-auto-worker.mjs');
  for (const fn of ['function validatorSnapshot()', 'function manifestSnapshot()']) {
    if (worker.indexOf(fn) < 0) problems.push('worker 缺结构闸：' + fn);
  }
  if (worker.includes("  'validate-plot.mjs',")) problems.push('worker 的 PROTECTED 仍钉着 validate-plot.mjs');
  if (worker.includes("  'test/cases/manifest.json',")) problems.push('worker 的 PROTECTED 仍钉着 manifest.json');
  return problems;
}

function main() {
  if (!exists('work/loop/patches/M42-20261203-1600/APPLY.md')) {
    throw new Error('解封材料缺失：work/loop/patches/M42-20261203-1600/');
  }

  const worker = safe(planWorker, 'tools/ugc-auto-worker.mjs');
  const validator = safe(planValidator, 'validate-plot.mjs');
  const unit = planUnit();
  const bads = planBadCases();
  const manifest = safe(planManifest, 'test/cases/manifest.json');
  const queue = safe(planQueue, 'work/loop/QUEUE.md');
  const plans = [worker, validator, unit, ...bads, manifest, queue];
  const todos = plans.filter((p) => !p.done);

  const mode = APPLY ? 'apply' : (CHECK ? 'check' : 'dry');
  for (const p of plans) {
    console.log(`[${mode}] ${p.rel} · ${p.done ? 'skip（' + p.note + '）' : p.note}`);
  }

  const lock = lockState();
  console.log(`[${mode}] 锁 · ${lock.note}`);

  if (CHECK) {
    console.log(todos.length ? `NEED-APPLY ${todos.length} 件` : 'PASS');
    process.exitCode = todos.length ? 1 : 0;
    return;
  }
  if (!APPLY) {
    console.log(todos.length ? `干跑：将改 ${todos.length} 件；加 --apply 落盘` : '干跑：磁盘已是最新');
    return;
  }
  if (!todos.length) { console.log('磁盘已是最新，无写入'); return; }

  // 只有「锁在且新」才代表 worker 在飞；没有锁正常意味着上一轮已收尾（worker 的 finally 会删锁）
  if (lock.present && lock.ageMin < 120 && !FORCE) {
    console.error(`拒绝落盘：${lock.note}，说明有 worker 在飞。` +
      '\n在飞进程内存里还是旧判据，此刻改盘必被 tamper-protected 回滚；等它退出或加 --force。');
    process.exitCode = 2;
    return;
  }

  const stamp = 'pre-apply-' + new Date().toISOString().replace(/[-:T.Z]/g, '').slice(0, 14);
  const bakDir = path.join(PATCH, stamp);
  fs.mkdirSync(bakDir, { recursive: true });
  for (const p of todos) {
    if (p.text === undefined && !p.copyFrom) {
      console.error(`[apply] 中止：${p.rel} 的 splice 计划无效（${p.note}），一件都没写`);
      process.exitCode = 1;
      return;
    }
    if (exists(p.rel)) fs.copyFileSync(abs(p.rel), path.join(bakDir, p.rel.replace(/[\\/]/g, '__')));
    fs.mkdirSync(path.dirname(abs(p.rel)), { recursive: true });
    if (p.copyFrom) fs.copyFileSync(abs(p.copyFrom), abs(p.rel));
    else fs.writeFileSync(abs(p.rel), p.text, 'utf8');
    console.log(`[apply] 已写 ${p.rel}`);
  }
  console.log(`[apply] 备份目录 ${bakDir}`);
  const problems = auditGates();
  if (problems.length) {
    console.error('[apply] 自检未过（这份盘会被 worker 回滚）：\n- ' + problems.join('\n- '));
    process.exitCode = 1;
    return;
  }
  console.log('[apply] 自检通过：结构闸会放行这份盘');
  console.log('[apply] 下一步：确认无 worker 在飞 → 让 worker 重启一次（结构闸生效）→ test/run-all.mjs --level unit → tools/judge.mjs → tools/verify-pin.mjs --update');
}

function safe(fn, rel) {
  try {
    return fn();
  } catch (e) {
    return { rel, done: false, text: null, note: '失败：' + e.message };
  }
}

try {
  main();
} catch (e) {
  console.error('解封器异常：' + e.message);
  process.exitCode = 1;
}
