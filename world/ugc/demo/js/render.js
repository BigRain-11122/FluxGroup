(function (U) {
  const R = U.render = {};
  R.cv = null; R.ctx = null; R.dpr = 1;
  R.W = 0; R.H = 0;

  /* ───── 相机（RTS 透视：魔兽/星际参数） ───── */
  const cam = U.cam = {
    pitch: 56,          // 俯角（度）——War3 实测 56°
    yaw: 45,            // 偏航（等距方向）
    fov: 30,            // 垂直视场角（度）——SC2 实测 27.8，略放宽
    dist: 110,          // 相机距离（米）
    target: { x: 32, z: 32 },
    eye: { x: 0, y: 0, z: 0 },
    right: { x: 1, y: 0, z: 0 },
    upv: { x: 0, y: 1, z: 0 },
    forward: { x: 0, y: 0, z: 1 },
    aspect: 16 / 9,
    padX: 0, padY: 0,   // 屏幕居中偏移
  };

  // 颜色亮度微调（配色变体）
  function shade(hex, f) {
    if (!hex || hex[0] !== '#' || hex.length !== 7) return hex;
    const n = parseInt(hex.slice(1), 16);
    const r = Math.min(255, Math.round(((n >> 16) & 255) * f));
    const g = Math.min(255, Math.round(((n >> 8) & 255) * f));
    const b = Math.min(255, Math.round((n & 255) * f));
    return '#' + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1);
  }

  const norm = v => { const l = Math.hypot(v.x, v.y, v.z) || 1; return { x: v.x / l, y: v.y / l, z: v.z / l }; };
  const cross = (a, b) => ({ x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x });
  const dot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z;
  const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });

  function updateCamera() {
    const p = cam.pitch * Math.PI / 180;
    const y = cam.yaw * Math.PI / 180;
    const cp = Math.cos(p), sp = Math.sin(p);
    cam.eye = {
      x: cam.target.x + cam.dist * cp * Math.sin(y),
      y: cam.dist * sp,
      z: cam.target.z + cam.dist * cp * Math.cos(y),
    };
    cam.forward = norm(sub({ x: cam.target.x, y: 0, z: cam.target.z }, cam.eye));
    cam.right = norm(cross(cam.forward, { x: 0, y: 1, z: 0 }));
    cam.upv = cross(cam.right, cam.forward);
  }

  // 世界点(米) → 屏幕(CSS 像素)；不可见返回 null
  function project(x, y, z) {
    const d = sub({ x, y, z }, cam.eye);
    const cz = dot(d, cam.forward);
    if (cz <= 0.1) return null;
    const cx = dot(d, cam.right);
    const cy = dot(d, cam.upv);
    const f = 1 / Math.tan(cam.fov * Math.PI / 360);
    const nx = cx * f / (cam.aspect * cz);
    const ny = cy * f / cz;
    return {
      x: (nx * 0.5 + 0.5) * R.W + cam.padX,
      y: (-ny * 0.5 + 0.5) * R.H + cam.padY,
    };
  }
  R.project = project;

  /* ───── 初始化 / 尺寸 ───── */
  R.init = function () {
    R.cv = document.getElementById('cv');
    R.ctx = R.cv.getContext('2d');
    R.resize();
    window.addEventListener('resize', R.resize);
  };

  R.resize = function () { R.fit(); };

  R.fit = function () {
    if (!R.cv) return;
    const stage = document.getElementById('stage') || R.cv.parentNode;
    const r = stage.getBoundingClientRect();
    if (!r || r.width < 80 || r.height < 80) return;

    R.dpr = window.devicePixelRatio || 1;
    R.W = r.width; R.H = r.height;
    const cw = Math.max(1, Math.floor(R.W * R.dpr));
    const ch = Math.max(1, Math.floor(R.H * R.dpr));
    if (R.cv.width !== cw || R.cv.height !== ch) { R.cv.width = cw; R.cv.height = ch; }

    cam.aspect = R.W / R.H;
    cam.target = { x: U.G * U.CELL_M / 2, z: U.G * U.CELL_M / 2 };
    cam.padX = 0; cam.padY = 0;

    // 迭代收敛：让"地块 + 最高地标"的包围盒铺满视口并居中
    const corners = [[0, 0], [U.G * U.CELL_M, 0], [U.G * U.CELL_M, U.G * U.CELL_M], [0, U.G * U.CELL_M]];
    const TOP = 16;
    const sample = function () {
      const out = [];
      for (const [x, z] of corners) {
        const a = project(x, 0, z); if (a) out.push(a);
        const b = project(x, TOP, z); if (b) out.push(b);
      }
      return out;
    };

    let d = 150;
    for (let it = 0; it < 5; it++) {
      cam.dist = d; updateCamera();
      const pts = sample();
      if (!pts.length) break;
      const xs = pts.map(p => p.x), ys = pts.map(p => p.y);
      const w = Math.max(...xs) - Math.min(...xs);
      const h = Math.max(...ys) - Math.min(...ys);
      const k = Math.max(w / (R.W * 0.86), h / (R.H * 0.86));
      if (!isFinite(k) || k <= 0) break;
      d *= k;
    }
    cam.dist = Math.max(20, Math.min(400, d));
    cam.fitDist = cam.dist;
    updateCamera();

    // 居中
    const pts = sample();
    if (pts.length) {
      const xs = pts.map(p => p.x), ys = pts.map(p => p.y);
      cam.padX = R.W / 2 - (Math.max(...xs) + Math.min(...xs)) / 2;
      cam.padY = R.H / 2 - (Math.max(...ys) + Math.min(...ys)) / 2;
    }

    U.state.view.init = true;
    R.draw();
  };

  R.zoomAt = function (cx, cy, factor) {
    cam.dist = Math.max(18, Math.min(420, cam.dist / factor));
    R.draw();
  };

  R.panBy = function (dx, dy) {
    const k = (2 * cam.dist * Math.tan(cam.fov * Math.PI / 360)) / R.H;
    const rl = Math.hypot(cam.right.x, cam.right.z) || 1;
    const fl = Math.hypot(cam.forward.x, cam.forward.z) || 1;
    cam.target.x += (-dx * k) * (cam.right.x / rl) + (dy * k) * (cam.forward.x / fl);
    cam.target.z += (-dx * k) * (cam.right.z / rl) + (dy * k) * (cam.forward.z / fl);
    const M = U.G * U.CELL_M;
    cam.target.x = Math.max(-M, Math.min(2 * M, cam.target.x));
    cam.target.z = Math.max(-M, Math.min(2 * M, cam.target.z));
  };

  /* ───── 拾取：屏幕 → 地面平面射线求交 ───── */
  R.pick = function (clientX, clientY) {
    const r = R.cv.getBoundingClientRect();
    const sx = clientX - r.left - cam.padX;
    const sy = clientY - r.top - cam.padY;
    const ndcX = (sx / r.width) * 2 - 1;
    const ndcY = -((sy / r.height) * 2 - 1);
    const tanF = Math.tan(cam.fov * Math.PI / 360);

    const dc = { x: ndcX * cam.aspect * tanF, y: ndcY * tanF, z: 1 };
    const dir = {
      x: cam.right.x * dc.x + cam.upv.x * dc.y + cam.forward.x * dc.z,
      y: cam.right.y * dc.x + cam.upv.y * dc.y + cam.forward.y * dc.z,
      z: cam.right.z * dc.x + cam.upv.z * dc.y + cam.forward.z * dc.z,
    };
    if (Math.abs(dir.y) < 1e-6) return { gx: -1, gz: -1, inside: false };
    const t = -cam.eye.y / dir.y;
    if (t <= 0) return { gx: -1, gz: -1, inside: false };

    const px = cam.eye.x + dir.x * t;
    const pz = cam.eye.z + dir.z * t;
    const gx = Math.floor(px / U.CELL_M);
    const gz = Math.floor(pz / U.CELL_M);
    return { gx, gz, inside: gx >= 0 && gz >= 0 && gx < U.G && gz < U.G };
  };

  /* ───── 绘制原语 ───── */
  function quad(pts, fill, stroke, lw) {
    const ctx = R.ctx;
    ctx.beginPath();
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i];
      if (!p) return;
      i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y);
    }
    ctx.closePath();
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw || 0.6; ctx.stroke(); }
  }

  // 3D 盒子：8 顶点 + 5 个面，按深度排序
  function drawBox3D(gx, gz, w, d, hMeters, colTop, colL, colR) {
    const C = U.CELL_M;
    const x0 = gx * C, z0 = gz * C, x1 = (gx + w) * C, z1 = (gz + d) * C;

    const P = [
      project(x0, 0, z0), project(x1, 0, z0), project(x1, 0, z1), project(x0, 0, z1),
      project(x0, hMeters, z0), project(x1, hMeters, z0), project(x1, hMeters, z1), project(x0, hMeters, z1),
    ];
    if (P.some(p => !p)) return;

    // 先画接地阴影（画在面之前，避免盖住建筑）
    quad([P[0], P[1], P[2], P[3]], 'rgba(0,0,0,.22)', null);

    const faces = [
      { idx: [4, 5, 6, 7], color: colTop },   // 顶
      { idx: [0, 1, 5, 4], color: colL },     // 北
      { idx: [1, 2, 6, 5], color: colR },     // 东
      { idx: [3, 0, 4, 7], color: colR },     // 西
      { idx: [2, 3, 7, 6], color: colL },     // 南
    ];

    // 俯视下屏幕 Y 与深度强相关：上方（远）先画
    const cy = f => f.idx.reduce((s, i) => s + P[i].y, 0) / 4;
    faces.sort((a, b) => cy(a) - cy(b));

    for (const f of faces) quad(f.idx.map(i => P[i]), f.color, null);

    // 顶面高光边
    quad([P[4], P[5], P[6], P[7]], null, 'rgba(255,255,255,.14)', 1);
  }

  /* ───── 主绘制 ───── */
  R.draw = function () {
    if (!R.ctx) return;
    const ctx = R.ctx, cv = R.cv;
    updateCamera();

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.setTransform(R.dpr, 0, 0, R.dpr, 0, 0);

    const C = U.CELL_M;

    // 地块底板
    const pad = 1.2 * C;
    quad([
      project(-pad, 0, -pad), project(U.G * C + pad, 0, -pad),
      project(U.G * C + pad, 0, U.G * C + pad), project(-pad, 0, U.G * C + pad),
    ], 'rgba(12,17,23,.45)', 'rgba(79,227,220,.08)', 1);

    // 地面棋盘
    for (let gx = 0; gx < U.G; gx++) {
      for (let gz = 0; gz < U.G; gz++) {
        const a = project(gx * C, 0, gz * C);
        const b = project((gx + 1) * C, 0, gz * C);
        const c = project((gx + 1) * C, 0, (gz + 1) * C);
        const e = project(gx * C, 0, (gz + 1) * C);
        if (!a || !b || !c || !e) continue;
        quad([a, b, c, e], (gx + gz) % 2 ? '#171f29' : '#19222d', '#1c2632', 0.4);
      }
    }

    // 悬停格
    if (U.state.hover && U.state.hover.inside) {
      const { gx, gz } = U.state.hover;
      quad([
        project(gx * C, 0, gz * C), project((gx + 1) * C, 0, gz * C),
        project((gx + 1) * C, 0, (gz + 1) * C), project(gx * C, 0, (gz + 1) * C),
      ], 'rgba(79,227,220,.16)', '#4fe3dc', 1);
    }

    // 物体：按到相机距离排序，远的先画
    const objs = U.state.objects.slice().sort((p, q) => {
      const dp = Math.hypot(p.gx * C + C - cam.eye.x, cam.eye.y, p.gz * C + C - cam.eye.z);
      const dq = Math.hypot(q.gx * C + C - cam.eye.x, cam.eye.y, q.gz * C + C - cam.eye.z);
      return dq - dp;
    });

    for (const o of objs) {
      const a = U.assetMap[o.id];
      if (!a) continue;
      const f = [1, 1.12, 0.86][o.variant || 0] || 1;
      const cTop = shade(a.top, f), cL = shade(a.left, f), cR = shade(a.right, f);
      if (a.h > 0) {
        drawBox3D(o.gx, o.gz, a.w, a.d, a.h * 3, cTop, cL, cR); // 每层 3 米
      } else {
        const x0 = o.gx * C, z0 = o.gz * C;
        const pts = [];
        for (let i = 0; i < a.w; i++) for (let j = 0; j < a.d; j++) { /* 平面件按格铺 */ }
        quad([
          project(x0, 0.02, z0), project((o.gx + a.w) * C, 0.02, z0),
          project((o.gx + a.w) * C, 0.02, (o.gz + a.d) * C), project(x0, 0.02, (o.gz + a.d) * C),
        ], a.top, 'rgba(0,0,0,.15)', 0.6);
      }
    }

    // 四边接口标记
    const mid = U.G / 2;
    const marks = { n: [mid, 0], s: [mid, U.G], w: [0, mid], e: [U.G, mid] };
    for (const k in marks) {
      if (U.state.edges[k] === 'open') continue;
      const [gx, gz] = marks[k];
      const p = project(gx * C, 0.3, gz * C);
      if (!p) continue;
      ctx.beginPath();
      ctx.arc(p.x, p.y, 5, 0, Math.PI * 2);
      ctx.fillStyle = U.state.edges[k] === 'road' ? '#4fe3dc' : '#efcf3f';
      ctx.fill();
      ctx.strokeStyle = 'rgba(0,0,0,.55)'; ctx.lineWidth = 1.5; ctx.stroke();
    }

    // 选中物体高亮
    if (U.state.selectedObj) {
      const so = U.state.selectedObj;
      const sa = U.assetMap[so.id];
      if (sa) {
        const C2 = U.CELL_M;
        const sx0 = so.gx * C2, sz0 = so.gz * C2;
        const sx1 = (so.gx + sa.w) * C2, sz1 = (so.gz + sa.d) * C2;
        quad([
          project(sx0, 0.06, sz0), project(sx1, 0.06, sz0),
          project(sx1, 0.06, sz1), project(sx0, 0.06, sz1),
        ], 'rgba(79,227,220,.16)', '#4fe3dc', 2);
      }
    }

    // 氛围渐变
    const grd = ctx.createRadialGradient(
      cv.width * 0.34, cv.height * 0.26, cv.height * 0.15,
      cv.width * 0.52, cv.height * 0.58, cv.height * 1.15
    );
    grd.addColorStop(0, 'rgba(255,255,255,.035)');
    grd.addColorStop(0.55, 'rgba(0,0,0,0)');
    grd.addColorStop(1, 'rgba(0,0,0,.30)');
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = grd;
    ctx.fillRect(0, 0, cv.width, cv.height);
  };
})(window.UGC);
