/**
 * D21 集成入口②：编辑事务（跨地块连续铺设 / 整笔撤销重做 / 锁版与权限契约）。
 */
import { IntegrationSuite, readJson, loadSampleBlocks, structuralHash } from './lib/harness.mjs';

const suite = new IntegrationSuite('d21-edit-transaction', 'D21 ②编辑事务');
const sample = readJson('samples/street-96x48/sample.json');
const placement = readJson('contracts/placement.schema.json');
const [nx, nz] = sample.workspace.blocksPerSide;
const canonical = loadSampleBlocks(sample);

suite.assert('D21-2a', '四笔编辑均有 from/to 补丁且 blockCount 自洽（整笔提交载体）', () => {
  const bad = [];
  for (const st of sample.stages) {
    const count = Object.keys(st.blocks || {}).length;
    if (st.blockCount !== count) bad.push(`${st.id}: blockCount ${st.blockCount} != ${count}`);
    for (const [id, patch] of Object.entries(st.blocks || {})) {
      for (const [field, delta] of Object.entries(patch)) {
        if (!Array.isArray(delta?.from) || !Array.isArray(delta?.to)) bad.push(`${st.id}/${id}/${field}`);
      }
    }
  }
  return {
    ok: sample.stages.length === 4 && bad.length === 0,
    evidence: { stages: sample.stages.map(s => ({ id: s.id, tool: s.tool, op: s.op, blockCount: s.blockCount })), problems: bad },
  };
});

suite.assert('D21-2b', '路线从 x=0 连到 x=96，跨 48m 地块边界两侧都实际铺了沥青', () => {
  const pts = sample.road.points;
  const crosses = pts.some(p => p[0] <= 48) && pts.some(p => p[0] >= 48);
  let left = 0, right = 0;
  for (const id of sample.blocks) {
    const bx = Number(id.slice(1).split('_')[0]);
    const n = canonical[id].surfaces.filter(s => s === 'asphalt').length;
    if (bx < 4) left += n; else right += n;
  }
  return { ok: crosses && left > 0 && right > 0, evidence: { roadPoints: pts, asphaltLeftOfPlotEdge: left, asphaltRightOfPlotEdge: right } };
});

suite.assert('D21-2c', '整笔撤销/重做逐笔哈希对齐 history.states（确认后一次写入、失败可整退）', () => {
  const state = JSON.parse(JSON.stringify(canonical));
  const back = [structuralHash(state, nx, nz)];
  for (const st of [...sample.stages].reverse()) {
    for (const [id, patch] of Object.entries(st.blocks)) {
      for (const [field, delta] of Object.entries(patch)) state[id][field] = delta.from;
    }
    back.unshift(structuralHash(state, nx, nz));
  }
  const fwd = [back[0]];
  for (const st of sample.stages) {
    for (const [id, patch] of Object.entries(st.blocks)) {
      for (const [field, delta] of Object.entries(patch)) state[id][field] = delta.to;
    }
    fwd.push(structuralHash(state, nx, nz));
  }
  const ok = JSON.stringify(back) === JSON.stringify(sample.history.states)
    && JSON.stringify(fwd) === JSON.stringify(sample.history.states);
  return { ok, evidence: { expected: sample.history.states, undo: back, redo: fwd } };
});

suite.assert('D21-2d', '落位契约具备锁版/摘要/所有者/状态字段（确认前校验的静态前提）', () => {
  const p = placement.properties || {};
  const req = placement.required || [];
  const need = ['work', 'locked', 'owner', 'state', 'spot'];
  const ok = need.every(k => req.includes(k))
    && !!p.locked?.properties?.version && !!p.locked?.properties?.digest
    && !!p.work?.properties?.digest && Array.isArray(p.owner?.properties?.kind?.enum)
    && Array.isArray(p.state?.enum);
  return { ok, evidence: { required: req, locked: Object.keys(p.locked?.properties || {}), ownerKinds: p.owner?.properties?.kind?.enum, states: p.state?.enum } };
});

suite.notAssessed('D21-2e', '越权放置触发整次回滚 / 保存重开后事务完整',
  '无权限运行时、无作者身份、无事务日志或存档；静态 schema 不等于运行时回滚');
suite.notAssessed('D21-2f', '三尺度编辑器（总览/跨地块连续一笔/局部精修）实机操作',
  '四工具编辑器按 D22 延后；本机无编辑器可执行入口与录像');

suite.finish();
