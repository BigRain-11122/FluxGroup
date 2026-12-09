#!/usr/bin/env node
/**
 * M24 无障碍基础单测（L1 unit）
 * 直接加载演示层同一份 plot-a11y.js，验证：
 *   - 对比度：颜色解析 / WCAG 相对亮度 / 阈值分级 / 主题色审计
 *   - 键盘：焦点序列、前后走位与循环、Home / End、模态框 Tab 锁
 *   - ARIA：tab / tablist / dialog / live / canvas 属性
 *   - 自检 A100..A105、页面接线、schema 与资产注册表契约未破坏
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const DIR = path.join(ROOT, 'demo', 'js');

const A = require(path.join(DIR, 'plot-a11y.js'));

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

/* ── 组 1：对比度 ─────────────────────────────── */
const c1 = A.parseColor('#0b0f14');
eq(c1.r, 11, '解析六位 hex 的 R');
eq(c1.g, 15, '解析六位 hex 的 G');
eq(c1.b, 20, '解析六位 hex 的 B');
eq(c1.a, 1, '不透明 hex 的 alpha = 1');

const c2 = A.parseColor('#abc');
eq(c2.r, 170, '三位 hex 展开 R');
eq(c2.g, 187, '三位 hex 展开 G');
eq(c2.b, 204, '三位 hex 展开 B');

const c3 = A.parseColor('rgb(1, 2, 3)');
eq(c3.r, 1, '解析 rgb() 的 R');
eq(c3.b, 3, '解析 rgb() 的 B');
eq(A.parseColor('rgba(255,255,255,0.5)').a, 0.5, '解析 rgba() 的 alpha');
eq(A.parseColor('rgb(100%, 0%, 50%)').r, 255, '解析百分数 rgb');
eq(A.parseColor('nope'), null, '非法颜色返回 null');
eq(A.parseColor('#12345'), null, '五位 hex 返回 null');
eq(A.parseColor(null), null, 'null 返回 null');

eq(A.contrast('#000000', '#ffffff'), 21, '黑白对比度 = 21');
eq(A.contrast('#ffffff', '#000000'), 21, '对比度与前后顺序无关');
const gray = A.contrast('#777777', '#ffffff');
ok(gray > 4.4 && gray < 4.6, '中灰对白约 4.48');
eq(A.contrast('rgba(0,0,0,0)', '#000000'), 1, '全透明前景等于底色');
eq(A.contrast('bad', '#ffffff'), null, '无法解析的配色返回 null');

const w1 = A.wcag(4.5, 'normal');
eq(w1.ok, true, '正文 4.5 过 AA');
eq(w1.level, 'AA', '正文 4.5 记 AA');
eq(A.wcag(7, 'normal').level, 'AAA', '正文 7 记 AAA');
eq(A.wcag(3, 'large').ok, true, '大字 3 过 AA');
eq(A.wcag(2.99, 'large').ok, false, '大字 2.99 不过');
eq(A.wcag(3, 'ui').ok, true, 'UI 边界 3 过 AA');
eq(A.wcag(3, 'ui').level, 'AA', 'UI 边界只记 AA');
eq(A.wcag(4.6, 'ui').ok, true, 'UI 边界 4.6 也过');

const theme = A.auditTheme();
eq(theme.ok, true, '主题色审计全过');
eq(theme.total, 10, '主题色共 10 组');
eq(theme.failed.length, 0, '主题色没有失败项');
ok(theme.min >= 3.9, '主题色最低对比度 ≥ 3.9');
ok(A.contrast('#7f8e9f', '#121821') >= 4.5, '次要文字对面板 ≥ 4.5');
ok(A.contrast('#33939a', '#121821') >= 3, '强调边对面板 ≥ 3');
eq(A.TOKENS.acc2, '#33939a', '强调边界色与 CSS 同步');

const badPair = A.auditPairs([{ name: '灰字白底', fg: '#777777', bg: '#ffffff', size: 'normal' }]);
eq(badPair.ok, false, '灰字白底不过审');
eq(badPair.failed[0].code, 'A101', '正文不足记 A101');
ok(badPair.failed[0].ratio < 4.5, '失败项带实际比值');

