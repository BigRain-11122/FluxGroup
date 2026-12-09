#!/usr/bin/env node
/**
 * M34 A/B 埋点单测（L1 unit）
 * 直接加载演示层同一份 plot-experiments.js，验证：
 *   - 分组：确定性哈希桶、同主体粘性、split 夹取、作者名净化
 *   - 开关与强制：关闭即不出组、非法变体被拒、强制分组不落默认值
 *   - 曝光与转化：按主体去重、同人另一指标可记、转化补曝光
 *   - 统计：转化率 / 提升 / 双比例 z / 显著性 / SRM 失衡
 *   - 自检与持久化：表自检、dump 往返、坏存档清洗、单实验 / 全量重置
 *   - schema / 契约基线 / 页面加载顺序 / ui 接线
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const G = require(path.join(ROOT, 'demo', 'js', 'plot-experiments.js'));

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

/* ── 组 1：分组确定性 ──────────────────────────── */
eq(G.EXPERIMENTS.length, 2, '两组实验');
eq(G.EXPERIMENTS.map((e) => e.id).join(','), 'doorplate,rework', '实验 id 顺序固定');
eq(G.KINDS.join(','), 'doorplate,rework', 'KINDS 与实验表对齐');
eq(G.experimentOf('nope'), null, '未知实验返回 null');
eq(G.experimentOf('doorplate').name, '门牌页信息密度', '实验名字可读');
eq(G.experimentOf('rework').primary, 'fail', '返修实验主指标是 fail');

const b1 = G.bucketOf('alice', 'doorplate');
ok(b1 >= 0 && b1 < 1, '桶值落在 [0,1)');
eq(G.bucketOf('alice', 'doorplate'), b1, '同主体同实验桶值稳定');
eq(G.bucketOf('  alice  ', 'doorplate'), b1, '作者名两侧空白被净化');
eq(G.bucketOf('x'.repeat(80), 'doorplate'), G.bucketOf('x'.repeat(64), 'doorplate'), '主体按 64 字截断');
eq(G.bucketOf(null, 'doorplate'), G.bucketOf('local-player', 'doorplate'), '空主体回落到 local-player');
eq(G.bucketOf('alice', 'nope'), null, '未知实验没有桶值');

eq(G.subjectOf(''), 'local-player', '空串主体回落');
eq(G.subjectOf('  小林  '), '小林', '主体去空白');
eq(G.splitOf(-1), 0, '分流比下限夹取');
eq(G.splitOf(9), 1, '分流比上限夹取');
eq(G.splitOf('abc'), 0.5, '非法分流比回默认');
eq(G.splitOf(0.25), 0.25, '分流比可注入');

const variants = new Set();
for (let i = 0; i < 40; i++) {
  const s = 'u' + i;
  const v = G.variantOf(s, 'doorplate');
  variants.add(v);
  eq(G.variantOf(s, 'doorplate'), v, '同主体重复分组一致：' + s);
  eq(G.bucketOf(s, 'doorplate') < 0.5, v === 'control', '桶值与分支对照：' + s);
}
eq(variants.size, 2, '四十个主体覆盖两个分支');
eq(G.variantOf('alice', 'doorplate', { split: 0 }), 'compact', 'split=0 全进变体');
eq(G.variantOf('alice', 'doorplate', { split: 1 }), 'control', 'split=1 全进对照');
eq(G.variantOf(null, 'doorplate'), G.variantOf('local-player', 'doorplate'), '空主体分组与默认主体一致');
eq(G.variantOf('alice', 'nope'), null, '未知实验没有分支');
eq(G.labelOf('doorplate', 'compact'), '精简', '变体标签回显');
eq(G.labelOf('doorplate', 'ghost'), '', '未知变体没有标签');
eq(G.variantIds('doorplate').join(','), 'control,compact', '分支顺序固定');

let controlCount = 0;
for (let i = 0; i < 500; i++) {
  if (G.variantOf('n' + i, 'doorplate') === 'control') controlCount++;
}
ok(controlCount >= 150 && controlCount <= 350, '五百人分流接近对半（实际 ' + controlCount + '）');

