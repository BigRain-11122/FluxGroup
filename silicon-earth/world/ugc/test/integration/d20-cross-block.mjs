/**
 * D20 集成入口 A：①跨块高程/路沿对上 ②跨块建筑单实例 ⑤换雨棚结构不变
 * 真读 samples/street-96x48 的 32 块与权威参数，重算结构摘要，不手搓结论。
 */
import { IntegrationSuite, ROOT, readJson, loadSampleBlocks, structuralHash } from './lib/harness.mjs';

const suite = new IntegrationSuite('d20-cross-block', 'D20 ①跨块高程 ②单实例 ⑤换件结构不变');
const PARAMS = readJson('../../silicon-earth/CONTRACTS/art-world-v1.json');
const sample = readJson('samples/street-96x48/sample.json');
const [nx, nz] = sample.workspace.blocksPerSide;
const blocks = loadSampleBlocks(sample);

suite.assert('D20-1a', '工作区与权威参数一致：96×48m / 2 个 48m 地块 / 8×4 个 12m 块', () => {
  const w = sample.workspace;
  const plots = JSON.stringify(w.plots);
  const ok = w.widthM === 96 && w.depthM === 48 && w.blockM === PARAMS.workshop.blockM
    && w.blocksPerSide[0] === nx && w.blocksPerSide[1] === nz
    && plots === JSON.stringify([[0, 0, 48, 48], [48, 0, 96, 48]]);
  return { ok, evidence: { widthM: w.widthM, depthM: w.depthM, blockM: w.blockM, plots: w.plots, blocksPerSide: w.blocksPerSide } };
});

suite.assert('D20-1b', '相邻块共享边界顶点逐位相等（25×25 顶点，含 48m 地块边界）', () => {
  const verts = PARAMS.terrain.vertsPerSide;
  let seams = 0, mismatch = 0;
  const examples = [];
  for (let bz = 0; bz < nz; bz++) {
    for (let bx = 0; bx < nx; bx++) {
      const b = blocks[`b${bx}_${bz}`];
      if (b.heights.length !== verts * verts) mismatch++;
      if (bx < nx - 1) {
        const r = blocks[`b${bx + 1}_${bz}`];
        for (let j = 0; j < verts; j++) {
          seams++;
          if (b.heights[j * verts + verts - 1] !== r.heights[j * verts]) {
            mismatch++;
            if (examples.length < 5) examples.push(`x缝 b${bx}_${bz}/b${bx + 1}_${bz}#${j}`);
          }
        }
      }
      if (bz < nz - 1) {
        const d = blocks[`b${bx}_${bz + 1}`];
        for (let i = 0; i < verts; i++) {
          seams++;
          if (b.heights[(verts - 1) * verts + i] !== d.heights[i]) {
            mismatch++;
            if (examples.length < 5) examples.push(`z缝 b${bx}_${bz}/b${bx}_${bz + 1}#${i}`);
          }
        }
      }
    }
  }
  return { ok: seams === 1300 && mismatch === 0, evidence: { seams, mismatch, examples }, note: mismatch ? `${mismatch} 个边界顶点不等` : '' };
});

suite.assert('D20-1c', '路沿高度由权威参数派生，沥青/路沿表面实际落块', () => {
  let asphalt = 0, curb = 0;
  for (const id of sample.blocks) {
    for (const s of blocks[id].surfaces) {
      if (s === 'asphalt') asphalt++;
      if (s === 'curb-stone') curb++;
    }
  }
  const ok = sample.road.curbHeightMm === Math.round(PARAMS.fixtures.curbHeightM * 1000)
    && sample.road.widthM === 12 && asphalt > 0 && curb > 0;
  return { ok, evidence: { curbHeightMm: sample.road.curbHeightMm, paramCurbMm: Math.round(PARAMS.fixtures.curbHeightM * 1000), roadWidthM: sample.road.widthM, asphaltCells: asphalt, curbCells: curb } };
});

suite.assert('D20-2a', '跨块建筑只有一个实例 ID，两个块各引用一次', () => {
  const refs = [];
  for (const id of sample.blocks) {
    for (const o of blocks[id].occupiers || []) {
      if (o.instanceRef === 'bld-01' || o.id === 'bld-01') refs.push(id);
    }
  }
  const declared = sample.instances['bld-01']?.blocks || [];
  const ok = Object.keys(sample.instances).length === 1
    && refs.length === 2 && JSON.stringify([...refs].sort()) === JSON.stringify([...declared].sort());
  return { ok, evidence: { instanceIds: Object.keys(sample.instances), referencedBy: refs, declaredBlocks: declared } };
});

suite.assert('D20-2b', '实例足迹跨过 x=48m 的地块边界（同时跨 12m 装配边界）', () => {
  const f = sample.instances['bld-01'].footprintMm;
  const x1 = f.x0 + f.w;
  const ok = f.x0 < 48000 && x1 > 48000 && f.x0 < 48000 && x1 > 48000;
  return { ok, evidence: { footprintMm: f, crossesPlotAtM: 48, blocks: sample.instances['bld-01'].blocks } };
});

suite.assert('D20-5a', '换材质前后结构摘要不变：重算 = swap.before = swap.after = finalHash', () => {
  const h = structuralHash(blocks, nx, nz);
  const ok = h === sample.swap.before && h === sample.swap.after && h === sample.history.finalHash;
  return {
    ok,
    evidence: { recomputed: h, swapBefore: sample.swap.before, swapAfter: sample.swap.after, finalHash: sample.history.finalHash },
    note: '摘要字段 = heights/walkable/occupiers/anchors，按生成器口径排除 surfaces',
  };
});

suite.assert('D20-5b', '换件材质确实不同且两种材质都在落块表面中出现', () => {
  const [a, b] = sample.swap.materials || [];
  const surfaces = new Set();
  for (const id of sample.blocks) for (const s of blocks[id].surfaces) surfaces.add(s);
  const ok = !!a && !!b && a !== b && surfaces.has(a) && surfaces.has(b);
  return { ok, evidence: { materials: sample.swap.materials, presentInBlocks: sample.swap.materials.filter(m => surfaces.has(m)), distinctSurfaceCount: surfaces.size } };
});

suite.notAssessed('D20-5c', '团结实机换雨棚后碰撞/通行/视觉一致',
  '本机 m-a4-engine 只有接口骨架，团结未编译、无实机录像与截图；禁止以 Node 摘要代替引擎结论');

suite.finish();
