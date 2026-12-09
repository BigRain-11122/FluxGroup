/**
 * W7 QA integration harness（零依赖，仅读盘 + 机检，不写被测产物）
 *
 * 设计约束：
 *  - 每个 test/integration/*.mjs 都是一个真实入口，被 test/run-all.mjs 的 block/milestone
 *    层自动扫描（无需改 run-all / judge / verify-pin）。
 *  - 每个入口把逐条判据写到 test/integration/results/<name>.json：PASS / FAIL /
 *    NOT_ASSESSED / MISSING 四态，避免把「没证据」伪装成「通过」。
 *  - 退出码：有 FAIL → 1；只有 NOT_ASSESSED / MISSING → 0（探测本身成功，但不等于验收通过）。
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
export const RESULTS_DIR = path.join(ROOT, 'test', 'integration', 'results');

export const exists = (rel) => fs.existsSync(path.join(ROOT, rel));
export const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));

/** 与 tools/art-world-gen2.mjs 的 stable()/sha() 同构：键排序、数组保序。 */
export function stable(v) {
  if (Array.isArray(v)) return '[' + v.map(stable).join(',') + ']';
  if (v && typeof v === 'object') {
    return '{' + Object.keys(v).sort().map(k => JSON.stringify(k) + ':' + stable(v[k])).join(',') + '}';
  }
  return JSON.stringify(v);
}
export const sha = (v) => 'sha256:' + crypto.createHash('sha256').update(stable(v), 'utf8').digest('hex');

/**
 * 结构摘要 = 生成器 hashState 的等价重算。
 * 顺序固定为 bx 外层 / bz 内层（与 sample.workspace.blocksPerSide 一致），
 * 因此传入的 blocks 读取顺序不影响结果——这正是「换加载顺序结构不变」的机检口径。
 * 摘要不含 surfaces：材质换皮不应改变结构/通行/占用。
 */
export function structuralHash(blocks, nx, nz) {
  const arr = [];
  for (let bx = 0; bx < nx; bx++) {
    for (let bz = 0; bz < nz; bz++) {
      const b = blocks[`b${bx}_${bz}`];
      if (!b) throw new Error(`缺块 b${bx}_${bz}`);
      arr.push({
        block: [bx, bz],
        heights: b.heights,
        walkable: b.walkable,
        occupiers: (b.occupiers || []).map(o => ({
          id: o.id, kind: o.kind, footprintMm: o.footprintMm,
          heightMm: o.heightMm, rotDeg: o.rotDeg,
        })),
        anchors: b.anchors || [],
      });
    }
  }
  return sha(arr);
}

/** 读 96×48 样板的全部块；order 可以是任意顺序（用于加载顺序不变性验证）。 */
export function loadSampleBlocks(sample, order = null) {
  const ids = order || sample.blocks;
  const out = {};
  for (const id of ids) out[id] = readJson(`samples/street-96x48/blocks/${id}.json`);
  return out;
}

/** 0.5m 通行格上的 BFS；返回 {ok, steps, visited}。 */
export function bfsWalk(blocks, { nx, nz, cellsPerBlock }, fromM, toM) {
  const cell = 0.5;
  const sx = Math.round(fromM[0] / cell), sz = Math.round(fromM[1] / cell);
  const tx = Math.round(toM[0] / cell), tz = Math.round(toM[1] / cell);
  const w = nx * cellsPerBlock, h = nz * cellsPerBlock;
  const key = (x, z) => x + ',' + z;
  const walkable = (x, z) => {
    if (x < 0 || z < 0 || x >= w || z >= h) return false;
    const b = blocks[`b${Math.floor(x / cellsPerBlock)}_${Math.floor(z / cellsPerBlock)}`];
    if (!b) return false;
    const idx = (z % cellsPerBlock) * cellsPerBlock + (x % cellsPerBlock);
    return b.walkable[idx] === true;
  };
  if (!walkable(sx, sz) || !walkable(tx, tz)) {
    return { ok: false, steps: -1, visited: 0, reason: '起点或终点不在可通行格' };
  }
  const q = [[sx, sz]];
  const seen = new Set([key(sx, sz)]);
  const prev = new Map();
  for (let head = 0; head < q.length; head++) {
    const [x, z] = q[head];
    if (x === tx && z === tz) {
      let steps = 0, cur = [x, z];
      while (prev.has(key(...cur))) { cur = prev.get(key(...cur)); steps++; }
      return { ok: true, steps, visited: seen.size };
    }
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nx2 = x + dx, nz2 = z + dz, k = key(nx2, nz2);
      if (!seen.has(k) && walkable(nx2, nz2)) {
        seen.add(k); prev.set(k, [x, z]); q.push([nx2, nz2]);
      }
    }
  }
  return { ok: false, steps: -1, visited: seen.size, reason: '无通路' };
}

/** AABB 相交：[x0,y0,z0,x1,y1,z1]。 */
export const overlaps = (a, b) =>
  a[0] < b[3] && a[3] > b[0] && a[1] < b[4] && a[4] > b[1] && a[2] < b[5] && a[5] > b[2];

export class IntegrationSuite {
  constructor(name, title = '') {
    this.name = name;
    this.title = title;
    this.checks = [];
  }

  #push(status, id, title, note, evidence) {
    this.checks.push({ id, title, status, note: note || '', evidence: evidence ?? null });
  }

  assert(id, title, fn) {
    let ok = false, note = '', evidence = null;
    try {
      const r = fn();
      if (r && typeof r === 'object' && 'ok' in r) {
        ok = !!r.ok; note = r.note || ''; evidence = r.evidence ?? null;
      } else {
        ok = !!r;
      }
    } catch (e) {
      note = (e && e.message) ? e.message : String(e);
    }
    this.#push(ok ? 'PASS' : 'FAIL', id, title, note, evidence);
    return ok;
  }

  notAssessed(id, title, reason, evidence = null) {
    this.#push('NOT_ASSESSED', id, title, reason, evidence);
  }

  missing(id, title, reason, evidence = null) {
    this.#push('MISSING', id, title, reason, evidence);
  }

  finish() {
    const counts = { PASS: 0, FAIL: 0, NOT_ASSESSED: 0, MISSING: 0 };
    for (const c of this.checks) counts[c.status]++;
    const doc = {
      schema: 'ugc.integration/1',
      name: this.name,
      title: this.title,
      generatedAt: new Date().toISOString(),
      counts,
      checks: this.checks,
    };
    fs.mkdirSync(RESULTS_DIR, { recursive: true });
    fs.writeFileSync(path.join(RESULTS_DIR, this.name + '.json'), JSON.stringify(doc, null, 2) + '\n', 'utf8');
    for (const c of this.checks) {
      console.log(`[${c.status}] ${c.id} ${c.title}${c.note ? ' — ' + c.note : ''}`);
    }
    console.log(`[integration:${this.name}] PASS ${counts.PASS} · FAIL ${counts.FAIL} · NOT ASSESSED ${counts.NOT_ASSESSED} · MISSING ${counts.MISSING}`);
    console.log(`[integration:results] test/integration/results/${this.name}.json`);
    process.exitCode = counts.FAIL ? 1 : 0;
  }
}
