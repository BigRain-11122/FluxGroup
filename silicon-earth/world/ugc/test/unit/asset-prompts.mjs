#!/usr/bin/env node
/**
 * 资产提示词集单测（L1 unit）
 *   - asset.prompts.json 是本地/云端生图共用的唯一提示词来源：结构、id、图层必须自洽
 *   - 机位口径锁死：镜头措辞必须跟 world.units.json 的机位同源（yaw 25 / 俯角 55），
 *     禁止回退到已被否决的等距/45° 视角措辞（2026-12-02「视角反了·欧美 3A 工作室不是这样」）
 *   - 中立光锁死：24 小时循环由引擎自己上时刻色，贴片不得带时刻色偏
 *   - tools/sd/gen.py 必须按同一套字段名取值（防改了 JSON 字段名后脚本静默拼错提示词）
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const read = (p) => fs.readFileSync(path.join(ROOT, p), 'utf8');
const readJson = (p) => JSON.parse(read(p));

let pass = 0;
const failures = [];
const ok = (c, m) => { if (c) pass++; else failures.push(m); };

const doc = readJson('asset.prompts.json');
const units = readJson('world.units.json');
const layerIds = new Set(readJson('world.layers.json').render.order.map(l => l.layer));

/* 1. 结构与 id */
ok(doc.schema === 'flux.asset-prompts/1', 'schema 必须是 flux.asset-prompts/1');
ok(Array.isArray(doc.assets) && doc.assets.length >= 16, '首街资产至少 16 件');
const ids = doc.assets.map(x => x.id);
ok(new Set(ids).size === ids.length, '资产 id 不得重复');
ok(ids.every(id => typeof id === 'string' && /^[a-z]+(-[a-z0-9]+)+$/.test(id)), '资产 id 必须是小写 kebab-case');
ok(doc.assets.every(x => typeof x.subject === 'string' && x.subject.trim().length >= 10), '每件资产必须有 subject 描述');
ok(doc.assets.every(x => x.subject.length <= 400), 'subject 不超过 400 字符（再长会被模型截断）');

/* 2. 图层必须在世界分层表里 */
const badLayer = doc.assets.filter(x => !layerIds.has(x.layer));
ok(badLayer.length === 0, 'layer 必须是 world.layers.json 里的层：' + badLayer.map(x => x.id + '→' + x.layer).join(', '));
ok(doc.assets.some(x => x.layer === 'building'), '提示词集必须含建筑');
ok(doc.assets.some(x => x.layer === 'road' || x.layer === 'terrain'), '提示词集必须含地面件');

/* 3. 机位：与单位表同源（单一真相源是 world.units.json） */
const cam = doc.camera || {};
const pitch = String(units.camera.pitchDeg);
ok(typeof cam.object === 'string' && cam.object.length > 20, '缺 camera.object（建筑/道具/人物镜头措辞）');
ok(typeof cam.ground === 'string' && cam.ground.length > 10, '缺 camera.ground（地面平铺镜头措辞）');
ok(units.camera.yawDeg === 25 && /\b25\s*degrees?\b/i.test(cam.object || ''), 'yaw 25 = 三分之四：camera.object 必须写出 25 degrees');
ok(/side wall/i.test(cam.object || ''), 'camera.object 必须说明可见一侧山墙（yaw 25 的收益）');
ok((cam.object || '').includes(pitch), `camera.object 必须写出俯角 ${pitch}（与 world.units.json 同源）`);
const REJECTED_VIEW = /isometric|\b(34|45)\s*deg|corner view|rotated 45/i;
ok(!REJECTED_VIEW.test(cam.object || ''), 'camera.object 不得回退到已被否决的等距/45° 视角措辞');
ok(!REJECTED_VIEW.test(doc.stylePrefix || ''), 'stylePrefix 不得夹带等距/45° 视角');
ok(typeof cam.prop === 'string' && /\b25\s*degrees?\b/i.test(cam.prop) && cam.prop.includes(pitch) && !REJECTED_VIEW.test(cam.prop),
  'camera.prop（道具/人物镜头）必须写 25 degrees 与俯角 55、不带等距措辞');
