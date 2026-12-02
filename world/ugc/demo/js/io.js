(function (U) {
  const KEY = 'ugc.plot.v1';

  U.io = {
    build: function () {
      const s = U.state;
      const b = U.rules.budget();
      const edgeArr = function (kind) {
        if (kind === 'open') return [];
        if (kind === 'wall') return [{ kind: 'wall', offset: 32 }];
        return [{ kind: 'road', offset: 32, width: 8 }];
      };
      const content = s.objects.map(function (o) {
        const a = U.assetMap[o.id];
        const it = {
          kind: a.h === 0 ? 'surface' : 'building',
          asset: o.id,
          sprite: o.id,
          tiles: [a.w, a.d],
          pos: [o.gx * U.CELL_M + 1, 0, o.gz * U.CELL_M + 1]
        };
        if (o.room) it.room = o.room;
        return it;
      });
      const $ = function (id, dflt) {
        const el = document.getElementById(id);
        return el ? (el.value || dflt) : dflt;
      };
      const plotId = $('plotId', 'city-01/p-0001');
      const ring = U.plotHistory ? U.plotHistory.read({ history: s.ring }) : [];
      const plate = U.plotDoorplate ? U.plotDoorplate.normalize(s.doorplate, { plotId: plotId }) : null;
      const rooms = {};
      for (const rid of Object.keys(s.rooms || {})) {
        const r = s.rooms[rid] || {};
        rooms[rid] = {
          size: { w: (r.size && r.size.w) || U.ROOM_M, h: (r.size && r.size.h) || U.ROOM_M },
          floor: r.floor || 'wood-01',
          items: (r.items || []).map(function (it) {
            const a = U.assetMap[it.id];
            if (!a) return null;
            return {
              kind: 'prop',
              asset: it.id,
              tiles: [a.w, a.d],
              pos: [it.gx + U.ROOM_MARGIN, 0, it.gz + U.ROOM_MARGIN]
            };
          }).filter(Boolean),
          doors: (r.doors || []).map(function (d) {
            const kind = d.kind || 'door';
            const door = { id: d.id, kind: kind, to: d.to, pos: (d.pos || [0, 0, 4]).slice() };
            if (d.facing) door.facing = d.facing;
            if (kind !== 'portal') door.to = plotId + '#' + rid;   // 出门回所属地块（M8 门保留原 URI）
            return door;
          })
        };
      }
      const out = {
        schema: 'flux.plot/1',
        id: plotId,
        author: { id: 'local-player', name: $('plotAuthor', '本地作者') },
        version: 1,
        size: { w: U.PLOT_M, h: U.PLOT_M },
        origin: { x: 0, z: 0 },
        terrain: { type: 'flat', elevation: 0 },
        edges: {
          n: edgeArr(s.edges.n), e: edgeArr(s.edges.e),
          s: edgeArr(s.edges.s), w: edgeArr(s.edges.w)
        },
        render: { mode: 'isometric2d', pxPerMeter: 8 },
        palette: s.palette,
        budget: { tris: b.tris, draws: b.draws },
        content: content
      };
      if (Object.keys(rooms).length) out.rooms = rooms;
      if (ring.length) out.history = ring;
      if (plate && (plate.no || plate.visits || plate.likes || plate.book.length)) out.doorplate = plate;
      return out;
    },

    apply: function (obj) {
      if (!obj || !Array.isArray(obj.content)) return false;
      const s = U.state;
      s.objects = [];
      for (const c of obj.content) {
        const a = U.assetMap[c.asset];
        if (!a || !Array.isArray(c.pos)) continue;
        const o = {
          gx: Math.max(0, Math.round(c.pos[0] / U.CELL_M - 0.5)),
          gz: Math.max(0, Math.round(c.pos[2] / U.CELL_M - 0.5)),
          id: c.asset
        };
        if (c.room) o.room = c.room;
        s.objects.push(o);
      }
      s.rooms = {};
      if (obj.rooms && typeof obj.rooms === 'object' && !Array.isArray(obj.rooms)) {
        for (const rid of Object.keys(obj.rooms)) {
          const r = obj.rooms[rid] || {};
          const items = [];
          for (const c of (r.items || [])) {
            const a = U.assetMap[c.asset];
            if (!a || !Array.isArray(c.pos)) continue;
            items.push({
              gx: Math.max(0, Math.round(c.pos[0] - U.ROOM_MARGIN)),
              gz: Math.max(0, Math.round(c.pos[2] - U.ROOM_MARGIN)),
              id: c.asset
            });
          }
          s.rooms[rid] = {
            id: rid,
            size: { w: (r.size && r.size.w) || U.ROOM_M, h: (r.size && r.size.h) || U.ROOM_M },
            floor: r.floor || 'wood-01',
            items: items,
            doors: (r.doors || []).map(function (d) {
              return {
                id: d.id,
                kind: d.kind || 'door',
                to: d.to,
                pos: (d.pos || [0, 0, 4]).slice(),
                facing: d.facing
              };
            })
          };
        }
      }
      U.exitRoomState();
      if (U.ui && U.ui.syncRoom) U.ui.syncRoom();
      s.ring = U.plotHistory ? U.plotHistory.read(obj) : (Array.isArray(obj.history) ? obj.history.slice() : []);
      s.doorplate = U.plotDoorplate ? U.plotDoorplate.normalize(obj.doorplate, { plotId: obj.id }) : null;
      const toKind = function (arr) {
        if (!arr || !arr.length) return 'open';
        return arr[0].kind === 'wall' ? 'wall' : 'road';
      };
      if (obj.edges) {
        s.edges = { n: toKind(obj.edges.n), e: toKind(obj.edges.e), s: toKind(obj.edges.s), w: toKind(obj.edges.w) };
      }
      if (obj.palette) s.palette = obj.palette;
      if (obj.id) { const el = document.getElementById('plotId'); if (el) el.value = obj.id; }
      if (obj.author && obj.author.name) { const el = document.getElementById('plotAuthor'); if (el) el.value = obj.author.name; }
      U.rebuildOcc();
      return true;
    },

    saveLocal: function () {
      try {
        localStorage.setItem(KEY, JSON.stringify(U.io.build()));
        U.state.dirty = false;
      } catch (e) { }
    },

    loadLocal: function () {
      try {
        const raw = localStorage.getItem(KEY);
        if (!raw) return false;
        return U.io.apply(JSON.parse(raw));
      } catch (e) { return false; }
    },

    clearLocal: function () {
      try { localStorage.removeItem(KEY); } catch (e) { }
    }
  };
})(window.UGC);