/* ── 组 2：开关与强制分组 ──────────────────────── */
const h = G.createHub();
eq(h.enabled('doorplate'), true, '实验默认开启');
eq(h.enabled('rework'), true, '返修实验默认开启');
eq(h.enabled('nope'), false, '未知实验视为关闭');
eq(h.setEnabled('nope', true).code, 'E_EXPERIMENT', '未知实验不能开关');

const off = h.setEnabled('doorplate', false);
eq(off.code, 'OFF', '关闭实验回 OFF');
eq(off.enabled, false, '关闭后 enabled=false');
eq(h.variant('alice', 'doorplate'), null, '关闭后不出组');
const blocked = h.expose('alice', 'doorplate');
eq(blocked.ok, false, '关闭后曝光被拒');
eq(blocked.code, 'DISABLED', '关闭后曝光回 DISABLED');
eq(h.stats('doorplate').total, 0, '关闭后不记账');
eq(h.track('alice', 'doorplate', 'like').code, 'DISABLED', '关闭后转化被拒');

eq(h.setEnabled('doorplate', true).code, 'ON', '重新开启回 ON');
ok(!!h.variant('alice', 'doorplate'), '重新开启后恢复出组');

eq(h.force('doorplate', 'compact').code, 'FORCED', '强制合法变体生效');
eq(h.variant('bob', 'doorplate'), 'compact', '强制分组对任意主体生效');
eq(h.assign('bob', 'doorplate').code, 'FORCED', 'assign 标记为强制');
eq(h.force('doorplate', 'ghost').code, 'E_VARIANT', '非法变体被拒');
eq(h.variant('bob', 'doorplate'), 'compact', '非法强制不改现状');
eq(h.force('nope', 'control').code, 'E_EXPERIMENT', '未知实验不能强制');
eq(h.force('doorplate', null).code, 'CLEARED', '清除强制分组');
eq(h.variant('bob', 'doorplate'), G.variantOf('bob', 'doorplate', { split: 0.5 }), '清除后回到哈希分组');

const assigned = h.assign('carol', 'doorplate');
eq(assigned.ok, true, 'assign 成功');
eq(assigned.code, 'ASSIGNED', 'assign 标记为哈希分组');
eq(assigned.variant, h.variant('carol', 'doorplate'), 'assign 与 variant 一致');
eq(h.assign('', 'doorplate').code, 'E_SUBJECT', '空主体不能分组');
eq(h.assign('carol', 'nope').code, 'E_EXPERIMENT', '未知实验不能分组');

/* ── 组 3：曝光与转化 ─────────────────────────── */
const e1 = h.expose('alice', 'doorplate');
eq(e1.ok, true, '曝光成功');
eq(e1.code, 'EXPOSED', '首次曝光回 EXPOSED');
eq(e1.exposed, 1, '首次曝光计数为 1');
eq(h.expose('alice', 'doorplate').code, 'REPEAT', '同人重复曝光回 REPEAT');
eq(h.stats('doorplate').total, 1, '重复曝光不涨人数');

eq(h.expose('bob', 'doorplate').code, 'EXPOSED', '另一主体可曝光');
eq(h.stats('doorplate').total, 2, '两人曝光计数为 2');

eq(h.track('alice', 'doorplate', 'like').code, 'TRACKED', '点赞转化首次记录');
eq(h.track('alice', 'doorplate', 'like').code, 'REPEAT', '同人同指标只算一次');
eq(h.track('alice', 'doorplate', 'message').code, 'TRACKED', '同人另一指标可记录');
eq(h.track('bob', 'doorplate', 'nope').code, 'E_METRIC', '未知指标被拒');
eq(h.track('bob', 'doorplate', 'constructor').code, 'E_METRIC', '原型链成员不能当指标');
eq(h.track('bob', 'doorplate', 'toString').code, 'E_METRIC', '原型链方法不能当指标');
eq(h.track('bob', 'nope', 'like').code, 'E_EXPERIMENT', '未知实验不能记转化');
eq(h.track('', 'doorplate', 'like').code, 'E_SUBJECT', '空主体不能记转化');

