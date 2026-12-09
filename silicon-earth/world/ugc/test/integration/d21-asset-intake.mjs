/**
 * D21 集成入口①：资产入库（五类几何、稳定 ID/修订、团结可加载前置）。
 * 直接调用既有 asset-check 33 项，并追加目录/修订/能力的交叉机检。
 */
import { spawnSync } from 'node:child_process';
import { IntegrationSuite, ROOT, readJson } from './lib/harness.mjs';

const suite = new IntegrationSuite('d21-asset-intake', 'D21 ①资产入库');
const pack = readJson('samples/repair-shop/assets.json');

suite.assert('D21-1a', 'asset-check 既有 33 项全绿（不降覆盖）', () => {
  const r = spawnSync('node', ['tools/asset-check.mjs', 'samples/repair-shop/assets.json', '--json'],
    { cwd: ROOT, encoding: 'utf8', timeout: 60000 });
  let doc = null;
  try { doc = JSON.parse((r.stdout || '').trim()); } catch { /* 结果缺失即失败 */ }
  const ok = r.status === 0 && !!doc && doc.ok === true && doc.passes >= 33
    && Array.isArray(doc.failures) && doc.failures.length === 0;
  return { ok, evidence: { rc: r.status, passes: doc?.passes, failures: doc?.failures, stderr: (r.stderr || '').slice(-300) } };
});

suite.assert('D21-1b', '五类几何字段在全部资产上齐全（solid/walkable/install/clearance/anchors）', () => {
  const fields = ['solid', 'walkable', 'install', 'clearance', 'anchors'];
  const bad = [];
  for (const a of pack.assets) {
    for (const f of fields) if (!Array.isArray(a[f])) bad.push(`${a.assetId}.${f}`);
  }
  return { ok: pack.assets.length === 5 && bad.length === 0, evidence: { assets: pack.assets.map(a => a.assetId), missingFields: bad } };
});

suite.assert('D21-1c', '资产 ID 稳定唯一、修订为整数、目录覆盖全部资产且旧修订可解析', () => {
  const ids = pack.assets.map(a => a.assetId);
  const unique = new Set(ids).size === ids.length;
  const revisionsOk = pack.assets.every(a => Number.isInteger(a.revision) && a.revision >= 1);
  const catalogIds = pack.catalog.map(c => c.assetId);
  const covered = ids.every(id => catalogIds.includes(id));
  const facade = pack.catalog.find(c => c.assetId === 'wall-facade');
  const old = (pack.catalogRevisions || []).find(r => r.assetId === 'wall-facade' && r.revision === 1);
  const instance = pack.instances[0];
  const oldResolvable = !!old && !!facade && facade.latestRevision === 2
    && instance.assetId === 'wall-facade' && instance.revision === 1;
  return {
    ok: unique && revisionsOk && covered && oldResolvable,
    evidence: { ids, unique, revisionsOk, catalogIds, oldResolvable, instanceRevision: instance.revision, latestFacadeRevision: facade?.latestRevision },
  };
});

suite.assert('D21-1d', '能力声明含角色/站位容量/净空槽，且默认开启', () => {
  const bench = pack.assets.find(a => a.assetId === 'bench-repair');
  const cap = bench?.capabilities?.find(c => c.id === 'service.repair');
  const ok = !!cap && cap.requires?.role === 'resident'
    && Number.isInteger(cap.requires?.capacity) && Number.isInteger(cap.requires?.clearanceSlot)
    && cap.enabledByDefault === true && bench.anchors.some(a => a.id === 'service');
  return { ok, evidence: { capability: cap || null, anchors: bench?.anchors || [] } };
});

suite.notAssessed('D21-1e', '团结工程可加载这些资产定义',
  'm-a4-engine 三个 .cs 为接口骨架、未编译；无 VERSION.md、无引擎导入日志与 Prefab 证据');

suite.finish();