const badColor = A.auditPairs([{ name: '坏色', fg: 'nope', bg: '#ffffff' }]);
eq(badColor.failed[0].code, 'A100', '坏颜色记 A100');
eq(A.auditPairs(null).total, 0, '空审计表返回 0 组');
eq(A.auditPairs(null).ok, true, '空审计表不算失败');

const largeFail = A.auditPairs([{ name: '大字', fg: '#aaaaaa', bg: '#ffffff', size: 'large' }]);
eq(largeFail.failed[0].code, 'A102', '大字不足记 A102');
const uiFail = A.auditPairs([{ name: '边界', fg: '#bbbbbb', bg: '#ffffff', size: 'ui' }]);
eq(uiFail.failed[0].code, 'A102', 'UI 边界不足记 A102');

/* ── 组 2：焦点顺序 / 走位 / 模态锁 ────────────── */
const items = [
  { id: 'a', order: 2 },
  { id: 'b', order: 0 },
  { id: 'c', order: 1, disabled: true },
  { id: 'd', order: 3, hidden: true },
  { id: 'e', order: 4, tabindex: -1 },
  { id: 'f', order: 5 }
];
eq(A.focusables(items).join(','), 'b,a,f', '焦点序列过滤禁用 / 隐藏 / tabindex=-1 并按 order 排序');
eq(A.focusables(null).length, 0, '非数组返回空序列');
eq(A.focusables([{ id: '' }]).length, 0, '空 id 不进序列');
eq(A.focusables([{ id: 'x', tabindex: 0 }, { id: 'y' }]).join(','), 'x,y', '缺省 tabindex 视为 0');

eq(A.nextFocus(items, 'b', 1).to, 'a', '向后走位');
eq(A.nextFocus(items, 'f', 1).to, 'b', '向后越界回到第一个');
eq(A.nextFocus(items, 'f', 1).wrapped, true, '越界标记 wrapped');
eq(A.nextFocus(items, 'b', -1).to, 'f', '向前越界回到最后一个');
eq(A.nextFocus(items, 'zzz', 1).to, 'b', '当前不在表里时落到第一个');
eq(A.nextFocus(items, 'zzz', -1).to, 'f', '当前不在表里时反向落到最后一个');
eq(A.focusAt(items, 'last').to, 'f', 'focusAt last');
eq(A.focusAt(items, 'first').to, 'b', 'focusAt first');
eq(A.nextFocus([], 'a', 1).code, 'E_EMPTY', '空序列走位返回 E_EMPTY');

const trapFwd = A.trapFocus(items, 'f', false);
eq(trapFwd.to, 'b', 'Tab 从最后回到第一个');
eq(trapFwd.wrapped, true, 'Tab 循环标记 wrapped');
eq(trapFwd.code, 'TRAPPED', '焦点锁返回 TRAPPED');
const trapBack = A.trapFocus(items, 'b', true);
eq(trapBack.to, 'f', 'Shift+Tab 从第一个回到最后');
eq(A.trapFocus(items, 'a', false).to, 'f', '中间项正常前进');
eq(A.trapFocus([], 'a', false).code, 'E_EMPTY', '空模态框返回 E_EMPTY');

const rov = A.roving(items, 'a');
eq(rov.active, 'a', 'roving 活动项');
eq(rov.map.a, 0, '活动项 tabindex=0');
eq(rov.map.b, -1, '非活动项 tabindex=-1');
eq(A.roving(items, 'nope').active, 'b', 'roving 找不到当前项时取第一个');
eq(A.roving([], '').ok, false, '空表 roving 失败');

