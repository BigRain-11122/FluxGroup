// 把一条单测登记进测试覆盖地板（只增不减）
//   node tools/baseline-add.mjs test/unit/voxel-kits.mjs
import fs from 'node:fs';
const file = 'test/suite-baseline.json';
const unit = process.argv[2];
if (!unit) { console.error('用法：node tools/baseline-add.mjs <test/unit/xxx.mjs>'); process.exit(2); }
const b = JSON.parse(fs.readFileSync(file, 'utf8'));
if (!b.units.includes(unit)) {
  const i = b.units.findIndex(u => u > unit);
  if (i < 0) b.units.push(unit); else b.units.splice(i, 0, unit);
  b.unitCount = (b.unitCount || b.units.length) + 1;
  fs.writeFileSync(file, JSON.stringify(b, null, 2) + '\n');
  console.log(`[baseline] 已登记 ${unit}；unitCount=${b.unitCount}；units=${b.units.length}`);
} else console.log(`[baseline] ${unit} 已存在`);
