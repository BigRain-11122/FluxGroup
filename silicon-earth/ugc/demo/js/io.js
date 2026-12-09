(function (U) {
  const KEY = 'ugc.plot.v1';

  U.io = {
    build: function () {
      const s = U.state;
      const b = U.rules.budget();
      // 边契约必须无损往返（威胁模型 #7）：导入时把原始 offset/width 存进 state.edgesRaw，
      // 只要这一边没被玩家手动改过（state.edgesDirty[key] === false），就原样写回。
      // 以前固定写 32/8，导致"导入→保存"把匹配的边全部抹掉，邻居必判不匹配。
      const edgeArr = function (kind, key) {
        const raw = s.edgesRaw && s.edgesRaw[key];
        const dirty = !!(s.edgesDirty && s.edgesDirty[key]);
        if (!dirty && Array.isArray(raw) && raw.length) return raw.map(function (e) { return Object.assign({}, e); });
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
        version: (s.version && Number.isFinite(s.version)) ? s.version : 1,
        size: { w: U.PLOT_M, h: U.PLOT_M },
        origin: s.origin ? { x: s.origin.x, z: s.origin.z } : { x: 0, z: 0 },
        terrain: { type: 'flat', elevation: 0 },
        edges: {
          n: edgeArr(s.edges.n, 'n'), e: edgeArr(s.edges.e, 'e'),
          s: edgeArr(s.edges.s, 's'), w: edgeArr(s.edges.w, 'w')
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

    // 外部输入唯一入口（localStorage / 导入 JSON / 网络回包）。
    // 安全席 P0：这里是输入闸——先验形状与上限，不合法整份拒绝，绝不做"部分写入"。
    apply: function (obj) {
      if (!obj || typeof obj !== 'object' || Array.isArray(obj)) return false;
      if (!Array.isArray(obj.content)) return false;

      let raw = '';
      try { raw = JSON.stringify(obj); } catch (e) { return false; }
      if (raw.length > 2 * 1024 * 1024) return false;               // 2MB 硬上限
      if (obj.content.length > U.MAX_ITEMS * 4) return false;        // 条数硬上限
      if (obj.id != null && !U.ID_RE.test(String(obj.id))) return false;   // 编号形状

      const s = U.state;
      const num = function (v) { const n = Number(v); return Number.isFinite(n) ? n : null; };
      const str = function (v, max) {
        return typeof v === 'string' && v.length <= (max || 64) ? v : '';
      };

      s.objects = [];
      for (const c of obj.content) {
        if (!c || typeof c !== 'object') continue;
        if (!U.hasAsset(c.asset) || !Array.isArray(c.pos)) continue;
        const px = num(c.pos[0]), pz = num(c.pos[2]);
        if (px === null || pz === null) continue;
        const o = {
          gx: Math.max(0, Math.round(px / U.CELL_M - 0.5)),
          gz: Math.max(0, Math.round(pz / U.CELL_M - 0.5)),
          id: c.asset
        };
        // 房间指针：只认合法房间 id（挡掉 toString / __proto__ 这类原型链键）
        if (c.room && U.ROOM_RE.test(String(c.room))) o.room = String(c.room);
        s.objects.push(o);
      }

      s.rooms = {};
      if (obj.rooms && typeof obj.rooms === 'object' && !Array.isArray(obj.rooms)) {
        const rids = Object.keys(obj.rooms).slice(0, 256);        // 房间数上限
        for (const rid of rids) {
          if (!U.ROOM_RE.test(rid)) continue;
          const r = obj.rooms[rid];
          if (!r || typeof r !== 'object') continue;
          const items = [];
          for (const c of (Array.isArray(r.items) ? r.items : []).slice(0, 400)) {
            if (!c || typeof c !== 'object') continue;
            if (!U.hasAsset(c.asset) || !Array.isArray(c.pos)) continue;
            const px = num(c.pos[0]), pz = num(c.pos[2]);
            if (px === null || pz === null) continue;
            items.push({
              gx: Math.max(0, Math.round(px - U.ROOM_MARGIN)),
              gz: Math.max(0, Math.round(pz - U.ROOM_MARGIN)),
              id: c.asset
            });
          }
          s.rooms[rid] = {
            id: rid,
            size: { w: (r.size && num(r.size.w)) || U.ROOM_M, h: (r.size && num(r.size.h)) || U.ROOM_M },
            floor: str(r.floor, 32) || 'wood-01',
            items: items,
            doors: (Array.isArray(r.doors) ? r.doors : []).slice(0, 8).map(function (d) {
              const pos = Array.isArray(d.pos) ? d.pos.slice(0, 3).map(num) : [0, 0, 4];
              while (pos.length < 3) pos.push(0);
              return {
                id: str(d.id, 16) || ('d' + Math.random().toString(36).slice(2, 6)),
                kind: d.kind === 'portal' ? 'portal' : 'door',
                to: str(d.to, 96),
                pos: pos.map(function (v) { return v === null ? 0 : v; }),
                facing: ['w', 'e', 'n', 's'].indexOf(d.facing) >= 0 ? d.facing : undefined
              };
            })
          };
        }
      }

      U.exitRoomState();
      if (U.ui && U.ui.syncRoom) U.ui.syncRoom();
      s.ring = U.plotHistory ? U.plotHistory.read(obj) : (Array.isArray(obj.history) ? obj.history.slice(0, 200) : []);
      s.doorplate = U.plotDoorplate ? U.plotDoorplate.normalize(obj.doorplate, { plotId: obj.id }) : null;
      const toKind = function (arr) {
        if (!arr || !arr.length) return 'open';
        return arr[0].kind === 'wall' ? 'wall' : 'road';
      };
      if (obj.edges) {
        s.edges = { n: toKind(obj.edges.n), e: toKind(obj.edges.e), s: toKind(obj.edges.s), w: toKind(obj.edges.w) };
        // 原始边（含 offset/width/water）留档；玩家没动过就原样导出（威胁模型 #7）
        s.edgesRaw = {};
        s.edgesDirty = { n: false, e: false, s: false, w: false };
        ['n', 'e', 's', 'w'].forEach(function (k) {
          const arr = obj.edges[k];
          s.edgesRaw[k] = Array.isArray(arr) ? arr.slice(0, 4).map(function (e) {
            const out = { kind: ['road', 'wall', 'water'].indexOf(e && e.kind) >= 0 ? e.kind : 'open' };
            if (e && typeof e === 'object') {
              const off = Number(e.offset), wid = Number(e.width);
              if (Number.isFinite(off)) out.offset = off;
              if (Number.isFinite(wid)) out.width = wid;
            }
            return out;
          }) : null;
        });
      }
      if (obj.palette && ['warm', 'cool', 'neutral', 'neon', 'mono'].indexOf(obj.palette) >= 0) s.palette = obj.palette;

      // 契约元信息原样保留，避免"导入再导出"丢掉 origin/version（契约席 P0）
      if (obj.version != null) s.version = num(obj.version) || 1;
      if (obj.origin && num(obj.origin.x) !== null && num(obj.origin.z) !== null) {
        s.origin = { x: num(obj.origin.x), z: num(obj.origin.z) };
      }

      if (obj.id) { const el = document.getElementById('plotId'); if (el) el.value = String(obj.id); }
      const author = obj.author && obj.author.name ? str(obj.author.name, 32) : '';
      if (author) { const el = document.getElementById('plotAuthor'); if (el) el.value = author; }
      U.rebuildOcc();
      return true;
    },

    // 落盘诚实化（产品化评审 3-1）：必须返回成败。配额满 / 隐私模式 / 企业策略下
    // 静默失败会让玩家"改了半天、看到已保存、刷新全没了"。
    saveLocal: function () {
      try {
        localStorage.setItem(KEY, JSON.stringify(U.io.build()));
        U.state.dirty = false;
        U.state.saveError = null;
        return true;
      } catch (e) {
        U.state.saveError = (e && e.name) || 'SAVE_FAILED';
        return false;
      }
    },

    // 读档区分"没有"和"坏了"：坏档先备份原始串再放弃，
    // 否则会被首屏模板顶掉且不可恢复（评审 3-2）
    loadLocal: function () {
      let raw = null;
      try { raw = localStorage.getItem(KEY); } catch (e) { return false; }
      if (!raw) return false;
      try {
        return U.io.apply(JSON.parse(raw));
      } catch (e) {
        try { localStorage.setItem(KEY + '.bak', raw); } catch (e2) { }
        U.state.loadError = 'CORRUPT';
        return false;
      }
    },

    clearLocal: function () {
      try { localStorage.removeItem(KEY); } catch (e) { }
    }
  };
})(window.UGC);