/* ── 组 3：键盘意图 / ARIA ─────────────────────── */
eq(A.moveFocus(items, 'b', 'ArrowRight').to, 'a', 'ArrowRight 向后');
eq(A.moveFocus(items, 'b', 'ArrowLeft').to, 'f', 'ArrowLeft 向前');
eq(A.moveFocus(items, 'a', 'Home').to, 'b', 'Home 到第一个');
eq(A.moveFocus(items, 'a', 'End').to, 'f', 'End 到最后一个');
eq(A.moveFocus(items, 'b', 'ArrowDown').handled, false, '横向模式不接管上下键');
eq(A.moveFocus(items, 'b', 'ArrowDown', { orientation: 'vertical' }).to, 'a', '纵向模式接管下键');
eq(A.moveFocus(items, 'b', 'x').handled, false, '无关按键不接管');

const tabOn = A.ariaTab(true);
eq(tabOn.role, 'tab', 'tab 角色');
eq(tabOn['aria-selected'], 'true', '选中 tab aria-selected=true');
eq(tabOn.tabindex, '0', '选中 tab tabindex=0');
const tabOff = A.ariaTab(false);
eq(tabOff['aria-selected'], 'false', '未选中 tab aria-selected=false');
eq(tabOff.tabindex, '-1', '未选中 tab tabindex=-1');

const tl = A.ariaTablist();
eq(tl.role, 'tablist', 'tablist 角色');
eq(tl['aria-label'], '模块页', 'tablist 默认标签');
eq(A.ariaTablist('主导航')['aria-label'], '主导航', 'tablist 自定义标签');

const dlg = A.ariaDialog('vpTitle');
eq(dlg.role, 'dialog', 'dialog 角色');
eq(dlg['aria-modal'], 'true', 'dialog 默认 aria-modal=true');
eq(dlg['aria-labelledby'], 'vpTitle', 'dialog 关联标题');
eq(A.ariaDialog('', false)['aria-modal'], 'false', '可显式关闭 aria-modal');
ok(!('aria-labelledby' in A.ariaDialog('')), '空标题不写 aria-labelledby');

const live = A.ariaLive();
eq(live.role, 'status', 'live region 角色');
eq(live['aria-live'], 'polite', '默认 polite');
eq(live['aria-atomic'], 'true', '整体播报');
eq(A.ariaLive('assertive')['aria-live'], 'assertive', '可切换 assertive');

const cv = A.ariaCanvas('地块画布');
eq(cv.role, 'img', 'canvas 角色');
eq(cv['aria-label'], '地块画布', 'canvas 标签');
eq(cv.tabindex, undefined, 'canvas 不强行进 Tab 序列');

/* ── 组 4：自检 / 页面接线 / 契约 ─────────────── */
eq(A.validate({ pairs: A.THEME_PAIRS }).ok, true, '主题色自检通过');
eq(A.validate({ pairs: [{ name: '灰', fg: '#777', bg: '#fff' }] }).issues[0].code,
  'A101', '自检正文不足 → A101');
eq(A.validate({ pairs: [{ name: '坏', fg: 'x', bg: '#fff' }] }).issues[0].code,
  'A100', '自检坏颜色 → A100');
eq(A.validate({ items: [] }).issues[0].code, 'A103', '空焦点序列 → A103');
eq(A.validate({ items: [{ id: 'a' }, { id: 'a' }] }).issues[0].code,
  'A103', '重复焦点 → A103');
eq(A.validate({ tabs: [{ selected: true, tabindex: 0 }, { selected: false, tabindex: -1 }] }).ok,
  true, '规范 tablist 自检通过');
eq(A.validate({ tabs: [{ selected: true, tabindex: 0 }, { selected: true, tabindex: 0 }] })
  .issues[0].code, 'A104', '多个选中项 → A104');
eq(A.validate({ dialogs: [{ modal: true, label: '标题' }] }).ok, true, '规范 dialog 自检通过');
eq(A.validate({ dialogs: [{ modal: true }] }).issues[0].code, 'A105', '缺标题 → A105');
eq(A.validate({ dialogs: [{ modal: false, label: '标题' }] }).issues[0].code,
  'A105', '非模态 → A105');
