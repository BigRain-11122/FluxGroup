#!/usr/bin/env node
/**
 * M23 错误处理与降级单测（L1 unit）
 * 直接加载演示层同一份 plot-resilience.js，验证：
 *   - 缺资产：exact → alias → placeholder → hidden 的逐级降级与占位外形
 *   - 断网：三态切换、退避时刻、每类动作的落点（save/check/browse/asset）
 *   - 超时 / 抛错：同步守卫与异步守卫的兜底形状
 *   - 离线写队列：去重 / 冲突 / 上限裁剪 / 恢复补写
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const require = createRequire(import.meta.url);

const R = require(path.join(ROOT, 'demo', 'js', 'plot-resilience.js'));

const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));
const readText = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');

let pass = 0;
const failures = [];

function ok(cond, msg) {
  if (cond) pass++;
  else failures.push(msg);
}

function eq(actual, expected, msg) {
  if (Object.is(actual, expected)) pass++;
  else failures.push(`${msg}（实际 ${String(actual)}，期望 ${String(expected)}）`);
}

function hasCode(list, code) {
  return Array.isArray(list) && list.some((x) => x.code === code);
}

/* ── 组 1：缺资产降级 ─────────────────────────── */
const ASSETS = [
  { id: 'tree-01', name: '树', kind: 'prop', tiles: [1, 1], w: 1, d: 1, h: 2, top: '#8fbf7a', left: '#6a9a58', right: '#4d7540' },
  { id: 'res-01', name: '住宅', kind: 'building', tiles: [2, 2], w: 2, d: 2, h: 2, top: '#e3d6c1', left: '#b9a888', right: '#8c7a60' }
];

const exact = R.assetOf({ id: 'tree-01' }, { assets: ASSETS });
eq(exact.ok, true, '已加载资产解析成功');
eq(exact.level, 'exact', '已加载资产走 exact');
eq(exact.code, 'EXACT', 'exact 返回 EXACT');
eq(exact.asset.id, 'tree-01', 'exact 返回原资产');
eq(exact.missing, false, 'exact 不算缺失');

const missing = R.assetOf({ id: 'mystery-01', kind: 'prop' }, { assets: ASSETS });
eq(missing.ok, true, '缺资产仍返回可绘制占位');
eq(missing.level, 'placeholder', '缺资产走 placeholder');
eq(missing.code, 'PLACEHOLDER', 'placeholder 返回 PLACEHOLDER');
eq(missing.placeholder, true, '占位件带 placeholder 标记');
eq(missing.asset.w, 1, '道具占位默认 1 宽');
eq(missing.asset.d, 1, '道具占位默认 1 深');
eq(missing.asset.h, 1, '道具占位默认 1 高');
ok(typeof missing.asset.top === 'string' && missing.asset.top[0] === '#', '占位件带顶面颜色');
ok(typeof missing.asset.left === 'string' && missing.asset.left[0] === '#', '占位件带左面颜色');
ok(typeof missing.asset.right === 'string' && missing.asset.right[0] === '#', '占位件带右面颜色');

const big = R.assetOf({ id: 'mystery-02', kind: 'building', tiles: [3, 4] }, { assets: ASSETS });
eq(big.asset.w, 3, '占位件按 ref.tiles 取宽');
eq(big.asset.d, 4, '占位件按 ref.tiles 取深');
eq(big.asset.h, 2, '建筑占位默认 2 高');

const capped = R.assetOf({ id: 'mystery-03', kind: 'surface', tiles: [99, 99] }, { assets: ASSETS });
eq(capped.asset.w, 8, '占位件宽度夹到 8');
eq(capped.asset.d, 8, '占位件深度夹到 8');
eq(capped.asset.h, 0, '地面占位高度为 0');
eq(capped.level, 'placeholder', '超界 tiles 仍能占位');

const registry = { assets: [
  { id: 'res-02', kind: 'building', tiles: [2, 2] },
  { id: 'shop-01', kind: 'building', tiles: [2, 3] }
] };
const alias = R.assetOf({ id: 'res-gone', kind: 'building', tiles: [2, 2] }, {
  assets: ASSETS,
  registry: registry
});
eq(alias.level, 'alias', '同类型同尺寸的官方件作别名');
eq(alias.code, 'ALIAS', 'alias 返回 ALIAS');
eq(alias.alias, 'res-02', '别名命中第一条同规格资产');
eq(alias.asset.id, 'res-01', '运行时已有别名件时直接用');
eq(alias.aliased, true, 'alias 带 aliased 标记');

