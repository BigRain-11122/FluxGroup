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
        return {
          kind: a.h === 0 ? 'surface' : 'building',
          asset: o.id,
          sprite: o.id,
          tiles: [a.w, a.d],
          pos: [o.gx * U.CELL_M + 1, 0, o.gz * U.CELL_M + 1]
        };
      });
      const $ = function (id, dflt) {
        const el = document.getElementById(id);
        return el ? (el.value || dflt) : dflt;
      };
      return {
        schema: 'flux.plot/1',
        id: $('plotId', 'city-01/p-0001'),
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
    },

    apply: function (obj) {
      if (!obj || !Array.isArray(obj.content)) return false;
      const s = U.state;
      s.objects = [];
      for (const c of obj.content) {
        const a = U.assetMap[c.asset];
        if (!a || !Array.isArray(c.pos)) continue;
        s.objects.push({
          gx: Math.max(0, Math.round(c.pos[0] / U.CELL_M - 0.5)),
          gz: Math.max(0, Math.round(c.pos[2] / U.CELL_M - 0.5)),
          id: c.asset
        });
      }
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