eq(A.validate({ dialogs: [{ 'aria-modal': 'true', 'aria-labelledby': 'vpTitle' }] }).ok,
  true, 'ARIA 字符串形式也认');

ok(A.report().includes('正文 / 页底'), '报告列出主题色对');
ok(A.report().includes('强调边 / 面板'), '报告列出 UI 边界对');
ok(A.summary().includes('全过'), '摘要写明全过');
ok(A.summary([{ name: 'x', fg: '#777', bg: '#fff' }]).includes('不足'), '摘要写明不足');

const html = readText('demo/index.html');
const uiSrc = readText('demo/js/ui.js');
const css = readText('demo/css/app.css');
const modSrc = readText('demo/js/plot-a11y.js');

const loadAt = html.indexOf('js/plot-a11y.js');
ok(loadAt > 0, '页面加载 plot-a11y.js');
ok(loadAt > html.indexOf('js/core.js'), '无障碍模块在 core.js 之后加载');
ok(loadAt < html.indexOf('js/ui.js'), '无障碍模块先于 ui.js 加载');
eq((html.match(/role="tab"/g) || []).length, 7, '页面有 7 个 tab');
eq((html.match(/role="tabpanel"/g) || []).length, 7, '页面有 7 个 tabpanel');
eq((html.match(/aria-selected="true"/g) || []).length, 1, '初始只有一个 tab 选中');
eq((html.match(/aria-controls="page-/g) || []).length, 7, '每个 tab 关联一个页面');
for (const id of ['tab-plot', 'tab-room', 'tab-door', 'tab-orders', 'tab-rings',
  'tab-discover', 'tab-mine', 'page-plot', 'page-room', 'page-door', 'page-orders',
  'page-rings', 'page-discover', 'page-mine']) {
  ok(html.includes('id="' + id + '"'), '页面含无障碍 id ' + id);
}
ok(html.includes('role="status" aria-live="polite"'), 'toast 是 live region');
ok(/class="vp-card"[^>]*tabindex="-1"/.test(html), '访客页可被脚本聚焦');
ok(/class="mp-card"[^>]*tabindex="-1"/.test(html), '手机页可被脚本聚焦');
ok(html.includes('role="img" aria-label="地块画布'), '地块画布有可读标签');

for (const name of ['UI.bindA11y', 'UI.enterModal', 'UI.exitModal', 'UI.trapModalFocus',
  'UI.a11yTabItems', 'UI.onTabKey']) {
  ok(uiSrc.includes(name), 'UI 有无障碍入口 ' + name);
}
ok(uiSrc.includes('U.plotA11y'), 'UI 调用 plotA11y 模块');
ok(uiSrc.includes("b.setAttribute('aria-selected'"), 'setTab 同步 aria-selected');
ok(uiSrc.includes('moveFocus(UI.a11yTabItems()'), 'tab 键盘走位接模块');
ok(uiSrc.includes('UI.enterModal(page)'), '模态框打开时进入焦点锁');

ok(css.includes('--acc2:#33939a'), 'CSS 强调边界色与主题表同步');
ok(css.includes('[tabindex]:focus-visible'), 'CSS 覆盖 tabindex 焦点环');
ok(css.includes('prefers-contrast:more'), 'CSS 支持增强对比偏好');
ok(css.includes('prefers-reduced-motion:reduce'), 'CSS 支持减少动效偏好');
ok(css.includes('.sr-only'), 'CSS 提供读屏专用文本类');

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
  const missing = (BASELINE.files[file] || []).filter((k) => !current.has(k));
  eq(missing.length, 0, file + ' 契约字段未删除');
}
const REG = readJson('assets.registry.json');
const regIds = new Set((REG.assets || []).map((a) => a.id));
const lostIds = (BASELINE.assetIds || []).filter((id) => !regIds.has(id));
eq(lostIds.length, 0, '资产注册表 id 未删除');

const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
ok(!!schema.properties.history, '既有 history 字段仍在');
ok(!!schema.properties.doorplate, '既有 doorplate 字段仍在');

/* ── 汇总 ─────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
