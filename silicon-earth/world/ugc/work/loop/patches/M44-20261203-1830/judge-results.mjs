#!/usr/bin/env node
/**
 * M44 结果通道（纯模块，零外部依赖，Node 侧）
 *
 * 背景：`test/run-all.mjs` 原来只在 stdout 打印一行中文汇总 `[unit] N 组 · Tools/asset_index.py 通过 · K 失败`，
 * `tools/judge.mjs` 再拿正则 `(\d+)\s*失败` 去解析它。中文文案一改、行被截断、或子测试自己往
 * stdout 打「失败」两个字，判据就失真（M17 就踩过「测试自己写错却判在别处」）。
 *
 * 现在的口径：
 *   run-all → `test/.results.json`（schema `ugc.results/1`，tmp→rename 原子写）
 *   judge   → 只读这个文件；stdout 只给人看，不参与判定
 *   地板    → `test/suite-baseline.json`（schema `ugc.suite/1`）：单测文件清单 + 规则用例清单
 *             按「只增不减」比对——删一条单测 = `suite-shrunk`，删一条用例 = `suite-cases`
 *
 * 为什么不只比数字：用例只会上涨，纯计数地板在「加了三条再删一条」时会漏判。按名字逐条比对，
 * 新增永远放行，删除必红。
 */
import fs from 'node:fs';
import path from 'node:path';

export const RESULTS_SCHEMA = 'ugc.results/1';
export const SUITE_SCHEMA = 'ugc.suite/1';
export const RESULTS_REL = 'test/.results.json';
export const BASELINE_REL = 'test/suite-baseline.json';

const isCount = (v) => Number.isInteger(v) && v >= 0;
const slash = (v) => String(v || '').replace(/\\/g, '/');

/** 用例清单里的有效条目（缺 name 的行不算用例，避免 manifest 半截时虚高）。 */
function validCases(manifest) {
  const list = manifest && Array.isArray(manifest.cases) ? manifest.cases : [];
  return list.filter(c => c && typeof c.name === 'string' && c.name);
}

export function caseCount(manifest) {
  return validCases(manifest).length;
}

export function caseNames(manifest) {
  return validCases(manifest).map(c => c.name);
}

/**
 * 把本轮各组结果整理成稳定结构。
 * groups: [{ kind: 'rules'|'unit'|'integration'|'e2e'|'load'|'chaos', label, file, ok, code, ms, out? }]
 */
export function buildResults({ level, groups, cases } = {}) {
  const list = (Array.isArray(groups) ? groups : []).map(g => {
    const ok = !!(g && g.ok === true);
    const row = {
      kind: String((g && g.kind) || 'unit'),
      label: String((g && g.label) || ''),
      file: slash(g && g.file),
      ok,
      code: Number.isInteger(g && g.code) ? g.code : (ok ? 0 : 1),
      ms: Number.isFinite(g && g.ms) ? g.ms : 0,
    };
    if (!ok) row.out = String((g && g.out) || '');
    return row;
  });
  const total = list.length;
  const pass = list.filter(g => g.ok).length;
  const unitGroups = list.filter(g => g.kind === 'unit' || g.kind === 'rules').length;
  const names = cases && Array.isArray(cases.names) ? cases.names.slice() : [];
  const manifest = cases && isCount(cases.manifest) ? cases.manifest : names.length;
  return {
    schema: RESULTS_SCHEMA,
    level: String(level || 'unit'),
    total,
    pass,
    fail: total - pass,
    unitGroups,
    cases: { manifest, count: manifest, names },
    groups: list,
  };
}

/** tmp→rename 原子写：判官读到的要么是完整结果，要么什么都没有。 */
export function writeResults(file, results) {
  const dir = path.dirname(file);
  fs.mkdirSync(dir, { recursive: true });
  const tmp = file + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(results, null, 2) + '\n', 'utf8');
  fs.renameSync(tmp, file);
  return file;
}

/** 读结果：缺失 / 半截 / schema 不符都返回 ok:false，交给判官统一判 FAIL。 */
export function readResults(file) {
  let text;
  try { text = fs.readFileSync(file, 'utf8'); }
  catch { return { ok: false, results: null, problems: ['results-missing'] }; }

  let doc;
  try { doc = JSON.parse(text); }
  catch { return { ok: false, results: null, problems: ['results-corrupt'] }; }

  const problems = [];
  if (!doc || doc.schema !== RESULTS_SCHEMA) problems.push('results-schema');
  if (!doc || !Array.isArray(doc.groups)) problems.push('results-groups');
  if (problems.length) return { ok: false, results: null, problems };
  return { ok: true, results: doc, problems: [] };
}

