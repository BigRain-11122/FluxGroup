// 给实验跑器追加下一批实验（append-only；已存在的 id 跳过）
import fs from 'node:fs';
const Q = 'work/sd-lab/queue.json';
const q = JSON.parse(fs.readFileSync(Q, 'utf8'));
const have = new Set(q.experiments.map(e => e.id));
const base = ['--batch', 'asset.prompts.json', '--size', '576', '--steps', '28'];
const seven = '--only', SEVEN = 'bld-repair-01,bld-shop-02,bld-house-01,prop-lamp-01,prop-sign-01,prop-bench-01,nature-tree-01';
const add = [
  { id: 'E9-ds-all-d090', note: '换底模 DreamShaper 8 重绘 0.9，7 件 × 3 种子（对照 E8-all-d090）', status: 'todo',
    args: [...base, '--model', 'E:\\Flux\\tools\\sd\\models\\dreamshaper_8.safetensors', '--seeds', '42,7,123', seven, SEVEN, '--init-dir', 'tmp\\sd\\gb\\ctl-all', '--denoise', '0.9'] },
  { id: 'E10-ground-seeds', note: '地面四件自由生成再抽 6 个种子，挑更干净的无缝纹理', status: 'todo',
    args: [...base, '--model', 'E:\\Flux\\tools\\sd\\models\\yntec-voxel', '--seeds', '11,12,13,14,15,16', '--only', 'gnd-road-01,gnd-sidewalk-01,gnd-lot-01,gnd-grass-01'] },
  { id: 'E11-props-seeds', note: '不稳的道具（路灯 / 招牌 / 围栏）自由生成再抽 8 个种子', status: 'todo',
    args: [...base, '--model', 'E:\\Flux\\tools\\sd\\models\\yntec-voxel', '--seeds', '21,22,23,24,25,26,27,28', '--only', 'prop-lamp-01,prop-sign-01,prop-fence-01'] },
];
let n = 0;
for (const e of add) { if (!have.has(e.id)) { q.experiments.push(e); n++; } }
fs.writeFileSync(Q, JSON.stringify(q, null, 1) + '\n');
console.log(`[feed] 新增 ${n} 项；待跑 ${q.experiments.filter(e => e.status === 'todo').length} 项`);