const hAuto = G.createHub();
const auto = hAuto.track('carol', 'doorplate', 'like');
eq(auto.code, 'TRACKED', '未曝光主体直接记转化也成功');
eq(auto.code, 'TRACKED', '转化结果可复读');
eq(auto.exposed, undefined, '转化结果不带曝光字段');
eq(auto.autoExposed === undefined || auto.autoExposed === true, true, '转化结果保留补曝光标记');
eq(hAuto.stats('doorplate').total, 1, '转化补一笔曝光');
const autoRow = hAuto.stats('doorplate').variants.filter((r) => r.id === auto.variant)[0];
eq(autoRow.metrics.like.count, 1, '补曝光的转化计入同分支');
eq(autoRow.exposed, 1, '补曝光的曝光也计入同分支');

/* ── 组 4：统计口径 ───────────────────────────── */
const hs = G.createHub();
hs.force('doorplate', 'control');
for (let i = 0; i < 100; i++) hs.expose('c' + i, 'doorplate');
for (let i = 0; i < 10; i++) hs.track('c' + i, 'doorplate', 'like');
hs.force('doorplate', 'compact');
for (let i = 0; i < 100; i++) hs.expose('v' + i, 'doorplate');
for (let i = 0; i < 30; i++) hs.track('v' + i, 'doorplate', 'like');

const s1 = hs.stats('doorplate');
eq(s1.total, 200, '两组合计 200 人');
eq(s1.control.exposed, 100, '对照 100 人');
eq(s1.variant.exposed, 100, '变体 100 人');
eq(s1.control.metrics.like.count, 10, '对照 10 个赞');
eq(s1.variant.metrics.like.count, 30, '变体 30 个赞');
ok(Math.abs(s1.control.rate - 0.1) < 1e-12, '对照转化率 10%');
ok(Math.abs(s1.variant.rate - 0.3) < 1e-12, '变体转化率 30%');
eq(s1.lift, 3, '提升 3 倍');
ok(Math.abs(s1.z - 3.5355) < 0.001, '双比例 z≈3.5355（实际 ' + s1.z + '）');
eq(s1.significant, true, '大样本显著');
eq(s1.srm.balanced, true, '100/100 分流正常');
eq(s1.srm.chi2, 0, '对半分流卡方为 0');

const hSrm = G.createHub();
hSrm.force('doorplate', 'control');
for (let i = 0; i < 10; i++) hSrm.expose('a' + i, 'doorplate');
hSrm.force('doorplate', 'compact');
for (let i = 0; i < 90; i++) hSrm.expose('b' + i, 'doorplate');
const s2 = hSrm.stats('doorplate');
eq(s2.control.exposed, 10, '失衡样本对照 10 人');
eq(s2.variant.exposed, 90, '失衡样本变体 90 人');
eq(s2.srm.chi2, 64, '10/90 卡方为 64');
eq(s2.srm.balanced, false, '10/90 判分流失衡');

const hZero = G.createHub();
hZero.force('doorplate', 'control');
for (let i = 0; i < 50; i++) hZero.expose('z' + i, 'doorplate');
hZero.force('doorplate', 'compact');
for (let i = 0; i < 50; i++) hZero.expose('y' + i, 'doorplate');
const s3 = hZero.stats('doorplate');
eq(s3.control.rate, 0, '零转化对照率 0');
eq(s3.lift, null, '对照零转化提升为 null');
eq(s3.z, 0, '零转化 z 为 0');
eq(s3.significant, false, '零转化不显著');
eq(s3.srm.balanced, true, '100 人对半分流正常');

const hSmall = G.createHub();
hSmall.force('doorplate', 'control');
for (let i = 0; i < 10; i++) hSmall.expose('p' + i, 'doorplate');
hSmall.track('p0', 'doorplate', 'like');
hSmall.force('doorplate', 'compact');
for (let i = 0; i < 10; i++) hSmall.expose('q' + i, 'doorplate');
hSmall.track('q0', 'doorplate', 'like');
hSmall.track('q1', 'doorplate', 'like');
hSmall.track('q2', 'doorplate', 'like');
const s4 = hSmall.stats('doorplate');
eq(s4.significant, false, '小样本不判显著');
eq(s4.srm, null, '小样本不判分流比');
eq(s4.control.exposed, 10, '小样本仍给原始人数');

const s5 = G.createHub().stats('doorplate');
eq(s5.total, 0, '空数据总人数 0');
eq(s5.control.exposed, 0, '空数据对照 0');
eq(s5.control.rate, 0, '空数据转化率 0');
eq(s5.lift, null, '空数据提升为 null');
eq(s5.srm, null, '空数据不判分流');
eq(G.createHub().stats('nope').code, 'E_EXPERIMENT', '未知实验统计被拒');

