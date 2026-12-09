#!/usr/bin/env node
/* W2 / job 14 —— flux.ugc-package/1 机检（PLAN-v2 P0，D15）
 *
 * 用法：
 *   node tools/pkg-check.mjs <package.json|package-dir> [...] [--json] [--adoption <file>]
 *   node tools/pkg-check.mjs --stamp <package-dir>        # 仅为候选样例计算并写回 work.digest
 *
 * 检查：①schema 子集校验（契约正身 contracts/ugc-package.schema.json 为唯一真源）
 *      ②任意嵌套层禁 effects / affects（作者只提参数）
 *      ③八/四通道文件逐字节哈希，digest = sha256(canonical(workId,version,role,
 *        params.values, channels{name:sha256(raw bytes)}))，与 work.digest 比对
 *      ④review.contentDigest 必须等于该 digest（证据绑内容）
 *      ⑤可选 --adoption：workDigest / dryrun.digest / review.contentDigest 三者同值，
 *        且 review.status!=pass 时 adoption.status 不得为 adopted（评审≠采用）。
 *
 * 零依赖；不写被检包（除显式 --stamp）；不触碰 contracts / DECISIONS / 其他 tools。
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const adopt = require('../rules/adopt.js');

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const SCHEMA_PATH = path.join(ROOT, 'contracts', 'ugc-package.schema.json');
const DIGEST_RE = /^sha256:[0-9a-f]{64}$/;

function stableStringify(value) { return adopt.canonical(value); }
function fileDigest(abs) {
  return 'sha256:' + crypto.createHash('sha256').update(fs.readFileSync(abs)).digest('hex');
}

function typeOf(value) {
  if (value === null) return 'null';
  if (Array.isArray(value)) return 'array';
  if (Number.isInteger(value)) return 'integer';
  return typeof value;
}

function validateSchema(value, schema, at, errors) {
  if (!schema || typeof schema !== 'object') return;
  if ('const' in schema && JSON.stringify(value) !== JSON.stringify(schema.const)) {
    errors.push(`${at}: const ${JSON.stringify(schema.const)} 不符（实际 ${JSON.stringify(value)}）`);
  }
  if (Array.isArray(schema.enum) && !schema.enum.some((x) => JSON.stringify(x) === JSON.stringify(value))) {
    errors.push(`${at}: 不在 enum ${JSON.stringify(schema.enum)} 内`);
  }
  if (schema.type) {
    const actual = typeOf(value);
    const allowed = Array.isArray(schema.type) ? schema.type : [schema.type];
    const okType = allowed.some((t) => t === actual || (t === 'number' && actual === 'integer'));
    if (!okType) {
      errors.push(`${at}: type 应为 ${allowed.join('|')}，实际 ${actual}`);
      return; // 类型已错，继续下钻只会产生噪声
    }
  }
  if (typeof value === 'string') {
    if (schema.pattern && !new RegExp(schema.pattern).test(value)) {
      errors.push(`${at}: 不匹配 pattern ${schema.pattern}`);
    }
    if (schema.minLength !== undefined && value.length < schema.minLength) errors.push(`${at}: 短于 minLength`);
    if (schema.maxLength !== undefined && value.length > schema.maxLength) errors.push(`${at}: 长于 maxLength`);
  }
  if (typeof value === 'number') {
    if (schema.minimum !== undefined && value < schema.minimum) errors.push(`${at}: 小于 minimum`);
    if (schema.maximum !== undefined && value > schema.maximum) errors.push(`${at}: 大于 maximum`);
  }
  if (Array.isArray(value)) {
    if (schema.minItems !== undefined && value.length < schema.minItems) errors.push(`${at}: 少于 minItems`);
    if (schema.maxItems !== undefined && value.length > schema.maxItems) errors.push(`${at}: 多于 maxItems`);
    if (schema.items) value.forEach((v, i) => validateSchema(v, schema.items, `${at}[${i}]`, errors));
  }
  if (value && typeof value === 'object' && !Array.isArray(value)) {
    const props = schema.properties || {};
    for (const r of (schema.required || [])) {
      if (!(r in value)) errors.push(`${at}: 缺必填字段 ${r}`);
    }
    for (const [k, v] of Object.entries(value)) {
      const child = `${at}.${k}`;
      if (props[k]) validateSchema(v, props[k], child, errors);
      else if (schema.additionalProperties === false) errors.push(`${child}: 禁止的附加字段`);
      else if (schema.additionalProperties && typeof schema.additionalProperties === 'object') {
        validateSchema(v, schema.additionalProperties, child, errors);
      }
    }
  }
}

function resolvePackageDir(input) {
  const abs = path.resolve(input);
  const stat = fs.existsSync(abs) ? fs.statSync(abs) : null;
  if (stat && stat.isFile()) return { dir: path.dirname(abs), json: abs };
  if (stat && stat.isDirectory()) {
    const direct = path.join(abs, 'package.json');
    if (fs.existsSync(direct)) return { dir: abs, json: direct };
    const children = fs.readdirSync(abs, { withFileTypes: true })
      .filter((d) => d.isDirectory())
      .map((d) => path.join(abs, d.name, 'package.json'))
      .filter((p) => fs.existsSync(p));
    return { dir: abs, json: null, children };
  }
  return { dir: path.dirname(abs), json: abs, missing: true };
}

function collectChannelHashes(pkg, dir) {
  const hashes = {};
  const problems = [];
  const channels = (pkg.work && pkg.work.assets && pkg.work.assets.channels) || {};
  for (const [name, rel] of Object.entries(channels)) {
    const abs = path.resolve(dir, String(rel));
    if (!fs.existsSync(abs) || !fs.statSync(abs).isFile()) {
      problems.push(`channel ${name}: 文件不存在 ${rel}`);
      continue;
    }
    const size = fs.statSync(abs).size;
    if (!size) problems.push(`channel ${name}: 空文件 ${rel}`);
    hashes[name] = fileDigest(abs);
  }
  return { hashes, problems };
}

function computePackageDigest(pkg, dir) {
  const { hashes, problems } = collectChannelHashes(pkg, dir);
  const work = pkg.work || {};
  const digest = adopt.workDigestFromManifest({
    workId: work.workId,
    version: work.version,
    role: work.role,
    values: work.params && work.params.values,
    channels: hashes,
  });
  return { digest, hashes, problems };
}

function readJson(abs) {
  try { return JSON.parse(fs.readFileSync(abs, 'utf8')); }
  catch (e) { throw new Error(`JSON 解析失败 ${abs}: ${e.message}`); }
}

function checkOne(jsonPath, opts, schema) {
  const dir = path.dirname(jsonPath);
  const result = {
    path: path.relative(process.cwd(), jsonPath).replace(/\\/g, '/') || jsonPath,
    ok: false, errors: [], checks: {},
  };
  let pkg;
  try {
    pkg = readJson(jsonPath);
  } catch (e) {
    result.errors.push(e.message);
    return result;
  }

  if (opts.stamp) {
    const { digest, problems } = computePackageDigest(pkg, dir);
    if (problems.length) { result.errors.push(...problems); return result; }
    pkg.work.digest = digest;
    if (pkg.review) pkg.review.contentDigest = digest; // 证据绑内容：评审证据随内容重钉
    fs.writeFileSync(jsonPath, JSON.stringify(pkg, null, 2) + '\n', 'utf8');
    result.ok = true;
    result.stamped = digest;
    return result;
  }

  const forbidden = adopt.findDeclaredEffects(pkg);
  result.checks.noEffectsOrAffects = forbidden.length === 0;
  if (forbidden.length) result.errors.push(`作者包禁 effects/affects: ${forbidden.join(', ')}`);

  const schemaErrors = [];
  validateSchema(pkg, schema, '$', schemaErrors);
  result.checks.schema = schemaErrors.length === 0;
  result.errors.push(...schemaErrors);

  const { digest, hashes, problems } = computePackageDigest(pkg, dir);
  result.computedDigest = digest;
  result.declaredDigest = pkg.work && pkg.work.digest;
  result.checks.channels = problems.length === 0;
  result.errors.push(...problems);
  if (!DIGEST_RE.test(String(pkg.work && pkg.work.digest || ''))) {
    result.checks.digest = false;
    result.errors.push('work.digest 格式非法');
  } else {
    result.checks.digest = pkg.work.digest === digest;
    if (!result.checks.digest) {
      result.errors.push(`work.digest 不符：声明 ${pkg.work.digest}，实算 ${digest}`);
    }
  }

  const review = pkg.review;
  const reviewBindingOk = !review || review.contentDigest === undefined || review.contentDigest === digest;
  result.checks.reviewBinding = reviewBindingOk;
  if (!reviewBindingOk) {
    result.errors.push(`review.contentDigest 未绑定内容：${review.contentDigest} != ${digest}`);
  }

  result.checks.adoptionBinding = null;
  if (opts.adoption) {
    const adoption = readJson(opts.adoption);
    const binding = adopt.checkEvidenceBinding(adoption, digest);
    const gateOk = !(review && review.status !== 'pass' && adoption.status === 'adopted');
    const rulesOk = adoption.rules && adoption.rules.id === adopt.RULE_ID;
    result.checks.adoptionBinding = binding.ok && gateOk && rulesOk;
    if (!binding.ok) result.errors.push(`采用证据未绑定内容：${binding.mismatches.join(', ')}`);
    if (!gateOk) result.errors.push('评审未通过却 status=adopted（违反评审≠采用）');
    if (!rulesOk) result.errors.push(`adoption.rules.id 应为 ${adopt.RULE_ID}`);
    result.adoptionStatus = adoption.status;
  }

  result.ok = result.errors.length === 0;
  result.channelDigests = hashes;
  return result;
}

function parseArgs(argv) {
  const opts = { json: false, stamp: false, adoption: null, inputs: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--json') opts.json = true;
    else if (a === '--stamp') opts.stamp = true;
    else if (a === '--adoption') opts.adoption = argv[++i];
    else if (a === '--help' || a === '-h') opts.help = true;
    else opts.inputs.push(a);
  }
  return opts;
}

function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help || !opts.inputs.length) {
    process.stdout.write('Usage: node tools/pkg-check.mjs <pkg.json|pkg-dir> [...] [--json] [--adoption <file>] [--stamp <dir>]\n');
    return opts.help ? 0 : 2;
  }
  const schema = readJson(SCHEMA_PATH);
  const results = [];
  for (const input of opts.inputs) {
    const resolved = resolvePackageDir(input);
    if (resolved.json) results.push(checkOne(resolved.json, opts, schema));
    else if (resolved.children) {
      for (const child of resolved.children) results.push(checkOne(child, opts, schema));
    } else {
      results.push({
        path: input, ok: false,
        errors: [resolved.missing ? '路径不存在' : '目录下没有 package.json'],
        checks: {},
      });
    }
  }
  const passed = results.filter((r) => r.ok).length;
  const report = {
    tool: 'pkg-check',
    schema: 'flux.ugc-package/1',
    schemaPath: path.relative(ROOT, SCHEMA_PATH).replace(/\\/g, '/'),
    digestRule: 'sha256:canonical{workId,version,role,params.values,channels{name:sha256(raw bytes)}}',
    checked: results.length, passed, failed: results.length - passed,
    ok: results.length > 0 && passed === results.length,
    results,
  };
  if (opts.json) {
    process.stdout.write(JSON.stringify(report, null, 2) + '\n');
  } else {
    for (const r of results) {
      process.stdout.write(`${r.ok ? 'PASS' : 'FAIL'} ${r.path}${r.computedDigest ? ' ' + r.computedDigest : ''}\n`);
      for (const e of r.errors) process.stdout.write('  - ' + e + '\n');
    }
    process.stdout.write(`pkg-check: ${passed}/${results.length} pass\n`);
  }
  return report.ok ? 0 : 1;
}

try { process.exitCode = main(); }
catch (e) { process.stderr.write(String(e && e.stack || e) + '\n'); process.exitCode = 1; }
