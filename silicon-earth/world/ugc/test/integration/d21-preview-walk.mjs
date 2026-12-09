/**
 * D21 集成入口③：实机预览与试走（数据层可验部分）。
 * 角色穿雨棚进店 / 换门面入口仍可用 / 堵住维修台能定位——前两项走 0.5m 掩码 BFS，
 * 第三项走资产 clearance AABB。引擎实机部分一律 NOT ASSESSED。
 */
import { IntegrationSuite, readJson, loadSampleBlocks, bfsWalk, overlaps } from './lib/harness.mjs';

const suite = new IntegrationSuite('d21-preview-walk', 'D21 ③预览与试走（数据层）');
const sample = readJson('samples/street-96x48/sample.json');
const pack = readJson('samples/repair-shop/assets.json');
const params = readJson('../../silicon-earth/CONTRACTS/art-world-v1.json');
const [nx, nz] = sample.workspace.blocksPerSide;
const cfg = { nx, nz, cellsPerBlock: sample.workspace.blockM / 0.5 };
const blocks = loadSampleBlocks(sample);

suite.assert('D21-3a', '试走：路起点 → 门 → 雨棚下方全程可通行', () => {
  const a = bfsWalk(blocks, cfg, sample.route.from, sample.route.to);
  const b = bfsWalk(blocks, cfg, sample.route.to, sample.route.underAwning);
  return { ok: a.ok && b.ok, evidence: { toDoor: a, underAwning: b } };
});

suite.assert('D21-3b', '门与雨棚锚点同 x/z，雨棚高于门洞净高', () => {
  const inst = sample.instances['bld-01'];
  const door = inst.door.posMm, awning = inst.awning.posMm;
  const requiredY = door.y + Math.round(params.fixtures.doorHeightM * 1000);
  const ok = door.x === awning.x && door.z === awning.z && awning.y >= requiredY;
  return { ok, evidence: { doorMm: door, awningMm: awning, requiredAwningYmm: requiredY } };
});

suite.assert('D21-3c', '雨棚上方占用、下方通行：install/solid 在 walkable 层之上', () => {
  const awning = pack.assets.find(a => a.assetId === 'awning-span');
  const walkTop = Math.max(...awning.walkable.map(b => b[4]));
  const solidBottom = Math.min(...awning.solid.map(b => b[1]));
  const installBottom = Math.min(...awning.install.map(b => b[1]));
  const clearTop = Math.max(...awning.clearance.map(b => b[4]));
  const ok = walkTop >= params.fixtures.doorHeightM
    && solidBottom >= walkTop && installBottom >= walkTop && clearTop <= walkTop;
  return { ok, evidence: { walkTopM: walkTop, solidBottomM: solidBottom, installBottomM: installBottom, clearanceTopM: clearTop, requiredDoorHeightM: params.fixtures.doorHeightM } };
});

suite.assert('D21-3d', '堵住维修台净空可被定位：测试货架与 clearance 相交', () => {
  const bench = pack.assets.find(a => a.assetId === 'bench-repair');
  const shelf = pack.testPlacement?.shelf;
  const hits = bench.clearance.filter(box => overlaps(shelf, box));
  const cap = bench.capabilities?.find(c => c.id === 'service.repair');
  const ok = hits.length > 0 && !!cap && Number.isInteger(cap.requires?.clearanceSlot);
  return {
    ok,
    evidence: { shelf, clearance: bench.clearance, overlappingBoxes: hits, capability: cap },
    note: '相交给出可定位 blocker；能力是否真的禁用需运行时结算',
  };
});

suite.notAssessed('D21-3e', '团结实机试走与截图：穿雨棚进店、换门面仍可用、堵台定位',
  '无引擎运行时、无角色控制器、无实机录像；本入口只证明数据层具备可走性与净空判据');

suite.finish();