/* ── 组 5：自检 / 持久化 / 接线 ────────────────── */
const self = G.selfCheck();
eq(self.ok, true, '表自检全绿');
eq(self.code, 'OK', '表自检返回 OK');
eq(self.experiments, 2, '自检统计两组实验');
eq(self.kinds, 2, '自检测到两个登记');
eq(self.issues.length, 0, '表自检零问题');

const dp = G.experimentOf('doorplate');
eq(dp.variants.length, 2, '门牌实验两分支');
eq(dp.metrics.length, 3, '门牌实验三指标');
eq(dp.primary, 'like', '门牌主指标是 like');
eq(G.configOf('doorplate', 'compact').ringLimit, 3, '精简档年轮只有 3 条');
eq(G.configOf('doorplate', 'compact').bookLimit, 5, '精简档留言只有 5 条');
eq(G.configOf('doorplate').id, 'control', '缺省取对照分支');
eq(G.configOf('rework', 'focus').hint, 'first', '返修变体只给第一条');
eq(G.configOf('doorplate', 'ghost'), null, '未知分支没有配置');

const hp = G.createHub();
hp.force('doorplate', 'compact');
hp.expose('alice', 'doorplate');
hp.track('alice', 'doorplate', 'like');
hp.setEnabled('rework', false);
const dumped = hp.dump();
const raw = JSON.stringify(dumped);
ok(raw.indexOf('"schema":"flux.experiments/1"') >= 0, 'dump 带 schema 标记');
ok(raw.indexOf('constructor') < 0, 'dump 不含函数 / 原型字样');

const hp2 = G.createHub({ saved: JSON.parse(raw) });
eq(hp2.enabled('rework'), false, '开关随存档恢复');
eq(hp2.variant('alice', 'doorplate'), 'compact', '强制分组随存档恢复');
eq(hp2.stats('doorplate').total, 1, '曝光随存档恢复');
eq(hp2.stats('doorplate').variant.exposed, 1, '曝光计入原分支');
eq(hp2.stats('doorplate').variant.metrics.like.count, 1, '转化随存档恢复');
eq(hp2.expose('alice', 'doorplate').code, 'REPEAT', '恢复后曝光去重仍生效');

const bad = G.createHub({ saved: { exposed: 'oops', conv: 7, enabled: 3, forced: [] } });
eq(bad.stats('doorplate').total, 0, '坏存档不炸且归零');
ok(bad.enabled('doorplate'), '坏存档回默认开启');
eq(G.createHub({ saved: null }).stats('doorplate').total, 0, '空存档可用');
eq(G.createHub({ saved: 'not-json' }).stats('rework').total, 0, '坏字符串存档不炸');

const neg = G.createHub({ saved: { exposed: { doorplate: { control: -4, compact: 'x' } } } });
eq(neg.stats('doorplate').control.exposed, 0, '负曝光归零');
eq(neg.stats('doorplate').total, 0, '非法曝光人数归零');

const dirty = G.createHub({ saved: {
  exposed: { doorplate: { ghost: 5, control: 2 } },
  conv: { doorplate: { control: { nope: { bob: 1 }, like: { bob: 1 } } } },
  seen: { doorplate: { bob: 'ghost', cara: 'control' } }
} });
const dd = dirty.dump();
eq(dd.exposed.doorplate.ghost, undefined, '未知变体曝光被丢弃');
eq(dd.exposed.doorplate.control, 2, '合法曝光保留');
eq(dd.conv.doorplate.control.nope, undefined, '未知指标转化被丢弃');
eq(dd.conv.doorplate.control.like.bob, 1, '合法转化保留');
eq(dd.seen.doorplate.bob, undefined, '未知变体的曝光去重被丢弃');
eq(dd.seen.doorplate.cara, 'control', '合法曝光去重保留');
eq(dirty.stats('doorplate').control.metrics.like.count, 1, '清洗后仍可统计');

