/**
 * D21 集成入口⑤：规模验证（多地块、重建范围与耗时、帧时间与显存）。
 * 只做可复算的静态规模与摘要；帧时间/显存一律 NOT ASSESSED，本机无 Profiler 数据。
 */
import { IntegrationSuite, readJson, loadSampleBlocks, structuralHash } from './lib/harness.mjs';

const suite = new IntegrationSuite('d21-scale', 'D21 ⑤规模验证');
const sample = readJson('samples/street-96x48/sample.json');
const params = readJson('../../silicon-earth/CONTRACTS/art-world-v1.json');
const [nx, nz] = sample.workspace.blocksPerSide;
const blocks = loadSampleBlocks(sample);

suite.assert('D21-5a', '32 块（96×48m）逐块网格尺寸与参数源一致', () => {
  const bad = [];
  let heights = 0, walkable = 0;
  for (const id of sample.blocks) {
    const b = blocks[id];
    heights += b.heights.length;
    walkable += b.walkable.length;
    if (b.schema !== 'flux.terrain-block/1'
      || b.cells !== params.terrain.cellsPerBlock
      || b.verts !== params.terrain.vertsPerSide
      || b.heights.length !== b.verts * b.verts
      || b.walkable.length !== b.cells * b.cells
      || b.surfaces.length !== b.cells * b.cells) bad.push(id);
  }
  return {
    ok: sample.blocks.length === nx * nz && nx * nz === 32 && bad.length === 0,
    evidence: { blockCount: sample.blocks.length, nx, nz, badBlocks: bad, totalHeightVerts: heights, totalWalkableCells: walkable },
  };
});

suite.assert('D21-5b', '全量结构摘要可复算且与历史终态一致', () => {
  const h = structuralHash(blocks, nx, nz);
  return { ok: h === sample.history.finalHash, evidence: { recomputed: h, expected: sample.history.finalHash } };
});

suite.assert('D21-5c', '重建范围可按笔画枚举（每笔受影响块数可机读）', () => {
  const rows = sample.stages.map(s => ({ id: s.id, tool: s.tool, op: s.op, blockCount: s.blockCount }));
  const ok = rows.length === 4 && rows.every(r => Number.isInteger(r.blockCount) && r.blockCount > 0)
    && rows.every(r => r.blockCount === Object.keys(sample.stages.find(s => s.id === r.id).blocks).length);
  return { ok, evidence: { stages: rows, totalBlockTouches: rows.reduce((a, r) => a + r.blockCount, 0) } };
});

suite.notAssessed('D21-5d', '帧时间 / 显存 / 引擎重建耗时',
  '本机无 Profiler 采样、无团结实机会话、无 VERSION.md；不编数字，捕获计划见 REVISION-20261205/W7-QA-PERF.md');
suite.notAssessed('D21-5e', '多地块压力（>2 地块）与卸载重载只出现一次实例',
  '当前仅 96×48 双地块样板；D22 已把多地块压力测试延至 M2');

suite.finish();