const aliasMissing = R.assetOf({ id: 'shop-gone', kind: 'building', tiles: [2, 3] }, {
  assets: ASSETS,
  registry: registry
});
eq(aliasMissing.level, 'alias', '运行时缺别名件时仍走 alias');
eq(aliasMissing.alias, 'shop-01', '别名按 tiles 精确匹配');
eq(aliasMissing.asset.placeholder, true, '别名件未加载时退成占位外形');
eq(aliasMissing.asset.w, 2, '别名占位继承别名尺寸（宽）');
eq(aliasMissing.asset.d, 3, '别名占位继承别名尺寸（深）');

const hidden = R.assetOf({ id: 'mystery-04' }, { assets: ASSETS, allowPlaceholder: false });
eq(hidden.ok, false, '禁用占位时返回失败');
eq(hidden.level, 'hidden', '禁用占位时走 hidden');
eq(hidden.missing, true, 'hidden 标记 missing');
eq(hidden.asset, null, 'hidden 不带绘制资产');

const badId = R.assetOf({ id: 'city-01/p-0001' }, { assets: ASSETS });
eq(badId.ok, false, '地块编号不是资产编号');
eq(badId.code, 'E_ID', '非法资产编号 → E_ID');
eq(badId.level, 'hidden', '非法编号直接隐藏');
eq(R.assetOf(null, {}).code, 'E_REF', '非对象引用 → E_REF');

const all = R.resolveAll([
  { id: 'tree-01', kind: 'prop' },
  { id: 'res-gone', kind: 'building', tiles: [2, 2] },
  { id: 'mystery-05', kind: 'prop' },
  { id: 'mystery-06', kind: 'prop' }
], { assets: ASSETS, registry: registry });
eq(all.total, 4, '批量解析总数');
eq(all.counts.exact, 1, '批量解析 exact 计数');
eq(all.counts.alias, 1, '批量解析 alias 计数');
eq(all.counts.placeholder, 2, '批量解析 placeholder 计数');
eq(all.missing, 2, '缺失数 = 占位 + 隐藏');
eq(all.missingRatio, 0.5, '缺失率 = 2/4');
eq(all.watermark, true, '缺失率 >20% 打水印');
eq(all.lod, 'full', '缺失率未过 60% 不降 LOD');
ok(R.summary(all).includes('50%'), '摘要写明缺失比例');

const coarse = R.resolveAll([
  { id: 'mystery-07' }, { id: 'mystery-08' }, { id: 'tree-01' }
], { assets: ASSETS });
eq(coarse.missingRatio, 0.6666666666666666, '2/3 缺失率');
eq(coarse.lod, 'coarse', '缺失率 >60% 降 LOD');
eq(R.resolveAll([], { assets: ASSETS }).missingRatio, 0, '空表缺失率 0');
eq(R.resolveAll([], { assets: ASSETS }).lod, 'full', '空表不降 LOD');

/* ── 组 2：断网三态与动作落点 ─────────────────── */
let now = 1000;
const net = R.createNet({ now: () => now, retryBase: 2000, maxRetry: 10000 });
const s0 = net.snapshot();
eq(s0.mode, 'online', '初始为在线');
eq(s0.online, true, '初始 online=true');
eq(s0.canTry, true, '在线时可尝试');

const f1 = net.mark(false, { error: 'timeout', at: 1000 });
eq(f1.mode, 'degraded', '服务失败进入降级');
eq(f1.degraded, true, '降级标记');
eq(f1.failures, 1, '失败计数 1');
eq(f1.error, 'timeout', '记录错误原因');
eq(f1.retryAt, 3000, '首次失败退避 2s');
eq(f1.canTry, false, '退避窗内不可重试');
eq(net.snapshot(2999).canTry, false, '退避未到点仍不可试');
eq(net.snapshot(3000).canTry, true, '退避到点允许半开重试');

