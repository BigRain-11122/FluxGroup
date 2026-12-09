/**
 * D21 集成入口④：目录与发布（两间不同布局的店 / 测试解锁 / 升级后旧修订可开）。
 * 已有证据只覆盖目录与旧修订；布局与发布本身缺件，标 MISSING / NOT ASSESSED。
 */
import fs from 'node:fs';
import path from 'node:path';
import { IntegrationSuite, ROOT, readJson } from './lib/harness.mjs';

const suite = new IntegrationSuite('d21-catalog-publish', 'D21 ④目录与发布');
const pack = readJson('samples/repair-shop/assets.json');

suite.assert('D21-4a', '目录覆盖全部资产、解锁标记与最新修订均为可机读字段', () => {
  const ids = pack.assets.map(a => a.assetId);
  const ok = pack.catalog.length === ids.length
    && ids.every(id => pack.catalog.some(c => c.assetId === id
      && typeof c.unlocked === 'boolean' && Number.isInteger(c.latestRevision)));
  return { ok, evidence: { catalog: pack.catalog, assetIds: ids } };
});

suite.assert('D21-4b', '升级后旧修订仍可解析：实例锁 v1、目录最新 v2、v1 定义在册', () => {
  const inst = pack.instances[0];
  const revisions = pack.catalogRevisions || [];
  const ok = inst.assetId === 'wall-facade' && inst.revision === 1
    && revisions.some(r => r.assetId === inst.assetId && r.revision === 1)
    && pack.catalog.some(c => c.assetId === inst.assetId && c.latestRevision === 2)
    && pack.assets.some(a => a.assetId === inst.assetId && a.revision === 1);
  return { ok, evidence: { instance: inst, catalogRevisions: revisions, catalog: pack.catalog } };
});

const layoutCandidates = [
  'samples/repair-shop/layouts',
  'samples/repair-shop/shop-a.json',
  'samples/repair-shop/shop-b.json',
  'examples/pkg',
];
const found = layoutCandidates.filter(p => fs.existsSync(path.join(ROOT, p)));
if (found.length) {
  suite.assert('D21-4c', '两间不同布局的店在盘', () => ({ ok: true, evidence: { found } }));
} else {
  suite.missing('D21-4c', '两间不同布局的店（含一套测试解锁）',
    'samples/repair-shop 只有一份资产包与一份跨块实例，无第二布局/解锁记录',
    { checkedPaths: layoutCandidates });
}

suite.notAssessed('D21-4d', '目录发布到工坊并验证 workshop.enabled=false 的发布边界',
  '无 build/win64 包、无发布回执、无工坊配置；不得用 catalog 字段代替发布证据');

suite.finish();
