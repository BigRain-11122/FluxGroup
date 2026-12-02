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

    // M4：小屋机检（与引擎 C119/C120 同口径）
    roomCheck: function (room) {
      const list = [];
      if (!room) return { list, count: 0 };
      const w = (room.size && room.size.w) || 8;
      const h = (room.size && room.size.h) || 8;
      const eps = U.ROOM_MARGIN || 0.25;
      const boxes = [];
      room.items.forEach(function (it, i) {
        const a = U.assetMap[it.id];
        if (!a) return;
        if (it.gx < 0 || it.gz < 0 || it.gx + a.w > w || it.gz + a.d > h)
          list.push({ lvl: 'err', code: 'C120', msg: `家具 ${i + 1} 超出小屋内墙` });
        if (!Array.isArray(a.place) || !a.place.includes('indoor'))
          list.push({ lvl: 'err', code: 'A305', msg: `${a.name} 不是室内资产，不能放进房间` });
        if (U.roomDoorBlocked(room, it.gx, it.gz, a))
          list.push({ lvl: 'err', code: 'C122', msg: `家具 ${i + 1} 挡住了门（门口需留 1m 净空）` });
        boxes.push({ i, x: it.gx + eps, z: it.gz + eps, w: a.w, h: a.d });
      });
      for (let a = 0; a < boxes.length; a++) {
        for (let b = a + 1; b < boxes.length; b++) {
          const A = boxes[a], B = boxes[b];
          const apart = A.x + A.w <= B.x + 1e-9 || B.x + B.w <= A.x + 1e-9
            || A.z + A.h <= B.z + 1e-9 || B.z + B.h <= A.z + 1e-9;
          if (!apart) list.push({ lvl: 'err', code: 'C120', msg: `家具 ${A.i + 1} 与 ${B.i + 1} 重叠` });
        }
      }
      const pid = (document.getElementById('plotId') || {}).value || 'city-01/p-0001';
      const PP = U.plotPortal;
      for (const d of room.doors || []) {
        if (PP) {
          // M8-2：与引擎 C116 / C119 / C124 同口径（门户地址、回所属地块、禁自指）
          const issues = PP.validateDoor(d, { plotId: pid, roomId: room.id, path: 'doors' });
          for (const it of issues) list.push({ lvl: it.level === 'error' ? 'err' : 'warn', code: it.code, msg: it.msg });
          continue;
        }
        if (d.kind === 'portal') continue;
        if (d.to !== pid + '#' + room.id)
          list.push({ lvl: 'err', code: 'C119', msg: `门应返回所属地块 ${pid}#${room.id}` });
      }
      if (!Array.isArray(room.doors) || !room.doors.length)
        list.push({ lvl: 'warn', code: 'C123', msg: '房间没有门，出不去' });
      if (room.items.length < 3)
        list.push({ lvl: 'warn', code: 'W103', msg: '家具少于 3 件，小屋会很空' });
      if (!list.some(x => x.lvl === 'err'))
        list.unshift({ lvl: 'ok', code: 'PASS', msg: '小屋机检通过' });
      return { list, count: room.items.length };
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

      // M11：门牌自检（与 plot-doorplate 同源）；没有门牌不算错
      const DP = U.plotDoorplate;
      if (DP) {
        const pidEl = document.getElementById('plotId');
        const pid = (pidEl && pidEl.value ? pidEl.value.trim() : '') || 'city-01/p-0001';
        const d = DP.validate({ id: pid, doorplate: s.doorplate });
        for (const it of d.issues)
          list.push({ lvl: it.level === 'error' ? 'err' : 'warn', code: it.code, msg: it.msg });
      }

      if (!list.some(x => x.lvl === 'err')) {
        list.unshift({ lvl: 'ok', code: 'PASS', msg: '机检通过' });
      }
      return { list, budget: b };
    }
  };
})(window.UGC);