const f2 = net.mark(false, { error: 'again', at: 3000 });
eq(f2.failures, 2, '连续失败计数累加');
eq(f2.retryAt, 7000, '第二次失败退避翻倍（4s）');

const back = net.mark(true, { at: 8000 });
eq(back.mode, 'online', '恢复后回到在线');
eq(back.online, true, '恢复后 online=true');
eq(back.failures, 0, '恢复后失败计数清零');
eq(back.retryAt, null, '恢复后退避时刻清空');

const off = net.mark(false, { offline: true, at: 9000 });
eq(off.mode, 'offline', '明确离线时进入 offline');
eq(off.online, false, '离线 online=false');
eq(off.error, 'offline', '离线默认原因');
eq(R.banner(off).includes('离线'), true, '离线横幅写明离线');
eq(R.banner(back), '在线', '在线横幅');
eq(R.banner(f1).includes('降级'), true, '降级横幅');

eq(R.plan('save', back).action, 'store', '在线保存直写仓库');
eq(R.plan('save', off).action, 'queue', '离线保存先入队');
eq(R.plan('save', off).queue, true, '离线保存标记 queue');
eq(R.plan('check', f1).action, 'local', '降级时机检走本地');
eq(R.plan('check', off).action, 'local', '离线时机检走本地');
eq(R.plan('browse', off).action, 'cache', '离线浏览读缓存');
eq(R.plan('browse', off).readOnly, true, '离线浏览只读');
eq(R.plan('browse', back).action, 'fresh', '在线浏览读最新');
eq(R.plan('asset', off).action, 'fallback', '缺资产动作恒走占位');
eq(R.plan('bogus', back).ok, false, '未知动作返回失败');
eq(R.plan('bogus', back).code, 'E_KIND', '未知动作 → E_KIND');
ok(R.formatPlan(R.plan('save', off)).includes('queue'), 'plan 格式化写明落点');
eq(R.createNet().snapshot().mode, 'online', '缺省网络状态为在线');

/* ── 组 3：离线写队列 ─────────────────────────── */
const q = R.createQueue({ max: 2 });
eq(q.size(), 0, '队列初始为空');

const a1 = q.add({ opId: 'save:1', kind: 'save', payload: { id: 'city-01/p-0001', v: 1 } });
eq(a1.ok, true, '入队成功');
eq(a1.code, 'QUEUED', '首次入队返回 QUEUED');
eq(a1.size, 1, '入队后长度 1');
eq(a1.dropped.length, 0, '未满不丢件');

const a1b = q.add({ opId: 'save:1', kind: 'save', payload: { v: 1, id: 'city-01/p-0001' } });
eq(a1b.code, 'REPLAY', '同编号同内容重复入队 → REPLAY');
eq(q.size(), 1, 'REPLAY 不增长度');

const a1c = q.add({ opId: 'save:1', kind: 'save', payload: { id: 'city-01/p-0001', v: 2 } });
eq(a1c.ok, false, '同编号不同内容拒绝');
eq(a1c.code, 'E_OP', '冲突返回 E_OP');
eq(q.size(), 1, '冲突不增长度');

eq(q.add({ opId: '', kind: 'save' }).code, 'E_OP', '空 opId → E_OP');
eq(q.add({ opId: 'x', kind: 'nope' }).code, 'E_OP', '非法动作类型 → E_OP');
eq(q.add(null).code, 'E_OP', '非对象队列项 → E_OP');

q.add({ opId: 'save:2', kind: 'save', payload: { id: 'city-01/p-0002' } });
const a3 = q.add({ opId: 'save:3', kind: 'save', payload: { id: 'city-01/p-0003' } });
eq(a3.size, 2, '超过上限只保留上限条数');
eq(a3.dropped.join(','), 'save:1', '超限丢最旧一条');
eq(q.has('save:1'), false, '被丢的最旧件已离队');
eq(q.has('save:3'), true, '最新件在队');

const listed = q.list();
eq(listed.length, 2, 'list 返回全部队列项');
listed.pop();
eq(q.size(), 2, 'list 的改动不影响队列本体');
eq(q.list()[0].opId, 'save:2', '队列保持入队顺序');