ok(typeof doc.texturePrefix === 'string' && /seamless tileable/i.test(doc.texturePrefix),
  '缺 texturePrefix（地面要走平铺纹理模板：立体资产模板画不出可平铺的地面）');
ok(typeof doc.textureSuffix === 'string' && /no objects/i.test(doc.textureSuffix),
  'textureSuffix 必须排除物体（否则地面里会冒出路灯和影子）');
ok(/\btop-down\b/i.test(cam.ground || '') && !REJECTED_VIEW.test(cam.ground || ''), 'camera.ground 必须是俯视平铺且不带等距');

/* 4. 中立光：贴片不带时刻色 */
ok(/no time-of-day tint/i.test(doc.styleSuffix || ''), 'styleSuffix 必须声明无时刻色偏');
ok(!/color cast/i.test(doc.stylePrefix + ' ' + doc.styleSuffix),
  '不得写 no color cast（Voxel 模型会理解成黑白灰，2026-12-03 实测 48 张里一半变灰）');
ok(!/\b(sunset|dusk|golden hour|dawn|at night|night time)\b/i.test([doc.stylePrefix, cam.object, cam.ground, doc.styleSuffix].join(' ')),
  '正向提示词不得出现时刻光（黄昏/清晨/夜晚）');
ok(doc.assets.every(x => !/\b(sunset|dusk|golden hour|dawn|at night|night time)\b/i.test(x.subject)), 'subject 不得带时刻色偏');
ok(/\bsunset\b/i.test(doc.negative) && /\bnight\b/i.test(doc.negative), '负面词必须压住 sunset / night');
ok(/\bpeople\b/.test(doc.negative), '负面词要压住路人（建筑/道具画面里不要冒出真人）');
ok(doc.assets.every(x => x.layer !== 'npc' || (Array.isArray(x.negativeDrop) && x.negativeDrop.includes('people'))),
  '人物件的 negativeDrop 必须含 people（否则负面词会和主体打架）');
ok(doc.assets.every(x => !/\b\d+(\.\d+)?\s*(meters?|m)\b/i.test(x.subject)), 'subject 不得写米制尺寸（图像模型不懂，会去画一块地或街景；尺寸记在 size 字段）');
ok(doc.assets.every(x => typeof x.size === 'string' && x.size.length > 0), '每件资产要有 size 字段（供 block 契约用）');
ok(/single isolated object/i.test(doc.stylePrefix + ' ' + doc.styleSuffix), '「单个物体」必须写进提示词（否则模型出整片场景）');
ok(typeof doc.model === 'string' && doc.model.length > 0, '提示词集必须写明推荐模型 model（三模型对照实测选出的那个）');

/* 5. gen.py 与 JSON 同字段名、同参数面 */
const gen = read('tools/sd/gen.py');
for (const key of ['stylePrefix', 'styleSuffix', 'negative', 'camera', 'assets', 'subject', 'layer', 'negativeDrop', 'model',
  'texturePrefix', 'textureSuffix']) {
  ok(gen.includes(`'${key}'`), `gen.py 没有读取字段 ${key}`);
}
for (const flag of ['--batch', '--outdir', '--seeds', '--only', '--skip-existing', '--dry-run', '--camera']) {
  ok(gen.includes(flag), `gen.py 缺参数 ${flag}`);
}
ok(/manual_seed\(job\['seed'\]\)/.test(gen), 'gen.py 必须按固定 seed 生成（可复现）');
ok(/torch\.float32/.test(gen) && /pipe\.vae/.test(gen), 'gen.py 的 VAE 必须 fp32 解码（fp16 会出纯黑图）');

for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
