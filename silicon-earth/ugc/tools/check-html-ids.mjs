#!/usr/bin/env node
/**
 * DOM id 对账：index.html 里定义的 id 必须覆盖 js/*.js 引用的每个 id。
 *
 * 为什么需要：编辑器是零构建、22 个脚本按序加载、大量 getElementById。
 * 重排布局（改 index.html）时最容易漏掉某个 id，而浏览器只在运行时静默返回 null，
 * 表现为"按钮点了没反应"。这个脚本把这类错误提前到提交前。
 *
 * 用法：node tools/check-html-ids.mjs
 * 退出码：0 = 全对齐；1 = 有缺失 id
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const demo = path.resolve(here, '../demo');

// 运行时由 renderInspector() 动态注入的 id，不写在 index.html 里
const RUNTIME_IDS = new Set(['inspDup', 'inspDel', 'inspRoom']);

const html = fs.readFileSync(path.join(demo, 'index.html'), 'utf8');
const htmlIds = new Set([...html.matchAll(/\sid="([^"]+)"/g)].map(m => m[1]));

const used = new Map();
for (const f of fs.readdirSync(path.join(demo, 'js')).filter(f => f.endsWith('.js'))) {
  const src = fs.readFileSync(path.join(demo, 'js', f), 'utf8');
  for (const m of src.matchAll(/getElementById\(\s*['"]([^'"]+)['"]\s*\)/g)) {
    if (!used.has(m[1])) used.set(m[1], new Set());
    used.get(m[1]).add(f);
  }
}

const missing = [...used].filter(([id]) => !htmlIds.has(id) && !RUNTIME_IDS.has(id));
for (const [id, where] of missing) {
  console.error(`MISSING #${id}  ← ${[...where].join(',')}`);
}
console.log(`引用 id ${used.size} 个 · 缺失 ${missing.length}（动态注入白名单 ${RUNTIME_IDS.size}）`);
process.exit(missing.length ? 1 : 0);