const empty = R.flush(R.createQueue(), () => ({ ok: true }));
eq(empty.code, 'EMPTY', '空队列补写返回 EMPTY');
eq(empty.ok, true, '空队列补写不算错');
eq(R.flush(q, null).code, 'E_APPLY', '缺少 apply → E_APPLY');

const doneIds = [];
const one = R.flush(q, (op) => { doneIds.push(op.opId); return { ok: true }; }, { limit: 1 });
eq(one.code, 'FLUSHED', '限一条补写成功');
eq(one.done.join(','), 'save:2', '限一条只补最旧一条');
eq(one.remaining, 1, '补写后剩一条');

q.add({ opId: 'save:4', kind: 'save', payload: { id: 'city-01/p-0004' } });
const mixed = R.flush(q, (op) => {
  if (op.opId === 'save:3') throw new Error('boom');
  if (op.opId === 'save:4') return { ok: false, fatal: true, code: 'E_BAD' };
  return { ok: true };
});
eq(mixed.code, 'PARTIAL', '有致命项时返回 PARTIAL');
eq(mixed.done.length, 0, '抛错与致命都不算完成');
eq(mixed.retry.length, 1, '抛错留队重试');
eq(mixed.retry[0].code, 'E_TASK', '抛错记为 E_TASK');
eq(mixed.fatal.length, 1, '致命项出队');
eq(mixed.fatal[0].code, 'E_BAD', '致命项保留错误码');
eq(mixed.remaining, 1, '只剩抛错那条');

const allOk = R.flush(q, () => ({ ok: true }));
eq(allOk.code, 'FLUSHED', '全部补写成功');
eq(allOk.remaining, 0, '全部补写后队列清空');
eq(q.clear().removed, 0, '清空空队列 removed=0');
eq(q.remove('save:9').code, 'MISSING', '删除不存在项 → MISSING');

/* ── 组 4：超时 / 抛错守卫 / 自检 / 接线 / 契约 ── */
const gOk = R.guard(() => 42);
eq(gOk.ok, true, '守卫放行正常任务');
eq(gOk.value, 42, '守卫回传任务结果');

const gThrow = R.guard(() => { throw new Error('boom'); }, { fallback: 'fb' });
eq(gThrow.ok, false, '任务抛错被兜住');
eq(gThrow.code, 'E_TASK', '抛错 → E_TASK');
eq(gThrow.fallback, 'fb', '抛错回传 fallback');
ok(gThrow.error.includes('boom'), '保留错误信息');

let tick = 0;
const slow = R.guard(() => { tick = 100; return 'late'; }, { timeout: 50, now: () => tick, fallback: 'fb' });
eq(slow.ok, false, '超过预算的任务判失败');
eq(slow.code, 'E_TIMEOUT', '超时 → E_TIMEOUT');
eq(slow.timedOut, true, '标记 timedOut');
eq(slow.late, 'late', '迟到结果单独保留');
eq(slow.elapsed, 100, '记录耗时');
eq(R.guard(() => 1, { timeout: 0 }).code, 'E_OPTS', '非法超时 → E_OPTS');
eq(R.guard(null).code, 'E_TASK', '非函数任务 → E_TASK');

const asyncOk = await R.guardAsync(async () => 'async-ok', { timeout: 200 });
eq(asyncOk.ok, true, '异步守卫放行');
eq(asyncOk.value, 'async-ok', '异步守卫回传结果');
const asyncThrow = await R.guardAsync(async () => { throw new Error('async-boom'); }, { timeout: 200 });
eq(asyncThrow.code, 'E_TASK', '异步抛错 → E_TASK');
const asyncTimeout = await R.guardAsync(() => new Promise(() => {}), { timeout: 10 });
eq(asyncTimeout.code, 'E_TIMEOUT', '异步超时 → E_TIMEOUT');
eq(asyncTimeout.timedOut, true, '异步超时标记 timedOut');

const goodCheck = R.validate({ refs: [{ id: 'tree-01' }], ctx: { assets: ASSETS } });
eq(goodCheck.ok, true, '合法引用自检通过');
eq(goodCheck.code, 'OK', '通过返回 OK');
eq(goodCheck.issues.length, 0, '通过时无问题');