/** 读地板：缺失 = 无法判「用例有没有被删」，按 FAIL 处理（judge 传 requireBaseline）。 */
export function readBaseline(file) {
  let text;
  try { text = fs.readFileSync(file, 'utf8'); }
  catch { return { ok: false, baseline: null, problems: ['baseline-missing'] }; }

  let doc;
  try { doc = JSON.parse(text); }
  catch { return { ok: false, baseline: null, problems: ['baseline-corrupt'] }; }

  const problems = [];
  if (!doc || doc.schema !== SUITE_SCHEMA) problems.push('baseline-schema');
  if (doc && doc.units != null && !Array.isArray(doc.units)) problems.push('baseline-units');
  if (doc && doc.cases != null && !Array.isArray(doc.cases)) problems.push('baseline-cases');
  if (doc && doc.unitCount != null && !isCount(doc.unitCount)) problems.push('baseline-unitCount');
  if (doc && doc.caseCount != null && !isCount(doc.caseCount)) problems.push('baseline-caseCount');
  if (problems.length) return { ok: false, baseline: null, problems };

  return {
    ok: true,
    baseline: {
      schema: doc.schema,
      units: (doc.units || []).map(slash),
      cases: (doc.cases || []).map(String),
      unitCount: isCount(doc.unitCount) ? doc.unitCount : null,
      caseCount: isCount(doc.caseCount) ? doc.caseCount : null,
    },
    problems: [],
  };
}

/**
 * 判据：schema / level / 自洽 / 失败组 / 覆盖地板。
 * 返回 problems 顺序有语义：judge 取 problems[0] 作为 testCode（tests-failed / results-* / suite-*）。
 */
export function checkResults(results, opts = {}) {
  const problems = [];
  const groups = Array.isArray(results && results.groups) ? results.groups : [];
  const total = groups.length;
  const pass = groups.filter(g => g && g.ok === true).length;
  const fail = total - pass;
  const unitGroups = groups.filter(g => g && (g.kind === 'unit' || g.kind === 'rules')).length;
  const failing = groups.filter(g => !(g && g.ok === true))
    .map(g => String((g && g.label) || (g && g.file) || '?'));

  const boxed = results && results.cases && typeof results.cases === 'object' ? results.cases : null;
  const cases = boxed
    ? (isCount(boxed.manifest) ? boxed.manifest : (isCount(boxed.count) ? boxed.count : 0))
    : (results && isCount(results.cases) ? results.cases : 0);
  const caseNamesSeen = boxed && Array.isArray(boxed.names) ? boxed.names.map(String) : [];

  if (!results || results.schema !== RESULTS_SCHEMA) problems.push('results-schema');
  if (opts.level && results && results.level !== opts.level) problems.push('level-mismatch');
  if (!results || results.total !== total || results.pass !== pass || results.fail !== fail) {
    problems.push('results-inconsistent');
  }
  if (fail > 0) problems.push('tests-failed');

  const baseline = opts.baseline || null;
  if (opts.requireBaseline && !baseline) problems.push('baseline-missing');

  if (baseline) {
    if (Array.isArray(baseline.units) && baseline.units.length) {
      const have = new Set(groups.filter(g => g && g.kind === 'unit').map(g => slash(g.file)));
      const missing = baseline.units.filter(f => !have.has(slash(f)));
      if (missing.length) problems.push('suite-shrunk');
    } else if (isCount(baseline.unitCount) && unitGroups < baseline.unitCount) {
      problems.push('suite-shrunk');
    }

    if (Array.isArray(baseline.cases) && baseline.cases.length) {
      const have = new Set(caseNamesSeen);
      const missing = baseline.cases.filter(n => !have.has(String(n)));
      if (missing.length) problems.push('suite-cases');
    } else if (isCount(baseline.caseCount) && cases < baseline.caseCount) {
      problems.push('suite-cases');
    }
  }

  return { ok: problems.length === 0, problems, total, pass, fail, unitGroups, cases, failing };
}
