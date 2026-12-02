/* world.js — M5-3 世界视图接入（world-tiles 数据 + world-view LOD + world-scene 相机）
 *
 * 32×32 世界（1024 地块）直接消费 world-tiles 的确定性瓦片数据；
 * 相机（缩放 / 平移 / 居中）与帧计划来自 world-scene，绘制只在浏览器发生。
 * Node 侧可 require 本文件，用 planScene() 回归“1024 地块都进入画面”的接线。
 */
(function (root, factory) {
  const isNode = typeof module === 'object' && module && module.exports;
  const deps = isNode
    ? { scene: require('./world-scene.js'), tiles: require('./world-tiles.js') }
    : {
      scene: root && root.UGC ? root.UGC.worldScene : null,
      tiles: root && root.UGC ? root.UGC.worldTiles : null,
    };
  const api = factory(deps.scene, deps.tiles, isNode ? null : (root && root.UGC));
  if (isNode) module.exports = api;
  if (!isNode && root) {
    root.UGC = root.UGC || {};
    root.UGC.world = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function (S, T, UGC) {
  const W = {};
  const U = UGC || null;
  const GRID = (T && T.GRID) || 32;
  const PLOT_M = (T && T.PLOT_M) || 64;
  const WORLD_M = (T && T.WORLD_M) || GRID * PLOT_M;
  const OPP = (T && T.OPP) || { n: 's', s: 'n', e: 'w', w: 'e' };
  const DIRV = { n: [0, -1], s: [0, 1], e: [1, 0], w: [-1, 0] };

  const PALETTE_FILL = {
    warm: '#191510', cool: '#0f1720', neutral: '#161a1f',
    neon: '#121023', mono: '#16181b',
  };
  const KIND_FILL = {
    res: '#c08a5f', shop: '#d0b357', park: '#4f9a63',
    farm: '#86a44e', tower: '#8499bb', plaza: '#a79ec4',
  };

  let cv = null, ctx = null, dpr = 1;
  let cam = null;
  let bound = false;
  let panning = false, moved = false, down = { x: 0, y: 0 }, last = { x: 0, y: 0 };

  /* ── 纯逻辑（Node 可直接测） ─────────────────────── */
  W.createCamera = S.createCamera;
  W.fitCamera = S.fitWorld;
  W.fitScale = S.fitScale;
  W.setCameraScale = S.setScale;
  W.pxPerTile = S.pxPerTile;
  W.worldToScreen = S.worldToScreen;
  W.screenToWorld = S.screenToWorld;
  W.zoomAt = S.zoomAt;
  W.panBy = S.panBy;
  W.centerOnTile = S.centerOnTile;
  W.centerOnPlot = S.centerOnPlot;
  W.plotIndexFromId = S.plotIndexFromId;
  W.tileAtScreen = S.tileAtScreen;

  // M11：世界视图跳转的纯换算——格位 ↔ 地块编号，真正的切换由 UI.jumpToPlot 收口
  W.jumpTarget = function (i, j) {
    const gi = Math.floor(Number(i));
    const gj = Math.floor(Number(j));
    if (!isFinite(gi) || !isFinite(gj) || gi < 0 || gj < 0 || gi >= GRID || gj >= GRID)
      return { ok: false, i: -1, j: -1, id: '' };
    return { ok: true, i: gi, j: gj, id: T.tileId(gi, gj) };
  };

  W.jumpToPlotId = function (id) {
    const pid = typeof id === 'string' ? id.trim() : '';
    const idx = S.plotIndexFromId(pid);
    if (idx < 0) return { ok: false, i: -1, j: -1, id: '' };
    return { ok: true, i: idx % GRID, j: Math.floor(idx / GRID), id: pid };
  };

  W.planScene = function (camera, vw, vh, opts) {
    const c = camera || S.fitWorld(null, vw, vh);
    return S.buildScene(c, vw, vh, opts);
  };

  W.planOverview = function (vw, vh, opts) {
    const camera = S.fitWorld(null, vw, vh);
    return { camera: camera, scene: S.buildScene(camera, vw, vh, opts) };
  };

  // 边界契约：任一侧 open 即可拼；否则必须同类（与 M2 的 join 规则同口径）
  W.joinEdges = function (mine, theirs) {
    if (mine === 'open' || theirs === 'open') return true;
    return mine === theirs;
  };

  W.currentPlotId = function () {
    if (typeof document === 'undefined') return 'city-01/p-0001';
    const el = document.getElementById('plotId');
    const v = el && el.value ? el.value.trim() : '';
    return v || 'city-01/p-0001';
  };

  W.currentIndex = function () {
    const idx = S.plotIndexFromId(W.currentPlotId());
    return idx >= 0 ? idx : 0;
  };

  // 当前地块某一侧的邻居边数据（world-tiles 的 edgeList[0].kind）
  W.neighborEdge = function (dir) {
    const d = DIRV[dir];
    if (!d) return 'road';
    const idx = W.currentIndex();
    const i = idx % GRID;
    const j = Math.floor(idx / GRID);
    const tile = T && typeof T.tileAt === 'function' ? T.tileAt(i + d[0], j + d[1]) : null;
    if (!tile) return 'open';                 // 世界边界视为开放
    const list = tile.edges[OPP[dir]];
    return list && list[0] ? list[0].kind : 'open';
  };

  W.joinOk = function (dir) {
    if (!U || !U.state || !U.state.edges) return true;
    return W.joinEdges(U.state.edges[dir], W.neighborEdge(dir));
  };

  /* ── 浏览器：初始化与相机动作 ───────────────────── */
  function rectOf() {
    if (!cv || typeof cv.getBoundingClientRect !== 'function') return { left: 0, top: 0, width: 800, height: 600 };
    const r = cv.getBoundingClientRect();
    if (!r || !(r.width > 1) || !(r.height > 1)) return { left: 0, top: 0, width: 800, height: 600 };
    return r;
  }

  function ensureCamera(rect) {
    if (!cam) cam = S.fitWorld(null, rect.width, rect.height);
    return cam;
  }

  W.init = function () {
    if (typeof document === 'undefined') return;
    cv = document.getElementById('cvWorld');
    if (!cv) return;
    ctx = cv.getContext('2d');
    if (bound) return;
    bound = true;

    cv.addEventListener('pointerdown', function (e) {
      if (e.button !== 0 && e.button !== 1) return;
      panning = true;
      moved = false;
      down = { x: e.clientX, y: e.clientY };
      last = { x: e.clientX, y: e.clientY };
      if (cv.setPointerCapture) cv.setPointerCapture(e.pointerId);
      cv.style.cursor = 'grabbing';
    });

    cv.addEventListener('pointermove', function (e) {
      if (!panning) return;
      const dx = e.clientX - last.x;
      const dy = e.clientY - last.y;
      if (Math.abs(e.clientX - down.x) + Math.abs(e.clientY - down.y) > 3) moved = true;
      if (!dx && !dy) return;
      const rect = rectOf();
      cam = S.panBy(ensureCamera(rect), dx, dy, rect.width, rect.height);
      last = { x: e.clientX, y: e.clientY };
      W.draw();
    });

    window.addEventListener('pointerup', function (e) {
      if (!panning) return;
      panning = false;
      cv.style.cursor = 'grab';
      if (moved || e.button !== 0) return;
      const rect = rectOf();
      const hit = S.tileAtScreen(ensureCamera(rect), e.clientX - rect.left, e.clientY - rect.top, rect.width, rect.height);
      if (!hit.inside) return;
      cam = S.centerOnTile(cam, hit.i, hit.j);
      W.draw();
      if (U && U.ui && U.ui.toast && T) U.ui.toast('已居中 ' + T.tileId(hit.i, hit.j));
    });

    // M11：双击地块 = 跳转到那块地；双击空白 = 收起世界视图
    cv.addEventListener('dblclick', function (e) {
      const rect = rectOf();
      const hit = S.tileAtScreen(ensureCamera(rect), e.clientX - rect.left, e.clientY - rect.top, rect.width, rect.height);
      if (!hit.inside) {
        W.show(false);
        const btn = document.getElementById('btnWorld');
        if (btn) btn.textContent = '世界视图';
        if (U && U.ui && U.ui.toast) U.ui.toast('已收起世界视图');
        return;
      }
      const id = T.tileId(hit.i, hit.j);
      if (U && U.ui && U.ui.jumpToPlot) {
        U.ui.jumpToPlot(id);
      } else {
        cam = S.centerOnTile(cam, hit.i, hit.j);
        W.draw();
        if (U && U.ui && U.ui.toast) U.ui.toast('已跳转 ' + id);
      }
    });

    cv.addEventListener('wheel', function (e) {
      e.preventDefault();
      const rect = rectOf();
      const factor = e.deltaY < 0 ? 1.12 : 1 / 1.12;
      cam = S.zoomAt(ensureCamera(rect), factor, e.clientX - rect.left, e.clientY - rect.top, rect.width, rect.height);
      W.draw();
    }, { passive: false });

    cv.addEventListener('contextmenu', function (e) { e.preventDefault(); });

    window.addEventListener('resize', function () {
      if (U && U.state && U.state.worldMode) W.draw();
    });
  };

  W.fit = function () {
    if (!cv) W.init();
    const rect = rectOf();
    cam = S.fitWorld(null, rect.width, rect.height);
    W.draw();
  };

  W.zoomBy = function (factor) {
    const rect = rectOf();
    cam = S.zoomAt(ensureCamera(rect), factor, rect.width / 2, rect.height / 2, rect.width, rect.height);
    W.draw();
  };

  // 观察高度：0.55 近 / 1 中 / 2.4 远，以“适应窗口”为 1 倍基准
  W.setHeight = function (k) {
    const rect = rectOf();
    const base = S.fitScale(rect.width, rect.height);
    const level = Number(k) > 0 ? Number(k) : 1;
    cam = S.setCameraScale(ensureCamera(rect), base / level, rect.width, rect.height);
    W.draw();
  };

  W.centerOnCurrent = function () {
    const rect = rectOf();
    cam = S.centerOnPlot(ensureCamera(rect), W.currentPlotId(), rect.width, rect.height);
    W.draw();
  };

  W.zoomPercent = function () {
    const rect = rectOf();
    const base = S.fitScale(rect.width, rect.height);
    if (!cam || !(base > 0)) return 100;
    return cam.pxPerM / base * 100;
  };

  /* ── 浏览器：绘制 ───────────────────────────────── */
  function shade(hex, f) {
    if (!hex || hex[0] !== '#' || hex.length !== 7) return hex;
    const n = parseInt(hex.slice(1), 16);
    const r = Math.min(255, Math.round(((n >> 16) & 255) * f));
    const g = Math.min(255, Math.round(((n >> 8) & 255) * f));
    const b = Math.min(255, Math.round((n & 255) * f));
    return '#' + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1);
  }

  function drawTiles(scene) {
    for (const t of scene.tiles) {
      const tile = t.tile;
      if (!tile) continue;
      ctx.fillStyle = PALETTE_FILL[tile.palette] || '#161a1f';
      ctx.fillRect(t.x, t.y, t.w + 0.6, t.h + 0.6);

      const accent = KIND_FILL[tile.kind] || '#7d8b9f';
      ctx.globalAlpha = 0.38;
      ctx.fillStyle = accent;
      ctx.fillRect(t.x, t.y, t.w + 0.6, t.h + 0.6);
      ctx.globalAlpha = 1;

      // 近景（单块）才画体块：数据直接来自 world-tiles
      if (t.step === 1 && t.w >= 22) {
        for (const b of tile.blocks) {
          const bx = t.x + (b.x / PLOT_M) * t.w;
          const bz = t.y + (b.z / PLOT_M) * t.h;
          const bw = Math.max(1, (b.w / PLOT_M) * t.w);
          const bh = Math.max(1, (b.d / PLOT_M) * t.h);
          const f = 0.58 + Math.min(0.72, b.h / 90);
          ctx.fillStyle = shade(accent, f);
          ctx.fillRect(bx, bz, bw, bh);
        }
      }

      ctx.strokeStyle = t.step === 1 ? 'rgba(120,150,175,.20)' : 'rgba(84,104,126,.14)';
      ctx.lineWidth = 1;
      ctx.strokeRect(t.x + 0.5, t.y + 0.5, Math.max(0, t.w - 1), Math.max(0, t.h - 1));
    }
  }

  function drawCurrent(scene) {
    const idx = W.currentIndex();
    const i = idx % GRID;
    const j = Math.floor(idx / GRID);
    const p0 = S.worldToScreen(scene.camera, i * PLOT_M, j * PLOT_M, scene.width, scene.height);
    const p1 = S.worldToScreen(scene.camera, (i + 1) * PLOT_M, (j + 1) * PLOT_M, scene.width, scene.height);
    const x = p0.x, y = p0.y;
    const w = Math.max(2, p1.x - p0.x);
    const h = Math.max(2, p1.y - p0.y);

    // 当前地块对象（真实编辑内容）按 32 格铺进地块
    if (U && U.state && Array.isArray(U.state.objects) && w >= 6) {
      const unit = w / GRID;
      for (const o of U.state.objects) {
        const a = U.assetMap && U.assetMap[o.id];
        if (!a) continue;
        const bw = Math.max(2, a.w * unit);
        const bh = Math.max(2, a.d * unit);
        ctx.globalAlpha = 0.92;
        ctx.fillStyle = a.top || '#9aa8b6';
        ctx.fillRect(x + o.gx * unit, y + o.gz * unit, bw, bh);
        ctx.globalAlpha = 1;
      }
    }

    ctx.strokeStyle = '#4fe3dc';
    ctx.lineWidth = 2;
    ctx.strokeRect(x + 1, y + 1, w - 2, h - 2);

    const sides = {
      n: [[x, y], [x + w, y]],
      e: [[x + w, y], [x + w, y + h]],
      s: [[x + w, y + h], [x, y + h]],
      w: [[x, y + h], [x, y]],
    };
    ctx.lineCap = 'round';
    for (const k in sides) {
      const open = U && U.state && U.state.edges ? U.state.edges[k] === 'open' : false;
      const ok = W.joinOk(k);
      ctx.beginPath();
      ctx.moveTo(sides[k][0][0], sides[k][0][1]);
      ctx.lineTo(sides[k][1][0], sides[k][1][1]);
      ctx.strokeStyle = open ? '#374658' : (ok ? '#5fd08a' : '#ef6f76');
      ctx.lineWidth = 4;
      ctx.stroke();
    }

    // M8-2：当前地块的传送门入口在世界视图留痕（缩得太小时不画，避免糊成一片）
    if (w >= 24 && U && U.state && U.state.rooms) {
      let portalN = 0;
      for (const rid of Object.keys(U.state.rooms)) {
        for (const d of (U.state.rooms[rid] || {}).doors || []) {
          if (d && d.kind === 'portal') portalN++;
        }
      }
      if (portalN > 0) {
        const mx = x + w - 12, my = y + 12;
        ctx.fillStyle = '#b48cff';
        ctx.beginPath();
        ctx.moveTo(mx, my - 6); ctx.lineTo(mx + 6, my); ctx.lineTo(mx, my + 6); ctx.lineTo(mx - 6, my);
        ctx.closePath();
        ctx.fill();
        ctx.font = '11px "Segoe UI","Microsoft YaHei",sans-serif';
        ctx.fillStyle = 'rgba(180,140,255,.92)';
        ctx.fillText('门 ' + portalN, mx + 9, my + 4);
      }
    }

    if (w >= 46 && T) {
      ctx.font = '12px "Segoe UI","Microsoft YaHei",sans-serif';
      ctx.fillStyle = 'rgba(79,227,220,.92)';
      ctx.fillText(T.tileId(i, j), x + 3, y - 5);

      // M11：当前地块门牌（号 / 访客 / 留言），放得下才画
      const DP = U && U.plotDoorplate;
      if (DP && U.state && U.state.doorplate) {
        const info = DP.plate({ id: W.currentPlotId(), doorplate: U.state.doorplate });
        ctx.font = '11px "Segoe UI","Microsoft YaHei",sans-serif';
        ctx.fillStyle = 'rgba(196,214,230,.88)';
        ctx.fillText(info.label + ' · 访客 ' + info.visits + ' · 留言 ' + info.messages, x + 3, y + 15);
      }
    }
  }

  function drawHud(scene, rect) {
    const frame = scene.frame;
    const zoom = Math.round(W.zoomPercent());
    ctx.font = '13px "Segoe UI","Microsoft YaHei",sans-serif';
    ctx.fillStyle = '#9fb3c4';
    ctx.fillText('世界地图 · 32×32 · 1024 地块', 20, 26);

    ctx.fillStyle = '#6f8499';
    ctx.fillText(
      '档位 ' + frame.lod.id + ' ' + frame.lod.label
      + ' · 本帧 ' + scene.tiles.length + ' 单元 / ' + scene.drawnPlots + ' 地块'
      + ' · 预算 ' + frame.units + '/' + frame.budget,
      20, 46
    );

    ctx.fillStyle = '#6f8499';
    ctx.fillText(
      '当前 ' + W.currentPlotId() + ' · 缩放 ' + zoom + '%'
      + ' · ' + scene.pxPerTile.toFixed(1) + ' px/地块',
      20, 66
    );

    const fails = ['n', 'e', 's', 'w'].filter(function (k) { return !W.joinOk(k); });
    ctx.font = '13px "Segoe UI","Microsoft YaHei",sans-serif';
    ctx.fillStyle = fails.length ? '#ef6f76' : '#5fd08a';
    ctx.fillText(
      fails.length
        ? 'JOIN FAIL：' + fails.map(function (k) { return { n: '北', e: '东', s: '南', w: '西' }[k]; }).join('/') + ' 与邻块边界不匹配'
        : 'JOIN OK：当前地块四边与邻块匹配',
      20, rect.height - 42
    );

    ctx.fillStyle = '#56697c';
    ctx.fillText('拖拽平移 · 滚轮缩放 · 单击居中 · F 适应 · 双击世界视图返回编辑', 20, rect.height - 20);
  }

  W.draw = function () {
    if (!cv) W.init();
    if (!cv || !ctx) return;

    const rect = cv.getBoundingClientRect();
    if (!rect || rect.width < 2 || rect.height < 2) return;

    dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1;
    const cw = Math.max(1, Math.floor(rect.width * dpr));
    const ch = Math.max(1, Math.floor(rect.height * dpr));
    if (cv.width !== cw || cv.height !== ch) { cv.width = cw; cv.height = ch; }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, rect.width, rect.height);
    ctx.fillStyle = '#0a0f15';
    ctx.fillRect(0, 0, rect.width, rect.height);

    const scene = S.buildScene(ensureCamera(rect), rect.width, rect.height, { budget: 600 });
    cam = scene.camera;

    if (scene.tiles.length) drawTiles(scene);
    drawCurrent(scene);
    drawHud(scene, rect);
  };

  W.show = function (on) {
    if (!cv) W.init();
    if (!cv) return;
    const plot = document.getElementById('cv');
    cv.style.display = on ? 'block' : 'none';
    if (plot) plot.style.display = on ? 'none' : 'block';
    cv.style.cursor = 'grab';
    if (U && U.state) U.state.worldMode = !!on;
    if (on) {
      if (!cam) {
        const rect = rectOf();
        cam = S.fitWorld(null, rect.width, rect.height);
      }
      W.draw();
    }
  };

  return W;
});