const badCheck = R.validate(null);
eq(badCheck.ok, false, '非对象自检失败');
eq(badCheck.issues[0].code, 'R101', '非对象 → R101');
eq(R.validate({ refs: 'x' }).issues[0].code, 'R101', 'refs 非数组 → R101');
ok(hasCode(R.validate({ refs: [{ id: 'bad id!' }] }).issues, 'R102'), '不可解析引用 → R102');
ok(hasCode(R.validate({ refs: [{ id: 'm1' }, { id: 'm2' }] }).issues, 'R103'), '缺资产超 60% → R103');
ok(hasCode(R.validate({ kinds: ['save', 'bogus'] }).issues, 'R104'), '未知动作 → R104');
ok(hasCode(R.validate({ ops: [{ opId: '', kind: 'save' }] }).issues, 'R105'), '非法队列项 → R105');

const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-resilience.js');
ok(tag > 0, '页面加载 plot-resilience.js');
ok(tag > html.indexOf('js/plot-distribution.js'), '降级层在分发层之后加载');
ok(tag < html.indexOf('js/render.js'), '降级层先于渲染层加载');
ok(tag < html.indexOf('js/ui.js'), '降级层先于 ui.js 加载');
ok(html.includes('id="netState"'), '页面含网络状态位 #netState');

const uiSrc = readText('demo/js/ui.js');
for (const name of ['UI.loadResilience', 'UI.netSnapshot', 'UI.syncNetState', 'UI.noteNet',
  'UI.degrade', 'UI.flushOfflineQueue']) {
  ok(uiSrc.includes(name), 'UI 有降级入口 ' + name);
}
ok(uiSrc.includes('plotResilience'), 'UI 调用 plotResilience 模块');
ok(uiSrc.includes("addEventListener('offline'"), 'UI 监听离线事件');
ok(uiSrc.includes("addEventListener('online'"), 'UI 监听恢复事件');

const renderSrc = readText('demo/js/render.js');
ok(renderSrc.includes('plotResilience'), '渲染层接入缺资产占位');
ok(renderSrc.includes('assetView'), '渲染层统一走 assetView');

const css = readText('demo/css/app.css');
ok(css.includes('.net-state'), '样式含网络状态位');
ok(css.includes('.net-degraded'), '样式含降级态');
ok(css.includes('.net-offline'), '样式含离线态');

const modSrc = readText('demo/js/plot-resilience.js');
ok(!/require\s*\(/.test(modSrc), '模块零 require 依赖');
ok(!/document\./.test(modSrc), '模块不碰 DOM');
ok(!/window\./.test(modSrc), '模块不读全局 window');

function signature(obj, prefix = '') {
  const out = [];
  if (Array.isArray(obj)) {
    if (obj.length <= 20 && obj.every((x) => typeof x !== 'object')) out.push(prefix + '=' + JSON.stringify(obj));
    else out.push(prefix + '[*]');
    return out;
  }
  if (obj && typeof obj === 'object') {
    for (const k of Object.keys(obj)) {
      out.push(prefix + k);
      out.push(...signature(obj[k], prefix + k + '.'));
    }
  }
  return out;
}

const BASELINE = readJson('test/contract-baseline.json');
for (const file of ['plot.schema.json', 'assets.registry.json']) {
  const current = new Set(signature(readJson(file)));
  const lost = (BASELINE.files[file] || []).filter((k) => !current.has(k));
  eq(lost.length, 0, file + ' 契约字段未删除');
}

const REG = readJson('assets.registry.json');
const regIds = new Set((REG.assets || []).map((a) => a.id));
const lostIds = (BASELINE.assetIds || []).filter((id) => !regIds.has(id));
eq(lostIds.length, 0, '资产注册表 id 未删除');

const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
ok(schema.required.includes('edges'), 'edges 仍是必填字段');
ok(!!schema.properties.history, '既有 history 字段仍在');
ok(!!schema.properties.doorplate, '既有 doorplate 字段仍在');
eq(schema.properties.edges.additionalProperties, false, 'edges 仍拒绝未知字段');
eq(schema.properties.doorplate.additionalProperties, false, 'doorplate 仍拒绝未知字段');

/* ── 汇总 ───────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
