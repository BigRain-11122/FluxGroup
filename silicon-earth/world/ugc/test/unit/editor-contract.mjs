#!/usr/bin/env node
/**
 * 口径一致性回归：机检的"等级枚举"必须两端同名。
 *
 * 事故：编辑器机检汇总按 lvl === 'error' 统计，而 rules.js 实际发的是 'err'，
 * 于是"门被家具挡住"这种硬错误也被显示成「通过」——而且因为编辑器 UI 没有行为测试，
 * 这个口径错位活了很久才被评审抓出来。
 *
 * 这条测试不测 DOM，只锁住"两端用同一个词"这个契约：
 *   1. rules.js 只能发 'err' / 'warn' / 'info'
 *   2. ui.js 的汇总统计必须同时认 'err' 与 'error'（校验服务走 'error'）
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const demo = path.resolve(here, '../../demo/js');
const rulesSrc = fs.readFileSync(path.join(demo, 'rules.js'), 'utf8');
const uiSrc = fs.readFileSync(path.join(demo, 'ui.js'), 'utf8');

test('rules.js 的等级枚举是 ok/err/warn/info（不是 error）', () => {
  const levels = new Set([...rulesSrc.matchAll(/lvl:\s*'([a-z]+)'/g)].map(m => m[1]));
  assert.ok(levels.size > 0, '没扫到任何 lvl 字面量，说明写法变了，测试需要更新');
  for (const lvl of levels) {
    // 'ok' = 通过结论行，UI 侧已过滤掉，避免与汇总行重复
    assert.ok(['ok', 'err', 'warn', 'info'].includes(lvl), `rules.js 出现了未预期的等级 '${lvl}'`);
  }
});

test('ui.js 的机检汇总同时认 err 与 error', () => {
  const hits = [...uiSrc.matchAll(/x\.lvl === 'error' \|\| x\.lvl === 'err'/g)];
  assert.ok(hits.length >= 2, `汇总过滤应有两处（地块 + 小屋）都兼容两种写法，实际 ${hits.length} 处`);
});

test('ui.js 拼 HTML 的玩家可控字段走 U.esc', () => {
  // 资产名进检查器必须转义；未转义即为 XSS 回归
  assert.ok(/U\.esc\(a\.name\)/.test(uiSrc), '检查器标题没有对资产名转义');
  // UI.row 是所有字段-值行的唯一出口，必须内部转义
  assert.ok(/UI\.row = function[\s\S]{0,200}U\.esc\(v\)/.test(uiSrc), 'UI.row 没有对值转义');
});

test('io.apply 是带闸的入口（尺寸/条数/坐标有限性）', () => {
  const ioSrc = fs.readFileSync(path.join(demo, 'io.js'), 'utf8');
  assert.ok(/2 \* 1024 \* 1024/.test(ioSrc), '缺少导入字节上限');
  assert.ok(/U\.MAX_ITEMS \* 4/.test(ioSrc), '缺少导入条数上限');
  assert.ok(/Number\.isFinite/.test(ioSrc), '缺少坐标有限性校验');
  assert.ok(/U\.hasAsset\(/.test(ioSrc), '没有用 hasAsset 白名单查资产（原型链风险）');
});
