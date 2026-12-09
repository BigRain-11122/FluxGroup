/**
 * 相机俯角对照图（M38）：同一批体素模型、同一 yaw，两种 pitch 各出一张 sheet
 *
 *   node tools/camera-sheet.mjs                                  # 默认 assets/voxel/camera
 *   node tools/camera-sheet.mjs --out tmp/camera --size 128
 *
 * 为什么要这张图：M37 把 8 件体素入库后，主视角到底定 56°（SC2 / War3 源码值，
 * 见 CAMERA-PARAMS-RESEARCH-v1 §二/§三）还是 40°（SC2 近档，更"贴地俯看"），
 * 只靠参数争论没有结论。这里把同一批模型按同一 yaw 各出一张，只改 pitch，
 * 摆在一起看体积感、遮挡与地面占比，再落一行决策到 PROCESS-LEDGER。
 *
 * 口径：
 *   - 模型、图集排布与出图密度全部来自 tools/voxel-models.mjs，不自带几何
 *   - 投影 / 光栅 / PNG 编码来自 tools/voxel-render.mjs，与图集出图同源
 *   - 两张 sheet 除了 pitch 之外逐项相同（件数 / 列数 / 单格 / yaw / 取景 bottom）
 *   - 落盘幂等：内容没变不重写，manifest 里存 sha256 与墨量（不透明像素数）
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { buildAll } from './voxel-models.mjs';
import { drawModel, encodePNG } from './voxel-render.mjs';

/** 对照的两个俯角：56 = 主视角候选（SC2 初始档），40 = 近档候选（SC2 Distance 18） */
export const PITCHES = [56, 40];
export const DEFAULT_CELL = 256;
export const DEFAULT_YAW = -12;
export const DEFAULT_DIR = 'assets/voxel/camera';
/** 单边最多 4 列，与图集排布口径一致：加模型只涨行 */
export const MAX_COLS = 4;

/** 不透明像素数：同批模型里俯角越接近正上方，地面/顶面露出越多，墨量越大 */
export function inkOf(px) {
  let n = 0;
  for (let i = 3; i < px.length; i += 4) if (px[i]) n++;
  return n;
}

function blit(sheet, sub, W, cell, cols, i) {
  const ox = (i % cols) * cell;
  const oy = Math.floor(i / cols) * cell;
  for (let y = 0; y < cell; y++) {
    for (let x = 0; x < cell; x++) {
      const si = (y * cell + x) * 4, di = ((oy + y) * W + (ox + x)) * 4;
      sheet[di] = sub[si]; sheet[di + 1] = sub[si + 1];
      sheet[di + 2] = sub[si + 2]; sheet[di + 3] = sub[si + 3];
    }
  }
}

/**
 * 出一张对照 sheet（纯计算，不落盘）
 * @param {Array} built buildAll() 的结果
 * @param {{pitch:number, cell?:number, yaw?:number}} opts pitch 单位度
 * @returns {{schema:string,pitch:number,yaw:number,cell:number,cols:number,rows:number,
 *            width:number,height:number,px:Uint8ClampedArray,ink:number,cells:Array}}
 */
export function sheetOf(built = buildAll(), opts = {}) {
  const cell = opts.cell || DEFAULT_CELL;
  const yawDeg = opts.yaw == null ? DEFAULT_YAW : opts.yaw;
  const pitch = opts.pitch == null ? PITCHES[0] : Number(opts.pitch);
  const cols = Math.min(MAX_COLS, Math.max(1, built.length));
  const rows = Math.max(1, Math.ceil(built.length / cols));
  const yaw = yawDeg * Math.PI / 180;
  const rad = pitch * Math.PI / 180;
  const W = cell * cols, H = cell * rows;
  const px = new Uint8ClampedArray(W * H * 4);
  const cells = [];

  built.forEach(({ id, model }, i) => {
    const sub = drawModel(model, cell, cell, { pitch: rad, yaw, bottom: 0.94, name: id }).px;
    blit(px, sub, W, cell, cols, i);
    cells.push({ id, col: i % cols, row: Math.floor(i / cols) });
  });

  return {
    schema: 'flux.camera-sheet/1',
    pitch, yaw: yawDeg, cell, cols, rows, width: W, height: H,
    px, ink: inkOf(px), cells,
  };
}

/** 两个俯角各出一张（同批模型、同 yaw、同单格） */
export function sheetsOf(built = buildAll(), opts = {}) {
  return PITCHES.map(pitch => sheetOf(built, { ...opts, pitch }));
}

export function sha256(buf) {
  return crypto.createHash('sha256').update(buf).digest('hex');
}

/**
 * 落盘两张 sheet + manifest，幂等：内容一致时不重写文件
 * @param {string} dir 目标目录（相对项目根或绝对路径）
 * @param {{cell?:number, yaw?:number, built?:Array}} opts
 */
