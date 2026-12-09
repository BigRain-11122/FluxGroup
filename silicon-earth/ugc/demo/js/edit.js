(function (U) {
  const E = U.edit = {};
  let panning = false, painting = false, erasing = false;
  let roomPainting = false, roomErasing = false, roomLastCell = null;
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
    U.render.invalidate();
    if (U.ui && U.ui.renderInspector) U.ui.renderInspector();
    return true;
  };

  E.eraseAt = function (gx, gz) {
    const s = U.state;
    const o = s.occ[gx * U.G + gz];
    if (!o) return false;
    const i = s.objects.indexOf(o);
    if (i < 0) return false;
    s.objects.splice(i, 1);
    if (s.selectedObj === o) s.selectedObj = null;
    U.rebuildOcc();
    U.render.invalidate();
    if (U.ui && U.ui.renderInspector) U.ui.renderInspector();
    return true;
  };

  /* ── 房间内（M4）：1m 网格，拖放 + 自动吸附 ── */
  E.placeRoomAt = function (gx, gz) {
    const s = U.state;
    const room = s.rooms[s.roomId];
    if (!room) return false;
    const a = U.assetMap[s.selected];
    if (!a || !Array.isArray(a.place) || !a.place.includes('indoor')) return false;
    if (!U.roomFreeAt(room, gx, gz, a)) return false;
    room.items.push({ gx, gz, id: a.id, variant: 0 });
    U.render.invalidate();
    if (U.ui && U.ui.renderInspector) U.ui.renderInspector();
    return true;
  };

  E.eraseRoomAt = function (gx, gz) {
    const s = U.state;
    const room = s.rooms[s.roomId];
    if (!room) return false;
    const it = U.roomItemAt(room, gx, gz);
    if (!it) return false;
    const i = room.items.indexOf(it);
    if (i < 0) return false;
    room.items.splice(i, 1);
    if (s.roomSelected === it) s.roomSelected = null;
    U.render.invalidate();
    if (U.ui && U.ui.renderInspector) U.ui.renderInspector();
    return true;
  };

  E.deleteRoomSelected = function () {
    const s = U.state;
    const room = s.rooms[s.roomId];
    const sel = s.roomSelected;
    if (!room || !sel) return false;
    U.pushHistory();
    const i = room.items.indexOf(sel);
    if (i >= 0) room.items.splice(i, 1);
    s.roomSelected = null;
    U.render.invalidate();
    U.markDirty(true);
    return true;
  };

  // 房间内复制选中家具：向邻格找空位，仍受门口净空与重叠约束
  E.duplicateRoomSelected = function () {
    const s = U.state;
    const room = s.rooms[s.roomId];
    const sel = s.roomSelected;
    if (!room || !sel) return false;
    const a = U.assetMap[sel.id];
    if (!a) return false;
    const tries = [[a.w, 0], [0, a.d], [-(a.w), 0], [0, -(a.d)], [a.w, a.d], [-(a.w), -(a.d)]];
    for (const t of tries) {
      const gx = sel.gx + t[0], gz = sel.gz + t[1];
      if (!U.roomFreeAt(room, gx, gz, a)) continue;
      U.pushHistory();
      const copy = { gx, gz, id: sel.id, variant: sel.variant || 0 };
      room.items.push(copy);
      s.roomSelected = copy;
      U.render.invalidate();
      U.markDirty(true);
      return true;
    }
    return false;
  };

  E.init = function () {
    const cv = U.render.cv;

    cv.addEventListener('pointerdown', function (e) {
      const s = U.state;
      if (s.worldMode) return;             // 世界视图由 world.js 独占画布事件
      // 多指：只让主指针参与编辑，否则捏合时第二根手指会在另一条轨迹上落件
      if (e.isPrimary === false) return;
      cv.setPointerCapture && cv.setPointerCapture(e.pointerId);

      // 房间模式：左键放/选，右键删，全部吸附 1m 网格
      if (s.roomMode) {
        const rp = U.render.roomPick(e.clientX, e.clientY);
        if (e.button === 2) {
          if (!rp.inside) return;
          U.pushHistory();
          txStart = U.snapshot();
          roomErasing = true;
          roomLastCell = rp.gx + ',' + rp.gz;
          E.eraseRoomAt(rp.gx, rp.gz);
          return;
        }
        if (e.button !== 0 || !rp.inside) return;
        const room = s.rooms[s.roomId];
        const hit = U.roomItemAt(room, rp.gx, rp.gz);
        if (hit) {
          s.roomSelected = hit;
          const ha = U.assetMap[hit.id];
          if (U.ui && U.ui.toast) U.ui.toast('已选中 ' + (ha ? ha.name : '') + ' · Del 删除');
          U.render.invalidate();
          if (U.ui && U.ui.renderInspector) U.ui.renderInspector();
          return;
        }
        U.pushHistory();
        txStart = U.snapshot();
        roomPainting = true;
        roomLastCell = rp.gx + ',' + rp.gz;
        E.placeRoomAt(rp.gx, rp.gz);
        return;
      }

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
          if (e.detail >= 2 && U.ui && U.ui.enterRoomFor) { U.ui.enterRoomFor(hit); return; }
          s.selectedObj = hit;
          s.armed = false;                 // 选中物件 = 收拾手里的东西，避免"点空地又凭空多一件"
          const a = U.assetMap[hit.id];
          if (U.ui && U.ui.toast) U.ui.toast('已选中 ' + (a ? a.name : '') + ' · V 换配色 / Ctrl+D 复制 / Del 删除');
          U.render.invalidate();
          if (U.ui && U.ui.renderInspector) U.ui.renderInspector();
          if (U.ui && U.ui.updateMode) U.ui.updateMode();
          return;
        }
        // 手里没拿东西就不许落地：默认 selected 有值，但没有 armed 时点空地会"凭空多一件"，
        // 首屏第一次触摸/点击尤其容易踩（产品化评审 2-1）。
        if (!s.armed || !U.assetMap[s.selected]) {
          if (U.ui && U.ui.toast) U.ui.toast('先从下方素材栏选一件东西');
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
      if (s.worldMode) return;             // 隐藏的编辑画布不再空转
      if (s.roomMode) {
        const rp = U.render.roomPick(e.clientX, e.clientY);
        const key = rp.gx + ',' + rp.gz;
        if (roomPainting || roomErasing) {
          if (rp.inside && key !== roomLastCell) {
            roomLastCell = key;
            if (roomPainting) E.placeRoomAt(rp.gx, rp.gz);
            else E.eraseRoomAt(rp.gx, rp.gz);
          }
          return;
        }
        const h = s.roomHover;
        if (!h || h.gx !== rp.gx || h.gz !== rp.gz || h.inside !== rp.inside) {
          s.roomHover = rp.inside ? rp : null;
          U.render.invalidate();
        }
        return;
      }
      if (panning) {
        U.render.panBy(e.clientX - lastPan.x, e.clientY - lastPan.y);
        lastPan = { x: e.clientX, y: e.clientY };
        U.render.invalidate();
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
        U.render.invalidate();
      }
    });

    window.addEventListener('pointerup', function () {
      if (roomPainting || roomErasing) {
        if (U.snapshot() === txStart) U.state.history.pop();
        else {
          U.markDirty(true);
          if (U.ui && U.ui.recordRing) U.ui.recordRing(roomPainting ? 'place' : 'remove', '小屋 ' + (U.state.roomId || ''));
        }
        roomPainting = false; roomErasing = false; roomLastCell = null;
      }
      if (painting || erasing) {
        if (U.snapshot() === txStart) U.state.history.pop();
        else {
          U.markDirty(true);
          if (U.ui && U.ui.recordRing) {
            const a = U.assetMap[U.state.selected];
            U.ui.recordRing(painting ? 'place' : 'remove', painting && a ? a.name : '');
          }
        }
        painting = false; erasing = false; lastCell = null;
      }
      if (panning) { panning = false; U.render.cv.style.cursor = 'crosshair'; }
    });

    cv.addEventListener('wheel', function (e) {
      e.preventDefault();
      if (U.state.roomMode || U.state.worldMode) return;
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
    U.render.invalidate();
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
          U.render.invalidate();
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
    U.state.rooms = {};
    U.exitRoomState();
    U.rebuildOcc();
    if (U.ui && U.ui.syncRoom) U.ui.syncRoom();
    U.render.invalidate();
    U.markDirty(true);
  };
})(window.UGC);
