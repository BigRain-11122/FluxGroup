/**
 * D20 集成入口 B：③居民能沿路到门口并穿过雨棚下方 ④换加载顺序/重开存档再验。
 * 通行用 0.5m 格的 walkable 掩码做 BFS；加载顺序用「任意读盘顺序 → 规范坐标序摘要」验证。
 */
import { IntegrationSuite, readJson, loadSampleBlocks, structuralHash, bfsWalk } from './lib/harness.mjs';

const suite = new IntegrationSuite('d20-walk-loadorder', 'D20 ③通行 ④加载顺序/重开存档');
const sample = readJson('samples/street-96x48/sample.json');
const [nx, nz] = sample.workspace.blocksPerSide;
const cfg = { nx, nz, cellsPerBlock: sample.workspace.blockM / 0.5 };
const canonical = loadSampleBlocks(sample);

suite.assert('D20-3a', '0.5m 格 BFS：路起点 → 店门可达', () => {
  const r = bfsWalk(canonical, cfg, sample.route.from, sample.route.to);
  return { ok: r.ok && r.steps > 0, evidence: { from: sample.route.from, to: sample.route.to, ...r } };
});

suite.assert('D20-3b', '店门 → 雨棚下方航点可达（雨棚下方可走）', () => {
  const r = bfsWalk(canonical, cfg, sample.route.to, sample.route.underAwning);
  return { ok: r.ok && r.steps > 0, evidence: { from: sample.route.to, to: sample.route.underAwning, ...r } };
});

suite.assert('D20-3c', '建筑实体不可走、门洞可走：通行掩码按占用分层', () => {
  const f = sample.instances['bld-01'].footprintMm;
  const door = sample.instances['bld-01'].door.posMm;
  let blocked = 0, doorCells = 0;
  const cellM = 500;
  for (let xmm = f.x0; xmm < f.x0 + f.w; xmm += cellM) {
    for (let zmm = f.z0; zmm < f.z0 + f.d; zmm += cellM) {
      const b = canonical[`b${Math.floor(xmm / 12000)}_${Math.floor(zmm / 12000)}`];
      if (!b) continue;
      const i = Math.floor((xmm % 12000) / cellM), j = Math.floor((zmm % 12000) / cellM);
      if (b.walkable[j * 24 + i] !== true) blocked++;
      if (Math.abs(xmm + cellM / 2 - door.x) < cellM && Math.abs(zmm + cellM / 2 - door.z) < cellM) {
        if (b.walkable[j * 24 + i] === true) doorCells++;
      }
    }
  }
  return {
    ok: blocked > 0 && doorCells > 0,
    evidence: { blockedCellsInsideFootprint: blocked, walkableDoorCells: doorCells, doorMm: door },
  };
});

suite.assert('D20-4a', '换三种读盘顺序：规范坐标序结构摘要恒定', () => {
  const orders = [
    sample.blocks,
    [...sample.blocks].reverse(),
    [...sample.blocks].sort((a, b) => {
      const [ax, az] = a.slice(1).split('_').map(Number);
      const [bx, bz] = b.slice(1).split('_').map(Number);
      return az - bz || ax - bx;
    }),
  ];
  const hashes = orders.map(order => structuralHash(loadSampleBlocks(sample, order), nx, nz));
  const ok = hashes.every(h => h === sample.history.finalHash);
  return {
    ok,
    evidence: { orderHashes: hashes, expected: sample.history.finalHash, orderSizes: orders.map(o => o.length) },
    note: '读盘顺序可变；摘要按块坐标规范化，避免把序列化顺序当作世界状态',
  };
});

suite.assert('D20-4b', '存档重开等价：JSON 往返后结构摘要不变', () => {
  const reopened = JSON.parse(JSON.stringify(canonical));
  const h = structuralHash(reopened, nx, nz);
  return { ok: h === sample.history.finalHash, evidence: { reopenedHash: h, expected: sample.history.finalHash } };
});

suite.assert('D20-4c', '整笔撤销/重做逐笔回到历史状态（4 笔 × 5 态）', () => {
  const state = JSON.parse(JSON.stringify(canonical));
  const observed = [structuralHash(state, nx, nz)];
  for (const st of [...sample.stages].reverse()) {
    for (const [id, patch] of Object.entries(st.blocks)) {
      for (const [field, delta] of Object.entries(patch)) state[id][field] = delta.from;
    }
    observed.unshift(structuralHash(state, nx, nz));
  }
  const undoOk = JSON.stringify(observed) === JSON.stringify(sample.history.states);
  const redo = [observed[0]];
  for (const st of sample.stages) {
    for (const [id, patch] of Object.entries(st.blocks)) {
      for (const [field, delta] of Object.entries(patch)) state[id][field] = delta.to;
    }
    redo.push(structuralHash(state, nx, nz));
  }
  const redoOk = JSON.stringify(redo) === JSON.stringify(sample.history.states);
  return {
    ok: undoOk && redoOk,
    evidence: { expected: sample.history.states, undo: observed, redo },
    note: '仅验证数据层笔画补丁；不是引擎内撤销栈',
  };
});

suite.notAssessed('D20-4d', '团结里换分块加载顺序 / 真正重开存档再走一遍',
  '无引擎运行时与存档文件；Node 摘要等价不能替代实机重开与截图');

suite.finish();
