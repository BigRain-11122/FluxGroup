/* asset-pipeline.js — M7 资产管线（纯逻辑；浏览器 / Node 同源）
 *
 * 只回答一条链：提示词 → 生成 → 后处理 → 机检 → 入册，并产出资产护照。
 * 不碰 DOM、不读文件、不发网络请求：生成器 / OCR / 合规过滤都是注入的适配器，
 * 演示层接本地占位生成器与上传图片，测试层接确定性假生成器。
 *
 * 图像统一用 RGBA 缓冲 { w, h, data: Uint8ClampedArray }，与 Canvas ImageData 同构。
 * 调色板 / 目标尺寸 / 提示词模板来自 PROMPT-SPEC-v1.md 与 PROMPT-SPEC 第八节机检标准。
 * 资产注册表只做「只增不减」的追加：appendAsset 返回新文档，绝不原地改写输入。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.assetPipeline = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const VERSION = 1;
  const PASSPORT_SCHEMA = 'flux.assetpassport/1';
  const REGISTRY_SCHEMA = 'flux.assets/1';

  const STYLE_ANCHOR = 'isometric 45 degree top-down view, single isolated object, clean readable silhouette, ' +
    'flat cel shading, one soft light from top-left, subtle ambient occlusion, muted desaturated palette, ' +
    'transparent background, game asset, no text';
  const SURFACE_ANCHOR = 'muted desaturated palette, game asset, no text';
  const NEGATIVE_PROMPT = 'photorealistic, 3d render, octane, text, letters, watermark, logo, signature, ' +
    'people, characters, animals, perspective distortion, fisheye, multiple objects, grid, frame, border, ' +
    'background scenery, landscape, sky, oversaturated, neon, heavy black outline, anime face, blurry, ' +
    'low quality, jpeg artifacts';

  const PARAMS = Object.freeze({
    width: 1024, height: 1024, steps: 30, cfg: 6.5,
    sampler: 'DPM++ 2M Karras', batch: 4
  });
  const MODELS = Object.freeze({
    primary: Object.freeze({ name: 'SDXL 1.0', version: 'sdxl-base-1.0' }),
    fallback: Object.freeze({ name: 'SD1.5', version: 'sd15-base-1.0' })
  });

  const KINDS = ['building', 'prop', 'surface', 'landmark'];
  const TARGET = Object.freeze({ building: 256, prop: 128, surface: 256, landmark: 256 });
  const TILES = Object.freeze({ building: [2, 2], prop: [1, 1], surface: [3, 3], landmark: [2, 2] });
  const CATALOG = Object.freeze({
    building: { w: 2, d: 2, h: 3 },
    prop: { w: 1, d: 1, h: 2 },
    surface: { w: 3, d: 3, h: 0 },
    landmark: { w: 2, d: 2, h: 4 }
  });
  const ENTRY_KINDS = ['surface', 'building', 'prop', 'landmark'];
  const PLACES = ['indoor', 'outdoor'];
  const LICENSES = ['official', 'ugc', 'cc0', 'cc-by'];
  const MAX_BYTES = 256 * 1024;
  const MAX_ALPHA = 0.8;
  const MIN_ALPHA = 0.2;
  const MIN_PALETTE_RATIO = 0.95;
  const MIN_SILHOUETTE = 0.9;
  const MAX_DELTA_E = 12;
  const PAD_RATIO = 0.08;

  // 世界 16 色板（低饱和；与演示层程序化资产同一色温）
  const PALETTE_16 = Object.freeze([
    '#b3ab9d', '#a0968a', '#8b8176', '#5f7a52',
    '#475f3e', '#3f6f86', '#2f5466', '#e3d6c1',
    '#b9a888', '#8c7a60', '#cdd8e4', '#77879a',
    '#a86a6a', '#efcf3f', '#5a5a66', '#d6c7e0'
  ]);

  /* ── 小工具 ───────────────────────────────────── */
  function isInt(v) { return typeof v === 'number' && Number.isFinite(v) && Math.floor(v) === v; }
  function clamp(v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); }
  function hex2(n) { return ('0' + (n & 255).toString(16)).slice(-2); }
  function fnv1a(str) {
    let h = 0x811c9dc5;
    for (let i = 0; i < str.length; i++) h = Math.imul(h ^ str.charCodeAt(i), 0x01000193);
    return h >>> 0;
  }
  function hexToRgb(hex) {
    const s = String(hex || '').trim().replace('#', '');
    if (!/^[0-9a-fA-F]{6}$/.test(s)) return [0, 0, 0];
    return [parseInt(s.slice(0, 2), 16), parseInt(s.slice(2, 4), 16), parseInt(s.slice(4, 6), 16)];
  }
  function rgbToHex(r, g, b) { return '#' + hex2(r) + hex2(g) + hex2(b); }
  function shade(rgb, f) {
    return [clamp(Math.round(rgb[0] * f), 0, 255), clamp(Math.round(rgb[1] * f), 0, 255), clamp(Math.round(rgb[2] * f), 0, 255)];
  }

  /* ── 色彩：sRGB → Lab → ΔE76 ───────────────────── */
  function srgbToLinear(v) {
    const x = v / 255;
    return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
  }
  function rgbToLab(r, g, b) {
    const R = srgbToLinear(r), G = srgbToLinear(g), B = srgbToLinear(b);
    const X = (R * 0.4124 + G * 0.3576 + B * 0.1805) / 0.95047;
    const Y = (R * 0.2126 + G * 0.7152 + B * 0.0722) / 1.00000;
    const Z = (R * 0.0193 + G * 0.1192 + B * 0.9505) / 1.08883;
    const f = function (t) { return t > 0.008856 ? Math.cbrt(t) : (7.787 * t + 16 / 116); };
    const fx = f(X), fy = f(Y), fz = f(Z);
    return { L: 116 * fy - 16, a: 500 * (fx - fy), b: 200 * (fy - fz) };
  }
  function deltaE(l1, l2) {
    const dL = l1.L - l2.L, da = l1.a - l2.a, db = l1.b - l2.b;
    return Math.sqrt(dL * dL + da * da + db * db);
  }

  function paletteLabs(palette) {
    return (palette || PALETTE_16).map(function (hex) {
      const c = hexToRgb(hex);
      return { hex: hex, rgb: c, lab: rgbToLab(c[0], c[1], c[2]) };
    });
  }
  function nearestPalette(rgb, labs) {
    const lab = rgbToLab(rgb[0], rgb[1], rgb[2]);
    let best = 0, bestDE = Infinity;
    for (let i = 0; i < labs.length; i++) {
      const d = deltaE(lab, labs[i].lab);
      if (d < bestDE) { bestDE = d; best = i; }
    }
    return { index: best, rgb: labs[best].rgb, hex: labs[best].hex, deltaE: bestDE };
  }

  /* ── RGBA 缓冲 ─────────────────────────────────── */
  function isSprite(s) {
    return !!s && typeof s === 'object' && isInt(s.w) && isInt(s.h) && s.w > 0 && s.h > 0 &&
      s.data && typeof s.data.length === 'number' && s.data.length === s.w * s.h * 4;
  }
  function createSprite(w, h, rgba) {
    const W = Math.max(1, Math.round(w || 1)), H = Math.max(1, Math.round(h || 1));
    const s = { w: W, h: H, data: new Uint8ClampedArray(W * H * 4) };
    if (rgba) for (let i = 0; i < s.data.length; i += 4) {
      s.data[i] = rgba[0]; s.data[i + 1] = rgba[1]; s.data[i + 2] = rgba[2];
      s.data[i + 3] = rgba.length > 3 ? rgba[3] : 255;
    }
    return s;
  }
  function cloneSprite(s) {
    return { w: s.w, h: s.h, data: new Uint8ClampedArray(s.data) };
  }
  function getPixel(s, x, y) {
    if (x < 0 || y < 0 || x >= s.w || y >= s.h) return [0, 0, 0, 0];
    const i = (y * s.w + x) * 4;
    return [s.data[i], s.data[i + 1], s.data[i + 2], s.data[i + 3]];
  }
  function setPixel(s, x, y, rgba) {
    if (x < 0 || y < 0 || x >= s.w || y >= s.h) return;
    const i = (y * s.w + x) * 4;
    s.data[i] = rgba[0]; s.data[i + 1] = rgba[1]; s.data[i + 2] = rgba[2];
    s.data[i + 3] = rgba.length > 3 ? rgba[3] : 255;
  }
  function alphaCoverage(s, threshold) {
    const t = threshold == null ? 8 : threshold;
    let n = 0;
    for (let i = 3; i < s.data.length; i += 4) if (s.data[i] > t) n++;
    return n / (s.w * s.h);
  }
  function alphaBounds(s, threshold) {
    const t = threshold == null ? 8 : threshold;
    let x0 = s.w, y0 = s.h, x1 = -1, y1 = -1;
    for (let y = 0; y < s.h; y++) {
      for (let x = 0; x < s.w; x++) {
        if (s.data[(y * s.w + x) * 4 + 3] > t) {
          if (x < x0) x0 = x;
          if (x > x1) x1 = x;
          if (y < y0) y0 = y;
          if (y > y1) y1 = y;
        }
      }
    }
    if (x1 < x0) return null;
    return { x0: x0, y0: y0, x1: x1, y1: y1, w: x1 - x0 + 1, h: y1 - y0 + 1 };
  }
  function cropSprite(s, x0, y0, w, h) {
    const out = createSprite(w, h);
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const sx = x0 + x, sy = y0 + y;
        if (sx < 0 || sy < 0 || sx >= s.w || sy >= s.h) continue;
        const si = (sy * s.w + sx) * 4, di = (y * w + x) * 4;
        out.data[di] = s.data[si]; out.data[di + 1] = s.data[si + 1];
        out.data[di + 2] = s.data[si + 2]; out.data[di + 3] = s.data[si + 3];
      }
    }
    return out;
  }
  function blitSprite(dst, src, ox, oy) {
    for (let y = 0; y < src.h; y++) {
      const dy = oy + y;
      if (dy < 0 || dy >= dst.h) continue;
      for (let x = 0; x < src.w; x++) {
        const dx = ox + x;
        if (dx < 0 || dx >= dst.w) continue;
        const si = (y * src.w + x) * 4, di = (dy * dst.w + dx) * 4;
        const a = src.data[si + 3];
        if (!a) continue;
        dst.data[di] = src.data[si]; dst.data[di + 1] = src.data[si + 1];
        dst.data[di + 2] = src.data[si + 2]; dst.data[di + 3] = a;
      }
    }
  }

  function silhouetteStats(s, threshold) {
    const t = threshold == null ? 8 : threshold;
    const n = s.w * s.h;
    const seen = new Uint8Array(n);
    const stack = new Int32Array(n);
    let total = 0, largest = 0;
    for (let i = 0; i < n; i++) if (s.data[i * 4 + 3] > t) total++;
    for (let start = 0; start < n; start++) {
      if (seen[start] || s.data[start * 4 + 3] <= t) continue;
      let sp = 0, size = 0;
      stack[sp++] = start;
      seen[start] = 1;
      while (sp > 0) {
        const p = stack[--sp];
        size++;
        const x = p % s.w, y = (p - x) / s.w;
        if (x > 0 && !seen[p - 1] && s.data[(p - 1) * 4 + 3] > t) { seen[p - 1] = 1; stack[sp++] = p - 1; }
        if (x < s.w - 1 && !seen[p + 1] && s.data[(p + 1) * 4 + 3] > t) { seen[p + 1] = 1; stack[sp++] = p + 1; }
        if (y > 0 && !seen[p - s.w] && s.data[(p - s.w) * 4 + 3] > t) { seen[p - s.w] = 1; stack[sp++] = p - s.w; }
        if (y < s.h - 1 && !seen[p + s.w] && s.data[(p + s.w) * 4 + 3] > t) { seen[p + s.w] = 1; stack[sp++] = p + s.w; }
        if (size > n) break;
      }
      if (size > largest) largest = size;
    }
    return {
      opaque: total,
      ratio: total / n,
      largest: largest,
      largestRatio: total ? largest / total : 0
    };
  }

  /* ── 缩放（Lanczos3 / 盒式 / 最近邻；alpha 预乘） ── */
  function lanczos(x) {
    if (x === 0) return 1;
    if (Math.abs(x) >= 3) return 0;
    const px = Math.PI * x;
    return 3 * Math.sin(px) * Math.sin(px / 3) / (px * px);
  }
  function contributions(srcLen, dstLen, filter) {
    const out = new Array(dstLen);
    const scale = srcLen / dstLen;
    for (let i = 0; i < dstLen; i++) {
      const center = (i + 0.5) * scale - 0.5;
      if (filter === 'nearest') {
        const idx = clamp(Math.floor(center + 0.5), 0, srcLen - 1);
        out[i] = { idx: new Int32Array([idx]), w: new Float64Array([1]) };
        continue;
      }
      let radius, kernel;
      if (filter === 'box') {
        radius = Math.max(0.5, scale / 2);
        kernel = function (d) { return Math.abs(d) <= radius ? 1 : 0; };
      } else {
        const support = Math.max(1, scale);
        radius = 3 * support;
        kernel = function (d) { return lanczos(d / support); };
      }
      const i0 = Math.max(0, Math.ceil(center - radius));
      const i1 = Math.min(srcLen - 1, Math.floor(center + radius));
      const idx = [], ws = [];
      let sum = 0;
      for (let j = i0; j <= i1; j++) {
        const w = kernel(j - center);
        if (w === 0) continue;
        idx.push(j); ws.push(w); sum += w;
      }
      if (!idx.length) {
        const only = clamp(Math.round(center), 0, srcLen - 1);
        out[i] = { idx: new Int32Array([only]), w: new Float64Array([1]) };
      } else {
        for (let k = 0; k < ws.length; k++) ws[k] /= sum;
        out[i] = { idx: Int32Array.from(idx), w: Float64Array.from(ws) };
      }
    }
    return out;
  }
  function resize(s, tw, th, filter) {
    const W = Math.max(1, Math.round(tw)), H = Math.max(1, Math.round(th));
    if (!isSprite(s)) throw new Error('resize: 非法 sprite');
    if (W === s.w && H === s.h) return cloneSprite(s);
    const f = filter || 'lanczos';
    const cx = contributions(s.w, W, f);
    const cy = contributions(s.h, H, f);
    const tmp = new Float64Array(W * s.h * 4);
    for (let y = 0; y < s.h; y++) {
      for (let x = 0; x < W; x++) {
        const c = cx[x];
        let r = 0, g = 0, b = 0, a = 0;
        for (let k = 0; k < c.idx.length; k++) {
          const si = (y * s.w + c.idx[k]) * 4;
          const w = c.w[k];
          const al = s.data[si + 3] / 255;
          r += s.data[si] * al * w;
          g += s.data[si + 1] * al * w;
          b += s.data[si + 2] * al * w;
          a += s.data[si + 3] * w;
        }
        const ti = (y * W + x) * 4;
        tmp[ti] = r; tmp[ti + 1] = g; tmp[ti + 2] = b; tmp[ti + 3] = a;
      }
    }
    const out = new Uint8ClampedArray(W * H * 4);
    for (let y = 0; y < H; y++) {
      const c = cy[y];
      for (let x = 0; x < W; x++) {
        let r = 0, g = 0, b = 0, a = 0;
        for (let k = 0; k < c.idx.length; k++) {
          const si = (c.idx[k] * W + x) * 4;
          const w = c.w[k];
          r += tmp[si] * w; g += tmp[si + 1] * w; b += tmp[si + 2] * w; a += tmp[si + 3] * w;
        }
        const oi = (y * W + x) * 4;
        if (a > 0.5) {
          out[oi] = clamp(Math.round(r * 255 / a), 0, 255);
          out[oi + 1] = clamp(Math.round(g * 255 / a), 0, 255);
          out[oi + 2] = clamp(Math.round(b * 255 / a), 0, 255);
          out[oi + 3] = clamp(Math.round(a), 0, 255);
        }
      }
    }
    return { w: W, h: H, data: out };
  }

  /* ── 后处理链 ─────────────────────────────────── */
  function stripBackground(s, opts) {
    const o = opts || {};
    const cov = alphaCoverage(s, 0);
    if (cov < 0.995) return { sprite: cloneSprite(s), keyed: false, removed: 0 };
    const corners = [[0, 0], [s.w - 1, 0], [0, s.h - 1], [s.w - 1, s.h - 1]];
    let cr = 0, cg = 0, cb = 0;
    for (let i = 0; i < corners.length; i++) {
      const p = getPixel(s, corners[i][0], corners[i][1]);
      cr += p[0]; cg += p[1]; cb += p[2];
    }
    cr /= 4; cg /= 4; cb /= 4;
    const tol = o.tolerance == null ? 24 : o.tolerance;
    const out = cloneSprite(s);
    const n = s.w * s.h;
    const seen = new Uint8Array(n);
    const queue = new Int32Array(n);
    let qh = 0, qt = 0;
    function match(p) {
      return Math.abs(p[0] - cr) <= tol && Math.abs(p[1] - cg) <= tol && Math.abs(p[2] - cb) <= tol;
    }
    for (let x = 0; x < s.w; x++) {
      for (let k = 0; k < 2; k++) {
        const y = k === 0 ? 0 : s.h - 1;
        const p = y * s.w + x;
        if (!seen[p] && match(getPixel(s, x, y))) { seen[p] = 1; queue[qt++] = p; }
      }
    }
    for (let y = 0; y < s.h; y++) {
      for (let k = 0; k < 2; k++) {
        const x = k === 0 ? 0 : s.w - 1;
        const p = y * s.w + x;
        if (!seen[p] && match(getPixel(s, x, y))) { seen[p] = 1; queue[qt++] = p; }
      }
    }
    let removed = 0;
    while (qh < qt) {
      const p = queue[qh++];
      const x = p % s.w, y = (p - x) / s.w;
      out.data[p * 4 + 3] = 0;
      removed++;
      const nb = [
        x > 0 ? p - 1 : -1, x < s.w - 1 ? p + 1 : -1,
        y > 0 ? p - s.w : -1, y < s.h - 1 ? p + s.w : -1
      ];
      for (let k = 0; k < 4; k++) {
        const q = nb[k];
        if (q < 0 || seen[q]) continue;
        const qx = q % s.w, qy = (q - qx) / s.w;
        if (match(getPixel(s, qx, qy))) { seen[q] = 1; queue[qt++] = q; }
      }
    }
    if (removed / n < 0.05) return { sprite: cloneSprite(s), keyed: false, removed: 0 };
    return { sprite: out, keyed: true, removed: removed };
  }

  function quantize(s, palette, maxDE) {
    const pal = palette && palette.length ? palette.slice() : PALETTE_16.slice();
    const labs = paletteLabs(pal);
    const limit = maxDE == null ? MAX_DELTA_E : maxDE;
    const out = cloneSprite(s);
    const cache = new Map();
    let total = 0, within = 0, sumDE = 0, worst = 0;
    for (let i = 0; i < s.data.length; i += 4) {
      if (s.data[i + 3] <= 8) continue;
      const r = s.data[i], g = s.data[i + 1], b = s.data[i + 2];
      const key = (r << 16) | (g << 8) | b;
      let hit = cache.get(key);
      if (!hit) {
        hit = nearestPalette([r, g, b], labs);
        cache.set(key, hit);
      }
      total++;
      sumDE += hit.deltaE;
      if (hit.deltaE <= limit) within++;
      if (hit.deltaE > worst) worst = hit.deltaE;
      out.data[i] = hit.rgb[0]; out.data[i + 1] = hit.rgb[1]; out.data[i + 2] = hit.rgb[2];
    }
    return {
      sprite: out,
      palette: pal,
      stats: {
        total: total,
        paletteSize: pal.length,
        ratioWithin: total ? within / total : 0,
        meanDE: total ? sumDE / total : 0,
        maxDE: worst,
        maxAllowedDE: limit
      }
    };
  }

  function fitToCanvas(s, size, padRatio) {
    const S = Math.max(1, Math.round(size || 128));
    const b = alphaBounds(s);
    if (!b) return createSprite(S, S);
    const pad = padRatio == null ? PAD_RATIO : padRatio;
    const inner = Math.max(1, Math.round(S * (1 - 2 * pad)));
    const k = Math.min(inner / b.w, inner / b.h);
    const tw = Math.max(1, Math.round(b.w * k));
    const th = Math.max(1, Math.round(b.h * k));
    const cut = cropSprite(s, b.x0, b.y0, b.w, b.h);
    const small = resize(cut, tw, th, 'lanczos');
    const out = createSprite(S, S);
    blitSprite(out, small, Math.floor((S - tw) / 2), Math.floor((S - th) / 2));
    return out;
  }

  function featherAlpha(s, radius) {
    const r = Math.max(0, Math.round(radius == null ? 1 : radius));
    const out = cloneSprite(s);
    if (!r) return out;
    const alpha = new Uint8ClampedArray(s.w * s.h);
    for (let i = 0; i < alpha.length; i++) alpha[i] = s.data[i * 4 + 3];
    for (let y = 0; y < s.h; y++) {
      for (let x = 0; x < s.w; x++) {
        const a = alpha[y * s.w + x];
        if (a === 0) continue;
        let boundary = a < 255;
        if (!boundary) {
          if ((x > 0 && alpha[y * s.w + x - 1] < 128) ||
            (x < s.w - 1 && alpha[y * s.w + x + 1] < 128) ||
            (y > 0 && alpha[(y - 1) * s.w + x] < 128) ||
            (y < s.h - 1 && alpha[(y + 1) * s.w + x] < 128)) boundary = true;
        }
        if (!boundary) continue;
        let sum = 0, n = 0;
        for (let dy = -r; dy <= r; dy++) {
          const yy = y + dy;
          if (yy < 0 || yy >= s.h) continue;
          for (let dx = -r; dx <= r; dx++) {
            const xx = x + dx;
            if (xx < 0 || xx >= s.w) continue;
            sum += alpha[yy * s.w + xx]; n++;
          }
        }
        if (n) out.data[(y * s.w + x) * 4 + 3] = Math.round(sum / n);
      }
    }
    return out;
  }

  function outlineSprite(s, opts) {
    const o = opts || {};
    const color = o.color || [42, 42, 48];
    const alpha = o.alpha == null ? 153 : o.alpha;
    const out = cloneSprite(s);
    for (let y = 0; y < s.h; y++) {
      for (let x = 0; x < s.w; x++) {
        if (s.data[(y * s.w + x) * 4 + 3] !== 0) continue;
        const near = (x > 0 && s.data[(y * s.w + x - 1) * 4 + 3] > 40) ||
          (x < s.w - 1 && s.data[(y * s.w + x + 1) * 4 + 3] > 40) ||
          (y > 0 && s.data[((y - 1) * s.w + x) * 4 + 3] > 40) ||
          (y < s.h - 1 && s.data[((y + 1) * s.w + x) * 4 + 3] > 40);
        if (!near) continue;
        setPixel(out, x, y, [color[0], color[1], color[2], alpha]);
      }
    }
    return out;
  }

  function postprocess(s, opts) {
    const o = opts || {};
    if (!isSprite(s)) throw new Error('postprocess: 非法 sprite');
    const kind = KINDS.indexOf(o.kind) >= 0 ? o.kind : 'prop';
    const size = o.target || TARGET[kind] || 256;
    const cut = stripBackground(s, o);
    const first = quantize(cut.sprite, o.palette, o.maxDE);
    const fitted = fitToCanvas(first.sprite, size, o.pad);
    const feathered = featherAlpha(fitted, o.feather == null ? 1 : o.feather);
    const outlined = o.outline ? outlineSprite(feathered, o.outlineOpts) : feathered;
    const last = quantize(outlined, o.palette, o.maxDE);
    const steps = ['strip-background', 'palette-quantize', 'fit-canvas', 'feather-alpha'];
    steps.push(o.outline ? 'outline' : 'no-outline');
    steps.push('palette-snap');
    return {
      sprite: last.sprite,
      report: {
        kind: kind,
        target: { w: size, h: size },
        steps: steps,
        cutout: { keyed: cut.keyed, removed: cut.removed },
        quantize: first.stats,
        palette: first.palette
      }
    };
  }

  /* ── 机检 ─────────────────────────────────────── */
  function normalizeTarget(t) {
    if (isInt(t) && t > 0) return { w: t, h: t };
    if (t && isInt(t.w) && isInt(t.h) && t.w > 0 && t.h > 0) return { w: t.w, h: t.h };
    return null;
  }

  function inspect(s, opts) {
    const o = opts || {};
    const items = [];
    function add(code, name, level, pass, msg, value) {
      items.push({ code: code, name: name, level: level, ok: !!pass, msg: msg, value: value });
    }
    if (!isSprite(s)) {
      return { ok: false, items: [{ code: 'AS00', name: '图像', level: 'error', ok: false, msg: '非法图像缓冲', value: null }], errors: [{ code: 'AS00' }], bytes: 0 };
    }

    const target = normalizeTarget(o.target);
    if (target) {
      add('AS01', '尺寸', 'error', s.w === target.w && s.h === target.h,
        '尺寸 ' + s.w + '×' + s.h + '（要求 ' + target.w + '×' + target.h + '）', { w: s.w, h: s.h });
    } else {
      add('AS01', '尺寸', 'skip', true, '未指定目标尺寸（跳过）', null);
    }

    const cov = alphaCoverage(s, o.alphaThreshold == null ? 8 : o.alphaThreshold);
    const minA = o.minAlpha == null ? MIN_ALPHA : o.minAlpha;
    const maxA = o.maxAlpha == null ? MAX_ALPHA : o.maxAlpha;
    add('AS02', '透明覆盖率', 'error', cov >= minA && cov <= maxA,
      '覆盖率 ' + (cov * 100).toFixed(1) + '%（要求 ' + (minA * 100) + '%~' + (maxA * 100) + '%）', cov);

    const sil = silhouetteStats(s, o.alphaThreshold);
    const minSil = o.minSilhouetteRatio == null ? MIN_SILHOUETTE : o.minSilhouetteRatio;
    add('AS03', '剪影连通', 'error', sil.opaque > 0 && sil.largestRatio >= minSil,
      '主体占比 ' + (sil.largestRatio * 100).toFixed(1) + '%（要求 ≥' + (minSil * 100).toFixed(0) + '%）', sil);

    const q = o.report && o.report.quantize;
    const minPal = o.minPaletteRatio == null ? MIN_PALETTE_RATIO : o.minPaletteRatio;
    if (q && Number.isFinite(q.ratioWithin)) {
      add('AS04', '世界色板', 'error', q.ratioWithin >= minPal,
        '色板内 ' + (q.ratioWithin * 100).toFixed(1) + '%（要求 ≥' + (minPal * 100).toFixed(0) + '%，ΔE≤' + (q.maxAllowedDE == null ? MAX_DELTA_E : q.maxAllowedDE) + '）', q);
    } else {
      add('AS04', '世界色板', 'skip', true, '缺少量化报告（跳过）', null);
    }

    let ocrText = null;
    if (typeof o.ocr === 'function') {
      try {
        const r = o.ocr(s);
        ocrText = typeof r === 'string' ? r : (r && typeof r.text === 'string' ? r.text : '');
      } catch (e) { ocrText = null; }
      if (ocrText == null) add('AS05', '文字', 'error', false, 'OCR 适配器异常', null);
      else add('AS05', '文字', 'error', ocrText.trim() === '', ocrText.trim() ? '检出文字：' + ocrText.trim().slice(0, 24) : '未检出文字', ocrText);
    } else {
      add('AS05', '文字', 'skip', true, '未接 OCR（跳过，人工复核）', null);
    }

    let hits = null;
    if (typeof o.compliance === 'function') {
      try {
        const r = o.compliance(s, o.prompt);
        hits = Array.isArray(r) ? r : (r && Array.isArray(r.hits) ? r.hits : []);
      } catch (e) { hits = ['adapter-error']; }
      add('AS06', '合规', 'error', hits.length === 0,
        hits.length ? '命中 ' + hits.length + ' 项：' + hits.slice(0, 3).join(',') : '敏感内容命中 0', hits);
    } else {
      add('AS06', '合规', 'skip', true, '未接合规过滤（跳过）', null);
    }

    const bytes = Number.isFinite(o.bytes) && o.bytes > 0 ? o.bytes : estimatePngSize(s);
    const maxB = o.maxBytes == null ? MAX_BYTES : o.maxBytes;
    add('AS07', '文件体积', 'error', bytes <= maxB,
      (bytes / 1024).toFixed(1) + 'KB（要求 ≤' + (maxB / 1024).toFixed(0) + 'KB）', bytes);

    if (o.png) {
      const sigOk = o.png.length >= 8 && o.png[0] === 137 && o.png[1] === 80 && o.png[2] === 78 && o.png[3] === 71 &&
        o.png[4] === 13 && o.png[5] === 10 && o.png[6] === 26 && o.png[7] === 10;
      add('AS08', 'PNG 编码', 'error', sigOk, sigOk ? 'PNG 签名有效' : 'PNG 签名无效', null);
    } else {
      add('AS08', 'PNG 编码', 'skip', true, '未提供编码件（跳过）', null);
    }

    const errors = items.filter(function (i) { return i.level === 'error' && !i.ok; });
    return { ok: errors.length === 0, items: items, errors: errors, coverage: cov, silhouette: sil, bytes: bytes };
  }

  /* ── PNG 编码（自带 stored-deflate，浏览器 / Node 通用） ── */
  const CRC_TABLE = (function () {
    const t = new Int32Array(256);
    for (let n = 0; n < 256; n++) {
      let c = n;
      for (let k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
      t[n] = c;
    }
    return t;
  })();
  function crc32(buf) {
    let c = 0xFFFFFFFF;
    for (let i = 0; i < buf.length; i++) c = CRC_TABLE[(c ^ buf[i]) & 0xFF] ^ (c >>> 8);
    return (c ^ 0xFFFFFFFF) >>> 0;
  }
  function adler32(buf) {
    let a = 1, b = 0;
    for (let i = 0; i < buf.length; i++) {
      a = (a + buf[i]) % 65521;
      b = (b + a) % 65521;
    }
    return ((b << 16) | a) >>> 0;
  }
  function pushU32(arr, n) {
    arr.push((n >>> 24) & 255, (n >>> 16) & 255, (n >>> 8) & 255, n & 255);
  }
  function chunkBytes(type, data) {
    const out = [];
    pushU32(out, data.length);
    const td = [];
    for (let i = 0; i < 4; i++) td.push(type.charCodeAt(i) & 255);
    for (let i = 0; i < td.length; i++) out.push(td[i]);
    for (let i = 0; i < data.length; i++) out.push(data[i]);
    const crcBuf = new Uint8Array(td.length + data.length);
    crcBuf.set(td, 0);
    crcBuf.set(data, td.length);
    pushU32(out, crc32(crcBuf));
    return out;
  }
  function storedZlib(raw) {
    const blocks = [];
    let pos = 0;
    while (pos < raw.length) {
      const len = Math.min(65535, raw.length - pos);
      blocks.push({ len: len, start: pos });
      pos += len;
    }
    if (!blocks.length) blocks.push({ len: 0, start: 0 });
    const out = new Uint8Array(2 + blocks.length * 5 + raw.length + 4);
    out[0] = 0x78; out[1] = 0x01;
    let o = 2;
    for (let i = 0; i < blocks.length; i++) {
      const bl = blocks[i];
      out[o++] = i === blocks.length - 1 ? 1 : 0;
      out[o++] = bl.len & 255;
      out[o++] = (bl.len >>> 8) & 255;
      out[o++] = (~bl.len) & 255;
      out[o++] = ((~bl.len) >>> 8) & 255;
      out.set(raw.subarray(bl.start, bl.start + bl.len), o);
      o += bl.len;
    }
    const ad = adler32(raw);
    out[o++] = (ad >>> 24) & 255;
    out[o++] = (ad >>> 16) & 255;
    out[o++] = (ad >>> 8) & 255;
    out[o++] = ad & 255;
    return out.subarray(0, o);
  }
  function encodePNG(s) {
    if (!isSprite(s)) throw new Error('encodePNG: 非法 sprite');
    const stride = s.w * 4 + 1;
    const raw = new Uint8Array(stride * s.h);
    for (let y = 0; y < s.h; y++) {
      raw[y * stride] = 0;
      raw.set(s.data.subarray(y * s.w * 4, (y + 1) * s.w * 4), y * stride + 1);
    }
    const ihdr = [];
    pushU32(ihdr, s.w);
    pushU32(ihdr, s.h);
    ihdr.push(8, 6, 0, 0, 0);
    const idat = storedZlib(raw);
    const out = [];
    const sig = [137, 80, 78, 71, 13, 10, 26, 10];
    for (let i = 0; i < sig.length; i++) out.push(sig[i]);
    const parts = [
      chunkBytes('IHDR', Uint8Array.from(ihdr)),
      chunkBytes('IDAT', idat),
      chunkBytes('IEND', new Uint8Array(0))
    ];
    for (let p = 0; p < parts.length; p++) for (let i = 0; i < parts[p].length; i++) out.push(parts[p][i]);
    return Uint8Array.from(out);
  }
  function estimatePngSize(s) {
    let body = 0;
    for (let y = 0; y < s.h; y++) {
      body += 1;
      let runs = 1, prev = -1;
      for (let x = 0; x < s.w; x++) {
        const i = (y * s.w + x) * 4;
        const key = ((s.data[i] << 24) | (s.data[i + 1] << 16) | (s.data[i + 2] << 8) | s.data[i + 3]) >>> 0;
        if (x > 0 && key !== prev) runs++;
        prev = key;
      }
      body += runs * 5;
    }
    return 8 + 25 + 12 + body;
  }

  /* ── 提示词 ───────────────────────────────────── */
  const BANNED_RE = /\b(photorealistic|3d render|octane|text|letters|watermark|logo|signature|fisheye|neon|blurry)\b/gi;
  const BANNED_CN = /文字|水印|商标|签名|真人照片/g;

  function sanitize(desc) {
    const warnings = [];
    let out = String(desc).replace(BANNED_RE, function (m) { warnings.push('W_PROMPT_BANNED:' + m); return ''; });
    out = out.replace(BANNED_CN, function (m) { warnings.push('W_PROMPT_BANNED:' + m); return ''; });
    out = out.replace(/\s*,\s*(?=,)/g, ',').replace(/\s{2,}/g, ' ').replace(/^[\s,]+|[\s,]+$/g, '');
    return { text: out, warnings: warnings };
  }
  function seedFrom(text) { return fnv1a(String(text)) || 0x1f123bb5; }

  const TEMPLATES = {
    building: function (d) { return d + ', low-rise building, concrete walls, flat roof, small windows with warm interior light, rooftop details'; },
    prop: function (d) { return d + ', single prop, clean silhouette, simple materials'; },
    surface: function (d) { return 'seamless tiling texture, top-down orthographic, ' + d + ', flat lighting, no shadows, no perspective, tileable edges'; },
    landmark: function (d) { return d + ', iconic silhouette, clean shading'; }
  };

  function buildPrompt(desc, kind) {
    if (typeof desc !== 'string' || !desc.trim()) return { ok: false, code: 'E_DESC', msg: '提示词不能为空' };
    const raw = desc.trim();
    if (raw.length > 200) return { ok: false, code: 'E_DESC', msg: '提示词超 200 字' };
    const k = kind == null || kind === '' ? 'prop' : String(kind);
    if (KINDS.indexOf(k) < 0) return { ok: false, code: 'E_KIND', msg: '未知资产类别：' + k };
    const clean = sanitize(raw);
    if (!clean.text) return { ok: false, code: 'E_DESC', msg: '提示词清洗后为空' };
    const anchor = k === 'surface' ? SURFACE_ANCHOR : STYLE_ANCHOR;
    const body = TEMPLATES[k](clean.text);
    const positive = body + ', ' + anchor;
    return {
      ok: true,
      kind: k,
      description: clean.text,
      positive: positive,
      negative: NEGATIVE_PROMPT,
      params: {
        width: PARAMS.width, height: PARAMS.height, steps: PARAMS.steps,
        cfg: PARAMS.cfg, sampler: PARAMS.sampler, batch: PARAMS.batch
      },
      model: { name: MODELS.primary.name, version: MODELS.primary.version },
      seed: seedFrom(k + '|' + clean.text),
      warnings: clean.warnings
    };
  }

  /* ── 本地占位生成器（演示/测试用；护照会如实记录 mode） ── */
  function proceduralSprite(prompt, opts) {
    const o = opts || {};
    const S = Math.max(32, Math.round(o.size || 512));
    const seed = (prompt && prompt.seed) >>> 0 || 0x1f123bb5;
    let state = seed;
    function rnd() {
      state ^= (state << 13); state >>>= 0;
      state ^= (state >>> 17);
      state ^= (state << 5); state >>>= 0;
      return state / 4294967296;
    }
    const top = hexToRgb(PALETTE_16[Math.floor(rnd() * PALETTE_16.length)]);
    const labs = paletteLabs(PALETTE_16);
    const left = nearestPalette(shade(top, 0.8), labs).rgb;
    const right = nearestPalette(shade(top, 0.6), labs).rgb;
    const s = createSprite(S, S);
    const cx = S / 2;
    const topCy = S * 0.36;
    const halfW = S * 0.34;
    const halfH = S * 0.17;
    const bodyH = S * 0.30;
    for (let y = 0; y < S; y++) {
      for (let x = 0; x < S; x++) {
        const px = x + 0.5, py = y + 0.5;
        const dx = Math.abs(px - cx) / halfW;
        const dy = Math.abs(py - topCy) / halfH;
        if (dx + dy <= 1) {
          setPixel(s, x, y, [top[0], top[1], top[2], 255]);
          continue;
        }
        if (py >= topCy && py <= topCy + bodyH) {
          const t = (py - topCy) / bodyH;
          const hw = halfW * (1 - 0.12 * t);
          if (Math.abs(px - cx) <= hw) {
            const c = px < cx ? left : right;
            setPixel(s, x, y, [c[0], c[1], c[2], 255]);
          }
        }
      }
    }
    return s;
  }

  /* ── 资产护照 ─────────────────────────────────── */
  function contentHash(s) {
    let h1 = 0x811c9dc5, h2 = 0x01000193;
    const feed = function (b) {
      h1 = Math.imul(h1 ^ b, 0x01000193);
      h2 = Math.imul(h2 ^ b, 0x85ebca6b);
    };
    feed(s.w & 255); feed(s.w >>> 8); feed(s.h & 255); feed(s.h >>> 8);
    for (let i = 0; i < s.data.length; i++) feed(s.data[i]);
    return (h1 >>> 0).toString(16).padStart(8, '0') + (h2 >>> 0).toString(16).padStart(8, '0');
  }

  function createPassport(o) {
    const sprite = o.sprite;
    return {
      schema: PASSPORT_SCHEMA,
      version: 1,
      id: o.id,
      name: o.name || o.id,
      kind: o.kind,
      size: { w: sprite.w, h: sprite.h },
      bytes: o.bytes,
      hash: contentHash(sprite),
      prompt: {
        description: o.prompt.description,
        positive: o.prompt.positive,
        negative: o.prompt.negative,
        params: Object.assign({}, o.prompt.params),
        seed: o.prompt.seed
      },
      model: o.model,
      post: {
        target: o.post.target,
        steps: o.post.steps.slice(),
        quantize: Object.assign({}, o.post.quantize),
        palette: o.post.palette.slice()
      },
      checks: {
        ok: !!o.checks.ok,
        items: o.checks.items.map(function (it) { return Object.assign({}, it); })
      },
      at: o.at || new Date().toISOString()
    };
  }

  function deepFreeze(v) {
    if (!v || typeof v !== 'object') return v;
    Object.freeze(v);
    const keys = Object.keys(v);
    for (let i = 0; i < keys.length; i++) deepFreeze(v[keys[i]]);
    return v;
  }
  function freezePassport(p) { return deepFreeze(p); }

  function verifyPassport(p) {
    const missing = [], invalid = [];
    if (!p || typeof p !== 'object') return { ok: false, missing: ['passport'], invalid: [] };
    if (p.schema !== PASSPORT_SCHEMA) invalid.push('schema');
    if (p.version !== 1) invalid.push('version');
    if (typeof p.id !== 'string' || !/^[a-z0-9][a-z0-9-]{1,39}$/.test(p.id)) invalid.push('id');
    if (!p.size || !isInt(p.size.w) || !isInt(p.size.h) || p.size.w <= 0 || p.size.h <= 0) invalid.push('size');
    if (typeof p.hash !== 'string' || !/^[0-9a-f]{16}$/.test(p.hash)) invalid.push('hash');
    if (!(p.bytes > 0)) invalid.push('bytes');
    if (typeof p.at !== 'string' || !p.at) invalid.push('at');
    if (!p.prompt || typeof p.prompt !== 'object') missing.push('prompt');
    else {
      if (!p.prompt.positive) invalid.push('prompt.positive');
      if (!p.prompt.negative) invalid.push('prompt.negative');
      if (!p.prompt.params || !isInt(p.prompt.params.width) || !isInt(p.prompt.params.steps)) invalid.push('prompt.params');
      if (!isInt(p.prompt.seed) || p.prompt.seed < 0) invalid.push('prompt.seed');
    }
    if (!p.model || !p.model.name || !p.model.version) missing.push('model');
    if (!p.checks || typeof p.checks.ok !== 'boolean' || !Array.isArray(p.checks.items)) missing.push('checks');
    if (!p.post || !Array.isArray(p.post.steps) || !p.post.target) missing.push('post');
    return { ok: missing.length === 0 && invalid.length === 0, missing: missing, invalid: invalid };
  }

  function passportSummary(p) {
    if (!p) return '';
    const bits = [
      p.id,
      p.size ? p.size.w + '×' + p.size.h : '?',
      p.checks && p.checks.ok ? '机检通过' : '机检未过',
      (p.model && p.model.name ? p.model.name : '?') + ' #' + (p.prompt ? p.prompt.seed : '?'),
      p.bytes ? Math.round(p.bytes / 1024) + 'KB' : '?'
    ];
    return bits.join(' · ');
  }

  /* ── 入册（只增不减） ─────────────────────────── */
  function validateEntry(e) {
    if (!e || typeof e !== 'object') return { ok: false, code: 'E_ENTRY', msg: '条目不是对象' };
    if (typeof e.id !== 'string' || !/^[a-z0-9][a-z0-9-]{1,39}$/.test(e.id)) return { ok: false, code: 'E_ENTRY', msg: '资产 id 非法' };
    if (typeof e.name !== 'string' || !e.name.trim() || e.name.length > 32) return { ok: false, code: 'E_ENTRY', msg: '资产名称非法' };
    if (ENTRY_KINDS.indexOf(e.kind) < 0) return { ok: false, code: 'E_ENTRY', msg: '资产类别非法：' + e.kind };
    if (!Array.isArray(e.tiles) || e.tiles.length !== 2 || !isInt(e.tiles[0]) || !isInt(e.tiles[1]) ||
      e.tiles[0] < 1 || e.tiles[0] > 8 || e.tiles[1] < 1 || e.tiles[1] > 8)
      return { ok: false, code: 'E_ENTRY', msg: '占格 tiles 非法' };
    if (typeof e.license !== 'string' || !e.license) return { ok: false, code: 'E_LICENSE', msg: '缺少授权声明' };
    if (LICENSES.indexOf(e.license) < 0) return { ok: false, code: 'E_LICENSE', msg: '授权类型未知：' + e.license };
    if (typeof e.source !== 'string' || !e.source) return { ok: false, code: 'E_ENTRY', msg: '缺少来源' };
    if (e.place !== undefined) {
      if (!Array.isArray(e.place) || !e.place.length) return { ok: false, code: 'E_ENTRY', msg: 'place 必须是非空数组' };
      for (let i = 0; i < e.place.length; i++) if (PLACES.indexOf(e.place[i]) < 0)
        return { ok: false, code: 'E_ENTRY', msg: 'place 只能取 indoor / outdoor' };
    }
    return { ok: true };
  }

  function toRegistryEntry(passport, opts) {
    const o = opts || {};
    const e = {
      id: passport.id,
      name: o.name || passport.name,
      kind: passport.kind,
      tiles: (o.tiles || TILES[passport.kind] || [1, 1]).slice(),
      license: o.license || 'ugc',
      source: o.source || 'generated'
    };
    if (Array.isArray(o.place) && o.place.length) e.place = o.place.slice();
    return e;
  }

  function appendAsset(registry, entry) {
    if (!registry || typeof registry !== 'object' || !Array.isArray(registry.assets))
      return { ok: false, code: 'E_SCHEMA', msg: '注册表缺少 assets[]' };
    if (registry.schema && registry.schema !== REGISTRY_SCHEMA)
      return { ok: false, code: 'E_SCHEMA', msg: '注册表 schema 不符：' + registry.schema };
    const v = validateEntry(entry);
    if (!v.ok) return v;
    for (let i = 0; i < registry.assets.length; i++) {
      if (registry.assets[i] && registry.assets[i].id === entry.id)
        return { ok: false, code: 'E_DUP', msg: '资产已登记：' + entry.id };
    }
    let next;
    try { next = JSON.parse(JSON.stringify(registry)); }
    catch (e) { return { ok: false, code: 'E_SCHEMA', msg: '注册表不可序列化' }; }
    next.assets.push(JSON.parse(JSON.stringify(entry)));
    return { ok: true, code: 'ADDED', registry: next };
  }

  function stableEntry(e) {
    const keys = Object.keys(e).sort();
    const out = {};
    for (let i = 0; i < keys.length; i++) out[keys[i]] = e[keys[i]];
    return JSON.stringify(out);
  }

  function diffRegistry(before, after) {
    const b = (before && Array.isArray(before.assets)) ? before.assets : [];
    const a = (after && Array.isArray(after.assets)) ? after.assets : [];
    const byA = new Map();
    for (let i = 0; i < a.length; i++) if (a[i] && a[i].id) byA.set(a[i].id, a[i]);
    const byB = new Map();
    for (let i = 0; i < b.length; i++) if (b[i] && b[i].id) byB.set(b[i].id, b[i]);
    const removedIds = [], addedIds = [], changedIds = [], removedKeys = [];
    for (const id of byB.keys()) if (!byA.has(id)) removedIds.push(id);
    for (const id of byA.keys()) if (!byB.has(id)) addedIds.push(id);
    for (const id of byB.keys()) {
      if (!byA.has(id)) continue;
      const oldE = byB.get(id), newE = byA.get(id);
      if (stableEntry(oldE) !== stableEntry(newE)) changedIds.push(id);
      for (const k of Object.keys(oldE)) if (!(k in newE)) removedKeys.push(id + '.' + k);
    }
    return {
      ok: removedIds.length === 0 && changedIds.length === 0 && removedKeys.length === 0,
      removedIds: removedIds,
      addedIds: addedIds,
      changedIds: changedIds,
      removedKeys: removedKeys
    };
  }

  /* ── 端到端 ───────────────────────────────────── */
  function suggestId(prompt, sprite) {
    return 'ugc-' + (prompt.seed >>> 0).toString(36) + '-' + contentHash(sprite).slice(0, 6);
  }

  function finish(input, deps, prompt, generated) {
    const g = generated && generated.sprite ? generated : { sprite: generated };
    if (!isSprite(g.sprite)) return { ok: false, code: 'E_GEN', msg: '生成器未返回合法 sprite', prompt: prompt };
    const model = g.model || { name: 'offline-procedural', version: '1', mode: 'placeholder' };
    const target = input.target || TARGET[prompt.kind] || 256;
    const post = postprocess(g.sprite, {
      kind: prompt.kind,
      target: target,
      palette: input.palette,
      maxDE: input.maxDE,
      feather: input.feather,
      pad: input.pad,
      outline: !!input.outline,
      outlineOpts: input.outlineOpts
    });
    const png = encodePNG(post.sprite);
    const bytes = typeof deps.bytes === 'function' ? deps.bytes(post.sprite) : estimatePngSize(post.sprite);
    const checks = inspect(post.sprite, {
      target: post.report.target,
      report: post.report,
      bytes: bytes,
      png: png,
      ocr: deps.ocr,
      compliance: deps.compliance,
      prompt: prompt,
      minAlpha: input.minAlpha,
      maxAlpha: input.maxAlpha,
      minPaletteRatio: input.minPaletteRatio,
      maxBytes: input.maxBytes
    });
    const id = input.id || suggestId(prompt, post.sprite);
    const name = input.name || prompt.description.slice(0, 32);
    const passport = createPassport({
      id: id,
      name: name,
      kind: prompt.kind,
      sprite: post.sprite,
      bytes: bytes,
      prompt: prompt,
      model: model,
      post: post.report,
      checks: checks,
      at: input.now
    });
    const entry = checks.ok ? toRegistryEntry(passport, {
      tiles: input.tiles,
      place: input.place,
      license: input.license,
      source: input.source
    }) : null;
    return {
      ok: checks.ok,
      code: checks.ok ? 'PASS' : 'E_CHECK',
      prompt: prompt,
      sprite: post.sprite,
      model: model,
      png: png,
      post: post.report,
      checks: checks,
      passport: passport,
      entry: entry
    };
  }

  function runPipeline(input, deps) {
    const i = input || {};
    const d = deps || {};
    const prompt = buildPrompt(i.desc, i.kind);
    if (!prompt.ok) return { ok: false, code: prompt.code, msg: prompt.msg, prompt: null };
    let generated;
    try { generated = d.generate ? d.generate(prompt) : proceduralSprite(prompt); }
    catch (e) { return { ok: false, code: 'E_GEN', msg: String((e && e.message) || e), prompt: prompt }; }
    return finish(i, d, prompt, generated);
  }

  async function runPipelineAsync(input, deps) {
    const i = input || {};
    const d = deps || {};
    const prompt = buildPrompt(i.desc, i.kind);
    if (!prompt.ok) return { ok: false, code: prompt.code, msg: prompt.msg, prompt: null };
    let generated;
    try { generated = d.generate ? await d.generate(prompt) : proceduralSprite(prompt); }
    catch (e) { return { ok: false, code: 'E_GEN', msg: String((e && e.message) || e), prompt: prompt }; }
    return finish(i, d, prompt, generated);
  }

  return {
    VERSION: VERSION,
    PASSPORT_SCHEMA: PASSPORT_SCHEMA,
    REGISTRY_SCHEMA: REGISTRY_SCHEMA,
    STYLE_ANCHOR: STYLE_ANCHOR,
    SURFACE_ANCHOR: SURFACE_ANCHOR,
    NEGATIVE_PROMPT: NEGATIVE_PROMPT,
    PARAMS: PARAMS,
    MODELS: MODELS,
    KINDS: KINDS,
    TARGET: TARGET,
    TILES: TILES,
    CATALOG: CATALOG,
    PALETTE_16: PALETTE_16,
    MAX_BYTES: MAX_BYTES,
    MIN_ALPHA: MIN_ALPHA,
    MAX_ALPHA: MAX_ALPHA,
    MIN_PALETTE_RATIO: MIN_PALETTE_RATIO,
    MAX_DELTA_E: MAX_DELTA_E,
    isSprite: isSprite,
    createSprite: createSprite,
    cloneSprite: cloneSprite,
    getPixel: getPixel,
    setPixel: setPixel,
    hexToRgb: hexToRgb,
    rgbToHex: rgbToHex,
    rgbToLab: rgbToLab,
    deltaE: deltaE,
    paletteLabs: paletteLabs,
    nearestPalette: nearestPalette,
    alphaCoverage: alphaCoverage,
    alphaBounds: alphaBounds,
    cropSprite: cropSprite,
    silhouetteStats: silhouetteStats,
    resize: resize,
    stripBackground: stripBackground,
    quantize: quantize,
    fitToCanvas: fitToCanvas,
    featherAlpha: featherAlpha,
    outlineSprite: outlineSprite,
    postprocess: postprocess,
    inspect: inspect,
    encodePNG: encodePNG,
    estimatePngSize: estimatePngSize,
    buildPrompt: buildPrompt,
    sanitize: sanitize,
    seedFrom: seedFrom,
    proceduralSprite: proceduralSprite,
    contentHash: contentHash,
    createPassport: createPassport,
    freezePassport: freezePassport,
    verifyPassport: verifyPassport,
    passportSummary: passportSummary,
    suggestId: suggestId,
    validateEntry: validateEntry,
    toRegistryEntry: toRegistryEntry,
    appendAsset: appendAsset,
    diffRegistry: diffRegistry,
    runPipeline: runPipeline,
    runPipelineAsync: runPipelineAsync
  };
});
