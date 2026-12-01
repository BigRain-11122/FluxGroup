(function (U) {
  const E = U.edit = {};
  let panning = false, painting = false, erasing = false;
  let start = { x: 0, y: 0 }, lastPan = { x: 0, y: 0 }, txStart = null, lastCell = null;

  E.canPlace = function (gx, gz, a) {
    if (gx < 0 || gz < 0 || gx + a.w > U.G || gz + a.d > U.G) return false;
    for (let i = 0; i < a.w; i++) for (let j = 0; j < a.d; j++) {
      if (U.state.occ[(gx + i) * U.G + (gz + j)]) return false;
    }
    return true;
  };

  E.placeAt = function (gx, gz) {
    const s = U.state;
    const a = U.assetMap[s.selected];
    if (!a) return false;
    if (s.occ[gx * U.G + gz]) return false;
    if (!E.canPlace(gx, gz, a)) return false;
    s.objects.push({ gx, gz, id: a.id, variant: 0 });
    U.rebuildOcc();
    U.render.draw();
    return true;
  };

  E.eraseAt = function (gx, gz) {
    const s = U.state;
    const o = s.occ[gx * U.G + gz];
    if (!o) return false;
    const i = s.objects.indexOf(o);
    if (i < 0) return false;
    s.objects.splice(i, 1);
    U.rebuildOcc();
    U.render.draw();
    return true;
  };

  E.init = function () {
    const cv = U.render.cv;

    cv.addEventListener('pointerdown', function (e) {
      const s = U.state;
      cv.setPointerCapture && cv.setPointerCapture(e.pointerId);

      // 中键 / Alt+左键 → 平移
      if (e.button === 1 || (e.button === 0 && e.altKey)) {
        panning = true;
        start = { x: e.clientX, y: e.clientY };
        lastPan = { x: e.clientX, y: e.clientY };
        cv.style.cursor = 'grabbing';
        return;
      }

      const p = U.render.pick(e.clientX, e.clientY);

      if (e.button === 2) {              // 右键 → 删除
        if (!p.inside) return;
        U.pushHistory();
        txStart = U.snapshot();
        erasing = true;
        E.eraseAt(p.gx, p.gz);
        return;
      }

      if (e.button === 0) {              // 左键 → 点已有物体则选中，否则放置
        if (!p.inside) return;
        const hit = s.occ[p.gx * U.G + p.gz];
        if (hit) {
          s.selectedObj = hit;
          const a = U.assetMap[hit.id];
          if (U.ui && U.ui.toast) U.ui.toast('已选中 ' + (a ? a.name : '') + ' · V 换配色 / Ctrl+D 复制 / Del 删除');
          U.render.draw();
          return;
        }
        U.pushHistory();
        txStart = U.snapshot();
        painting = true;
        lastCell = p.gx + ',' + p.gz;
        E.placeAt(p.gx, p.gz);
      }
    });

    window.addEventListener('pointermove', function (e) {
      const s = U.state;
      if (panning) {
        U.render.panBy(e.clientX - lastPan.x, e.clientY - lastPan.y);
        lastPan = { x: e.clientX, y: e.clientY };
        U.render.draw();
        return;
      }
      const p = U.render.pick(e.clientX, e.clientY);
      const key = p.gx + ',' + p.gz;

      if (painting || erasing) {
        if (p.inside && key !== lastCell) {
          lastCell = key;
          if (painting) E.placeAt(p.gx, p.gz);
          else E.eraseAt(p.gx, p.gz);
        }
        return;
      }

      // 悬停高亮
      if (!s.hover || s.hover.gx !== p.gx || s.hover.gz !== p.gz || s.hover.inside !== p.inside) {
        s.hover = p.inside ? p : null;
        U.render.draw();
      }
    });

    window.addEventListener('pointerup', function () {
      if (painting || erasing) {
        if (U.snapshot() === txStart) U.state.history.pop();
        else U.markDirty(true);
        painting = false; erasing = false; lastCell = null;
      }
      if (panning) { panning = false; U.render.cv.style.cursor = 'crosshair'; }
    });

    cv.addEventListener('wheel', function (e) {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.12 : 1 / 1.12;
      U.render.zoomAt(e.clientX, e.clientY, factor);
    }, { passive: false });

    cv.addEventListener('contextmenu', e => e.preventDefault());
  };

  E.deleteSelected = function () {
    const s = U.state;
    const sel = s.selectedObj;
    if (!sel) return false;
    U.pushHistory();
    const i = s.objects.indexOf(sel);
    if (i >= 0) s.objects.splice(i, 1);
    s.selectedObj = null;
    U.rebuildOcc();
    U.render.draw();
    U.markDirty(true);
    return true;
  };

  E.duplicateSelected = function () {
    const s = U.state;
    const sel = s.selectedObj;
    if (!sel) return false;
    const a = U.assetMap[sel.id];
    if (!a) return false;
    for (let d = 1; d <= 8; d++) {
      const tries = [[d, 0], [0, d], [-d, 0], [0, -d], [d, d], [-d, -d]];
      for (const t of tries) {
        const gx = sel.gx + t[0], gz = sel.gz + t[1];
        if (E.canPlace(gx, gz, a)) {
          U.pushHistory();
          const o = { gx, gz, id: sel.id, variant: sel.variant || 0 };
          s.objects.push(o);
          U.rebuildOcc();
          s.selectedObj = o;
          U.render.draw();
          U.markDirty(true);
          return true;
        }
      }
    }
    return false;
  };

  E.clear = function () {
    U.pushHistory();
    U.state.objects = [];
    U.rebuildOcc();
    U.render.draw();
    U.markDirty(true);
  };
})(window.UGC);
