(function (U) {
  const UI = U.ui = {};
  let saveTimer = null;

  /* ─── 初始化 ─── */
  UI.init = function () {
    U.render.init();
    U.edit.init();
    U.world.init();
    UI.renderAssets();
    UI.bindEdges();
    UI.bindMeta();
    UI.bindButtons();
    UI.bindKeys();

    const restored = U.io.loadLocal();
    if (!restored) UI.applyTemplate('cross');

    U.render.fit();
    UI.refresh();
    UI.saveState(false);
    U.state.dirty = false;

    // 世界状态：真实时间/天气/共建进度
    UI.tickWorld();
    setInterval(UI.tickWorld, 30000);
    setInterval(UI.roomTick, 1000);

    // 布局完成后兜底再算一次（headless / 首帧尺寸可能为 0）
    requestAnimationFrame(function () {
      U.render.resize();
      U.render.fit();
      UI.refresh();
    });
    setTimeout(function () { U.render.fit(); UI.zoomLabel(); }, 220);
  };

  /* ─── 模板 ─── */
  UI.applyTemplate = function (name) {
    const G = U.G;
    const occ = new Array(G * G).fill(false);
    const out = [];
    const add = function (gx, gz, id) {
      const a = U.assetMap[id];
      if (!a) return;
      if (gx < 0 || gz < 0 || gx + a.w > G || gz + a.d > G) return;
      for (let i = 0; i < a.w; i++) for (let j = 0; j < a.d; j++)
        if (occ[(gx + i) * G + (gz + j)]) return;
      for (let i = 0; i < a.w; i++) for (let j = 0; j < a.d; j++)
        occ[(gx + i) * G + (gz + j)] = true;
      out.push({ gx: gx, gz: gz, id: id });
    };

    if (name === 'cross') {
      for (let i = 1; i < 29; i += 3) { add(i, 14, 'plaza-01'); add(14, i, 'plaza-01'); }
      add(3, 3, 'tower-01');
      add(8, 3, 'res-01'); add(12, 3, 'res-01');
      add(20, 3, 'shop-01'); add(25, 3, 'shop-01');
      add(3, 22, 'res-02'); add(7, 22, 'res-01');
      add(20, 22, 'res-01'); add(25, 22, 'res-02');
      add(2, 9, 'tree-01'); add(29, 9, 'tree-01');
      add(2, 28, 'tree-01'); add(29, 29, 'tree-01');
      add(10, 26, 'bench-01');
    } else if (name === 'residential') {
      for (let x = 2; x < 29; x += 5) for (let z = 2; z < 29; z += 5) add(x, z, 'res-01');
      for (let x = 4; x < 29; x += 5) for (let z = 4; z < 29; z += 5) add(x, z, 'tree-01');
    } else if (name === 'park') {
      for (let x = 0; x < 31; x += 3) for (let z = 0; z < 31; z += 3) add(x, z, 'grass-01');
      for (let i = 0; i < 26; i++) {
        const gx = 2 + (i * 7) % 28, gz = 2 + (i * 11) % 28;
        add(gx, gz, i % 3 === 0 ? 'bench-01' : 'tree-01');
      }
      add(13, 13, 'water-01');
    } else if (name === 'commercial') {
      for (let i = 2; i < 30; i += 5) { add(i, 6, 'shop-01'); add(i, 22, 'shop-01'); }
      add(4, 14, 'plaza-01'); add(11, 14, 'plaza-01'); add(18, 14, 'plaza-01'); add(25, 14, 'plaza-01');
      for (let i = 8; i < 28; i += 6) add(i, 13, 'lamp-01');
      add(20, 2, 'tower-01'); add(2, 2, 'sign-01');
    }
    // blank: 什么都不加

    U.state.objects = out;
    U.state.rooms = {};
    U.exitRoomState();
    U.rebuildOcc();
    if (UI.syncRoom) UI.syncRoom();
    U.render.draw();
    U.markDirty(true);
  };

  /* ─── 资产面板 ─── */
  UI.renderAssets = function () {
    const box = document.getElementById('assetList');
    const q = (document.getElementById('assetSearch').value || '').toLowerCase();
    const inRoom = !!U.state.roomMode;
    const indoor = function (a) { return Array.isArray(a.place) && a.place.includes('indoor'); };
    if (inRoom) {
      const cur = U.assetMap[U.state.selected];
      if (!cur || !indoor(cur)) {
        const first = U.assets.find(indoor);
        if (first) U.state.selected = first.id;
      }
    } else {
      const cur = U.assetMap[U.state.selected];
      if (cur && indoor(cur)) U.state.selected = 'res-01';
    }
    box.innerHTML = '';
    const cats = U.categories();
    for (const cat of cats) {
      const items = U.assets.filter(a => a.cat === cat && (!q || a.name.toLowerCase().includes(q)) && (inRoom ? indoor(a) : !indoor(a)));
      if (!items.length) continue;
      const h = document.createElement('div');
      h.className = 'panel-title';
      h.style.margin = '9px 0 5px';
      h.textContent = cat;
      box.appendChild(h);
      for (const a of items) {
        const d = document.createElement('div');
        d.className = 'asset' + (a.id === U.state.selected ? ' on' : '');
        d.dataset.id = a.id;
        const sw = a.img
          ? `<span class="sw" style="background:#333 url('${a.img}') center/cover"></span>`
          : `<span class="sw" style="background:${a.top || '#888'}"></span>`;
        d.innerHTML = sw + `<span class="nm">${a.name}</span><span class="sz">${a.w}×${a.d}</span>`;
        d.onclick = function () { UI.selectAsset(a.id); };
        box.appendChild(d);
      }
    }
  };

  UI.selectAsset = function (id) {
    U.state.selected = id;
    [...document.querySelectorAll('#assetList .asset')].forEach(function (el) {
      el.classList.toggle('on', el.dataset.id === id);
    });
    document.getElementById('emptyHint').style.opacity = '0';
  };

  /* ─── 四边接口 ─── */
  UI.bindEdges = function () {
    const box = document.getElementById('edges');
    const labels = { n: '北', e: '东', s: '南', w: '西' };
    const names = { road: '道路 32/8', wall: '边界墙', open: '开放' };
    const order = ['road', 'wall', 'open'];
    box.innerHTML = '';
    ['n', 'e', 's', 'w'].forEach(function (k) {
      const d = document.createElement('div');
      d.className = 'edge ' + U.state.edges[k];
      d.innerHTML = `<div class="k">${labels[k]}</div><div class="v">${names[U.state.edges[k]]}</div>`;
      d.title = '点击切换：道路 → 边界墙 → 开放';
      d.onclick = function () {
        const next = order[(order.indexOf(U.state.edges[k]) + 1) % order.length];
        U.state.edges[k] = next;
        U.state.edgeTouched = true;
        d.className = 'edge ' + next;
        d.querySelector('.v').textContent = names[next];
        U.markDirty(true);
        UI.refresh();
        U.render.draw();
        if (U.state.worldMode) U.world.draw();
      };
      box.appendChild(d);
    });
  };

  /* ─── 元数据 ─── */
  // 地块编号变更后，所有普通门指回新地址；portal（M8 世界门）保持原 URI
  UI.syncDoorTargets = function (plotId) {
    const pid = (plotId || '').trim();
    if (!pid) return;
    for (const rid of Object.keys(U.state.rooms || {})) {
      for (const d of U.state.rooms[rid].doors || []) {
        if ((d.kind || 'door') !== 'portal') d.to = pid + '#' + rid;
      }
    }
  };

  UI.bindMeta = function () {
    ['plotId', 'plotAuthor', 'palette'].forEach(function (id) {
      const el = document.getElementById(id);
      if (!el) return;
      el.addEventListener('input', function () {
        U.state.palette = document.getElementById('palette').value;
        if (id === 'plotId') UI.syncDoorTargets(el.value);
        U.markDirty(true);
        if (U.state.roomMode) UI.refreshRoom();
      });
    });
  };

  /* ─── 按钮 ─── */
  UI.bindButtons = function () {
    document.getElementById('undo').onclick = function () {
      if (U.undo()) { UI.refresh(); U.render.draw(); U.markDirty(true); UI.toast('已撤销'); }
    };
    document.getElementById('redo').onclick = function () {
      if (U.redo()) { UI.refresh(); U.render.draw(); U.markDirty(true); UI.toast('已重做'); }
    };
    document.getElementById('zoomIn').onclick = function () {
      const r = U.render.cv.getBoundingClientRect();
      U.render.zoomAt(r.left + r.width / 2, r.top + r.height / 2, 1.18);
      UI.zoomLabel();
    };
    document.getElementById('zoomOut').onclick = function () {
      const r = U.render.cv.getBoundingClientRect();
      U.render.zoomAt(r.left + r.width / 2, r.top + r.height / 2, 1 / 1.18);
      UI.zoomLabel();
    };
    document.getElementById('fit').onclick = function () { U.render.fit(); UI.zoomLabel(); };

    document.getElementById('tpl').onchange = function (e) {
      UI.applyTemplate(e.target.value);
      UI.refresh();
      UI.toast('已载入模板');
    };

    document.getElementById('height').onchange = function (e) {
      const k = parseFloat(e.target.value);
      U.cam.dist = (U.cam.fitDist || 150) * k;
      U.render.draw();
      UI.zoomLabel();
      UI.toast('高度：' + e.target.selectedOptions[0].textContent);
    };

    document.getElementById('btnSubmit').onclick = function () {
      const r = U.rules.check();
      const errs = r.list.filter(x => x.lvl === 'err');
      if (errs.length) { UI.toast('还有 ' + errs.length + ' 项不达标，看右侧机检'); return; }
      const n = (parseInt(localStorage.getItem('world.plots') || '127', 10) || 127) + 1;
      try { localStorage.setItem('world.plots', String(n)); } catch (e) { }
      document.getElementById('json').value = JSON.stringify(U.io.build(), null, 2);
      U.state.submitted = true;
      UI.toast('已加入世界 · 第 ' + n + ' 块 · ' + (document.getElementById('plotAuthor').value || '匿名'));
      UI.updateQuest();
      UI.tickWorld();
    };

    document.getElementById('btnExport').onclick = function () {
      document.getElementById('json').value = JSON.stringify(U.io.build(), null, 2);
      UI.toast('JSON 已生成');
    };
    document.getElementById('btnImport').onclick = function () {
      const txt = document.getElementById('json').value.trim();
      if (!txt) return UI.toast('请先粘贴 JSON');
      try {
        const obj = JSON.parse(txt);
        if (U.io.apply(obj)) {
          U.rebuildOcc(); UI.bindEdges(); UI.refresh(); U.render.draw(); U.markDirty(true);
          UI.toast('导入成功');
        } else UI.toast('JSON 不合法');
      } catch (e) { UI.toast('解析失败：' + e.message); }
    };
    document.getElementById('btnWorld').onclick = function () {
      if (U.state.roomMode) UI.exitRoom(true);
      const on = !U.state.worldMode;
      U.world.show(on);
      this.textContent = on ? '返回编辑' : '世界视图';
    };
    document.getElementById('btnClear').onclick = function () {
      U.edit.clear(); UI.refresh(); UI.toast('已清空');
    };

    document.getElementById('imgUpload').onchange = function (e) {
      const f = e.target.files && e.target.files[0];
      if (!f) return;
      const rd = new FileReader();
      rd.onload = function () {
        U.addImageAsset(f.name.replace(/\.[^.]+$/, ''), rd.result, 2, 2, 2);
        UI.toast('已添加图片资产：' + f.name);
        e.target.value = '';
      };
      rd.readAsDataURL(f);
    };

    document.getElementById('assetSearch').oninput = UI.renderAssets;

    const btnRoom = document.getElementById('btnRoom');
    if (btnRoom) btnRoom.onclick = function () {
      if (U.state.roomMode) UI.exitRoom();
      else UI.enterRoomFor(U.state.selectedObj);
    };
    const btnExit = document.getElementById('btnExitRoom');
    if (btnExit) btnExit.onclick = function () { UI.exitRoom(); };
    const btnAuto = document.getElementById('btnRoomAuto');
    if (btnAuto) btnAuto.onclick = UI.roomTemplate;
    const btnAuto2 = document.getElementById('btnRoomAuto2');
    if (btnAuto2) btnAuto2.onclick = UI.roomTemplate;
  };

  /* ─── 快捷键 ─── */
  UI.bindKeys = function () {
    window.addEventListener('keydown', function (e) {
      const tag = (e.target.tagName || '').toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select') return;

      if (e.ctrlKey && e.key.toLowerCase() === 'z') { e.preventDefault(); document.getElementById('undo').click(); return; }
      if (e.ctrlKey && e.key.toLowerCase() === 'y') { e.preventDefault(); document.getElementById('redo').click(); return; }

      if (U.state.roomMode) {
        if (e.key === 'Escape') { UI.exitRoom(); return; }
        if (e.key === 'Delete' || e.key === 'Backspace') {
          e.preventDefault();
          if (U.edit.deleteRoomSelected()) { UI.refresh(); UI.toast('已删除家具'); }
          return;
        }
        if (e.key.toLowerCase() === 'v' && U.state.roomSelected) {
          U.state.roomSelected.variant = ((U.state.roomSelected.variant || 0) + 1) % 3;
          U.render.draw(); U.markDirty(true);
          UI.toast('家具配色 ' + ((U.state.roomSelected.variant || 0) + 1) + '/3');
          return;
        }
        if (e.ctrlKey && e.key.toLowerCase() === 'd') {
          e.preventDefault();
          if (U.edit.duplicateRoomSelected()) { UI.refresh(); UI.toast('已复制家具'); }
          return;
        }
      }

      if (e.key.toLowerCase() === 'f') { U.render.fit(); UI.zoomLabel(); return; }

      // 选中物体操作
      const sel = U.state.selectedObj;
      if (sel) {
        if (e.key === 'Delete' || e.key === 'Backspace') {
          e.preventDefault();
          if (U.edit.deleteSelected()) { UI.refresh(); UI.toast('已删除'); }
          return;
        }
        if (e.key.toLowerCase() === 'v') {
          sel.variant = ((sel.variant || 0) + 1) % 3;
          U.render.draw(); U.markDirty(true);
          UI.toast('配色变体 ' + ((sel.variant || 0) + 1) + '/3');
          return;
        }
        if (e.ctrlKey && e.key.toLowerCase() === 'd') {
          e.preventDefault();
          if (U.edit.duplicateSelected()) { UI.refresh(); UI.toast('已复制'); }
          return;
        }
      }

      if (e.key === 'Escape') { U.state.selected = null; U.state.selectedObj = null; U.render.draw(); UI.renderAssets(); return; }
      if (/^[1-9]$/.test(e.key)) {
        const idx = parseInt(e.key, 10) - 1;
        const list = U.assets.filter(function (a) {
          if (a.img) return false;
          const ind = Array.isArray(a.place) && a.place.includes('indoor');
          return U.state.roomMode ? ind : !ind;
        });
        if (list[idx]) UI.selectAsset(list[idx].id);
      }
    });
  };

  /* ─── 刷新预算/问题 ─── */
  UI.refresh = function () {
    if (U.state.roomMode) { UI.refreshRoom(); UI.zoomLabel(); return; }
    const r = U.rules.check();
    const b = r.budget;

    const setBar = function (idBar, idTxt, val, max, label) {
      const pct = Math.min(100, Math.round(val / max * 100));
      const bar = document.getElementById(idBar).parentNode;
      document.getElementById(idBar).style.width = pct + '%';
      bar.classList.toggle('warn', pct >= 80 && pct < 100);
      bar.classList.toggle('bad', pct >= 100);
      document.getElementById(idTxt).textContent = label + ' ' + val + ' / ' + max;
    };
    setBar('barTris', 'txtTris', b.tris, U.MAX_TRIS, '三角');
    setBar('barDraws', 'txtDraws', b.draws, U.MAX_DRAWS, '批次');
    setBar('barItems', 'txtItems', b.items, U.MAX_ITEMS, '内容');

    const box = document.getElementById('issues');
    box.innerHTML = '';
    for (const it of r.list) {
      const d = document.createElement('div');
      d.className = 'issue ' + (it.lvl === 'info' ? 'warn' : it.lvl);
      d.innerHTML = `<span class="c">${it.code}</span><span>${it.msg}</span>`;
      box.appendChild(d);
    }

    document.getElementById('statusRight').textContent =
      `物件 ${b.items} · 种类 ${b.draws} · 三角 ${b.tris}`;
    UI.zoomLabel();
    UI.updateEmpty();
    UI.updateQuest();
    UI.syncRoom();
  };

  /* ─── 小屋（M4） ─── */
  UI.syncRoom = function () {
    const on = !!U.state.roomMode;
    const bar = document.getElementById('roomBar');
    if (bar) bar.classList.toggle('on', on);
    const quest = document.getElementById('quest');
    if (quest) quest.style.display = on ? 'none' : '';
    const title = document.getElementById('roomTitle');
    if (title && on) title.textContent = '小屋 ' + U.state.roomId;
  };

  UI.refreshRoom = function () {
    const s = U.state;
    const room = s.rooms[s.roomId];
    const r = U.rules.roomCheck(room);
    const box = document.getElementById('issues');
    box.innerHTML = '';
    for (const it of r.list) {
      const d = document.createElement('div');
      d.className = 'issue ' + (it.lvl === 'info' ? 'warn' : it.lvl);
      d.innerHTML = `<span class="c">${it.code}</span><span>${it.msg}</span>`;
      box.appendChild(d);
    }
    const n = room ? room.items.length : 0;
    ['barTris', 'barDraws', 'barItems'].forEach(function (id) {
      const el = document.getElementById(id);
      if (!el) return;
      el.style.width = '0%';
      if (el.parentNode) el.parentNode.classList.remove('warn', 'bad');
    });
    const barItems = document.getElementById('barItems');
    if (barItems) barItems.style.width = Math.min(100, Math.round(n / 40 * 100)) + '%';
    const txtTris = document.getElementById('txtTris');
    if (txtTris) txtTris.textContent = '房间 8m × 8m';
    const txtDraws = document.getElementById('txtDraws');
    if (txtDraws) txtDraws.textContent = '网格 1m';
    const txtItems = document.getElementById('txtItems');
    if (txtItems) txtItems.textContent = '家具 ' + n + ' / 40';
    const right = document.getElementById('statusRight');
    if (right) right.textContent = `小屋 ${s.roomId} · 家具 ${n} 件`;
    UI.syncRoom();
  };

  UI.enterRoomFor = function (obj) {
    const s = U.state;
    if (s.roomMode) return;
    if (!obj) { UI.toast('先在地块上点选一栋建筑'); return; }
    const a = U.assetMap[obj.id];
    if (!a || a.cat !== '建筑') { UI.toast('只有建筑能进屋'); return; }
    const rid = obj.room || ('r-' + obj.gx + '-' + obj.gz);
    const fresh = !obj.room || !s.rooms[obj.room];
    if (fresh) U.pushHistory();        // 进屋即产生数据（room 指针/房间），可撤销、可落盘
    obj.room = rid;
    UI.enterRoom(rid);
    U.markDirty(true);
  };

  UI.enterRoom = function (rid) {
    const s = U.state;
    if (s.worldMode) {
      U.world.show(false);
      const wb = document.getElementById('btnWorld');
      if (wb) wb.textContent = '世界视图';
    }
    const el = document.getElementById('plotId');
    const pid = ((el && el.value) || 'city-01/p-0001').trim() || 'city-01/p-0001';
    if (!s.rooms[rid]) s.rooms[rid] = U.newRoom(rid, pid);
    const room = s.rooms[rid];
    if (!Array.isArray(room.doors) || !room.doors.length) room.doors = U.newRoom(rid, pid).doors;
    UI.syncDoorTargets(pid);           // 旧存档里的门指回当前地块编号
    s.roomMode = true;
    s.roomId = rid;
    s.roomSelected = null;
    s.roomHover = null;
    s.roomStartedAt = Date.now();
    UI.renderAssets();
    UI.syncRoom();
    UI.roomTick();
    U.render.fit();
    UI.refresh();
    U.markDirty(true);
    UI.toast('进入小屋 ' + rid + ' · 左键摆家具，出门回地块');
  };

  UI.exitRoom = function (silent) {
    const s = U.state;
    if (!s.roomMode) return;
    const rid = s.roomId;
    const owner = s.objects.find(function (o) { return o.room === rid; }) || null;
    U.exitRoomState();
    s.selectedObj = owner;             // 出门后落回那栋建筑，玩家知道自己从哪来
    UI.syncRoom();
    UI.renderAssets();
    U.render.fit();
    UI.refresh();
    if (!silent) {
      const name = owner && U.assetMap[owner.id] ? U.assetMap[owner.id].name : '建筑';
      UI.toast(owner ? '出门 · 回到 ' + name : '出门 · 回到所属地块');
    }
  };

  UI.roomTemplate = function () {
    const s = U.state;
    const room = s.rooms[s.roomId];
    if (!s.roomMode || !room) { UI.toast('先进屋再布置'); return; }
    U.pushHistory();
    room.items = [
      { gx: 1, gz: 1, id: 'bed-01', variant: 0 },
      { gx: 4, gz: 1, id: 'table-01', variant: 0 },
      { gx: 4, gz: 2, id: 'chair-01', variant: 0 },
      { gx: 6, gz: 1, id: 'lamp-02', variant: 0 },
      { gx: 1, gz: 3, id: 'plant-01', variant: 0 },
      { gx: 3, gz: 4, id: 'rug-01', variant: 0 },
      { gx: 1, gz: 5, id: 'cabinet-01', variant: 0 },
      { gx: 6, gz: 5, id: 'shelf-01', variant: 0 }
    ];
    s.roomSelected = null;
    U.render.draw();
    UI.refresh();
    U.markDirty(true);
    UI.toast('已布置 8 件家具 · 可直接出门');
  };

  UI.roomTick = function () {
    const el = document.getElementById('roomTimer');
    if (!el) return;
    const s = U.state;
    if (!s.roomMode) { el.textContent = ''; return; }
    const sec = Math.max(0, Math.floor((Date.now() - (s.roomStartedAt || Date.now())) / 1000));
    el.textContent = Math.floor(sec / 60) + ':' + String(sec % 60).padStart(2, '0')
      + (sec <= 180 ? ' · 3 分钟窗内' : ' · 已超 3 分钟');
  };

  UI.updateEmpty = function () {
    const hint = document.getElementById('emptyHint');
    hint.style.opacity = U.state.objects.length ? '0' : '1';
  };

  UI.zoomLabel = function () {
    document.getElementById('zoomLabel').textContent = Math.round(U.state.view.zoom * 100) + '%';
  };

  /* ─── 保存状态 ─── */
  UI.saveState = function (dirty) {
    const el = document.getElementById('saveState');
    if (!el) return;
    if (dirty === false) { el.textContent = '已保存'; el.className = 'save-idle'; return; }
    el.textContent = '未保存…';
    el.className = 'save-dirty';
    clearTimeout(saveTimer);
    saveTimer = setTimeout(function () {
      U.io.saveLocal();
      el.textContent = '已保存';
      el.className = 'save-idle';
    }, 700);
  };

  /* ─── 入世三步 & 世界状态 ─── */
  UI.updateQuest = function () {
    const steps = {
      place: U.state.objects.length >= 3,
      edge: !!U.state.edgeTouched,
      submit: !!U.state.submitted
    };
    const keys = ['place', 'edge', 'submit'];
    let firstOpen = null;
    for (const k of keys) if (!steps[k] && !firstOpen) firstOpen = k;
    document.querySelectorAll('#quest .q-step').forEach(function (el) {
      const k = el.dataset.k;
      el.classList.toggle('done', !!steps[k]);
      el.classList.toggle('now', k === firstOpen);
    });
  };

  const WEATHER = ['☀ 晴', '🌤 多云', '🌧 小雨', '🌫 雾'];
  UI.tickWorld = function () {
    const now = new Date();
    const t = now.toLocaleString('zh-CN', { hour12: false, month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' });
    const w = WEATHER[(now.getDate() + now.getHours()) % WEATHER.length];
    const plots = parseInt(localStorage.getItem('world.plots') || '127', 10) || 127;
    const goal = 100;
    const pct = Math.min(100, Math.round(plots / goal * 100));
    const el = document.getElementById('worldState');
    if (el) el.textContent = `${w} · ${t} · 数据中心新区 ${plots}/${goal}（${pct}%）`;
  };

  /* ─── Toast ─── */
  UI.toast = function (msg) {
    const t = document.getElementById('toast');
    t.textContent = msg;
    t.classList.add('on');
    clearTimeout(UI._tt);
    UI._tt = setTimeout(function () { t.classList.remove('on'); }, 1600);
  };
})(window.UGC);

window.addEventListener('load', function () { window.UGC.ui.init(); });
