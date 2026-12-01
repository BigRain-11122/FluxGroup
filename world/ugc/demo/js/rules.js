(function (U) {
  U.rules = {
    budget: function () {
      let tris = 0;
      const kinds = new Set();
      for (const o of U.state.objects) {
        const a = U.assetMap[o.id];
        if (!a) continue;
        tris += a.tris || 0;
        kinds.add(o.id);
      }
      return { tris, draws: kinds.size, items: U.state.objects.length };
    },

    check: function () {
      const s = U.state;
      const list = [];
      const b = this.budget();

      if (b.tris > U.MAX_TRIS) list.push({ lvl: 'err', code: 'E012', msg: `三角超预算 ${b.tris}/${U.MAX_TRIS}` });
      if (b.draws > U.MAX_DRAWS) list.push({ lvl: 'err', code: 'E013', msg: `批次超预算 ${b.draws}/${U.MAX_DRAWS}` });
      if (b.items > U.MAX_ITEMS) list.push({ lvl: 'err', code: 'E016', msg: `内容过多 ${b.items}/${U.MAX_ITEMS}` });

      for (const o of s.objects) {
        const a = U.assetMap[o.id];
        if (!a) continue;
        if (o.gx < 1 || o.gz < 1 || o.gx + a.w > U.G - 1 || o.gz + a.d > U.G - 1) {
          list.push({ lvl: 'err', code: 'E015', msg: `压线：${a.name} @(${o.gx},${o.gz})` });
        }
      }

      if (b.items < 3) list.push({ lvl: 'warn', code: 'W101', msg: '内容过少（<3 件），世界会很空' });

      const e = s.edges;
      if (e.n === 'road' && e.s !== 'road' && e.e !== 'road' && e.w !== 'road') {
        list.push({ lvl: 'warn', code: 'W102', msg: '北侧有道路接口但其余三边全封，可能断头' });
      }

      const roads = ['n', 'e', 's', 'w'].filter(k => e[k] === 'road').length;
      if (roads >= 2) list.push({ lvl: 'info', code: 'I201', msg: `${roads} 条道路接口，记得用「广场」连通内部` });

      if (!list.some(x => x.lvl === 'err')) {
        list.unshift({ lvl: 'ok', code: 'PASS', msg: '机检通过' });
      }
      return { list, budget: b };
    }
  };
})(window.UGC);