export function writeSheets(dir = DEFAULT_DIR, opts = {}) {
  const abs = path.resolve(dir);
  fs.mkdirSync(abs, { recursive: true });
  const built = opts.built || buildAll();
  const modelIds = built.map(b => b.id);
  const cell = opts.cell || DEFAULT_CELL;
  const cols = Math.min(MAX_COLS, Math.max(1, built.length));
  const rows = Math.max(1, Math.ceil(built.length / cols));
  const sheets = [];

  for (const sheet of sheetsOf(built, opts)) {
    const file = 'sheet-' + sheet.pitch + '.png';
    const png = encodePNG(sheet.px, sheet.width, sheet.height);
    const full = path.join(abs, file);
    const digest = sha256(png);
    const existing = fs.existsSync(full) ? sha256(fs.readFileSync(full)) : '';
    if (existing !== digest) fs.writeFileSync(full, png);
    sheets.push({
      pitch: sheet.pitch,
      file,
      width: sheet.width,
      height: sheet.height,
      bytes: png.length,
      sha256: digest,
      ink: sheet.ink,
      rewritten: existing !== digest,   // 只在返回值里，不进 manifest（保证 manifest 稳定）
    });
  }

  const manifest = {
    schema: 'flux.camera-sheets/1',
    note: '同一批体素模型两种俯角的对照图（M38 定视角）；除 pitch 外逐项相同',
    cell,
    yaw: opts.yaw == null ? DEFAULT_YAW : opts.yaw,
    cols,
    rows,
    decided: { main: 56, near: 40, note: '主视角 56°，仅近档降到 40°；依据 R46 决策行' },
    models: modelIds,
    sheets: sheets.map(({ rewritten, ...rest }) => rest),
  };

  const mFile = path.join(abs, 'camera-sheets.json');
  const body = JSON.stringify(manifest, null, 2) + '\n';
  const old = fs.existsSync(mFile) ? fs.readFileSync(mFile, 'utf8') : '';
  if (old !== body) fs.writeFileSync(mFile, body, 'utf8');

  return { dir: abs, manifest, sheets };
}

/**
 * 回读校验：两张图都在、PNG 头正确、IHDR 尺寸对、sha256 与 manifest 一致、墨量 > 0
 * @param {string} dir
 * @returns {{ ok:boolean, issues:string[], manifest:object|null }}
 */
export function verifySheets(dir = DEFAULT_DIR) {
  const abs = path.resolve(dir);
  const issues = [];
  const mFile = path.join(abs, 'camera-sheets.json');
  if (!fs.existsSync(mFile)) return { ok: false, issues: ['缺 camera-sheets.json: ' + mFile], manifest: null };
  let manifest;
  try { manifest = JSON.parse(fs.readFileSync(mFile, 'utf8')); }
  catch (e) { return { ok: false, issues: ['camera-sheets.json 解析失败: ' + e.message], manifest: null }; }

  if (manifest.schema !== 'flux.camera-sheets/1') issues.push('manifest schema 不是 flux.camera-sheets/1');
  const list = Array.isArray(manifest.sheets) ? manifest.sheets : [];
  const pitches = list.map(s => s.pitch).sort((a, b) => a - b);
  if (pitches.join(',') !== PITCHES.slice().sort((a, b) => a - b).join(',')) {
    issues.push('sheet 俯角集合不是 ' + PITCHES.join('/') + '（实际 ' + pitches.join('/') + '）');
  }

  for (const s of list) {
    const full = path.join(abs, s.file);
    if (!fs.existsSync(full)) { issues.push('缺文件 ' + s.file); continue; }
    const buf = fs.readFileSync(full);
    if (!(buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4E && buf[3] === 0x47)) {
      issues.push(s.file + ' 不是 PNG（魔数不符）');
      continue;
    }
    const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
    if (w !== s.width || h !== s.height) issues.push(s.file + ' IHDR 尺寸 ' + w + '×' + h + ' ≠ manifest ' + s.width + '×' + s.height);
    const digest = sha256(buf);
    if (digest !== s.sha256) issues.push(s.file + ' sha256 与 manifest 不一致（图不是当前渲染）');
    if (!(s.ink > 0)) issues.push(s.file + ' 墨量为 0（空图）');
  }
  if (list.length !== PITCHES.length) issues.push('sheet 数量 ' + list.length + ' ≠ ' + PITCHES.length);

  return { ok: issues.length === 0, issues, manifest };
}

/* ── CLI ── */
const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const arg = (n, d) => {
    const i = process.argv.indexOf('--' + n);
    return i >= 0 ? process.argv[i + 1] : d;
  };
  const out = arg('out', DEFAULT_DIR);
  const cell = Number(arg('size', String(DEFAULT_CELL)));
  const yaw = Number(arg('yaw', String(DEFAULT_YAW)));
  const res = writeSheets(out, { cell, yaw });
  for (const s of res.sheets) {
    console.log('[camera] ' + s.pitch + '° · ' + s.width + '×' + s.height + ' · ink ' + s.ink +
      ' · ' + (s.rewritten ? '写出' : '未变') + ' → ' + path.join(res.dir, s.file));
  }
  const check = verifySheets(out);
  console.log('[camera] 自检 ' + (check.ok ? 'PASS' : 'FAIL: ' + check.issues.join(' | ')));
  if (!check.ok) process.exitCode = 1;
}
