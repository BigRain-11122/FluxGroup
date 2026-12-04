(function (U) {
  const R = U.render = {};
  R.cv = null; R.ctx = null; R.dpr = 1;
  R.W = 0; R.H = 0;

  // M23：缺资产不再静默消失——统一走占位件（同尺寸灰盒），保证地块仍可读。
  function assetView(id) {
    if (U.assetMap && U.assetMap[id]) return U.assetMap[id];
    if (!U.plotResilience || typeof U.plotResilience.assetOf !== 'function') return null;
    const r = U.plotResilience.assetOf({ id: id }, { assets: U.assets || [] });
    return r && r.ok && r.asset ? r.asset : null;
  }

  /* ───── 相机（固定正交斜俯视：单位表为唯一真源） ───── */
  const camU = (U.worldUnits && U.worldUnits.camera) || {};
  const cam = U.cam = {
    pitch: camU.pitchDeg != null ? camU.pitchDeg : 55,   // 俯角（度）
    // yaw 25°：同时看到正立面与一侧山墙（CEO 2026-12-04 最终拍板，60°/yaw0 已废弃）
    yaw: camU.yawDeg != null ? camU.yawDeg : 25,
    fov: 30,            // 仅预览用；正式机位是正交
    dist: camU.cameraDistanceM != null ? camU.cameraDistanceM : 44,
    orthoSizeM: camU.orthoSizeM != null ? camU.orthoSizeM : 13,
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

  /* ───── 重绘调度 + 地面缓存（性能席 #2/#3） ─────
     - invalidate()：事件里只排一帧，pointermove 120Hz 不会直接跑满 120 次整帧
     - 地面 Path2D 缓存：相机签名不变时，1024 格不再重投 4096 次 */
  R._raf = 0;
  R.invalidate = function () {
    if (R._raf) return;
    R._raf = requestAnimationFrame(function () { R._raf = 0; R.draw(); });
  };

  R._ground = null;

  function camSignature() {
    return [
      cam.dist.toFixed(3), cam.pitch, cam.yaw,
      cam.target.x.toFixed(3), cam.target.z.toFixed(3),
      R.W, R.H, cam.padX.toFixed(2), cam.padY.toFixed(2), cam.aspect.toFixed(4)
    ].join('|');
  }

  function buildGroundPaths() {
    const C = U.CELL_M;
    const odd = new Path2D();
    const even = new Path2D();
    for (let gx = 0; gx < U.G; gx++) {
      for (let gz = 0; gz < U.G; gz++) {
        const a = project(gx * C, 0, gz * C);
        const b = project((gx + 1) * C, 0, gz * C);
        const c = project((gx + 1) * C, 0, (gz + 1) * C);
        const e = project(gx * C, 0, (gz + 1) * C);
        if (!a || !b || !c || !e) continue;
        const p = (gx + gz) % 2 ? odd : even;
        p.moveTo(a.x, a.y); p.lineTo(b.x, b.y); p.lineTo(c.x, c.y); p.lineTo(e.x, e.y);
        p.closePath();
      }
    }
    return { key: camSignature(), a: odd, b: even };
  }


  /* ───── 房间视图（M4）：正交俯视 8m×8m，1m 网格 ───── */
  R.roomGeo = null;

  R.roomPick = function (clientX, clientY) {
    const g = R.roomGeo;
    if (!g || !R.cv) return { gx: -1, gz: -1, inside: false };
    const r = R.cv.getBoundingClientRect();
    const gx = Math.floor((clientX - r.left - g.ox) / g.cell);
    const gz = Math.floor((clientY - r.top - g.oy) / g.cell);
    return { gx, gz, inside: gx >= 0 && gz >= 0 && gx < U.ROOM_M && gz < U.ROOM_M };
  };

  function drawRoom() {
    const ctx = R.ctx, cv = R.cv;
    const s = U.state, room = s.rooms[s.roomId];
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.setTransform(R.dpr, 0, 0, R.dpr, 0, 0);
    if (!room) return;

    const pad = 64;
    const size = Math.max(120, Math.min(R.W - pad * 2, R.H - pad * 2));
    const ox = (R.W - size) / 2, oy = (R.H - size) / 2, cell = size / U.ROOM_M;
    R.roomGeo = { ox, oy, cell, size };

    ctx.fillStyle = 'rgba(12,17,23,.5)';
    ctx.fillRect(ox - 10, oy - 10, size + 20, size + 20);

    for (let gx = 0; gx < U.ROOM_M; gx++) {
      for (let gz = 0; gz < U.ROOM_M; gz++) {
        ctx.fillStyle = (gx + gz) % 2 ? '#1b242f' : '#1e2833';
        ctx.fillRect(ox + gx * cell, oy + gz * cell, cell, cell);
      }
    }

    const items = room.items.slice().sort((a, b) => a.gz - b.gz);
    for (const it of items) {
      const a = assetView(it.id);
      if (!a) continue;
      const x = ox + it.gx * cell, y = oy + it.gz * cell;
      const w = a.w * cell, d = a.d * cell;
      const f = [1, 1.12, 0.86][it.variant || 0] || 1;
      ctx.fillStyle = 'rgba(0,0,0,.28)';
      ctx.fillRect(x + 4, y + 4, w, d);
      ctx.fillStyle = shade(a.top, f);
      ctx.fillRect(x + 1, y + 1, w - 2, d - 2);
      if (a.h > 0) {
        const lip = Math.max(4, d * 0.18);
        ctx.fillStyle = shade(a.left, f);
        ctx.fillRect(x + 1, y + d - lip, w - 2, lip - 1);
      }
      ctx.strokeStyle = 'rgba(0,0,0,.35)';
      ctx.lineWidth = 1;
      ctx.strokeRect(x + 1.5, y + 1.5, w - 3, d - 3);
    }

    if (s.roomSelected) {
      const a = assetView(s.roomSelected.id);
      if (a) {
        const x = ox + s.roomSelected.gx * cell, y = oy + s.roomSelected.gz * cell;
        ctx.strokeStyle = '#4fe3dc';
        ctx.lineWidth = 2;
        ctx.strokeRect(x + 2, y + 2, a.w * cell - 4, a.d * cell - 4);
      }
    }

    if (s.roomHover && s.roomHover.inside) {
      const { gx, gz } = s.roomHover;
      const a = assetView(s.selected);
      const ok = a && Array.isArray(a.place) && a.place.includes('indoor') && U.roomFreeAt(room, gx, gz, a);
      ctx.fillStyle = ok ? 'rgba(79,227,220,.16)' : 'rgba(239,111,118,.14)';
      ctx.fillRect(ox + gx * cell, oy + gz * cell, cell, cell);
      ctx.strokeStyle = ok ? '#4fe3dc' : '#ef6f76';
      ctx.lineWidth = 1.5;
      ctx.strokeRect(ox + gx * cell + 0.5, oy + gz * cell + 0.5, cell - 1, cell - 1);
    }

    ctx.strokeStyle = '#3d4c5e';
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(ox, oy); ctx.lineTo(ox + size, oy);
    ctx.lineTo(ox + size, oy + size); ctx.lineTo(ox, oy + size);
    ctx.closePath();
    ctx.stroke();

    ctx.strokeStyle = 'rgba(58,74,92,.45)';
    ctx.lineWidth = 1;
    for (let i = 1; i < U.ROOM_M; i++) {
      ctx.beginPath();
      ctx.moveTo(ox + i * cell, oy); ctx.lineTo(ox + i * cell, oy + size);
      ctx.moveTo(ox, oy + i * cell); ctx.lineTo(ox + size, oy + i * cell);
      ctx.stroke();
    }

    // 空房引导：进屋后第一眼要看到"从哪儿开始"
    if (!room.items.length) {
      ctx.save();
      ctx.fillStyle = 'rgba(143,163,184,.92)';
      ctx.font = '14px "Segoe UI","Microsoft YaHei",sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('从下方选一件家具放下，或点「一键布置」', ox + size / 2, oy + size / 2);
      ctx.restore();
    }

    // 门洞：按 rooms[*].doors 开洞（不再硬编码左墙），门口净空与 C122 同口径。
    // M8-2：普通门青色，传送门按目的地着色（世界紫 / 他地蓝 / 本域黄 / 非法红）并标注入口。
    const ownEl = document.getElementById('plotId');
    const ownId = (ownEl && ownEl.value ? ownEl.value.trim() : '') || 'city-01/p-0001';
    const plotForDoors = { id: ownId, rooms: s.rooms };
    const doorList = room.doors || [];
    let portalCount = 0;
    for (let di = 0; di < doorList.length; di++) {
      const d = doorList[di];
      const side = U.roomDoorSide(room, d);
      if (!side) continue;
      const info = U.plotPortal ? U.plotPortal.entry(plotForDoors, s.roomId, d, di) : null;
      const isPortal = !!info && info.kind === 'portal';
      if (isPortal) portalCount++;
      const color = info ? info.tone.color : '#4fe3dc';
      const fill = info ? info.tone.fill : 'rgba(79,227,220,.16)';
      const half = cell * U.DOOR_CLEAR;   // 1.5m 门洞
      let gx0, gy0, gw, gh;
      if (side === 'w' || side === 'e') {
        gx0 = (side === 'w' ? ox : ox + size) - 3;
        gy0 = oy + d.pos[2] * cell - half;
        gw = 6; gh = half * 2;
      } else {
        gx0 = ox + d.pos[0] * cell - half;
        gy0 = (side === 'n' ? oy : oy + size) - 3;
        gw = half * 2; gh = 6;
      }
      ctx.fillStyle = isPortal ? '#141024' : '#0f151b';
      ctx.fillRect(gx0, gy0, gw, gh);
      if (isPortal) {
        ctx.fillStyle = fill;
        ctx.fillRect(gx0 + 2, gy0 + 2, Math.max(0, gw - 4), Math.max(0, gh - 4));
      }
      ctx.strokeStyle = color;
      ctx.lineWidth = isPortal ? 4 : 3;
      ctx.beginPath();
      if (side === 'w' || side === 'e') {
        const lx = side === 'w' ? ox + 1 : ox + size - 1;
        ctx.moveTo(lx, gy0 + 2); ctx.lineTo(lx, gy0 + gh - 2);
      } else {
        const ly = side === 'n' ? oy + 1 : oy + size - 1;
        ctx.moveTo(gx0 + 2, ly); ctx.lineTo(gx0 + gw - 2, ly);
      }
      ctx.stroke();

      // 箭头指向屋内：普通门一支，传送门两支（入口更醒目）
      const arrow = 7, mx = gx0 + gw / 2, my = gy0 + gh / 2;
      const marks = isPortal ? [12, 20] : [10];
      ctx.fillStyle = color;
      for (const dist of marks) {
        ctx.beginPath();
        if (side === 'w') { ctx.moveTo(ox + dist, my); ctx.lineTo(ox + dist + arrow, my - arrow / 2); ctx.lineTo(ox + dist + arrow, my + arrow / 2); }
        else if (side === 'e') { ctx.moveTo(ox + size - dist, my); ctx.lineTo(ox + size - dist - arrow, my - arrow / 2); ctx.lineTo(ox + size - dist - arrow, my + arrow / 2); }
        else if (side === 'n') { ctx.moveTo(mx, oy + dist); ctx.lineTo(mx - arrow / 2, oy + dist + arrow); ctx.lineTo(mx + arrow / 2, oy + dist + arrow); }
        else { ctx.moveTo(mx, oy + size - dist); ctx.lineTo(mx - arrow / 2, oy + size - dist - arrow); ctx.lineTo(mx + arrow / 2, oy + size - dist - arrow); }
        ctx.closePath();
        ctx.fill();
      }

      // 入口标签：普通门说人话，传送门才显示目的地
      if (info) {
        let text = isPortal ? info.label : '门 · 回地块';
        if (text.length > 20) text = text.slice(0, 19) + '…';
        ctx.font = '11px "Segoe UI","Microsoft YaHei",sans-serif';
        ctx.fillStyle = color;
        const tw = ctx.measureText ? ctx.measureText(text).width : text.length * 6;
        let lx, ly;
        if (side === 'w') { lx = ox + 8; ly = gy0 - 7; }
        else if (side === 'e') { lx = ox + size - 8 - tw; ly = gy0 - 7; }
        else if (side === 'n') { lx = Math.max(ox + 4, Math.min(ox + size - tw - 4, mx - tw / 2)); ly = oy + 17; }
        else { lx = Math.max(ox + 4, Math.min(ox + size - tw - 4, mx - tw / 2)); ly = oy + size - 9; }
        ctx.fillText(text, lx, ly);
      }
    }

    ctx.fillStyle = '#7d8b9f';
    ctx.font = '12px "Segoe UI","Microsoft YaHei",sans-serif';
    ctx.fillText(
      '小屋 ' + s.roomId + ' · 8m × 8m · 1m 网格'
      + (doorList.length ? ' · 门 ' + doorList.length + (portalCount ? '（传送 ' + portalCount + '）' : '') : ''),
      ox, oy + size + 20
    );
  }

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
    if (U.state.roomMode) { R.draw(); return; }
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
    if (U.state.roomMode) return;
    cam.dist = Math.max(18, Math.min(420, cam.dist / factor));
    R.draw();
  };

  R.panBy = function (dx, dy) {
    if (U.state.roomMode) return;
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

  // 3D 盒子：8 顶点 + 5 个面。先按法线剔除背面，再按深度从远到近画。
  // 只画背面剔除后的面，正面永远在最上层——不会出现"看得见内部"的翻面感。
  const FACES = [
    { idx: [4, 5, 6, 7], n: { x: 0, y: 1, z: 0 }, side: 'top' },   // 顶
    { idx: [0, 1, 5, 4], n: { x: 0, y: 0, z: -1 }, side: 'back' }, // 北（背墙）
    { idx: [3, 2, 6, 7], n: { x: 0, y: 0, z: 1 }, side: 'front' }, // 南（正墙）
    { idx: [1, 2, 6, 5], n: { x: 1, y: 0, z: 0 }, side: 'side' },  // 东
    { idx: [0, 3, 7, 4], n: { x: -1, y: 0, z: 0 }, side: 'side' }, // 西
  ];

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

    const list = [];
    for (const f of FACES) {
      if (dot(f.n, cam.forward) >= -1e-6) continue;      // 背面 / 侧接边 → 不画
      let sy = 0;
      for (const i of f.idx) sy += P[i].y;
      list.push({ f: f, y: sy / f.idx.length });
    }
    // 屏幕 Y 越小越远 → 先画（顶面与墙共边，按 y 排序即自然衔接）
    list.sort((a, b) => a.y - b.y);

    for (const it of list) {
      const f = it.f;
      const color = f.side === 'top' ? colTop : (f.side === 'front' ? colR : colL);
      quad(f.idx.map(i => P[i]), color, null);
    }

    // 顶面高光边
    quad([P[4], P[5], P[6], P[7]], null, 'rgba(255,255,255,.14)', 1);
  }

  /* ───── 主绘制 ───── */
  R.draw = function () {
    if (!R.ctx) return;
    if (U.state.roomMode) { drawRoom(); return; }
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

    // 地面棋盘：投影只依赖相机，悬停/放置时相机没变就不该重投 4096 次（性能席 #3）。
    // 两种颜色各建一条 Path2D 缓存，命中时整块地面只要 2 次 fill + 2 次 stroke。
    const sig = camSignature();
    if (!R._ground || R._ground.key !== sig) R._ground = buildGroundPaths();
    ctx.fillStyle = '#171f29'; ctx.fill(R._ground.a);
    ctx.fillStyle = '#19222d'; ctx.fill(R._ground.b);
    ctx.strokeStyle = '#1c2632'; ctx.lineWidth = 0.4;
    ctx.stroke(R._ground.a); ctx.stroke(R._ground.b);

    // 悬停格：虚线 + 淡填充，和"选中"（实线加粗 + 名字牌）明显区分
    if (U.state.hover && U.state.hover.inside) {
      const { gx, gz } = U.state.hover;
      ctx.save();
      ctx.setLineDash([4, 3]);
      quad([
        project(gx * C, 0, gz * C), project((gx + 1) * C, 0, gz * C),
        project((gx + 1) * C, 0, (gz + 1) * C), project(gx * C, 0, (gz + 1) * C),
      ], 'rgba(79,227,220,.10)', 'rgba(79,227,220,.75)', 1);
      ctx.restore();
    }

    // M33 前任旧物：从年轮推导出的旧道具，半透明垫在实体之前（派生数据，不落盘）
    if (U.plotRemnant && Array.isArray(U.state.remnants) && U.state.remnants.length) {
      for (const r of U.state.remnants) {
        const a = assetView(r.asset);
        if (!a || !(a.h > 0)) continue;
        ctx.save();
        ctx.globalAlpha = typeof r.fade === 'number' ? r.fade : 0.4;
        drawBox3D(r.x, r.z, a.w, a.d, a.h * 3, a.top, a.left, a.right);
        ctx.restore();
      }
    }

    // 物体：按"到相机的视线深度"排序，远的先画（用体心而非落地点，高楼不会穿到前景）
    const depthOf = function (o) {
      const a = assetView(o.id);
      const cx = (o.gx + (a ? a.w : 1) / 2) * C;
      const cz = (o.gz + (a ? a.d : 1) / 2) * C;
      const cy = a && a.h > 0 ? a.h * 1.5 : 0;
      return dot(sub({ x: cx, y: cy, z: cz }, cam.eye), cam.forward);
    };
    const objs = U.state.objects.slice().sort(function (p, q) { return depthOf(q) - depthOf(p); });

    for (const o of objs) {
      const a = assetView(o.id);
      if (!a) continue;
      const f = [1, 1.12, 0.86][o.variant || 0] || 1;
      const cTop = shade(a.top, f), cL = shade(a.left, f), cR = shade(a.right, f);
      if (a.h > 0) {
        drawBox3D(o.gx, o.gz, a.w, a.d, a.h * 3, cTop, cL, cR); // 每层 3 米
      } else {
        const x0 = o.gx * C, z0 = o.gz * C;
        quad([
          project(x0, 0.02, z0), project((o.gx + a.w) * C, 0.02, z0),
          project((o.gx + a.w) * C, 0.02, (o.gz + a.d) * C), project(x0, 0.02, (o.gz + a.d) * C),
        ], a.top, 'rgba(0,0,0,.15)', 0.6);
      }
    }

    // M13 前任痕迹：别人的施工动作留一枚淡印记（位置由年轮哈希确定性摆出，不落盘）
    if (U.plotTimeline && Array.isArray(U.state.traces) && U.state.traces.length) {
      const Ct = U.CELL_M;
      ctx.save();
      for (const t of U.state.traces) {
        const p = project((t.x + 0.5) * Ct, 0.05, (t.z + 0.5) * Ct);
        if (!p) continue;
        ctx.globalAlpha = t.fresh ? 0.85 : 0.5;
        ctx.beginPath();
        ctx.arc(p.x, p.y, 8, 0, Math.PI * 2);
        ctx.fillStyle = 'rgba(10,14,20,.55)';
        ctx.fill();
        ctx.setLineDash([3, 3]);
        ctx.lineWidth = 1.6;
        ctx.strokeStyle = t.tone;
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = t.tone;
        ctx.font = '9px system-ui, sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(String(t.author || '?').slice(0, 1), p.x, p.y + 0.5);
      }
      ctx.restore();
    }

    // M8-2 入口：房间门锚到建筑外墙，传送门按目的地配色（世界紫 / 他地蓝 / 本域黄 / 非法红）
    if (U.plotPortal && typeof U.plotPortal.plotEntries === 'function') {
      const pidEl = document.getElementById('plotId');
      const pid = pidEl && pidEl.value ? pidEl.value.trim() : 'city-01/p-0001';
      const doorContent = [];
      for (const o of U.state.objects) {
        const a = assetView(o.id);
        if (!a || !o.room || !U.state.rooms[o.room]) continue;
        doorContent.push({ kind: 'building', asset: o.id, room: o.room, tiles: [a.w, a.d], pos: [o.gx * C + 1, 0, o.gz * C + 1] });
      }
      if (doorContent.length) {
        const portals = U.plotPortal.plotEntries({ id: pid, content: doorContent, rooms: U.state.rooms });
        U.plotPortal.drawEntries(ctx, portals, function (x, z) { return project(x, 0.4, z); }, { radius: 4, maxLabels: 4 });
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
      const sa = assetView(so.id);
      if (sa) {
        const C2 = U.CELL_M;
        const sx0 = so.gx * C2, sz0 = so.gz * C2;
        const sx1 = (so.gx + sa.w) * C2, sz1 = (so.gz + sa.d) * C2;
        const q = [
          project(sx0, 0.06, sz0), project(sx1, 0.06, sz0),
          project(sx1, 0.06, sz1), project(sx0, 0.06, sz1),
        ];
        quad(q, 'rgba(79,227,220,.16)', '#4fe3dc', 2.5);
        // 选中角标：悬停只是虚线框，选中要有名字牌，避免"删错件"
        if (q[0]) {
          const tag = sa.name + ' ' + sa.w + '×' + sa.d;
          ctx.font = '11px "Segoe UI","Microsoft YaHei",sans-serif';
          const tw = ctx.measureText(tag).width;
          const tx = q[0].x, ty = q[0].y - 16;
          ctx.fillStyle = 'rgba(18,51,58,.95)';
          ctx.fillRect(tx, ty, tw + 12, 15);
          ctx.strokeStyle = '#2f7f79';
          ctx.lineWidth = 1;
          ctx.strokeRect(tx + .5, ty + .5, tw + 11, 14);
          ctx.fillStyle = '#a8f3ee';
          ctx.fillText(tag, tx + 6, ty + 11);
        }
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