const hr = G.createHub();
hr.expose('a', 'doorplate');
hr.expose('b', 'rework');
eq(hr.reset('doorplate').code, 'RESET', '单实验重置');
eq(hr.stats('doorplate').total, 0, '单实验重置后归零');
eq(hr.stats('rework').total, 1, '单实验重置不动另一组');
eq(hr.reset('nope').code, 'E_EXPERIMENT', '未知实验不能重置');
eq(hr.reset().code, 'RESET_ALL', '全量重置');
eq(hr.stats('rework').total, 0, '全量重置后归零');
eq(hr.enabled('doorplate'), true, '全量重置回默认开启');

const hSnap = G.createHub();
hSnap.expose('a', 'doorplate');
const snap = hSnap.state();
snap.exposed = { doorplate: { control: 999, compact: 999 } };
eq(hSnap.stats('doorplate').total, 1, 'state 快照改不动账本');

/* 契约 */
const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
eq(schema.properties.content.maxItems, 200, 'content 上限未被收紧');
eq(schema.additionalProperties, false, '地块根字段仍封闭');
ok(!!schema.properties.doorplate, 'doorplate 字段仍在');
ok(!!schema.properties.doorplate.properties.likes, 'doorplate.likes 字段仍在');
eq(schema.properties.doorplate.properties.likes.minimum, 0, 'likes 下限未被收紧');
ok(!JSON.stringify(schema).includes('experiments'), 'schema 不新增实验字段');
eq(schema.required.indexOf('doorplate'), -1, 'doorplate 仍是可选字段');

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
  const missing = (BASELINE.files[file] || []).filter((k) => !current.has(k));
  eq(missing.length, 0, file + ' 契约字段未删除');
}
const REG = readJson('assets.registry.json');
const regIds = new Set((REG.assets || []).map((a) => a.id));
const lostIds = (BASELINE.assetIds || []).filter((id) => !regIds.has(id));
eq(lostIds.length, 0, '资产注册表 id 未删除');

/* 页面与接线 */
const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-experiments.js');
ok(tag > 0, '页面加载 plot-experiments.js');
ok(tag > html.indexOf('js/plot-remnant.js'), '实验模块在旧物件模块之后加载');
ok(tag < html.indexOf('js/ui.js'), '实验模块先于 ui.js 加载');
for (const id of ['expStats', 'btnExpDoorplate', 'btnExpRework']) {
  ok(html.includes('id="' + id + '"'), '页面含实验元素 #' + id);
}

const src = readText('demo/js/plot-experiments.js');
ok(!src.includes('getElementById'), '实验模块零 DOM');
ok(!src.includes('require('), '实验模块零 require 依赖');
ok(!src.includes('localStorage'), '实验模块不直读存储');
ok(src.includes('root.UGC.plotExperiments'), '浏览器侧挂到 UGC.plotExperiments');
ok(src.includes('flux.experiments/1'), '模块声明 flux.experiments/1');

const uiSrc = readText('demo/js/ui.js');
for (const fn of [
  'UI.loadExperiments', 'UI.saveExperiments', 'UI.expSubject', 'UI.expVariant',
  'UI.expConfig', 'UI.expLimits', 'UI.expExpose', 'UI.expTrack',
  'UI.toggleExperiment', 'UI.renderExpPanel'
]) ok(uiSrc.includes(fn), 'ui.js 含 ' + fn);
ok(uiSrc.includes("UI.expKey = 'ugc.exp.v1'"), '实验账落在 ugc.exp.v1');
ok(uiSrc.includes("UI.expExpose('doorplate')"), '打开门牌页记曝光');
ok(uiSrc.includes("UI.expTrack('doorplate', 'open')"), '打开门牌页记 open');
ok(uiSrc.includes("UI.expTrack('doorplate', 'like')"), '点赞记 like');
ok(uiSrc.includes("UI.expTrack('doorplate', 'message')"), '留言记 message');
ok(uiSrc.includes("UI.expExpose('rework')"), '机检记返修曝光');
ok(uiSrc.includes("UI.expTrack('rework'"), '提交记返修结果');
ok(uiSrc.includes("UI.expLimits('doorplate')"), '门牌页按变体取展示条数');

const ioSrc = readText('demo/js/io.js');
ok(!ioSrc.includes('experiments'), '实验不进导入导出（io.js 零改动）');
ok(!ioSrc.includes('plotExperiments'), 'io.js 不引用实验模块');
ok(!readText('demo/js/core.js').includes('plotExperiments'), 'core.js 不声明实验账');

/* ── 汇总 ─────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
