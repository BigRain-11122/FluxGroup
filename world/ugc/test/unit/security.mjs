#!/usr/bin/env node
/**
 * 安全性测试（L1 unit）：把"输出闸 / 输入闸 / 部署面"变成可回归的断言
 *
 * 背景（UGC-THREAT-MODEL-v1 §2、§6）：玩家的资产名、地块编号、房间 id、留言正文
 * 全部是不可信输入；本地存档与导入 JSON 也是。这里测三件事：
 *   1. 输出闸：U.esc 真的转义；拼 HTML 的出口都用它
 *   2. 输入闸：原型链键不放行；io.apply 有字节/条数/坐标闸
 *   3. 部署面：无内联脚本、无 eval、无 onclick/onerror 属性（CSP 友好）
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const DEMO = path.join(ROOT, 'demo');
const read = (rel) => fs.readFileSync(path.join(DEMO, rel), 'utf8');

let pass = 0;
const failures = [];
const ok = (cond, msg) => { if (cond) pass++; else failures.push(msg); };

/* ── 载入浏览器侧模块（window 垫片，零依赖） ────────── */
global.window = global.window || {};
const require = createRequire(import.meta.url);
require(path.join(DEMO, 'js/core.js'));
require(path.join(DEMO, 'js/assets.js'));
const U = global.window.UGC;

/* ── 1. 输出闸 ──────────────────────────────────── */
const payloads = [
  '<img src=x onerror=alert(1)>',
  '"><script>alert(1)</script>',
  "' onmouseover='alert(1)",
  '</textarea><svg onload=alert(1)>',
  'javascript:alert(1)',
];
for (const p of payloads) {
  const out = U.esc(p);
  ok(!/[<>]/.test(out), `U.esc 没转掉尖括号：${p} → ${out}`);
  ok(!/["']/.test(out), `U.esc 没转掉引号：${p} → ${out}`);
}
ok(U.esc('a & b') === 'a &amp; b', 'U.esc 没处理 &');
ok(U.esc(null) === '' && U.esc(undefined) === '', 'U.esc 对 null/undefined 应返回空串');

const uiSrc = read('js/ui.js');
ok(/U\.esc\(a\.name\)/.test(uiSrc), '检查器标题没对资产名转义');
ok(/UI\.row = function[\s\S]{0,220}U\.esc\(v\)/.test(uiSrc), 'UI.row 没对值转义（所有字段-值行的唯一出口）');
ok(/U\.esc\(it\.msg\)/.test(uiSrc) && /U\.esc\(it\.code\)/.test(uiSrc), '机检行没转义（房间 id/门地址会带进来）');

/* ── 2. 输入闸：原型链 ─────────────────────────── */
ok(Object.getPrototypeOf(U.assetMap) === null, 'assetMap 不是无原型对象（assetMap["constructor"] 会被当成资产）');
for (const bad of ['constructor', '__proto__', 'toString', 'hasOwnProperty', 'valueOf']) {
  ok(U.hasAsset(bad) === false, `U.hasAsset('${bad}') 应拒绝原型链成员`);
}
ok(U.hasAsset('tree-01') === true, "U.hasAsset('tree-01') 应放行合法资产");
ok(U.hasAsset('../../etc/passwd') === false, 'U.hasAsset 应拒绝路径式 id');
ok(U.hasAsset('TREE-01') === false, 'U.hasAsset 应大小写敏感（资产 id 是小写约定）');

/* ── 3. 输入闸：导入路径 ───────────────────────── */
const ioSrc = read('js/io.js');
ok(/2 \* 1024 \* 1024/.test(ioSrc), 'io.apply 缺字节上限');
ok(/U\.MAX_ITEMS \* 4/.test(ioSrc), 'io.apply 缺条数上限');
ok(/Number\.isFinite/.test(ioSrc), 'io.apply 缺坐标有限性校验');
ok(/U\.hasAsset\(/.test(ioSrc), 'io.apply 没用 hasAsset 白名单');
ok(/U\.ROOM_RE\.test/.test(ioSrc), 'io.apply 没校验房间 id 形状');
ok(/U\.ID_RE\.test/.test(ioSrc), 'io.apply 没校验地块编号形状');

/* ── 4. 上传闸 ─────────────────────────────────── */
ok(/image\\\/\(png\|jpeg\|webp\)/.test(uiSrc) || /image\/(png\|jpeg\|webp)/.test(uiSrc), '上传没校验 MIME');
ok(/8 \* 1024 \* 1024/.test(uiSrc), '上传没限体积');
ok(/4e6|naturalWidth \* naturalHeight|naturalWidth \* \(img\.naturalHeight/.test(uiSrc), '上传没限像素');

/* ── 5. 部署面（CSP 友好性） ────────────────────── */
const html = read('index.html');
const inlineScript = [...html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>[\s\S]*?<\/script>/gi)];
ok(inlineScript.length === 0, `index.html 里有 ${inlineScript.length} 段内联脚本（CSP 会被挡）`);
ok(!/\son(click|error|load|mouseover)\s*=/i.test(html), 'index.html 里有内联事件属性（onclick/onerror 等）');

const jsFiles = fs.readdirSync(path.join(DEMO, 'js')).filter(f => f.endsWith('.js'));
const dangerous = [];
for (const f of jsFiles) {
  const src = fs.readFileSync(path.join(DEMO, 'js', f), 'utf8');
  // 允许 new Function 出现在无（例如无），一律标记，由人复核
  if (/\beval\s*\(/.test(src)) dangerous.push(f + ':eval');
  if (/new\s+Function\s*\(/.test(src)) dangerous.push(f + ':newFunction');
  if (/innerHTML\s*=\s*[^'"]*\$\{/.test(src) && !/U\.esc/.test(src)) dangerous.push(f + ':innerHTML-unchecked');
}
ok(dangerous.length === 0, `存在动态执行/未转义拼接：${dangerous.join(', ')}`);

/* ── 6. 导入入口可用（产品修复回归） ─────────────── */
ok(!/id="json"[^>]*readonly/.test(html), '#json 仍是 readonly —— "导入别人的地块"这条路是死的');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
