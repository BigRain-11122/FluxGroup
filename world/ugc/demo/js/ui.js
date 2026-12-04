(function (U) {
  /*
    地块工坊 UI 层
    ─────────────────────────────────────────────────────────────
    界面正典：world/ugc/UGC-UI-CANON-v1.md（四区布局 + 12 条交互铁律 + 验收清单）
    本文件的四个入口点：
      renderAssets()     素材抽屉：分类 chip / 卡片网格 / 搜索（唯一素材入口）
      renderInspector()  右栏检查器：选中物属性 + 地块状态（唯一"我现在选中了谁"）
      setTab()           左栏模块页切换（地块/小屋/门牌/订单/年轮/发现）
      updateMode()       模式条：放置中/世界视图必须有可见退路（Esc 同效）
    state 真值只有一份（U.state），本文件只做呈现与转发，不要在 DOM 里另存状态。
  */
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
    UI.bindPortals();
    UI.bindKeys();
    UI.bindA11y();
    UI.loadFlow();
    UI.loadExperiments();
    UI.loadFirstTimer();
    UI.loadFeedback();
    UI.timerEnter();
    UI.loadResilience();
    UI.syncNetState();
    window.addEventListener('online', function () { UI.noteNet(true); UI.flushOfflineQueue(); });
    window.addEventListener('offline', function () { UI.noteNet(false, { offline: true, error: 'offline' }); });

    const restored = U.io.loadLocal();
    // 首屏给空地块：入世三步的第一步必须由玩家自己完成
    // （载入"十字街区"会让"放置 3 件"一开局就打勾，新手第一个动作变成"提交别人的作品"）
    if (!restored) UI.applyTemplate('blank');
    // 坏档不再被模板静默顶掉：已经备份到 ugc.plot.v1.bak，这里明确告诉玩家
    if (U.state.loadError === 'CORRUPT') {
      setTimeout(function () { UI.toast('本地存档损坏 · 已备份到 ugc.plot.v1.bak'); }, 60);
    }

    // 首次进入：把素材栏摊开（新手 3 分钟内要看到"有东西可拿"），之后记住用户的选择
    let drawerPref = null;
    try { drawerPref = localStorage.getItem('ugc.drawer'); } catch (e) { }
    if (drawerPref === 'closed') {
      const dc = document.getElementById('drawerClose');
      if (dc) dc.textContent = '▴ 展开素材';
    } else {
      UI.openDrawer(UI.activeCat || '建筑');
    }

    U.render.fit();
    UI.refresh();
    UI.saveState(false);
    UI.renderRing();
    UI.renderTimeline();
    UI.loadOrders();
    UI.refreshOrders({ maxOpen: 8 });
    UI.renderDiscover();
    UI.renderMine();
    UI.renderDistricts();
    UI.renderExpPanel();
    UI.renderTimer();
    UI.renderFeedback();
    U.state.dirty = false;

    // 世界状态：真实时间/天气/共建进度
    UI.tickWorld();
    setInterval(UI.tickWorld, 30000);
    setInterval(UI.roomTick, 1000);
    setInterval(UI.timerTick, 1000);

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
    const hadObjects = U.state.objects.length > 0;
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
    UI.recordRing(hadObjects ? 'edit' : 'create', '模板 ' + name);
  };

  /* ─── 素材抽屉（分类 chip + 卡片网格） ─── */
  // 当前分类随模式变化：地块编辑用地面/建筑/道具/居民，屋内只剩家具。
  UI.activeCat = '建筑';

  UI.catsFor = function () {
    const indoor = U.state.roomMode;
    return U.categories().filter(function (c) {
      return indoor ? c === '家具' : c !== '家具';
    });
  };

  // 卡片列表（搜索 + 分类过滤后的结果，键盘 1–9 也用它）
  UI.cardList = function () {
    const q = (document.getElementById('assetSearch').value || '').toLowerCase();
    return U.assets.filter(function (a) {
      if (a.cat !== UI.activeCat) return false;
      return !q || a.name.toLowerCase().includes(q);
    });
  };

  UI.renderAssets = function () {
    const inRoom = !!U.state.roomMode;
    const indoor = function (a) { return Array.isArray(a.place) && a.place.includes('indoor'); };

    // 换模式时把选中件切到当前模式合法的第一件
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

    // 分类 chip：只在分类集合变化时重建，避免每次重绘闪烁
    const cats = UI.catsFor();
    if (cats.indexOf(UI.activeCat) < 0) UI.activeCat = cats[0] || '建筑';
    const tabs = document.getElementById('catTabs');
    if (tabs && tabs.dataset.sig !== cats.join('|')) {
      tabs.dataset.sig = cats.join('|');
      tabs.innerHTML = '';
      for (const c of cats) {
        const b = document.createElement('button');
        b.className = 'cat';
        b.dataset.cat = c;
        b.textContent = c;
        b.onclick = function () { UI.toggleDrawer(c); };
        tabs.appendChild(b);
      }
    }
    if (tabs) {
      [...tabs.children].forEach(function (b) { b.classList.toggle('on', b.dataset.cat === UI.activeCat); });
    }

    // 卡片网格
    const box = document.getElementById('assetGrid');
    if (!box) return;
    box.innerHTML = '';
    const list = UI.cardList();
    if (!list.length) {
      const e = document.createElement('div');
      e.className = 'asset-empty';
      e.textContent = '这个分类下没有匹配的资产';
      box.appendChild(e);
      return;
    }
    for (const a of list) {
      const d = document.createElement('div');
      d.className = 'card' + (a.id === U.state.selected ? ' on' : '');
      d.dataset.id = a.id;
      d.title = a.name + ' · ' + a.w + '×' + a.d;
      const bg = a.img
        ? `#333 url('${a.img}') center/cover`
        : (a.top || '#888');
      d.innerHTML = `<span class="thumb" style="background:${U.esc(bg)}"></span>`
        + `<span class="nm">${a.name}</span><span class="sz">${a.w}×${a.d}</span>`;
      d.onclick = function () { UI.selectAsset(a.id); };
      box.appendChild(d);
    }
  };

  /* ─── 抽屉开合 ─── */
  UI.openDrawer = function (cat) {
    if (cat) UI.activeCat = cat;
    const app = document.getElementById('app');
    if (app) app.classList.add('drawer-open');
    const dc = document.getElementById('drawerClose');
    if (dc) { dc.textContent = '▾ 收起'; dc.title = '收起素材栏 (Esc)'; }
    try { localStorage.setItem('ugc.drawer', 'open'); } catch (e) { }
    UI.renderAssets();
    UI.syncCanvas();
  };

  UI.closeDrawer = function () {
    const app = document.getElementById('app');
    if (app) app.classList.remove('drawer-open');
    const dc = document.getElementById('drawerClose');
    if (dc) { dc.textContent = '▴ 展开素材'; dc.title = '展开素材栏'; }
    try { localStorage.setItem('ugc.drawer', 'closed'); } catch (e) { }
    UI.syncCanvas();
  };

  UI.toggleDrawer = function (cat) {
    const app = document.getElementById('app');
    const open = app && app.classList.contains('drawer-open');
    if (open && (!cat || cat === UI.activeCat)) UI.closeDrawer();
    else UI.openDrawer(cat);
  };

  // 抽屉开合会改变视口高度：等布局落定再重算相机，避免画面停在中途尺寸
  UI.syncCanvas = function () {
    requestAnimationFrame(function () {
      if (!U.render) return;
      U.render.resize();
      U.render.fit();
    });
  };

  /* ─── 左栏模块页（地块 / 小屋 / 门牌 / 订单 / 年轮 / 发现） ─── */
  UI.setTab = function (name) {
    document.querySelectorAll('#tabs .tab').forEach(function (b) {
      const on = b.dataset.tab === name;
      b.classList.toggle('on', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
      b.setAttribute('tabindex', on ? '0' : '-1');
    });
    document.querySelectorAll('.pages .page').forEach(function (p) {
      p.classList.toggle('on', p.dataset.page === name);
    });
    if (name === 'discover') UI.renderDiscover();
    if (name === 'mine') UI.renderMine();
  };

  /* ─── 无障碍：tab 键盘走位 / 模态焦点锁（M24） ─── */
  UI.a11yTabItems = function () {
    return [...document.querySelectorAll('#tabs .tab')].map(function (b, i) {
      return {
        id: b.dataset.tab || ('tab-' + i),
        order: i,
        tabindex: b.tabIndex,
        disabled: !!b.disabled,
        hidden: !!b.hidden
      };
    });
  };

  UI.focusTab = function (name) {
    const el = document.querySelector('#tabs .tab[data-tab="' + name + '"]');
    if (el) el.focus();
  };

  // 方向键 / Home / End 走位并同步激活（APG 的自动激活模式），Enter / Space 由按钮原生触发
  UI.onTabKey = function (e) {
    const A = U.plotA11y;
    if (!A) return false;
    const cur = document.activeElement;
    if (!cur || !cur.dataset || !cur.dataset.tab) return false;
    const r = A.moveFocus(UI.a11yTabItems(), cur.dataset.tab, e.key,
      { orientation: 'horizontal' });
    if (!r || !r.ok || r.handled === false) return false;
    e.preventDefault();
    UI.setTab(r.to);
    UI.focusTab(r.to);
    return true;
  };

  UI.focusablesIn = function (root) {
    if (!root || !root.querySelectorAll) return [];
    const sel = (U.plotA11y && U.plotA11y.FOCUSABLE)
      || 'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),'
        + 'textarea:not([disabled]),summary,[tabindex]:not([tabindex="-1"])';
    return [...root.querySelectorAll(sel)].filter(function (el) {
      return !el.disabled && !el.hidden && el.getAttribute('aria-hidden') !== 'true'
        && (el.offsetWidth > 0 || el.offsetHeight > 0 || el === document.activeElement);
    });
  };

  UI.a11yModal = null;

  UI.enterModal = function (root) {
    if (!root || !root.querySelector) return null;
    const card = root.querySelector('[role="dialog"]') || root;
    const from = document.activeElement;
    if (card && typeof card.focus === 'function') card.focus();
    UI.a11yModal = { root: root, returnTo: from };
    return UI.a11yModal;
  };

  UI.exitModal = function () {
    const m = UI.a11yModal;
    UI.a11yModal = null;
    if (!m) return false;
    const back = m.returnTo;
    if (back && typeof back.focus === 'function' && document.contains(back)) back.focus();
    return true;
  };

  // 焦点锁：Tab / Shift+Tab 在模态框内循环；Esc 仍由既有全局快捷键关闭
  UI.trapModalFocus = function (e) {
    const m = UI.a11yModal;
    if (!m || !m.root || e.key !== 'Tab') return false;
    const A = U.plotA11y;
    if (!A) return false;
    const els = UI.focusablesIn(m.root);
    const items = els.map(function (el, i) {
      return { id: 'f' + i, order: i, tabindex: el.tabIndex };
    });
    const at = els.indexOf(document.activeElement);
    const r = A.trapFocus(items, at >= 0 ? 'f' + at : '', !!e.shiftKey);
    if (!r || !r.ok) return false;
    e.preventDefault();
    const target = els[r.index];
    if (target && typeof target.focus === 'function') target.focus();
    return true;
  };

  UI.bindA11y = function () {
    const tabs = document.getElementById('tabs');
    if (tabs) {
      tabs.addEventListener('keydown', function (e) {
        if (UI.onTabKey(e)) return;
        if (e.key === 'Enter' || e.key === ' ') {
          const cur = document.activeElement;
          if (cur && cur.dataset && cur.dataset.tab) {
            e.preventDefault();
            UI.setTab(cur.dataset.tab);
          }
        }
      });
    }
    document.addEventListener('keydown', function (e) {
      if (UI.trapModalFocus(e)) return;
    }, true);
    const first = document.querySelector('#tabs .tab.on');
    if (first) UI.setTab(first.dataset.tab);
  };

  /* ─── 检查器（选中物 + 地块状态） ─── */
  // 输出闸：值一律过 U.esc 再拼 HTML（编号/作者/房间名/资产名都是外部输入）
  UI.row = function (k, v) {
    return '<div class="irow"><span>' + U.esc(k) + '</span><span>' + U.esc(v) + '</span></div>';
  };

  UI.swatches = function (a, cur) {
    return '<div class="vts">' + [0, 1, 2].map(function (v) {
      return '<i data-var="' + v + '" class="' + (cur === v ? 'on' : '') + '"'
        + ' style="background:' + (a.top || '#888') + ';filter:brightness(' + [1, 1.18, 0.84][v] + ')"'
        + '></i>';
    }).join('') + '<em>配色</em></div>';
  };

  UI.renderInspector = function () {
    const s = U.state;
    const sel = document.getElementById('inspSel');
    const plot = document.getElementById('inspPlot');
    if (!sel || !plot) return;

    if (s.roomMode) {
      const room = s.rooms[s.roomId];
      const n = room ? room.items.length : 0;
      const it = s.roomSelected;
      const a = it ? U.assetMap[it.id] : null;
      sel.innerHTML = it && a
        ? '<b>' + U.esc(a.name) + '</b>'
          + UI.row('占格', a.w + '×' + a.d + ' m')
          + UI.row('位置', it.gx + ', ' + it.gz)
          + UI.swatches(a, (it.variant || 0))
          + '<div class="ibtns"><button id="inspDup">复制</button><button id="inspDel">删除</button></div>'
        : '小屋 ' + s.roomId + ' · 家具 ' + n + ' 件<br>点家具可选中，右键删除';
      const dup = document.getElementById('inspDup');
      if (dup) dup.onclick = function () { if (U.edit.duplicateRoomSelected()) { UI.refresh(); UI.toast('已复制家具'); } };
      const del = document.getElementById('inspDel');
      if (del) del.onclick = function () {
        const nm = a ? a.name : '家具';
        if (U.edit.deleteRoomSelected()) { UI.refresh(); UI.recordRing('remove', nm); UI.toast('已删除家具'); }
      };
      document.querySelectorAll('#inspSel .vts i').forEach(function (el) {
        el.onclick = function () {
          if (!s.roomSelected) return;
          s.roomSelected.variant = parseInt(el.dataset.var, 10) || 0;
          U.render.draw(); UI.renderInspector(); U.markDirty(true);
        };
      });
    } else {
      const o = s.selectedObj;
      const a = o ? U.assetMap[o.id] : null;
      sel.innerHTML = o && a
        ? '<b>' + U.esc(a.name) + '</b>'
          + UI.row('尺寸', a.w + '×' + a.d + ' 格 · ' + (a.h > 0 ? a.h * 3 + 'm 高' : '地面层'))
          + UI.row('位置', o.gx + ', ' + o.gz)
          + UI.row('房间', o.room ? o.room : '—')
          + UI.swatches(a, (o.variant || 0))
          + '<div class="ibtns">'
          + (a.cat === '建筑' ? '<button id="inspRoom">进屋</button>' : '')
          + '<button id="inspDup">复制</button><button id="inspDel">删除</button></div>'
        : '未选中 · 点地块上的物件';
      const dupBtn = document.getElementById('inspDup');
      if (dupBtn) dupBtn.onclick = function () {
        const nm = a ? a.name : '';
        if (U.edit.duplicateSelected()) { UI.refresh(); UI.recordRing('place', nm + '（复制）'); UI.toast('已复制'); }
      };
      const delBtn = document.getElementById('inspDel');
      if (delBtn) delBtn.onclick = function () {
        const nm = a ? a.name : '';
        if (U.edit.deleteSelected()) { UI.refresh(); UI.recordRing('remove', nm); UI.toast('已删除'); }
      };
      const roomBtn = document.getElementById('inspRoom');
      if (roomBtn) roomBtn.onclick = function () { UI.enterRoomFor(s.selectedObj); };
      document.querySelectorAll('#inspSel .vts i').forEach(function (el) {
        el.onclick = function () {
          if (!s.selectedObj) return;
          s.selectedObj.variant = parseInt(el.dataset.var, 10) || 0;
          U.render.draw(); UI.renderInspector(); U.markDirty(true);
        };
      });
    }

    // 地块状态：只放左栏没有的信息（边契约已在左栏可点，这里不重复罗列以免"两处显示只有一处能点"）
    const names = { road: '道路', wall: '墙', open: '开放' };
    const pidEl = document.getElementById('plotId');
    const pid = pidEl && pidEl.value ? pidEl.value : '—';
    const edgeSum = names[s.edges.n] + '·' + names[s.edges.e] + '·' + names[s.edges.s] + '·' + names[s.edges.w];
    plot.innerHTML = UI.row('编号', pid)
      + UI.row('四边', (s.edgeTouched ? '<b>已确认</b>' : '待确认') + ' ' + edgeSum)
      + UI.row('物件', s.objects.length + ' 件 · ' + Object.keys(s.rooms).length + ' 间小屋');
  };

  /* ─── 试玩：隐藏编辑辅助，只留画面 ─── */
  UI.togglePreview = function (on) {
    const s = U.state;
    const want = on === undefined ? !document.body.classList.contains('preview') : !!on;
    if (want && s.worldMode) { const wb = document.getElementById('btnWorld'); if (wb) wb.click(); }
    document.body.classList.toggle('preview', want);
    const btn = document.getElementById('btnPreview');
    if (btn) btn.textContent = want ? '退出试玩' : '试玩';
    setTimeout(function () { if (U.render) U.render.resize(); }, 30);
    U.render.draw();
    if (want) UI.toast('试玩模式 · 按 Esc 或点「退出试玩」回来');
  };

  UI.selectAsset = function (id) {
    U.state.selected = id;
    U.state.armed = true;
    [...document.querySelectorAll('#assetGrid .card')].forEach(function (el) {
      el.classList.toggle('on', el.dataset.id === id);
    });
    document.getElementById('emptyHint').style.opacity = '0';
    const a = U.assetMap[id];
    if (a && a.passport) UI.showPassport(a.passport, a.img);
    UI.updateMode();
  };

  /* ─── 模式条：任何"非默认态"都要有一条看得见的退路 ─── */
  UI.updateMode = function () {
    const s = U.state;
    const bar = document.getElementById('modeBar');
    document.body.classList.toggle('no-compass', !!(s.roomMode || s.worldMode));
    if (!bar) return;

    // 小屋自带操作条（含「出门」与倒计时），不再叠一条
    if (s.roomMode) { bar.hidden = true; bar.dataset.act = 'room'; return; }

    const txt = document.getElementById('modeText');
    const btn = document.getElementById('modeCancel');

    let text = '', label = '', act = '';
    if (s.worldMode) {
      text = '世界视图 · 只读浏览 · 拖拽平移 / 滚轮缩放';
      label = '返回编辑'; act = 'world';
    } else if (s.armed && s.selected && U.assetMap[s.selected]) {
      text = '放置：' + U.assetMap[s.selected].name + ' · 左键放下、拖动连放、右键删除';
      label = '取消放置'; act = 'place';
    }

    if (!act) {
      bar.hidden = true;
      bar.dataset.act = '';
      return;
    }
    bar.hidden = false;
    bar.dataset.act = act;
    txt.textContent = text;
    btn.textContent = label + ' · Esc';
  };

  // 统一取消：小屋 → 出门，世界视图 → 返回编辑，放置 → 收回资产
  UI.cancelMode = function () {
    const s = U.state;
    if (s.roomMode) { UI.exitRoom(); return true; }
    if (s.worldMode) {
      const wb = document.getElementById('btnWorld');
      if (wb) wb.click();
      return true;
    }
    if (s.armed) {
      s.armed = false;
      s.selected = null;
      s.selectedObj = null;
      UI.renderAssets();
      U.render.draw();
      UI.updateMode();
      UI.toast('已取消放置');
      return true;
    }
    return false;
  };

  /* ─── 资产管线（M7：提示词 → 生成 → 后处理 → 机检 → 入册） ─── */
  UI.passportKey = 'ugc.passports.v1';

  UI.spriteToDataUrl = function (sprite) {
    const cv = document.createElement('canvas');
    cv.width = sprite.w; cv.height = sprite.h;
    const ctx = cv.getContext('2d');
    const img = ctx.createImageData(sprite.w, sprite.h);
    img.data.set(sprite.data);
    ctx.putImageData(img, 0, 0);
    return cv.toDataURL('image/png');
  };

  UI.dataUrlBytes = function (url) {
    const i = String(url || '').indexOf(',');
    if (i < 0) return 0;
    const body = url.slice(i + 1);
    const pad = (body.match(/=*$/) || [''])[0].length;
    return Math.max(0, Math.floor(body.length * 3 / 4) - pad);
  };

  UI.spriteFromImage = function (img) {
    const iw = img.naturalWidth || img.width || 1;
    const ih = img.naturalHeight || img.height || 1;
    const k = Math.min(1, 1024 / Math.max(iw, ih));
    const w = Math.max(1, Math.round(iw * k));
    const h = Math.max(1, Math.round(ih * k));
    const cv = document.createElement('canvas');
    cv.width = w; cv.height = h;
    const ctx = cv.getContext('2d');
    ctx.clearRect(0, 0, w, h);
    ctx.drawImage(img, 0, 0, w, h);
    const d = ctx.getImageData(0, 0, w, h);
    return { w: w, h: h, data: d.data };
  };

  UI.showPassport = function (passport, dataUrl) {
    const box = document.getElementById('passportBox');
    const P = U.assetPipeline;
    if (!box || !passport) return;
    box.innerHTML = '';
    if (dataUrl) {
      const im = document.createElement('img');
      im.src = dataUrl;
      im.alt = passport.name || passport.id;
      box.appendChild(im);
    }
    const head = document.createElement('div');
    head.className = 'pc-head';
    head.textContent = P ? P.passportSummary(passport) : passport.id;
    box.appendChild(head);
    for (const it of (passport.checks && passport.checks.items) || []) {
      const row = document.createElement('div');
      row.className = 'pc ' + (it.level === 'skip' ? 'skip' : (it.ok ? 'ok' : 'bad'));
      row.textContent = (it.ok ? '✓ ' : '✗ ') + it.code + ' ' + it.name + ' · ' + it.msg;
      box.appendChild(row);
    }
  };

  UI.savePassport = function (passport) {
    try {
      const map = JSON.parse(localStorage.getItem(UI.passportKey) || '{}');
      map[passport.id] = passport;
      const ids = Object.keys(map);
      while (ids.length > 30) delete map[ids.shift()];
      localStorage.setItem(UI.passportKey, JSON.stringify(map));
      return true;
    } catch (e) { return false; }
  };

  UI.runAssetPipeline = function (sprite, meta) {
    const P = U.assetPipeline;
    if (!P) { UI.toast('资产管线未加载'); return null; }
    const m = meta || {};
    const kind = P.KINDS.indexOf(m.kind) >= 0 ? m.kind : 'prop';
    const prompt = m.prompt && m.prompt.ok ? m.prompt : P.buildPrompt(m.name || 'uploaded asset', kind);
    if (!prompt.ok) { UI.toast(prompt.msg); return null; }

    const post = P.postprocess(sprite, { kind: kind, target: P.TARGET[kind], outline: true });
    const dataUrl = UI.spriteToDataUrl(post.sprite);
    const bytes = UI.dataUrlBytes(dataUrl);
    const checks = P.inspect(post.sprite, {
      target: post.report.target,
      report: post.report,
      bytes: bytes,
      png: P.encodePNG(post.sprite)
    });
    const id = P.suggestId(prompt, post.sprite);
    const name = (m.name || prompt.description).slice(0, 32);
    const passport = P.createPassport({
      id: id,
      name: name,
      kind: kind,
      sprite: post.sprite,
      bytes: bytes,
      prompt: prompt,
      model: m.model || { name: 'offline-procedural', version: '1', mode: 'placeholder' },
      post: post.report,
      checks: checks
    });
    P.freezePassport(passport);
    UI.showPassport(passport, dataUrl);

    if (!checks.ok) {
      UI.toast('机检未过 · ' + checks.errors.length + ' 项，未入册');
      return passport;
    }
    const cat = P.CATALOG[kind] || { w: 1, d: 1, h: 2 };
    U.addImageAsset(name, dataUrl, cat.w, cat.d, cat.h, { id: id, passport: passport });
    UI.savePassport(passport);
    UI.toast('已入册 · ' + id);
    return passport;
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
        // 玩家手动改过这一边 → 记脏，导出时不再沿用导入的原始 offset/width（威胁模型 #7）
        if (!U.state.edgesDirty) U.state.edgesDirty = { n: false, e: false, s: false, w: false };
        U.state.edgesDirty[k] = true;
        d.className = 'edge ' + next;
        d.querySelector('.v').textContent = names[next];
        U.markDirty(true);
        UI.refresh();
        U.render.draw();
        if (U.state.worldMode) U.world.draw();
        UI.recordRing('edit', '边 ' + labels[k] + ' → ' + names[next]);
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
        if (id === 'plotId') { UI.syncDoorTargets(el.value); UI.syncFlow(); }
        if (id === 'plotId' || id === 'plotAuthor') { UI.renderDoorplate(); UI.renderOrders(); UI.renderTimeline(); }
        U.markDirty(true);
        if (U.state.roomMode) UI.refreshRoom();
        if (U.state.worldMode) U.world.draw();
      });
      el.addEventListener('change', function () {
        const note = id === 'plotId' ? '编号 ' + el.value
          : id === 'plotAuthor' ? '作者 ' + el.value
            : '配色 ' + el.value;
        UI.recordRing('edit', note);
      });
    });
  };

  /* ─── 按钮 ─── */
  UI.bindButtons = function () {
    document.getElementById('undo').onclick = function () {
      if (U.undo()) { UI.refresh(); U.render.draw(); U.markDirty(true); UI.recordRing('edit', '撤销'); UI.toast('已撤销'); }
    };
    document.getElementById('redo').onclick = function () {
      if (U.redo()) { UI.refresh(); U.render.draw(); U.markDirty(true); UI.recordRing('edit', '重做'); UI.toast('已重做'); }
    };
    document.getElementById('zoomIn').onclick = function () {
      if (U.state.worldMode) U.world.zoomBy(1.18);
      else {
        const r = U.render.cv.getBoundingClientRect();
        U.render.zoomAt(r.left + r.width / 2, r.top + r.height / 2, 1.18);
      }
      UI.zoomLabel();
    };
    document.getElementById('zoomOut').onclick = function () {
      if (U.state.worldMode) U.world.zoomBy(1 / 1.18);
      else {
        const r = U.render.cv.getBoundingClientRect();
        U.render.zoomAt(r.left + r.width / 2, r.top + r.height / 2, 1 / 1.18);
      }
      UI.zoomLabel();
    };
    document.getElementById('fit').onclick = function () {
      if (U.state.worldMode) U.world.fit();
      else U.render.fit();
      UI.zoomLabel();
    };

    const modeCancel = document.getElementById('modeCancel');
    if (modeCancel) modeCancel.onclick = function () { UI.cancelMode(); };

    document.getElementById('tpl').onchange = function (e) {
      UI.applyTemplate(e.target.value);
      UI.refresh();
      UI.toast('已载入模板');
    };

    document.getElementById('height').onchange = function (e) {
      const k = parseFloat(e.target.value);
      if (U.state.worldMode) {
        U.world.setHeight(k);
        UI.zoomLabel();
        UI.toast('世界高度：' + e.target.selectedOptions[0].textContent);
        return;
      }
      U.cam.dist = (U.cam.fitDist || 150) * k;
      U.render.draw();
      UI.zoomLabel();
      UI.toast('高度：' + e.target.selectedOptions[0].textContent);
    };

    document.getElementById('btnSubmit').onclick = function () {
      const F = U.submitFlow;
      if (!F) { UI.toast('流转模块未加载'); return; }
      if (!UI.flow) UI.loadFlow();

      const built = U.io.build();
      const plotId = built.id || UI.flowId();
      const checked = UI.machineCheck(built);
      UI.expTrack('rework', checked.ok ? (checked.manual ? 'manual' : 'pass') : 'fail');
      const gate = {
        ok: checked.ok,
        errors: checked.errors
      };

      // 逐格推进：draft → checking → reviewing → live（重复点击幂等）
      const to = F.nextOf(F.statusOf(UI.flow, plotId));
      if (!to) {
        UI.toast('已入世 · ' + plotId);
        UI.updateFlow('live');
        return;
      }

      const res = F.advance(UI.flow, plotId, to, {
        by: 'local-player',
        gate: gate,
        note: to === 'checking' ? '编辑器提交' : to === 'reviewing' ? '机检通过' : '审阅通过'
      });

      if (!res.ok) {
        if (res.code === 'E_GATE') {
          const errs = res.errors || gate.errors || [];
          const cfg = UI.expConfig('rework');
          if (cfg && cfg.hint === 'first' && errs.length) {
            const first = errs[0] || {};
            UI.toast('先修这一条 · ' + (first.code || '') + ' ' + (first.msg || ''));
          } else {
            UI.toast('机检未过（' + errs.length + ' 项）· 停在' + F.label(F.statusOf(UI.flow, plotId)));
          }
        }
        else if (res.code === 'IDEMPOTENT' || res.code === 'REPLAY') UI.toast('已处理 · ' + F.label(res.state || F.statusOf(UI.flow, plotId)));
        else UI.toast('流转被拒：' + res.code);
        UI.updateFlow(F.statusOf(UI.flow, plotId));
        return;
      }

      UI.saveFlow();
      UI.updateFlow(res.state);
      if (to === 'live') UI.timerSubmit();
      UI.recordRing(to === 'live' ? 'publish' : 'submit', '流转 → ' + F.label(res.state));

      if (to === 'live') {
        const n = (parseInt(localStorage.getItem('world.plots') || '127', 10) || 127) + 1;
        try { localStorage.setItem('world.plots', String(n)); } catch (e) { }
        document.getElementById('json').value = JSON.stringify(built, null, 2);
        U.state.submitted = true;
        UI.toast('已入世 · 第 ' + n + ' 块 · ' + (document.getElementById('plotAuthor').value || '匿名'));
        UI.tickWorld();
      } else {
        UI.toast(to === 'checking' ? '已提交 · 机检中' : '机检通过 · 审阅中');
      }

      UI.updateQuest();
    };

    document.getElementById('btnExport').onclick = function () {
      document.getElementById('json').value = JSON.stringify(U.io.build(), null, 2);
      UI.toast('JSON 已生成');
    };
    document.getElementById('btnImport').onclick = function () {
      const txt = document.getElementById('json').value.trim();
      if (!txt) return UI.toast('请先粘贴 JSON');
      try {
        let obj = JSON.parse(txt);
        // 分享包（M28）：信封里取出地块正文；纯地块 JSON 走原路
        if (U.plotIo && obj && typeof obj === 'object' && obj.schema === U.plotIo.SCHEMA) {
          const unpacked = U.plotIo.parse(txt);
          if (!unpacked.ok) return UI.toast('分享包不合法：' + unpacked.code);
          obj = unpacked.plot;
        }
        if (U.io.apply(obj)) {
          U.rebuildOcc(); UI.bindEdges(); UI.refresh(); U.render.draw(); U.markDirty(true);
          UI.recordRing('import', '导入 JSON');
          UI.toast('导入成功');
        } else UI.toast('JSON 不合法');
      } catch (e) { UI.toast('解析失败：' + e.message); }
    };
    const btnShareLink = document.getElementById('btnShareLink');
    if (btnShareLink) btnShareLink.onclick = function () { UI.sharePlot(); };
    const btnBackend = document.getElementById('btnBackend');
    if (btnBackend) btnBackend.onclick = function () { UI.backendPing(); };
    document.getElementById('btnWorld').onclick = function () {
      if (U.state.roomMode) UI.exitRoom(true);
      const on = !U.state.worldMode;
      U.world.show(on);
      this.textContent = on ? '返回编辑' : '世界视图';
      document.body.classList.toggle('no-compass', on);
      UI.updateMode();
      UI.zoomLabel();
    };
    const btnWorldCenter = document.getElementById('btnWorldCenter');
    if (btnWorldCenter) btnWorldCenter.onclick = function () {
      if (!U.state.worldMode) { UI.toast('先点「世界视图」'); return; }
      U.world.centerOnCurrent();
      UI.zoomLabel();
      UI.toast('已居中 ' + U.world.currentPlotId());
    };
    document.getElementById('btnClear').onclick = function () {
      U.edit.clear(); UI.refresh(); UI.recordRing('clear', '清空地块'); UI.toast('已清空');
    };

    document.getElementById('imgUpload').onchange = function (e) {
      const f = e.target.files && e.target.files[0];
      if (!f) return;
      // 上传闸（安全席 P2）：accept 只是提示，这里才是真校验——类型、体积、像素上限
      if (!/^image\/(png|jpeg|webp)$/.test(f.type)) { UI.toast('只收 PNG / JPEG / WebP'); e.target.value = ''; return; }
      if (f.size > 8 * 1024 * 1024) { UI.toast('图片超过 8MB'); e.target.value = ''; return; }
      const url = URL.createObjectURL(f);
      const img = new Image();
      img.onload = function () {
        const px = (img.naturalWidth || 0) * (img.naturalHeight || 0);
        if (px > 4e6) { UI.toast('图片太大（上限 2000×2000 级）'); URL.revokeObjectURL(url); e.target.value = ''; return; }
        try {
          const name = f.name.replace(/\.[^.]+$/, '').replace(/[^\w\u4e00-\u9fff -]/g, '').slice(0, 32) || '上传资产';
          const P = U.assetPipeline;
          const prompt = P ? P.buildPrompt(name, 'prop') : null;
          UI.runAssetPipeline(UI.spriteFromImage(img), {
            kind: 'prop',
            name: name,
            prompt: prompt && prompt.ok ? prompt : null,
            model: { name: 'upload/1', version: '1', mode: 'upload' }
          });
        } catch (err) {
          UI.toast('图片解析失败：' + err.message);
        } finally {
          URL.revokeObjectURL(url);
          e.target.value = '';
        }
      };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        e.target.value = '';
        UI.toast('图片无法读取');
      };
      img.src = url;
    };

    // 生成资产：底栏「生成」与抽屉里「提示词生成」是同一个动作
    const btnAssetGen = document.getElementById('btnAssetGen');
    const btnAssetGen2 = document.getElementById('btnAssetGen2');
    const doAssetGen = function () {
      const P = U.assetPipeline;
      if (!P) { UI.toast('资产管线未加载'); return; }
      const el = document.getElementById('assetPrompt');
      const kindEl = document.getElementById('assetKind');
      const kind = kindEl ? kindEl.value : 'prop';
      const desc = (el && el.value || '').trim();
      if (!desc) { UI.toast('先写一句资产描述'); if (el) el.focus(); return; }
      const prompt = P.buildPrompt(desc, kind);
      if (!prompt.ok) { UI.toast(prompt.msg); return; }
      const sprite = P.proceduralSprite(prompt);
      UI.runAssetPipeline(sprite, {
        kind: kind,
        name: prompt.description.slice(0, 16),
        prompt: prompt,
        model: { name: 'offline-procedural', version: '1', mode: 'placeholder' }
      });
    };
    if (btnAssetGen) btnAssetGen.onclick = doAssetGen;
    if (btnAssetGen2) btnAssetGen2.onclick = doAssetGen;

    document.getElementById('assetSearch').oninput = UI.renderAssets;

    // 左栏模块 tab（暴雪系：一个 tab 一个模块，不堆折叠面板）
    document.querySelectorAll('#tabs .tab').forEach(function (b) {
      b.onclick = function () { UI.setTab(b.dataset.tab); };
    });

    // 底栏：收起 / 试玩
    const drawerClose = document.getElementById('drawerClose');
    if (drawerClose) drawerClose.onclick = function () { UI.toggleDrawer(); };
    const btnPreview = document.getElementById('btnPreview');
    if (btnPreview) btnPreview.onclick = function () { UI.togglePreview(); };

    // 四边确认：边契约是"改 + 认"两件事，认过才算走完入世第二步
    const btnConfirmEdges = document.getElementById('btnConfirmEdges');
    if (btnConfirmEdges) btnConfirmEdges.onclick = function () {
      U.state.edgeTouched = true;
      UI.refresh();
      UI.recordRing('edit', '确认四边契约');
      UI.toast('四边已确认 · 可以提交入世了');
    };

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

    // M11：门牌 / 访客 / 留言
    const btnStamp = document.getElementById('btnStamp');
    if (btnStamp) btnStamp.onclick = function () { UI.stampPlate(); };
    const btnVisit = document.getElementById('btnVisit');
    if (btnVisit) btnVisit.onclick = function () { UI.visitPlot(); };
    const btnLeave = document.getElementById('btnLeave');
    if (btnLeave) btnLeave.onclick = function () { UI.leaveMessage(); };
    const msgText = document.getElementById('msgText');
    if (msgText) msgText.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); UI.leaveMessage(); }
    });

    // M14：门牌页（访客视角）
    const btnVisitorOpen = document.getElementById('btnVisitorOpen');
    if (btnVisitorOpen) btnVisitorOpen.onclick = function () { UI.openVisitorPage(); };
    const btnVisitorClose = document.getElementById('btnVisitorClose');
    if (btnVisitorClose) btnVisitorClose.onclick = function () { UI.closeVisitorPage(); };
    const btnVisitorLike = document.getElementById('btnVisitorLike');
    if (btnVisitorLike) btnVisitorLike.onclick = function () { UI.likePlot(); };

    // M34：A/B 实验开关（门牌 / 校验返修）
    const btnExpDoorplate = document.getElementById('btnExpDoorplate');
    if (btnExpDoorplate) btnExpDoorplate.onclick = function () { UI.toggleExperiment('doorplate'); };
    const btnExpRework = document.getElementById('btnExpRework');
    if (btnExpRework) btnExpRework.onclick = function () { UI.toggleExperiment('rework'); };

    // M35：首块计时清零
    const btnTimerReset = document.getElementById('btnTimerReset');
    if (btnTimerReset) btnTimerReset.onclick = function () { UI.timerReset(); };

    // M36：反馈收集（点赞 / 举报 / 文字反馈）
    const btnFbLike = document.getElementById('btnFbLike');
    if (btnFbLike) btnFbLike.onclick = function () { UI.fbLike(); };
    const btnFbReportSend = document.getElementById('btnFbReportSend');
    if (btnFbReportSend) btnFbReportSend.onclick = function () { UI.fbReport(); };
    const btnFbText = document.getElementById('btnFbText');
    if (btnFbText) btnFbText.onclick = function () { UI.fbText(); };
    const fbText = document.getElementById('fbText');
    if (fbText) fbText.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); UI.fbText(); }
    });
    document.querySelectorAll('#feedbackEntries .fb-entry').forEach(function (b) {
      b.onclick = function () { UI.openFeedback(b.dataset.feedback); };
    });

    // M15：留言簿（留言 / 删除本人）
    const btnGbLeave = document.getElementById('btnGbLeave');
    if (btnGbLeave) btnGbLeave.onclick = function () { UI.leaveGuestbook(); };
    const gbText = document.getElementById('gbText');
    if (gbText) gbText.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); UI.leaveGuestbook(); }
    });
    const visitorPage = document.getElementById('visitorPage');
    if (visitorPage) visitorPage.addEventListener('click', function (e) {
      if (e.target === visitorPage) UI.closeVisitorPage();
    });

    // M22：移动端只读页（打开 / 关闭 / 翻页 / 排序 / 收藏 / 分享）
    const btnMobile = document.getElementById('btnMobile');
    if (btnMobile) btnMobile.onclick = function () { UI.openMobilePage(); };
    const btnMobileClose = document.getElementById('btnMobileClose');
    if (btnMobileClose) btnMobileClose.onclick = function () { UI.closeMobilePage(); };
    const btnMobilePrev = document.getElementById('btnMobilePrev');
    if (btnMobilePrev) btnMobilePrev.onclick = function () { UI.mobileMore(-1); };
    const btnMobileNext = document.getElementById('btnMobileNext');
    if (btnMobileNext) btnMobileNext.onclick = function () { UI.mobileMore(1); };
    const mobileSort = document.getElementById('mobileSort');
    if (mobileSort) mobileSort.addEventListener('change', function () {
      UI.mobileState.sort = mobileSort.value;
      UI.mobileState.page = 0;
      UI.renderMobilePage();
    });
    const mobilePage = document.getElementById('mobilePage');
    if (mobilePage) mobilePage.addEventListener('click', function (e) {
      if (e.target === mobilePage) UI.closeMobilePage();
    });
    const mobileList = document.getElementById('mobileList');
    if (mobileList) mobileList.addEventListener('click', function (e) {
      const act = e.target && e.target.closest ? e.target.closest('[data-mact]') : null;
      if (act && mobileList.contains(act)) {
        const id = act.getAttribute('data-mact-id');
        const what = act.getAttribute('data-mact');
        if (what === 'like') UI.openVisitorPage(id);
        else if (what === 'fav') UI.toggleMobileFav(id);
        else if (what === 'share') UI.shareMobile(id);
        return;
      }
      const card = e.target && e.target.closest ? e.target.closest('[data-mcard-id]') : null;
      if (card && mobileList.contains(card)) UI.openVisitorPage(card.getAttribute('data-mcard-id'));
    });

    // M12：订单板
    const btnOrderScan = document.getElementById('btnOrderScan');
    if (btnOrderScan) btnOrderScan.onclick = function () {
      const r = UI.refreshOrders({ maxOpen: 8 });
      if (!r) { UI.toast('订单模块未加载'); return; }
      if (!r.ok) { UI.toast(r.code === 'E_PROVIDER' ? '世界瓦片未加载' : '开单失败：' + r.code); return; }
      UI.toast(r.opened.length ? '已开单 ' + r.opened.length + ' 张' : '没有新的断头路 / 空地');
    };
    const btnOrderClaim = document.getElementById('btnOrderClaim');
    if (btnOrderClaim) btnOrderClaim.onclick = function () { UI.claimNextOrder(); };

    // M16：订单板筛选（状态 chip / 类型 / 排序）
    const orderFilters = document.getElementById('orderFilters');
    if (orderFilters) orderFilters.addEventListener('click', function (e) {
      const chip = e.target && e.target.closest ? e.target.closest('[data-order-status]') : null;
      if (!chip || !orderFilters.contains(chip)) return;
      UI.setOrderFilter('status', chip.getAttribute('data-order-status'));
    });
    const orderKind = document.getElementById('orderKind');
    if (orderKind) orderKind.addEventListener('change', function () {
      UI.setOrderFilter('kind', orderKind.value);
    });
    const orderSort = document.getElementById('orderSort');
    if (orderSort) orderSort.addEventListener('change', function () {
      UI.setOrderFilter('sort', orderSort.value);
    });

    // M13：时间线 / 前任痕迹开关
    const btnTrace = document.getElementById('btnTraceToggle');
    if (btnTrace) btnTrace.onclick = function () { UI.toggleTraces(); };
    const btnRemnant = document.getElementById('btnRemnantToggle');
    if (btnRemnant) btnRemnant.onclick = function () { UI.toggleRemnants(); };

    // M18：发现页（世界浏览 / 精选 / 搜索）
    const discoverEntries = document.getElementById('discoverEntries');
    if (discoverEntries) discoverEntries.addEventListener('click', function (e) {
      const chip = e.target && e.target.closest ? e.target.closest('[data-discover]') : null;
      if (!chip || !discoverEntries.contains(chip)) return;
      UI.setDiscoverEntry(chip.getAttribute('data-discover'));
    });
    const discoverRow = document.getElementById('discoverList');
    if (discoverRow) discoverRow.addEventListener('click', function (e) {
      const row = e.target && e.target.closest ? e.target.closest('[data-plot-id]') : null;
      if (!row || !discoverRow.contains(row)) return;
      UI.openDiscover(row.getAttribute('data-plot-id'));
    });
    const discoverSort = document.getElementById('discoverSort');
    if (discoverSort) discoverSort.addEventListener('change', function () {
      UI.setDiscoverFilter('sort', discoverSort.value);
    });
    const discoverKind = document.getElementById('discoverKind');
    if (discoverKind) discoverKind.addEventListener('change', function () {
      UI.setDiscoverFilter('kind', discoverKind.value);
    });
    const discoverSearch = document.getElementById('discoverSearch');
    if (discoverSearch) discoverSearch.addEventListener('input', function () {
      UI.setDiscoverFilter('q', discoverSearch.value);
    });
    const btnDiscoverMore = document.getElementById('btnDiscoverMore');
    if (btnDiscoverMore) btnDiscoverMore.onclick = function () {
      UI.discoverState.page += 1;
      UI.renderDiscover();
    };
    const btnDiscoverRandom = document.getElementById('btnDiscoverRandom');
    if (btnDiscoverRandom) btnDiscoverRandom.onclick = function () { UI.discoverRandom(); };

    // M19：我的地块（存下 / 刷新 / 筛选 / 两次确认删除）
    const btnMineSave = document.getElementById('btnMineSave');
    if (btnMineSave) btnMineSave.onclick = function () { UI.saveMine(); };
    const btnMineRefresh = document.getElementById('btnMineRefresh');
    if (btnMineRefresh) btnMineRefresh.onclick = function () { UI.renderMine(); };
    const mineStatus = document.getElementById('mineStatus');
    if (mineStatus) mineStatus.addEventListener('change', function () {
      UI.mineState.status = mineStatus.value;
      UI.renderMine();
    });
    const mineSort = document.getElementById('mineSort');
    if (mineSort) mineSort.addEventListener('change', function () {
      UI.mineState.sort = mineSort.value;
      UI.renderMine();
    });
    const mineList = document.getElementById('mineList');
    if (mineList) mineList.addEventListener('click', function (e) {
      const del = e.target && e.target.closest ? e.target.closest('[data-mine-del]') : null;
      if (del && mineList.contains(del)) {
        if (del.getAttribute('data-armed') === '1') UI.removeMine(del.getAttribute('data-mine-del'));
        else {
          del.setAttribute('data-armed', '1');
          del.textContent = '确认删除';
          UI.toast('再点一次删除 ' + del.getAttribute('data-mine-del'));
        }
        return;
      }
      const row = e.target && e.target.closest ? e.target.closest('[data-mine-id]') : null;
      if (row && mineList.contains(row)) UI.openMine(row.getAttribute('data-mine-id'));
    });
  };

  /* ─── 快捷键 ─── */
  UI.bindKeys = function () {
    window.addEventListener('keydown', function (e) {
      const tag = (e.target.tagName || '').toLowerCase();
      const visitorPage = document.getElementById('visitorPage');
      // 模态优先：Esc 必须在输入框里也生效（"留一句话"点进去后仍能关窗）
      if (visitorPage && visitorPage.hidden === false && e.key === 'Escape') {
        e.preventDefault();
        UI.closeVisitorPage();
        return;
      }
      const mobilePage = document.getElementById('mobilePage');
      if (mobilePage && mobilePage.hidden === false && e.key === 'Escape') {
        e.preventDefault();
        UI.closeMobilePage();
        return;
      }
      if (tag === 'input' || tag === 'textarea' || tag === 'select') return;

      if (e.ctrlKey && e.key.toLowerCase() === 'z') { e.preventDefault(); document.getElementById('undo').click(); return; }
      if (e.ctrlKey && e.key.toLowerCase() === 'y') { e.preventDefault(); document.getElementById('redo').click(); return; }

      if (U.state.roomMode) {
        if (e.key === 'Escape') { UI.exitRoom(); return; }
        if (e.key === 'Delete' || e.key === 'Backspace') {
          e.preventDefault();
          const ra = U.state.roomSelected ? U.assetMap[U.state.roomSelected.id] : null;
          if (U.edit.deleteRoomSelected()) {
            UI.refresh();
            UI.recordRing('remove', ra ? ra.name : '小屋 ' + U.state.roomId);
            UI.toast('已删除家具');
          }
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
          const ra = U.state.roomSelected ? U.assetMap[U.state.roomSelected.id] : null;
          if (U.edit.duplicateRoomSelected()) {
            UI.refresh();
            UI.recordRing('place', ra ? ra.name : '小屋 ' + U.state.roomId);
            UI.toast('已复制家具');
          }
          return;
        }
      }

      if (e.key.toLowerCase() === 'f') {
        if (U.state.worldMode) U.world.fit();
        else U.render.fit();
        UI.zoomLabel();
        return;
      }

      // 选中物体操作
      const sel = U.state.selectedObj;
      const selName = sel && U.assetMap[sel.id] ? U.assetMap[sel.id].name : '';
      if (sel) {
        if (e.key === 'Delete' || e.key === 'Backspace') {
          e.preventDefault();
          if (U.edit.deleteSelected()) { UI.refresh(); UI.recordRing('remove', selName); UI.toast('已删除'); }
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
          if (U.edit.duplicateSelected()) { UI.refresh(); UI.recordRing('place', selName + '（复制）'); UI.toast('已复制'); }
          return;
        }
      }

      if (e.key === 'Escape') {
        if (document.body.classList.contains('preview')) { UI.togglePreview(false); return; }
        if (UI.cancelMode()) return;
        const app = document.getElementById('app');
        if (app && app.classList.contains('drawer-open')) { UI.closeDrawer(); return; }
        U.state.selected = null;
        U.state.selectedObj = null;
        U.render.draw();
        UI.renderAssets();
        UI.renderInspector();
        UI.updateMode();
        return;
      }
      if (/^[1-9]$/.test(e.key)) {
        const idx = parseInt(e.key, 10) - 1;
        const list = UI.cardList ? UI.cardList() : [];
        if (list[idx]) UI.selectAsset(list[idx].id);
      }
    });
  };

  /* ─── 刷新预算/问题 ─── */
  UI.refresh = function () {
    UI.renderDoorplate();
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
    // 结论先说清楚：通过/不通过 + 计数；建议和错误分开数，避免"PASS 与黄字同框"的自相矛盾
    // rules.js 发 'err'、校验服务发 'error'，两种都要算（此前只算 error → 带错也显"通过"）
    const errs = r.list.filter(function (x) { return x.lvl === 'error' || x.lvl === 'err'; }).length;
    const warns = r.list.filter(function (x) { return x.lvl === 'warn' || x.lvl === 'info'; }).length;
    const head = document.createElement('div');
    head.className = 'issue ' + (errs ? 'err' : 'ok');
    head.innerHTML = '<span>' + (errs
      ? '不通过 · ' + errs + ' 个错误'
      : '通过' + (warns ? ' · ' + warns + ' 条建议' : '')) + '</span>';
    box.appendChild(head);
    for (const it of r.list) {
      if (it.lvl === 'ok') continue;   // 通过结论已由上面的汇总行给出，避免"通过"重复两次
      const d = document.createElement('div');
      d.className = 'issue ' + (it.lvl === 'info' ? 'warn' : it.lvl);
      d.innerHTML = `<span>${U.esc(it.msg)}</span><span class="c">${U.esc(it.code)}</span>`;
      box.appendChild(d);
    }

    document.getElementById('statusRight').textContent =
      `物件 ${b.items} · 种类 ${b.draws} · 三角 ${b.tris}`;
    UI.zoomLabel();
    UI.updateEmpty();
    UI.updateQuest();
    UI.syncFlow();
    UI.syncRoom();
    UI.renderInspector();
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
    UI.renderPortals();
    UI.updateMode();
  };

  /* ─── 门牌 / 访客（M11） ─── */
  UI.dpPlot = function () {
    return {
      id: UI.flowId(),
      author: { id: 'local-player', name: UI.ringAuthor() },
      doorplate: U.state.doorplate
    };
  };

  UI.renderDoorplate = function () {
    const box = document.getElementById('doorSummary');
    const DP = U.plotDoorplate;
    if (!box || !DP) return;
    const plot = UI.dpPlot();
    const info = DP.plate(plot);
    box.textContent = info.label + ' · 作者 ' + info.author
      + ' · 访客 ' + info.visits + ' · 赞 ' + info.likes + ' · 留言 ' + info.messages;
    const vc = document.getElementById('visitCount');
    if (vc) vc.textContent = '访客 ' + info.visits;
    const dl = document.getElementById('doorLikes');
    if (dl) dl.textContent = '赞 ' + info.likes;
    const page = document.getElementById('visitorPage');
    if (page && page.hidden === false) UI.renderVisitorPage();

    const noEl = document.getElementById('doorNo');
    if (noEl && document.activeElement !== noEl) noEl.value = info.no || '';

    const list = document.getElementById('msgList');
    if (!list) return;
    list.innerHTML = '';
    const rows = DP.read(plot, { limit: 6 });
    if (!rows.length) { list.textContent = '还没有留言'; return; }
    for (const m of rows) {
      const row = document.createElement('div');
      row.className = 'msg-row';
      const head = document.createElement('b');
      head.textContent = m.author;
      const time = document.createElement('em');
      time.textContent = new Date(m.at).toLocaleString('zh-CN', {
        hour12: false, month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit'
      });
      const body = document.createElement('span');
      body.textContent = m.text;
      row.appendChild(head);
      row.appendChild(time);
      row.appendChild(body);
      list.appendChild(row);
    }
  };

  /* ─── A/B 实验（M34）：门牌 / 校验返修两组开关 + 埋点 ─── */
  // 实验账是旁路账：只进 ugc.exp.v1，不写地块 JSON、不进导入导出
  UI.expKey = 'ugc.exp.v1';
  UI.expHub = null;

  UI.loadExperiments = function () {
    const E = U.plotExperiments;
    if (!E) { UI.expHub = null; return null; }
    if (!UI.expHub) {
      let saved = null;
      try { saved = JSON.parse(localStorage.getItem(UI.expKey) || 'null'); } catch (e) { saved = null; }
      UI.expHub = E.createHub({ saved: saved });
    }
    return UI.expHub;
  };

  UI.saveExperiments = function () {
    if (!UI.expHub) return false;
    try { localStorage.setItem(UI.expKey, JSON.stringify(UI.expHub.dump())); return true; }
    catch (e) { return false; }
  };

  UI.expSubject = function () { return UI.ringAuthor(); };

  UI.expVariant = function (expId) {
    const h = UI.loadExperiments();
    if (!h) return null;
    return h.variant(UI.expSubject(), expId);
  };

  UI.expConfig = function (expId) {
    const E = U.plotExperiments;
    if (!E) return null;
    return E.configOf(expId, UI.expVariant(expId));
  };

  // 变体只改展示条数，不改任何写路径
  UI.expLimits = function (expId) {
    const cfg = UI.expConfig(expId);
    const out = {};
    if (cfg && typeof cfg.ringLimit === 'number') out.ringLimit = cfg.ringLimit;
    if (cfg && typeof cfg.bookLimit === 'number') out.bookLimit = cfg.bookLimit;
    return out;
  };

  UI.expExpose = function (expId) {
    const h = UI.loadExperiments();
    if (!h) return null;
    const r = h.expose(UI.expSubject(), expId);
    if (r && r.ok) { UI.saveExperiments(); UI.renderExpPanel(); }
    return r;
  };

  UI.expTrack = function (expId, metric) {
    const h = UI.loadExperiments();
    if (!h) return null;
    const r = h.track(UI.expSubject(), expId, metric);
    if (r && r.ok) { UI.saveExperiments(); UI.renderExpPanel(); }
    return r;
  };

  UI.toggleExperiment = function (expId) {
    const h = UI.loadExperiments();
    if (!h) { UI.toast('实验模块未加载'); return null; }
    const on = !h.enabled(expId);
    h.setEnabled(expId, on);
    UI.saveExperiments();
    UI.renderExpPanel();
    if (expId === 'doorplate') UI.renderVisitorPage();
    UI.toast((on ? '已开启' : '已关闭') + '实验：' + expId);
    return on;
  };

  UI.renderExpPanel = function () {
    const h = UI.loadExperiments();
    const box = document.getElementById('expStats');
    const bd = document.getElementById('btnExpDoorplate');
    const br = document.getElementById('btnExpRework');
    if (!h) { if (box) box.textContent = '实验模块未加载'; return null; }
    if (bd) bd.textContent = '门牌实验：' + (h.enabled('doorplate') ? '开' : '关');
    if (br) br.textContent = '返修实验：' + (h.enabled('rework') ? '开' : '关');
    if (!box) return h;
    box.innerHTML = '';
    for (const row of h.panel()) {
      const el = document.createElement('div');
      el.className = 'exp-row';
      const name = document.createElement('b');
      name.textContent = row.name;
      const val = document.createElement('span');
      val.textContent = h.text(row.id);
      el.appendChild(name);
      el.appendChild(val);
      box.appendChild(el);
    }
    return h;
  };

  /* ─── 首块计时器（M35）：进入 → 放首件 → 机检 → 提交 ─── */
  // 计时账是旁路账：只进 ugc.timer.v1，不写地块 JSON、不进导入导出
  UI.timerKey = 'ugc.timer.v1';
  UI.timerKit = null;

  UI.loadFirstTimer = function () {
    const T = U.plotFirstTimer;
    if (!T) { UI.timerKit = null; return null; }
    if (!UI.timerKit) {
      let saved = null;
      try { saved = JSON.parse(localStorage.getItem(UI.timerKey) || 'null'); } catch (e) { saved = null; }
      UI.timerKit = T.createTimerKit({ saved: saved });
    }
    return UI.timerKit;
  };

  UI.saveFirstTimer = function () {
    if (!UI.timerKit) return false;
    try { localStorage.setItem(UI.timerKey, JSON.stringify(UI.timerKit.dump())); return true; }
    catch (e) { return false; }
  };

  UI.timerSubject = function () { return UI.ringAuthor(); };

  // 进入：首次开跑；刷新续跑；超时后的旧跑封 abandoned（模块内判）
  UI.timerEnter = function () {
    const kit = UI.loadFirstTimer();
    if (!kit) return null;
    const r = kit.enter(UI.timerSubject(), { plotId: UI.flowId() });
    if (r && r.ok) UI.saveFirstTimer();
    UI.renderTimer();
    return r;
  };

  UI.timerMark = function (step) {
    const kit = UI.loadFirstTimer();
    if (!kit) return null;
    const r = kit.mark(UI.timerSubject(), step);
    if (r && r.ok) { UI.saveFirstTimer(); UI.renderTimer(); }
    return r;
  };

  UI.timerSubmit = function () {
    const kit = UI.loadFirstTimer();
    if (!kit) return null;
    const r = kit.submit(UI.timerSubject());
    if (r && r.ok) { UI.saveFirstTimer(); UI.renderTimer(); }
    return r;
  };

  // 每秒只改一行文本；没有正在跑的样本就不重绘整块面板
  UI.timerTick = function () {
    const kit = UI.loadFirstTimer();
    const box = document.getElementById('timerSummary');
    if (!kit || !box) return null;
    const run = kit.current(UI.timerSubject());
    if (!run) return null;
    box.textContent = kit.text(UI.timerSubject());
    return run;
  };

  UI.timerReset = function () {
    const kit = UI.loadFirstTimer();
    if (!kit) { UI.toast('计时模块未加载'); return null; }
    kit.reset();
    UI.saveFirstTimer();
    UI.renderTimer();
    UI.toast('首块计时已清零');
    return kit;
  };

  UI.renderTimer = function () {
    const kit = UI.loadFirstTimer();
    const sum = document.getElementById('timerSummary');
    const fun = document.getElementById('timerFunnel');
    const first = document.getElementById('timerFirst');
    const btn = document.getElementById('btnTimerReset');
    if (!kit) { if (sum) sum.textContent = '计时模块未加载'; return null; }
    if (btn) btn.textContent = '清零';
    if (sum) sum.textContent = kit.text(UI.timerSubject());
    if (fun) {
      fun.innerHTML = '';
      for (const row of kit.funnel().rows) {
        const el = document.createElement('div');
        el.className = 'timer-row';
        const name = document.createElement('b');
        name.textContent = row.label;
        const val = document.createElement('span');
        val.textContent = row.count + ' 人 · ' + Math.round(row.rate * 100) + '%';
        el.appendChild(name);
        el.appendChild(val);
        fun.appendChild(el);
      }
    }
    if (first) first.textContent = kit.firstText();
    return kit;
  };

  /* ─── 门牌页 · 访客视角（M14） ─── */
  UI.visitorPlot = function () {
    return {
      id: UI.flowId(),
      author: { id: 'local-player', name: UI.ringAuthor() },
      history: (U.state.ring || []).slice(),
      doorplate: U.state.doorplate
    };
  };

  UI.visitorModel = function (opts) {
    const V = U.plotVisitor;
    if (!V) return null;
    return V.view(UI.visitorPlot(), Object.assign({
      viewer: UI.ringAuthor(),
      ringLimit: 8,
      bookLimit: 10
    }, UI.expLimits('doorplate'), opts || {}));
  };

  UI.renderVisitorPage = function () {
    const V = U.plotVisitor;
    const page = document.getElementById('visitorPage');
    const title = document.getElementById('vpTitle');
    if (!V || !page || !title) return null;
    const m = UI.visitorModel();
    if (!m) return null;

    title.textContent = m.label;
    const mode = document.getElementById('vpMode');
    if (mode) mode.textContent = m.owner ? '本人门牌' : '访客视角';
    const who = document.getElementById('vpAuthor');
    if (who) who.textContent = '作者 ' + m.author;
    const stats = document.getElementById('vpStats');
    if (stats) {
      stats.textContent = '访客 ' + m.visits + ' · 赞 ' + m.likes
        + ' · 留言 ' + m.messages + ' · 年轮 ' + m.ringTotal;
    }

    const fmt = function (at) {
      return new Date(at).toLocaleString('zh-CN', {
        hour12: false, month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit'
      });
    };
    const row = function (head, time, body, wrap) {
      const el = document.createElement('div');
      el.className = 'vp-row';
      const h = document.createElement('b');
      h.textContent = head;
      const t = document.createElement('em');
      t.textContent = time;
      const b = document.createElement('span');
      if (wrap) b.className = 'vp-note-text';
      b.textContent = body;
      el.appendChild(h);
      el.appendChild(t);
      el.appendChild(b);
      return el;
    };

    const ring = document.getElementById('vpRing');
    if (ring) {
      ring.innerHTML = '';
      if (!m.ring.length) ring.textContent = '还没有年轮';
      else {
        for (const e of m.ring) {
          ring.appendChild(row(e.label || V.label(e.action), fmt(e.at),
            e.author + (e.note ? ' · ' + e.note : '')));
        }
      }
    }

    const book = document.getElementById('vpBook');
    if (book) {
      book.innerHTML = '';
      const bookRows = UI.guestbookModel() || m.book.map(function (e) {
        return { id: e.id, author: e.author, at: e.at, text: e.text, mine: false, canDelete: false };
      });
      if (!bookRows.length) book.textContent = '还没有留言';
      else {
        for (const e of bookRows) {
          const el = row(e.author, fmt(e.at), e.text, true);
          if (e.canDelete) {
            const del = document.createElement('button');
            del.className = 'vp-del';
            del.type = 'button';
            del.textContent = '删除';
            del.title = '删除自己的留言';
            del.onclick = function () { UI.removeGuestbook(e.id); };
            el.appendChild(del);
          }
          book.appendChild(el);
        }
      }
    }

    const like = document.getElementById('btnVisitorLike');
    if (like) like.textContent = '点赞 ' + m.likes;
    const note = document.getElementById('vpLikeNote');
    if (note) {
      note.textContent = m.owner
        ? '这是你自己的地块 · 也可以给自己点个赞'
        : '喜欢这块地就点个赞';
    }
    UI.renderFeedback();
    return m;
  };

  UI.openVisitorPage = function (id) {
    const V = U.plotVisitor;
    const page = document.getElementById('visitorPage');
    if (!V || !page) { UI.toast('访客门牌模块未加载'); return null; }
    const pid = typeof id === 'string' ? id.trim() : '';
    if (pid && pid !== UI.flowId()) {
      const j = UI.jumpToPlot(pid);
      if (!j || !j.ok) {
        UI.toast('打不开 ' + pid);
        return { ok: false, code: (j && j.code) || 'E_ID' };
      }
    }
    page.hidden = false;
    page.classList.add('on');
    UI.expExpose('doorplate');
    UI.expTrack('doorplate', 'open');
    const model = UI.renderVisitorPage();
    UI.enterModal(page);
    return { ok: true, code: 'OPENED', model: model };
  };

  UI.closeVisitorPage = function () {
    const page = document.getElementById('visitorPage');
    if (!page) return false;
    UI.exitModal();
    page.hidden = true;
    page.classList.remove('on');
    return true;
  };

  UI.likePlot = function () {
    const V = U.plotVisitor;
    if (!V) { UI.toast('访客门牌模块未加载'); return null; }
    const r = V.like(UI.visitorPlot());
    if (!r.ok) { UI.toast('点赞失败：' + r.code); return r; }
    U.state.doorplate = r.doorplate;
    UI.expTrack('doorplate', 'like');
    UI.feedbackAdd({ kind: 'like' });
    U.markDirty(true);
    UI.renderDoorplate();
    UI.renderVisitorPage();
    if (U.state.worldMode) U.world.draw();
    UI.toast('已点赞 · 共 ' + r.likes + ' 个赞');
    return r;
  };

  /* ─── 留言簿（M15） ─── */
  UI.guestbookModel = function (opts) {
    const G = U.plotGuestbook;
    if (!G) return null;
    return G.rows(UI.visitorPlot(), Object.assign({
      viewer: UI.ringAuthor(),
      limit: 10
    }, opts || {}));
  };

  UI.leaveGuestbook = function () {
    const G = U.plotGuestbook;
    if (!G) { UI.toast('留言簿模块未加载'); return null; }
    const el = document.getElementById('gbText');
    const r = G.leave(UI.visitorPlot(), { author: UI.ringAuthor(), text: el ? el.value : '' });
    if (!r.ok) {
      const msg = {
        E_TEXT: '先写一句留言',
        E_LONG: '留言最多 120 字',
        E_AUTHOR: '先填作者名',
        DUP: '这句话已经留过了'
      }[r.code] || ('留言失败：' + r.code);
      UI.toast(msg);
      return r;
    }
    U.state.doorplate = r.doorplate;
    UI.expTrack('doorplate', 'message');
    if (el) el.value = '';
    U.markDirty(true);
    UI.renderDoorplate();
    UI.renderVisitorPage();
    UI.recordRing('edit', '留言 ' + r.entry.id);
    UI.toast('已留言');
    if (U.state.worldMode) U.world.draw();
    return r;
  };

  UI.removeGuestbook = function (id) {
    const G = U.plotGuestbook;
    if (!G) { UI.toast('留言簿模块未加载'); return null; }
    const r = G.remove(UI.visitorPlot(), { id: id, by: UI.ringAuthor() });
    if (!r.ok) {
      const msg = {
        E_NOT_MINE: '只能删除自己写的留言',
        E_MISSING: '这条留言已经不在了',
        E_ID: '留言编号无效',
        E_BY: '先填作者名'
      }[r.code] || ('删除失败：' + r.code);
      UI.toast(msg);
      return r;
    }
    U.state.doorplate = r.doorplate;
    U.markDirty(true);
    UI.renderDoorplate();
    UI.renderVisitorPage();
    UI.recordRing('edit', '删留言 ' + r.removed.id);
    UI.toast('已删除留言');
    if (U.state.worldMode) U.world.draw();
    return r;
  };

  /* ─── 反馈收集（M36）：点赞 / 举报 / 文字反馈 ─── */
  // 反馈账是旁路账：只落 ugc.feedback.v1，不写地块 JSON、不进导入导出
  UI.feedbackKey = 'ugc.feedback.v1';
  UI.feedbackInbox = null;

  UI.loadFeedback = function () {
    const F = U.plotFeedback;
    if (!F) return null;
    if (UI.feedbackInbox) return UI.feedbackInbox;
    let saved = null;
    try { saved = localStorage.getItem(UI.feedbackKey); } catch (e) { saved = null; }
    UI.feedbackInbox = F.createInbox({ saved: saved || null });
    if (!saved) UI.saveFeedback();
    return UI.feedbackInbox;
  };

  UI.saveFeedback = function () {
    const ib = UI.feedbackInbox;
    if (!ib) return false;
    try {
      localStorage.setItem(UI.feedbackKey, JSON.stringify(ib.dump()));
      return true;
    } catch (e) { return false; }
  };

  UI.feedbackTarget = function () { return UI.flowId(); };
  UI.feedbackBy = function () { return UI.ringAuthor(); };

  UI.feedbackAdd = function (input) {
    const ib = UI.loadFeedback();
    if (!ib) { UI.toast('反馈模块未加载'); return null; }
    const r = ib.add(Object.assign({
      target: UI.feedbackTarget(),
      by: UI.feedbackBy()
    }, input || {}));
    if (r.ok) {
      UI.saveFeedback();
      UI.renderFeedback();
    }
    return r;
  };

  UI.fbLike = function () {
    return UI.likePlot();
  };

  UI.fbReport = function () {
    const reasonEl = document.getElementById('fbReason');
    const noteEl = document.getElementById('fbNote');
    const r = UI.feedbackAdd({
      kind: 'report',
      reason: reasonEl ? reasonEl.value : '',
      note: noteEl ? noteEl.value : ''
    });
    if (!r) return null;
    if (!r.ok) {
      const msg = {
        E_REASON: '先选一个举报理由',
        DUP: '这块地你已经举报过了',
        THROTTLED: '操作太快，稍后再试',
        E_TARGET: '地块编号无效',
        E_BY: '先填作者名'
      }[r.code] || ('举报失败：' + r.code);
      UI.toast(msg);
      return r;
    }
    if (noteEl) noteEl.value = '';
    UI.toast('已举报 · ' + (r.entry.reasonLabel || '待处理'));
    return r;
  };

  UI.fbText = function () {
    const el = document.getElementById('fbText');
    const r = UI.feedbackAdd({ kind: 'text', text: el ? el.value : '' });
    if (!r) return null;
    if (!r.ok) {
      const msg = {
        E_TEXT: '先写一句反馈',
        E_LONG: '反馈最多 200 字',
        DUP: '这句反馈已经提交过了',
        THROTTLED: '操作太快，稍后再试',
        E_TARGET: '地块编号无效',
        E_BY: '先填作者名'
      }[r.code] || ('反馈失败：' + r.code);
      UI.toast(msg);
      return r;
    }
    if (el) el.value = '';
    UI.toast('已收到反馈，谢谢');
    return r;
  };

  UI.renderFeedback = function () {
    const ib = UI.loadFeedback();
    if (!ib) return null;
    const target = UI.feedbackTarget();
    const by = UI.feedbackBy();
    const model = ib.available(target, by);
    const stats = ib.stats();
    const statsEl = document.getElementById('fbStats');
    if (statsEl) {
      statsEl.textContent = stats.total
        ? '反馈 ' + stats.total + ' 条 · 赞 ' + stats.likeAmount + ' · 待处理举报 ' + stats.openReports
        : '反馈 0 条 · 还没有人反馈';
    }

    const sum = document.getElementById('fbSummary');
    const list = document.getElementById('fbList');
    if (!model.ok) {
      if (sum) sum.textContent = '地块编号无效 · 暂不收集反馈';
      if (list) { list.innerHTML = ''; list.textContent = '—'; }
      return { stats: stats, model: model, mine: null };
    }

    const mine = ib.list({ target: target, limit: 5 });
    if (sum) {
      sum.textContent = mine.total
        ? '本块反馈 ' + mine.total + ' 条 · 最新 ' + mine.rows[0].label
        : '本块还没有反馈';
    }
    if (list) {
      list.innerHTML = '';
      if (!mine.rows.length) list.textContent = '还没有反馈';
      else {
        for (const e of mine.rows) {
          const row = document.createElement('div');
          row.className = 'vp-row';
          const head = document.createElement('b');
          head.textContent = e.kindLabel;
          const time = document.createElement('em');
          time.textContent = new Date(e.at).toLocaleString('zh-CN', {
            hour12: false, month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit'
          });
          const body = document.createElement('span');
          body.textContent = e.label.replace(/^[^·]+· /, '') + ' · ' + e.statusLabel;
          row.appendChild(head);
          row.appendChild(time);
          row.appendChild(body);
          list.appendChild(row);
        }
      }
    }

    const reportBtn = document.getElementById('btnFbReportSend');
    const report = model.entries.find(function (e) { return e.key === 'report'; });
    if (reportBtn) {
      reportBtn.disabled = !!(report && !report.enabled);
      reportBtn.title = report && report.note ? report.note : '举报这块地';
    }
    return { stats: stats, model: model, mine: mine };
  };

  UI.openFeedback = function (kind) {
    const r = UI.openVisitorPage();
    if (!r || !r.ok) return r;
    const k = kind === 'report' || kind === 'text' ? kind : 'like';
    let el = null;
    if (k === 'report') el = document.getElementById('fbReason');
    else if (k === 'text') el = document.getElementById('fbText');
    else el = document.getElementById('btnVisitorLike');
    if (el && typeof el.focus === 'function') el.focus();
    UI.renderFeedback();
    return { ok: true, code: 'FOCUSED', kind: k };
  };

  /* ─── 移动端只读页（M22） ─── */
  // 竖屏单栏 + 三行卡；收藏只活在内存，不写 localStorage，也不写地块 JSON
  UI.mobileState = { page: 0, sort: 'recent', favs: [] };

  // 数据源与发现页同一条：1024 块世界瓦片 + 当前地块的真实门牌 / 年轮
  // 当前地块额外补上四边接口，三行卡的第二行才是真实状态而不是「未确认」
  UI.mobileSource = function () {
    const src = UI.discoverSource();
    const me = UI.flowId();
    const e = U.state.edges || {};
    const side = function (k) { return e[k] ? [{ kind: e[k] }] : []; };
    return src.map(function (x) {
      if (x.id !== me || x.edges) return x;
      return Object.assign({}, x, {
        edges: { n: side('n'), e: side('e'), s: side('s'), w: side('w') }
      });
    });
  };

  UI.mobileModel = function () {
    const M = U.plotMobile;
    if (!M) return null;
    const s = UI.mobileState;
    return M.cards(UI.mobileSource(), {
      page: s.page,
      sort: s.sort,
      favorites: s.favs,
      current: UI.flowId()
    });
  };

  UI.renderMobilePage = function () {
    const M = U.plotMobile;
    const list = document.getElementById('mobileList');
    if (!M || !list) return null;
    const m = UI.mobileModel();
    if (!m) { list.textContent = '移动端模块未加载'; return null; }

    const sortEl = document.getElementById('mobileSort');
    if (sortEl && sortEl.value !== UI.mobileState.sort) sortEl.value = UI.mobileState.sort;
    const stats = document.getElementById('mpStats');
    if (stats) {
      stats.textContent = m.ok
        ? '共 ' + m.total + ' 块 · 收藏 ' + m.favorites + ' · 竖屏单栏'
        : '地块表不可用';
    }
    const pageEl = document.getElementById('mpPage');
    if (pageEl) pageEl.textContent = (m.page + 1) + ' / ' + m.pages;
    const prev = document.getElementById('btnMobilePrev');
    if (prev) prev.disabled = m.page <= 0;
    const next = document.getElementById('btnMobileNext');
    if (next) next.disabled = !m.hasMore;

    list.innerHTML = '';
    if (!m.rows.length) {
      list.textContent = m.total ? '没有匹配的地块' : '这座城市还空着';
      return m;
    }
    for (const c of m.rows) {
      const el = document.createElement('article');
      el.className = 'mcard' + (c.current ? ' mine' : '');
      el.setAttribute('data-mcard-id', c.id);
      el.title = '打开 ' + c.label;

      const head = document.createElement('div');
      head.className = 'mcard-head';
      const name = document.createElement('b');
      name.textContent = c.label;
      const tag = document.createElement('em');
      tag.className = 'mcard-tag';
      tag.textContent = c.kindLabel || (c.edge.code === 'RESERVED' ? '预留' : '地块');
      head.appendChild(name);
      head.appendChild(tag);
      el.appendChild(head);

      for (const line of c.lines) {
        const row = document.createElement('div');
        row.className = 'mcard-line mcard-' + line.key;
        row.title = line.label + '：' + line.text;
        row.textContent = line.text;
        el.appendChild(row);
      }

      const acts = document.createElement('div');
      acts.className = 'mcard-acts';
      const like = document.createElement('button');
      like.type = 'button';
      like.setAttribute('data-mact', 'like');
      like.setAttribute('data-mact-id', c.id);
      like.title = '打开门牌页点赞';
      like.textContent = '赞 ' + c.likes;
      const fav = document.createElement('button');
      fav.type = 'button';
      fav.className = c.favorite ? 'on' : '';
      fav.setAttribute('data-mact', 'fav');
      fav.setAttribute('data-mact-id', c.id);
      fav.textContent = c.favorite ? '已收藏' : '收藏';
      const share = document.createElement('button');
      share.type = 'button';
      share.setAttribute('data-mact', 'share');
      share.setAttribute('data-mact-id', c.id);
      share.title = c.share;
      share.textContent = '分享';
      acts.appendChild(like);
      acts.appendChild(fav);
      acts.appendChild(share);
      el.appendChild(acts);

      list.appendChild(el);
    }
    return m;
  };

  UI.openMobilePage = function () {
    const M = U.plotMobile;
    const page = document.getElementById('mobilePage');
    if (!M || !page) { UI.toast('移动端只读页未加载'); return null; }
    page.hidden = false;
    page.classList.add('on');
    UI.mobileState.page = 0;
    const model = UI.renderMobilePage();
    UI.enterModal(page);
    return model;
  };

  UI.closeMobilePage = function () {
    const page = document.getElementById('mobilePage');
    if (!page) return false;
    UI.exitModal();
    page.hidden = true;
    page.classList.remove('on');
    return true;
  };

  UI.mobileMore = function (dir) {
    const m = UI.mobileModel();
    if (!m || !m.ok) return m;
    const next = Math.max(0, Math.min(m.pages - 1, m.page + (dir < 0 ? -1 : 1)));
    UI.mobileState.page = next;
    return UI.renderMobilePage();
  };

  UI.toggleMobileFav = function (id) {
    const M = U.plotMobile;
    if (!M) { UI.toast('移动端只读页未加载'); return null; }
    const r = M.toggleFav(UI.mobileState.favs, id);
    if (!r.ok) { UI.toast('收藏失败：' + r.code); return r; }
    UI.mobileState.favs = r.list;
    UI.renderMobilePage();
    UI.toast(r.on ? '已收藏' : '已取消收藏');
    return r;
  };

  UI.sharePlot = function () {
    const I = U.plotIo;
    const plot = U.io.build();
    const box = document.getElementById('shareLink');
    if (!I) { UI.toast('导入导出模块未加载'); return null; }
    const r = I.encodeLink(plot);
    const link = r.ok ? r.link : I.shareLink(plot.id);
    if (box) box.value = link || '';
    if (!link) { UI.toast('分享链接生成失败：' + (r.code || 'E_ID')); return null; }
    UI.toast(r.ok ? '分享链接（含地块）· ' + link.length + ' 字符' : '分享链接 · 只带编号（地块过大）');
    return link;
  };

  /* ─── 后端适配层（M29）：本地 mock 与真实后端同一接口 ─── */
  UI.backend = null;

  UI.loadBackend = function () {
    const B = U.plotBackend;
    if (!B) { UI.backend = null; return null; }
    if (!UI.backend) {
      const store = U.plotStore && U.plotStore.createMemoryStore
        ? U.plotStore.createMemoryStore()
        : null;
      const check = UI.loadCheckService ? UI.loadCheckService() : null;
      UI.backend = B.createClient(B.createMockBackend({ store: store, check: check }), { timeout: 0 });
    }
    return UI.backend;
  };

  UI.backendPing = function () {
    const client = UI.loadBackend();
    if (!client) { UI.toast('后端适配层未加载'); return null; }
    return client.ping().then(function (r) {
      UI.toast(r.ok ? '后端接口 · ' + r.mode + ' · ' + r.code : '后端接口异常 · ' + r.code);
      return r;
    }, function () {
      UI.toast('后端接口异常');
      return null;
    });
  };

  UI.shareMobile = function (id) {
    const M = U.plotMobile;
    const link = M ? M.shareLink(id) : '';
    if (!link) { UI.toast('这块地没有分享深链'); return ''; }
    UI.toast('分享深链 · ' + link);
    return link;
  };

  UI.stampPlate = function () {
    const DP = U.plotDoorplate;
    if (!DP) { UI.toast('门牌模块未加载'); return null; }
    const el = document.getElementById('doorNo');
    const r = DP.stamp(UI.dpPlot(), { no: el ? el.value.trim() : '' });
    if (!r.ok) {
      UI.toast(r.code === 'E_NO' ? '门牌号需 1..12 位字母/数字/短横线' : '挂牌失败：' + r.code);
      return r;
    }
    U.state.doorplate = r.doorplate;
    U.markDirty(true);
    UI.renderDoorplate();
    UI.recordRing('edit', '门牌 ' + r.doorplate.no);
    UI.toast(r.code === 'UNCHANGED' ? '门牌已是 ' + r.doorplate.no : '已挂牌 ' + r.doorplate.no);
    if (U.state.worldMode) U.world.draw();
    return r;
  };

  UI.visitPlot = function () {
    const DP = U.plotDoorplate;
    if (!DP) { UI.toast('门牌模块未加载'); return null; }
    const r = DP.visit(UI.dpPlot());
    if (!r.ok) { UI.toast('到访失败：' + r.code); return r; }
    U.state.doorplate = r.doorplate;
    U.markDirty(true);
    UI.renderDoorplate();
    UI.toast(r.code === 'FIRST' ? '首次到访 · 门牌点亮' : '欢迎回来 · 第 ' + r.visits + ' 次到访');
    if (U.state.worldMode) U.world.draw();
    return r;
  };

  UI.leaveMessage = function () {
    const DP = U.plotDoorplate;
    if (!DP) { UI.toast('门牌模块未加载'); return null; }
    const el = document.getElementById('msgText');
    const r = DP.leave(UI.dpPlot(), { author: UI.ringAuthor(), text: el ? el.value : '' });
    if (!r.ok) {
      const msg = {
        E_TEXT: '先写一句留言',
        E_LONG: '留言最多 120 字',
        E_AUTHOR: '先填作者名',
        DUP: '这句话已经留过了'
      }[r.code] || ('留言失败：' + r.code);
      UI.toast(msg);
      return r;
    }
    U.state.doorplate = r.doorplate;
    UI.expTrack('doorplate', 'message');
    if (el) el.value = '';
    U.markDirty(true);
    UI.renderDoorplate();
    UI.recordRing('edit', '留言 ' + r.entry.id);
    UI.toast('已留言');
    if (U.state.worldMode) U.world.draw();
    return r;
  };

  // 世界视图双击的落点：退小屋 / 切编号 / 同步门地址 / 居中；不承诺目标地内容已载入
  UI.jumpToPlot = function (id, opts) {
    const pid = typeof id === 'string' ? id.trim() : '';
    if (!pid) return { ok: false, code: 'E_ID' };
    const o = opts && typeof opts === 'object' ? opts : {};
    const info = U.world && U.world.jumpToPlotId ? U.world.jumpToPlotId(pid) : { ok: false };
    if (!info.ok) return { ok: false, code: 'E_ID' };
    if (U.state.roomMode) UI.exitRoom(true);
    const el = document.getElementById('plotId');
    if (el) el.value = pid;
    UI.syncDoorTargets(pid);
    UI.syncFlow();
    if (U.state.worldMode) { U.world.centerOnCurrent(); UI.zoomLabel(); }
    UI.renderDoorplate();
    UI.renderRing();
    UI.renderTimeline();
    UI.renderOrders();
    UI.renderFeedback();
    if (!U.state.roomMode) U.render.draw();
    const page = document.getElementById('visitorPage');
    if (o.visit) UI.openVisitorPage(pid);
    else if (page && page.hidden === false) UI.renderVisitorPage();
    UI.toast('已跳转 · ' + pid);
    return { ok: true, code: 'JUMPED', i: info.i, j: info.j, id: pid };
  };

  /* ─── 发现页（M18） ─── */
  // 三入口：世界浏览 / 精选 / 搜索；筛选状态只活在内存，不写 localStorage
  UI.discoverState = { entry: 'browse', sort: 'recent', kind: 'all', q: '', page: 0 };

  // 数据源：1024 块世界瓦片 + 当前地块的真实门牌 / 年轮；没有瓦片时退回当前地块
  UI.discoverSource = function () {
    const T = U.worldTiles;
    const me = UI.visitorPlot();
    const out = [];
    if (T && typeof T.tileAt === 'function') {
      for (let j = 0; j < T.GRID; j++) {
        for (let i = 0; i < T.GRID; i++) {
          const t = T.tileAt(i, j);
          if (!t) continue;
          if (t.id === me.id) {
            out.push({
              id: t.id, kind: t.kind, palette: t.palette, density: t.density,
              author: me.author, doorplate: me.doorplate, history: me.history
            });
          } else {
            out.push({ id: t.id, kind: t.kind, palette: t.palette, density: t.density });
          }
        }
      }
    }
    // 当前地块可能不在 city-01 的 1024 块里（自定义编号），发现页里也要能找到自己
    if (!out.length || !out.some(function (x) { return x.id === me.id; })) out.push(me);
    return out;
  };

  UI.discoverModel = function () {
    const D = U.plotDiscover;
    if (!D) return null;
    const s = UI.discoverState;
    const src = UI.discoverSource();
    if (s.entry === 'featured') return D.featured(src, { limit: 6, kind: s.kind });
    if (s.entry === 'search') {
      return D.search(src, s.q, {
        sort: s.sort, kind: s.kind, limit: D.DEFAULT_LIMIT, offset: s.page * D.DEFAULT_LIMIT
      });
    }
    return D.browse(src, {
      sort: s.sort, kind: s.kind, limit: D.DEFAULT_LIMIT, offset: s.page * D.DEFAULT_LIMIT
    });
  };

  UI.setDiscoverEntry = function (key) {
    const D = U.plotDiscover;
    if (!D || D.ENTRY_KEYS.indexOf(key) < 0) return false;
    UI.discoverState.entry = key;
    UI.discoverState.page = 0;
    UI.renderDiscover();
    return true;
  };

  UI.setDiscoverFilter = function (name, value) {
    const s = UI.discoverState;
    if (name === 'sort') s.sort = value;
    else if (name === 'kind') s.kind = value;
    else if (name === 'q') s.q = String(value == null ? '' : value).slice(0, 40);
    else return false;
    s.page = 0;
    if (name === 'q') {
      if (s.q) s.entry = 'search';
      else if (s.entry === 'search') s.entry = 'browse';
    }
    UI.renderDiscover();
    return true;
  };

  UI.renderDiscover = function () {
    const D = U.plotDiscover;
    const list = document.getElementById('discoverList');
    const sum = document.getElementById('discoverSummary');
    if (!D || !list) return null;
    const s = UI.discoverState;

    document.querySelectorAll('#discoverEntries .disc-entry').forEach(function (b) {
      b.classList.toggle('on', b.dataset.discover === s.entry);
    });
    const sortEl = document.getElementById('discoverSort');
    if (sortEl && sortEl.value !== s.sort) sortEl.value = s.sort;
    const kindEl = document.getElementById('discoverKind');
    if (kindEl && kindEl.value !== s.kind) kindEl.value = s.kind;
    const qEl = document.getElementById('discoverSearch');
    if (qEl && document.activeElement !== qEl && qEl.value !== s.q) qEl.value = s.q;

    const m = UI.discoverModel();
    if (!m) { list.textContent = '发现模块未加载'; return null; }

    if (sum) {
      if (m.code === 'E_QUERY') {
        sum.textContent = '搜索 · 输入门牌 / 作者 / 类型，多词空格分隔';
      } else if (m.code === 'FEATURED') {
        sum.textContent = '精选 ' + m.shown + ' 块 · 全城 ' + m.total + ' 块 · 综合点赞 / 留言 / 年轮';
      } else {
        sum.textContent = D.SORT_LABEL[s.sort] + ' · 命中 ' + m.total + ' 块 · 本页 ' + m.shown
          + ' 块' + (m.hasMore ? ' · 还有更多' : '');
      }
    }

    list.innerHTML = '';
    if (m.code === 'E_QUERY') {
      list.textContent = '还没有关键词 · 试试「住宅」「阿澄」或门牌号';
    } else if (!m.rows.length) {
      list.textContent = m.entry === 'search' ? '没有匹配的地块' : '这座城市还空着';
    } else {
      for (const r of m.rows) {
        const row = document.createElement('button');
        row.type = 'button';
        row.className = 'disc-row' + (r.id === UI.flowId() ? ' mine' : '');
        row.setAttribute('data-plot-id', r.id);
        row.title = '打开 ' + (r.no ? '门牌 ' + r.no : r.id);

        const main = document.createElement('span');
        main.className = 'disc-row-main';
        main.textContent = r.text;
        const tag = document.createElement('em');
        tag.className = 'disc-row-tag';
        tag.textContent = m.code === 'FEATURED'
          ? (r.reason ? r.reason.label : '精选')
          : (r.kindLabel || '地块');
        row.appendChild(main);
        row.appendChild(tag);
        list.appendChild(row);
      }
    }

    const more = document.getElementById('btnDiscoverMore');
    if (more) {
      more.hidden = !(m.hasMore && m.entry !== 'featured');
      more.disabled = !m.hasMore;
    }
    return m;
  };

  UI.openDiscover = function (id) {
    const pid = typeof id === 'string' ? id.trim() : '';
    if (!pid) { UI.toast('这块地没有编号'); return { ok: false, code: 'E_ID' }; }
    const r = UI.jumpToPlot(pid, { visit: true });
    if (!r || !r.ok) { UI.toast('打不开 ' + pid); return { ok: false, code: (r && r.code) || 'E_ID' }; }
    return r;
  };

  // 「随便看看」：按分钟片确定性取一块，不引入随机数，会话内可复现
  UI.discoverRandom = function () {
    const D = U.plotDiscover;
    const src = UI.discoverSource();
    if (!src.length) { UI.toast('世界还没加载'); return null; }
    const pick = src[Math.floor(Date.now() / 60000) % src.length];
    const label = D ? (D.plateNo(pick.id) || pick.id) : pick.id;
    UI.toast('随便看看 · ' + label);
    return UI.openDiscover(pick.id);
  };

  /* ─── 我的地块（M19） ─── */
  // 仓库与单档 ugc.plot.v1 用不同前缀，互不覆盖
  UI.minePrefix = 'ugc.plots:';
  UI.mineStore = null;
  UI.mineState = { status: 'all', sort: 'recent' };

  UI.mineSvc = function () {
    if (UI.mineStore) return UI.mineStore;
    const S = U.plotStore;
    if (!S || typeof S.createLocalStore !== 'function') return null;
    try { UI.mineStore = S.createLocalStore(localStorage, UI.minePrefix); }
    catch (e) { UI.mineStore = null; }
    return UI.mineStore;
  };

  UI.mineModel = function () {
    const M = U.plotMine;
    const store = UI.mineSvc();
    if (!M) return null;
    const s = UI.mineState;
    return M.list(store || [], {
      flow: UI.flow,
      version: U.plotVersion,
      status: s.status,
      sort: s.sort
    });
  };

  UI.renderMine = function () {
    const M = U.plotMine;
    const list = document.getElementById('mineList');
    const sum = document.getElementById('mineSummary');
    if (!M || !list) return null;

    const statusEl = document.getElementById('mineStatus');
    if (statusEl && statusEl.value !== UI.mineState.status) statusEl.value = UI.mineState.status;
    const sortEl = document.getElementById('mineSort');
    if (sortEl && sortEl.value !== UI.mineState.sort) sortEl.value = UI.mineState.sort;

    const m = UI.mineModel();
    if (!m) { list.textContent = '我的地块模块未加载'; return null; }
    if (!m.ok) {
      if (sum) sum.textContent = '本地仓库不可用';
      list.textContent = '打不开本地仓库（浏览器可能拒绝了存储）';
      return m;
    }

    if (sum) {
      const s = m.summary;
      sum.textContent = '共 ' + s.total + ' 块 · 草稿 ' + s.draft
        + ' · 在审 ' + (s.checking + s.reviewing) + ' · 已入世 ' + s.live
        + (m.bad ? ' · 坏件 ' + m.bad : '');
    }

    list.innerHTML = '';
    if (!m.rows.length) {
      const tip = document.createElement('div');
      tip.className = 'mine-empty';
      tip.textContent = m.total ? '没有匹配的地块' : '还没有存下的地块 · 点「存下当前地块」开始';
      list.appendChild(tip);
      return m;
    }
    for (const r of m.rows) {
      const row = document.createElement('div');
      row.className = 'mine-row';
      row.setAttribute('data-mine-id', r.id);

      const open = document.createElement('button');
      open.type = 'button';
      open.className = 'mine-open';
      open.title = '打开 ' + r.id;
      open.textContent = r.text;

      const tag = document.createElement('em');
      tag.className = 'mine-tag mine-tag-' + r.status;
      tag.textContent = r.locked ? r.statusLabel + ' · 锁' : r.statusLabel;

      const del = document.createElement('button');
      del.type = 'button';
      del.className = 'mine-del';
      del.setAttribute('data-mine-del', r.id);
      del.textContent = '删除';

      row.appendChild(open);
      row.appendChild(tag);
      row.appendChild(del);
      list.appendChild(row);
    }
    return m;
  };

  // 存下当前编辑中的地块：走 M9-2 内容哈希，内容没变不涨修订号
  UI.saveMine = function () {
    const M = U.plotMine;
    const store = UI.mineSvc();
    const plot = U.io.build();

    // 离线 / 仓库不可用时先排队，恢复后由 UI.flushOfflineQueue() 补写
    const route = UI.degrade('save');
    if (route && route.action === 'queue' && UI.offlineQueue) {
      const add = UI.offlineQueue.add({ opId: 'save:' + plot.id, kind: 'save', payload: plot });
      UI.syncNetState();
      UI.toast(add.ok ? '离线 · 已排队 ' + UI.offlineQueue.size() + ' 条，恢复后自动补写' : '离线队列已满');
      return add.ok ? { ok: true, code: 'QUEUED', queued: true } : add;
    }

    if (!M || !store) {
      UI.noteNet(false, { error: 'store-unavailable' });
      UI.toast('本地仓库不可用');
      return null;
    }

    let r = null;
    try {
      r = M.save(store, plot, { version: U.plotVersion });
    } catch (e) {
      UI.noteNet(false, { error: String(e && e.message || e) });
      UI.toast('保存失败 · 编辑内容仍留在页面上');
      return { ok: false, code: 'E_STORE' };
    }
    if (!r || !r.ok) {
      UI.noteNet(false, { error: (r && r.code) || 'E_STORE' });
      UI.toast('保存失败：' + ((r && r.code) || 'E_STORE'));
      return r;
    }
    UI.noteNet(true);
    UI.renderMine();
    UI.toast(r.code === 'UNCHANGED' ? '内容没变 · 没有重复存' : '已存下 · ' + plot.id);
    return r;
  };

  UI.openMine = function (id) {
    const store = UI.mineSvc();
    if (!store) { UI.toast('本地仓库不可用'); return { ok: false, code: 'E_STORE' }; }
    const got = store.load(id);
    if (!got || !got.ok) { UI.toast('打开失败：' + ((got && got.code) || 'E_STORE')); return got; }
    if (!U.io.apply(got.plot)) { UI.toast('地块内容不可用'); return { ok: false, code: 'E_PLOT', id: id }; }
    UI.refresh();
    UI.recordRing('import', '打开 ' + id);
    UI.saveState(true);
    UI.toast('已打开 ' + id);
    return { ok: true, code: 'OPENED', id: id };
  };

  // 删除两次确认：第一次只上膛（不写盘），第二次才真删
  UI.removeMine = function (id) {
    const M = U.plotMine;
    const store = UI.mineSvc();
    if (!M || !store) { UI.toast('本地仓库不可用'); return null; }
    const r = M.remove(store, id, { confirm: true });
    if (!r || !r.ok) {
      const msg = {
        E_ID: '地块编号不合法',
        E_LOCKED: '有人正在编辑这块地 · 先释放编辑锁',
        E_CONFIRM: '请再点一次确认删除',
        E_STORE: '本地仓库不可用'
      }[r && r.code] || ('删除失败：' + ((r && r.code) || 'E_STORE'));
      UI.toast(msg);
      return r;
    }
    UI.renderMine();
    UI.toast(r.code === 'MISSING' ? '这块地已经不在仓库里' : '已删除 ' + id);
    return r;
  };

  /* ─── 订单板（M12） ─── */
  UI.ordersKey = 'ugc.orders.v1';
  UI.orders = null;

  UI.orderCenter = function () {
    const info = U.world && U.world.jumpToPlotId ? U.world.jumpToPlotId(UI.flowId()) : null;
    return info && info.ok ? { i: info.i, j: info.j } : null;
  };

  UI.orderProvider = function () {
    const T = U.worldTiles;
    if (!T || typeof T.tileAt !== 'function') return null;
    return function (i, j) { return T.tileAt(i, j); };
  };

  UI.loadOrders = function () {
    if (UI.orders) return UI.orders;
    const O = U.plotOrders;
    if (!O) return null;
    let saved = null;
    try { saved = JSON.parse(localStorage.getItem(UI.ordersKey) || 'null'); } catch (e) { saved = null; }
    UI.orders = O.createBoard({
      orders: Array.isArray(saved) ? saved : [],
      provider: UI.orderProvider()
    });
    return UI.orders;
  };

  UI.saveOrders = function () {
    if (!UI.orders) return false;
    try {
      localStorage.setItem(UI.ordersKey, JSON.stringify(UI.orders.dump()));
      return true;
    } catch (e) { return false; }
  };

  // 自动开单：断头路 / 空地按世界瓦片扫一遍；已有目标的单不重复开
  UI.refreshOrders = function (opts) {
    const O = U.plotOrders;
    const board = UI.loadOrders();
    if (!O || !board) { UI.renderOrders(); return null; }
    if (!board.setProvider(UI.orderProvider())) {
      UI.renderOrders();
      return { ok: false, code: 'E_PROVIDER' };
    }
    const o = opts || {};
    const r = board.refresh({
      center: UI.orderCenter(),
      maxOpen: typeof o.maxOpen === 'number' ? o.maxOpen : 8,
      now: Date.now()
    });
    if (r.ok && r.opened.length) UI.saveOrders();
    UI.renderOrders();
    return r;
  };

  // M16：筛选状态单一来源（只活在内存，不写 localStorage，也不写地块 JSON）
  UI.orderFilters = { status: 'all', kind: 'all', sort: 'reward' };
  UI.orderPageSize = 10;

  UI.orderBoardModel = function () {
    const OB = U.plotOrderBoard;
    if (!OB) return null;
    const board = UI.orders;
    const all = board && typeof board.dump === 'function' ? board.dump() : [];
    const f = UI.orderFilters;
    return OB.gapList(all, {
      status: f.status,
      kind: f.kind,
      sort: f.sort,
      q: f.q,
      minReward: f.minReward,
      maxReward: f.maxReward,
      limit: UI.orderPageSize,
      player: UI.ringAuthor()
    });
  };

  UI.setOrderFilter = function (name, value) {
    const f = UI.orderFilters;
    if (name === 'status') f.status = typeof value === 'string' && value ? value : 'all';
    else if (name === 'kind') f.kind = typeof value === 'string' && value ? value : 'all';
    else if (name === 'sort') f.sort = typeof value === 'string' && value ? value : 'reward';
    UI.renderOrders();
    return f;
  };

  UI.syncOrderFilters = function () {
    const f = UI.orderFilters;
    const box = document.getElementById('orderFilters');
    if (box) {
      const chips = box.querySelectorAll('[data-order-status]');
      for (let i = 0; i < chips.length; i++) {
        chips[i].classList.toggle('on', chips[i].getAttribute('data-order-status') === f.status);
      }
    }
    const kind = document.getElementById('orderKind');
    if (kind) kind.value = f.kind;
    const sort = document.getElementById('orderSort');
    if (sort) sort.value = f.sort;
  };

  UI.renderOrders = function () {
    const O = U.plotOrders;
    const OB = U.plotOrderBoard;
    const board = UI.orders;
    const box = document.getElementById('orderList');
    const statsEl = document.getElementById('orderStats');
    const gapsEl = document.getElementById('orderGaps');
    if (!box || !O || !board) return;
    UI.syncOrderFilters();
    const s = OB ? OB.summary(board, { player: UI.ringAuthor() }) : board.stats();
    if (statsEl) statsEl.textContent = '待领 ' + s.open + ' · 在办 ' + s.claimed
      + ' · 已付 ' + (s.rewards ? s.rewards.paid : 0) + ' 赏';
    if (!OB) {
      if (gapsEl) gapsEl.textContent = '订单板 UI 模块未加载';
      box.textContent = '订单板 UI 模块未加载';
      return;
    }
    const page = UI.orderBoardModel();
    if (gapsEl) {
      gapsEl.textContent = '缺口 ' + s.gaps + ' · 赏池 ' + s.rewards.open + ' · ' + page.filterText;
    }
    box.innerHTML = '';
    if (!page.rows.length) {
      const clean = page.filters.status === 'all' && page.filters.kind === 'all' && !page.filters.q;
      box.textContent = clean ? '还没有订单 · 点「重扫开单」' : '当前筛选没有订单 · 换一个筛选试试';
      return;
    }
    for (const row of page.rows) {
      const el = document.createElement('div');
      el.className = 'order-row ' + row.status + (row.mine ? ' mine' : '');
      const tag = document.createElement('b');
      tag.textContent = row.kindLabel;
      const txt = document.createElement('span');
      txt.className = 'order-target';
      txt.textContent = row.target + ' · 赏 ' + row.reward
        + (row.claimedBy ? ' · @' + row.claimedBy : '');
      const act = document.createElement('button');
      act.className = 'order-act' + (row.action.code === 'claim' ? ' primary' : '');
      act.textContent = row.action.label;
      act.disabled = !row.action.enabled;
      if (row.action.code === 'claim') act.onclick = function () { UI.claimOrder(row.id); };
      else if (row.action.code === 'deliver') act.onclick = function () { UI.deliverOrder(row.id); };
      el.appendChild(tag);
      el.appendChild(txt);
      el.appendChild(act);
      box.appendChild(el);
    }
    if (page.hasMore) {
      const more = document.createElement('div');
      more.className = 'order-more';
      more.textContent = '还有 ' + (page.total - (page.filters.offset + page.shown))
        + ' 张 · 用筛选收窄或换排序';
      box.appendChild(more);
    }
  };

  UI.claimOrder = function (id) {
    const board = UI.loadOrders();
    if (!board) { UI.toast('订单模块未加载'); return { ok: false, code: 'E_MODULE' }; }
    const r = board.claim(id, UI.ringAuthor(), { now: Date.now() });
    if (!r.ok) {
      const msg = {
        TAKEN: '这单已被别人领走',
        E_PLAYER: '先填作者名',
        CLOSED: '这单已经结案'
      }[r.code] || ('领单失败：' + r.code);
      UI.toast(msg);
      UI.renderOrders();
      return r;
    }
    UI.saveOrders();
    UI.renderOrders();
    if (r.code === 'HELD') { UI.toast('这单本来就在你手上'); return r; }
    const target = r.order && r.order.target;
    if (target) UI.jumpToPlot(target);
    UI.toast('已领单 · ' + (target || id) + ' · 完工后点「交付」');
    return r;
  };

  UI.claimNextOrder = function () {
    const board = UI.loadOrders();
    const OB = U.plotOrderBoard;
    if (!board) { UI.toast('订单模块未加载'); return { ok: false, code: 'E_MODULE' }; }
    if (!OB) { UI.toast('订单板 UI 模块未加载'); return { ok: false, code: 'E_MODULE' }; }
    const f = UI.orderFilters;
    const opts = {
      kind: f.kind, sort: f.sort, q: f.q,
      minReward: f.minReward, maxReward: f.maxReward, now: Date.now()
    };
    let r = OB.claimNext(board, UI.ringAuthor(), opts);
    if (!r.ok && r.code === 'E_EMPTY' && f.status === 'all' && f.kind === 'all' && !f.q) {
      const scan = UI.refreshOrders({ maxOpen: 8 });
      if (scan && scan.ok && scan.opened.length) {
        r = OB.claimNext(board, UI.ringAuthor(), opts);
      }
    }
    if (!r.ok) {
      const msg = {
        TAKEN: '这单已被别人领走',
        E_PLAYER: '先填作者名',
        CLOSED: '这单已经结案',
        E_EMPTY: '当前筛选没有可领的订单',
        E_BOARD: '订单模块未加载'
      }[r.code] || ('领单失败：' + r.code);
      UI.toast(msg);
      UI.renderOrders();
      return r;
    }
    UI.saveOrders();
    UI.renderOrders();
    const target = r.order && r.order.target;
    if (target) UI.jumpToPlot(target);
    UI.toast('已领单 · ' + (target || r.id) + ' · 完工后点「交付」');
    return r;
  };

  UI.deliverOrder = function (id) {
    const board = UI.loadOrders();
    if (!board) { UI.toast('订单模块未加载'); return { ok: false, code: 'E_MODULE' }; }
    const order = board.get(id);
    if (!order) { UI.toast('订单不存在'); return { ok: false, code: 'E_ORDER' }; }
    if (order.target !== UI.flowId()) {
      UI.jumpToPlot(order.target);
      UI.toast('先走到 ' + order.target + ' 再交付');
      return { ok: false, code: 'E_TARGET' };
    }
    const r = board.deliver(id, {
      by: UI.ringAuthor(),
      at: Date.now(),
      plot: U.io.build()
    });
    if (!r.ok) {
      const msg = {
        E_CLAIM: '还没领这单',
        E_OWNER: '这单不在你手上',
        E_EMPTY: '这块地还是空的，先建点东西',
        E_TARGET: '地块编号对不上',
        E_PROOF: '拿不到当前地块内容'
      }[r.code] || ('交付失败：' + r.code);
      UI.toast(msg);
      return r;
    }
    UI.saveOrders();
    UI.renderOrders();
    UI.recordRing('publish', '订单 ' + id + ' 交付 · 赏 ' + r.reward);
    UI.toast('交付成功 · 赏格 ' + r.reward + ' 已入账');
    return r;
  };

  /* ─── 官方样板街区（M30） ─── */
  UI.loadDistricts = function () {
    return U.plotDistricts || null;
  };

  UI.renderDistricts = function () {
    const D = UI.loadDistricts();
    const box = document.getElementById('districtList');
    const sum = document.getElementById('districtSummary');
    if (!box) return null;
    box.innerHTML = '';
    if (!D) {
      if (sum) sum.textContent = '街区模块未加载';
      box.textContent = '街区模块未加载';
      return null;
    }
    if (sum) sum.textContent = '3 个官方 8×8 街区 · 每街区 64 块（骨架 57 / 地标 1 / 预留 6）';
    const all = D.buildAll();
    for (const d of all) {
      const row = document.createElement('div');
      row.className = 'district-row';
      const name = document.createElement('b');
      name.textContent = d.name;
      const stat = document.createElement('span');
      stat.textContent = d.id + ' · 骨架 ' + d.roles.skeleton + ' / 地标 ' + d.roles.landmark
        + ' / 预留 ' + d.roles.reserved + ' · 三角 ' + d.stats.triTotal;
      const btn = document.createElement('button');
      btn.textContent = '载入地标';
      btn.onclick = function () { UI.loadDistrictPlot(d.id); };
      row.appendChild(name);
      row.appendChild(stat);
      row.appendChild(btn);
      box.appendChild(row);
    }
    const check = document.getElementById('btnDistrictCheck');
    if (check) check.onclick = UI.districtCheck;
    return all;
  };

  UI.loadDistrictPlot = function (id) {
    const D = UI.loadDistricts();
    if (!D) { UI.toast('街区模块未加载'); return { ok: false, code: 'E_MODULE' }; }
    const d = D.buildDistrict(id);
    if (!d) { UI.toast('没有这个街区'); return { ok: false, code: 'E_DISTRICT' }; }
    const plot = D.plotAt(id, D.LANDMARK_AT.x, D.LANDMARK_AT.z) || d.plots[0];
    if (!U.io || typeof U.io.apply !== 'function') { UI.toast('导入入口未就绪'); return { ok: false, code: 'E_IO' }; }
    if (!U.io.apply(plot)) { UI.toast('街区地块载入失败'); return { ok: false, code: 'E_APPLY' }; }
    UI.recordRing('import', '载入街区 ' + d.name + ' · ' + plot.id);
    U.render.draw();
    UI.refresh();
    U.markDirty(true);
    UI.toast('已载入 ' + d.name + ' · ' + plot.id);
    return { ok: true, code: 'LOADED', plot: plot, district: d };
  };

  UI.districtCheck = function () {
    const D = UI.loadDistricts();
    if (!D) { UI.toast('街区模块未加载'); return null; }
    const results = D.buildAll().map(function (d) { return D.validate(d.id); });
    const bad = results.filter(function (r) { return !r.ok; });
    UI.toast(bad.length ? ('街区自检未过 · ' + bad[0].issues[0]) : '3 个街区自检全绿 · 192 块');
    return { ok: bad.length === 0, results: results };
  };

  /* ─── 门 / 传送门（M8-2） ─── */
  UI.renderPortals = function () {
    const box = document.getElementById('portalList');
    if (!box) return;
    box.innerHTML = '';
    const s = U.state;
    if (!s.roomMode || !s.rooms[s.roomId]) {
      box.textContent = '进屋后可添加入口';
      return;
    }
    const PP = U.plotPortal;
    if (!PP) { box.textContent = '传送门模块未加载'; return; }
    const plot = { id: UI.flowId(), rooms: s.rooms };
    const list = PP.entries(plot, s.roomId);
    if (!list.length) { box.textContent = '还没有入口'; return; }
    for (const e of list) {
      const row = document.createElement('div');
      row.className = 'portal-row' + (e.ok ? '' : ' bad');
      row.title = (e.target && e.target.raw) || '';
      const tag = document.createElement('b');
      tag.textContent = e.kind === 'portal' ? '传送门' : '门';
      tag.style.color = e.tone.color;
      const txt = document.createElement('span');
      txt.textContent = e.label;
      row.appendChild(tag);
      row.appendChild(txt);
      box.appendChild(row);
    }
  };

  // 找一面没门、门口也没家具的墙；四面都占满则返回 null
  UI.portalSlot = function (room) {
    const w = (room.size && room.size.w) || U.ROOM_M;
    const h = (room.size && room.size.h) || U.ROOM_M;
    const cands = [
      { pos: [0, 0, 4], facing: 'w' }, { pos: [w, 0, 4], facing: 'e' },
      { pos: [4, 0, 0], facing: 'n' }, { pos: [4, 0, h], facing: 's' },
      { pos: [0, 0, 2], facing: 'w' }, { pos: [w, 0, 2], facing: 'e' },
      { pos: [2, 0, 0], facing: 'n' }, { pos: [2, 0, h], facing: 's' },
      { pos: [0, 0, 6], facing: 'w' }, { pos: [w, 0, 6], facing: 'e' },
      { pos: [6, 0, 0], facing: 'n' }, { pos: [6, 0, h], facing: 's' }
    ];
    const doors = room.doors || [];
    for (const c of cands) {
      // 同一条墙 1.5m 内已有门就算占用
      const busy = doors.some(function (d) {
        const ds = U.roomDoorSide(room, d);
        if (ds !== c.facing || !d || !Array.isArray(d.pos)) return false;
        return c.facing === 'w' || c.facing === 'e'
          ? Math.abs(d.pos[2] - c.pos[2]) < 1.5
          : Math.abs(d.pos[0] - c.pos[0]) < 1.5;
      });
      if (busy) continue;
      const zone = U.roomDoorZones({ size: room.size, doors: [c] })[0];
      if (!zone) continue;
      let blocked = false;
      for (const it of room.items || []) {
        const a = U.assetMap[it.id];
        if (!a) continue;
        const x0 = it.gx, z0 = it.gz, x1 = x0 + a.w, z1 = z0 + a.d;
        if (x0 < zone.x1 - 1e-9 && zone.x0 < x1 - 1e-9
          && z0 < zone.z1 - 1e-9 && zone.z0 < z1 - 1e-9) { blocked = true; break; }
      }
      if (!blocked) return c;
    }
    return null;
  };

  UI.addPortal = function () {
    const s = U.state;
    const PP = U.plotPortal;
    if (!s.roomMode || !s.rooms[s.roomId]) { UI.toast('先进屋再添加入口'); return false; }
    if (!PP) { UI.toast('传送门模块未加载'); return false; }
    const kindEl = document.getElementById('portalKind');
    const toEl = document.getElementById('portalTo');
    const kind = kindEl ? kindEl.value : 'plot';
    const to = toEl ? String(toEl.value || '').trim() : '';
    const t = PP.parse(to);
    if (!t.ok) { UI.toast('地址非法 · 例：city-01/p-0605#r-main 或 flux://world/portal'); return false; }
    if (kind === 'world' && t.kind !== 'world') { UI.toast('世界入口要写 scheme://…'); return false; }
    if (kind === 'plot' && t.kind !== 'plot') { UI.toast('他地入口要写 domain/p-XXXX#room'); return false; }
    if (t.kind === 'world' && t.safe === false) { UI.toast('协议不在白名单：' + t.scheme + '://'); return false; }
    if (t.plotId === UI.flowId() && t.roomId === s.roomId) {
      UI.toast('传送门不能指向当前小屋'); return false;
    }
    const room = s.rooms[s.roomId];
    const slot = UI.portalSlot(room);
    if (!slot) { UI.toast('四面墙没有空位了'); return false; }
    U.pushHistory();
    let n = 1;
    while ((room.doors || []).some(function (d) { return d && d.id === 'p' + n; })) n++;
    const id = 'p' + n;
    room.doors = (room.doors || []).concat([{ id: id, kind: 'portal', to: to, pos: slot.pos.slice(), facing: slot.facing }]);
    U.markDirty(true);
    if (toEl) toEl.value = '';
    U.render.draw();
    UI.refreshRoom();
    UI.recordRing('edit', '传送门 → ' + to);
    UI.toast('已添加入口 · ' + PP.label(t, UI.flowId()));
    return true;
  };

  UI.removePortal = function () {
    const s = U.state;
    const room = s.roomMode ? s.rooms[s.roomId] : null;
    if (!room || !Array.isArray(room.doors)) { UI.toast('先进屋再管理入口'); return false; }
    let idx = -1;
    for (let i = room.doors.length - 1; i >= 0; i--) {
      if (room.doors[i] && room.doors[i].kind === 'portal') { idx = i; break; }
    }
    if (idx < 0) { UI.toast('还没有传送门'); return false; }
    U.pushHistory();
    const gone = room.doors.splice(idx, 1)[0];
    U.markDirty(true);
    U.render.draw();
    UI.refreshRoom();
    UI.recordRing('remove', '传送门 ' + (gone && gone.id ? gone.id : ''));
    UI.toast('已移除传送门');
    return true;
  };

  UI.bindPortals = function () {
    const add = document.getElementById('btnAddPortal');
    if (add) add.onclick = function () { UI.addPortal(); };
    const del = document.getElementById('btnRemovePortal');
    if (del) del.onclick = function () { UI.removePortal(); };
  };

  UI.refreshRoom = function () {
    const s = U.state;
    const room = s.rooms[s.roomId];
    const r = U.rules.roomCheck(room);
    const box = document.getElementById('issues');
    box.innerHTML = '';
    const rErrs = r.list.filter(function (x) { return x.lvl === 'error' || x.lvl === 'err'; }).length;
    const rWarns = r.list.filter(function (x) { return x.lvl === 'warn' || x.lvl === 'info'; }).length;
    const rHead = document.createElement('div');
    rHead.className = 'issue ' + (rErrs ? 'err' : 'ok');
    rHead.innerHTML = '<span>' + (rErrs
      ? '小屋不通过 · ' + rErrs + ' 个错误'
      : '小屋通过' + (rWarns ? ' · ' + rWarns + ' 条建议' : '')) + '</span>';
    box.appendChild(rHead);
    for (const it of r.list) {
      if (it.lvl === 'ok') continue;   // 通过结论已由上面的汇总行给出，避免"通过"重复两次
      const d = document.createElement('div');
      d.className = 'issue ' + (it.lvl === 'info' ? 'warn' : it.lvl);
      d.innerHTML = `<span>${U.esc(it.msg)}</span><span class="c">${U.esc(it.code)}</span>`;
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
    UI.renderInspector();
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
    if (fresh) UI.recordRing('create', '小屋 ' + rid);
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
    UI.recordRing('edit', '小屋 ' + s.roomId + ' 一键布置');
    UI.toast('已布置 8 件家具 · 可直接出门');
  };

  UI.roomTick = function () {
    const el = document.getElementById('roomTimer');
    if (!el) return;
    const s = U.state;
    if (!s.roomMode) { el.textContent = ''; return; }
    const sec = Math.max(0, Math.floor((Date.now() - (s.roomStartedAt || Date.now())) / 1000));
    el.textContent = Math.floor(sec / 60) + ':' + String(sec % 60).padStart(2, '0')
      + (sec <= 180 ? ' · 建议 3 分钟内完成' : ' · 已超 3 分钟');
  };

  UI.updateEmpty = function () {
    const hint = document.getElementById('emptyHint');
    hint.style.opacity = U.state.objects.length ? '0' : '1';
  };

  UI.zoomLabel = function () {
    if (U.state.worldMode && U.world && U.world.zoomPercent) {
      document.getElementById('zoomLabel').textContent = Math.round(U.world.zoomPercent()) + '%';
      return;
    }
    document.getElementById('zoomLabel').textContent = Math.round(U.state.view.zoom * 100) + '%';
  };

  /* ─── 年轮（M8-1） ─── */
  UI.ringAuthor = function () {
    const el = document.getElementById('plotAuthor');
    const v = el && typeof el.value === 'string' ? el.value.trim() : '';
    return v || '本地作者';
  };

  UI.renderRing = function () {
    const H = U.plotHistory;
    const box = document.getElementById('ringList');
    if (!box) return;
    box.innerHTML = '';
    if (!H) { box.textContent = '年轮模块未加载'; return; }
    const s = H.stats(U.state.ring || []);
    const sum = document.getElementById('ringSummary');
    if (sum) sum.textContent = s.total
      ? `共 ${s.total} 笔 · 最近 ${H.formatAt(s.last)}`
      : '还没有记录';
    const rows = H.recent(U.state.ring || [], 8);
    if (!rows.length) {
      const empty = document.createElement('div');
      empty.className = 'ring-empty';
      empty.textContent = '放置 / 提交 / 导入会在这里留下年轮';
      box.appendChild(empty);
      return;
    }
    for (const e of rows) {
      const row = document.createElement('div');
      row.className = 'ring-row';
      row.title = H.format(e);
      const a = document.createElement('b');
      a.textContent = H.LABELS[e.action] || e.action;
      const t = document.createElement('span');
      t.className = 'ring-time';
      t.textContent = H.formatAt(e.at);
      const who = document.createElement('em');
      who.textContent = e.author + (e.note ? ' · ' + e.note : '');
      row.appendChild(a);
      row.appendChild(t);
      row.appendChild(who);
      box.appendChild(row);
    }
  };

  /* ─── 时间线 / 前任痕迹（M13） ─── */
  UI.timelinePlot = function () {
    return { id: UI.flowId(), history: U.state.ring || [] };
  };

  // 由年轮重算痕迹：不落盘、不进撤销栈，换作者 / 换地块即自动重摆
  UI.syncTraces = function () {
    const T = U.plotTimeline;
    if (!T) { U.state.traces = []; return null; }
    const r = T.traces(UI.timelinePlot(), { me: UI.ringAuthor(), grid: U.G, now: Date.now() });
    U.state.traces = U.state.tracesOn === false ? [] : r.traces;
    const el = document.getElementById('traceStats');
    if (el) {
      const s = T.traceSummary(r);
      el.textContent = s.count
        ? '前任 ' + s.authors.length + ' 人 · 痕迹 ' + s.count + ' 处' + (s.fresh ? ' · 近 24h ' + s.fresh : '')
        : '还没有前任痕迹';
    }
    return r;
  };

  /* ─── 前任旧物件（M33） ─── */
  UI.remnantPlot = function () {
    const content = [];
    for (const o of U.state.objects || []) {
      if (o.room) continue;   // 房间家具是室内坐标，不占地块格
      const a = U.assetMap && U.assetMap[o.id];
      content.push({
        kind: a && a.cat === '建筑' ? 'building' : 'prop',
        asset: o.id,
        tiles: [a ? a.w : 1, a ? a.d : 1],
        pos: [o.gx * U.CELL_M, 0, o.gz * U.CELL_M]
      });
    }
    return { id: UI.flowId(), history: U.state.ring || [], content: content };
  };

  // 读年轮 + 当前地块内容重算旧物件：避开已占格子，不落盘、不进撤销栈
  UI.syncRemnants = function () {
    const R = U.plotRemnant;
    if (!R) { U.state.remnants = []; return null; }
    const r = R.generate(UI.remnantPlot(), {
      me: UI.ringAuthor(),
      grid: U.G,
      now: Date.now()
    });
    U.state.remnants = U.state.remnantsOn === false ? [] : r.items;
    const el = document.getElementById('remnantStats');
    if (el) {
      const s = R.summary(r);
      el.textContent = s.count
        ? '旧物件 ' + s.count + ' 件 · 前任 ' + s.authors.length + ' 人' + (s.fresh ? ' · 近 24h ' + s.fresh : '')
        : '还没有旧物件';
    }
    return r;
  };

  /* ─── 时间轴 / 痕迹图例（M17） ─── */
  UI.timelineAxisModel = function () {
    const A = U.plotTimelineAxis;
    if (!A) return null;
    return A.view(UI.timelinePlot(), {
      me: UI.ringAuthor(),
      grid: U.G,
      now: Date.now(),
      traces: U.state.traces || []
    });
  };

  // 轴带 + 天刻度 + 痕迹图例：只用 textContent / style 赋值，不拼 HTML
  UI.renderTimelineAxis = function () {
    const box = document.getElementById('timelineAxis');
    const legend = document.getElementById('traceLegend');
    const A = U.plotTimelineAxis;
    const model = UI.timelineAxisModel();
    if (!box) return null;
    box.innerHTML = '';
    if (legend) legend.innerHTML = '';
    if (!A || !model) { box.textContent = '时间轴模块未加载'; return null; }
    if (!model.total) { box.textContent = '还没有记录'; return model; }
    box.title = model.text;
    for (const tick of model.axis.ticks) {
      const mark = document.createElement('i');
      mark.className = 'tl-axis-tick';
      mark.style.left = tick.left + '%';
      const cap = document.createElement('span');
      cap.textContent = tick.label;
      mark.appendChild(cap);
      box.appendChild(mark);
    }
    for (const bar of model.axis.bars) {
      const seg = document.createElement('i');
      seg.className = 'tl-axis-seg';
      seg.style.left = bar.left + '%';
      seg.style.width = bar.width + '%';
      seg.style.background = bar.tone;
      seg.title = bar.label + ' · ' + bar.count + ' 笔 · ' + A.formatSpan(bar.span);
      box.appendChild(seg);
    }
    if (legend && model.traces.legend.length) {
      for (const who of model.traces.legend) {
        const row = document.createElement('span');
        row.className = 'tl-who' + (who.fresh ? ' fresh' : '');
        row.title = who.author + ' 留痕 ' + who.count + ' 处'
          + (who.fresh ? ' · 近 24h ' + who.fresh : '');
        const dot = document.createElement('i');
        dot.style.background = who.tone;
        const name = document.createElement('b');
        name.textContent = who.author;
        const n = document.createElement('span');
        n.textContent = '×' + who.count + (who.fresh ? ' · 新 ' + who.fresh : '');
        row.appendChild(dot);
        row.appendChild(name);
        row.appendChild(n);
        legend.appendChild(row);
      }
    }
    return model;
  };

  UI.renderTimeline = function () {
    const T = U.plotTimeline;
    const box = document.getElementById('timelineList');
    UI.syncTraces();
    UI.syncRemnants();
    UI.renderTimelineAxis();
    const btn = document.getElementById('btnTraceToggle');
    if (btn) btn.textContent = U.state.tracesOn === false ? '显示痕迹' : '隐藏痕迹';
    const rbtn = document.getElementById('btnRemnantToggle');
    if (rbtn) rbtn.textContent = U.state.remnantsOn === false ? '显示旧物' : '隐藏旧物';
    if (!box) return;
    box.innerHTML = '';
    if (!T) { box.textContent = '时间线模块未加载'; return; }
    const groups = T.days(U.state.ring || [], { maxDays: 3, maxRows: 4 });
    if (!groups.length) { box.textContent = '还没有记录'; return; }
    for (const day of groups) {
      const head = document.createElement('div');
      head.className = 'tl-day';
      head.textContent = day.label + ' · ' + day.count + ' 笔';
      box.appendChild(head);
      for (const g of day.sessions.slice(0, 3)) {
        const s = document.createElement('div');
        s.className = 'tl-session';
        s.textContent = g.label + ' · ' + g.count + ' 笔 · ' + T.formatSpan(g.span);
        box.appendChild(s);
        for (const r of g.rows) {
          const row = document.createElement('div');
          row.className = 'tl-row';
          row.title = T.format(r);
          const t = document.createElement('b');
          t.textContent = r.clock;
          const a = document.createElement('em');
          a.textContent = r.label;
          const who = document.createElement('span');
          who.textContent = r.author + (r.note ? ' · ' + r.note : '');
          row.appendChild(t);
          row.appendChild(a);
          row.appendChild(who);
          box.appendChild(row);
        }
      }
    }
  };

  UI.toggleTraces = function () {
    U.state.tracesOn = U.state.tracesOn === false;
    UI.renderTimeline();
    U.render.draw();
    if (U.state.worldMode) U.world.draw();
    UI.toast(U.state.tracesOn === false ? '已隐藏前任痕迹' : '已显示前任痕迹');
    return U.state.tracesOn;
  };

  UI.toggleRemnants = function () {
    U.state.remnantsOn = U.state.remnantsOn === false;
    UI.renderTimeline();
    U.render.draw();
    if (U.state.worldMode) U.world.draw();
    UI.toast(U.state.remnantsOn === false ? '已隐藏前任旧物' : '已显示前任旧物');
    return U.state.remnantsOn;
  };

  // 只增不删：append 失败不落笔、不弹半成品
  UI.recordRing = function (action, note) {
    const H = U.plotHistory;
    if (!H) return null;
    const r = H.append(U.state.ring || [], {
      author: UI.ringAuthor(),
      action: action,
      note: note || ''
    });
    if (!r.ok) return r;
    U.state.ring = r.list;
    if (action === 'place') UI.timerMark('place');
    UI.renderRing();
    UI.renderTimeline();
    if (!U.state.roomMode && (U.state.traces.length || U.state.remnants.length)) U.render.draw();
    return r;
  };

  /* ─── 保存状态 ─── */
  // 不再"先写未保存、定时器一到就写已保存"——必须看 saveLocal 的真实返回值。
  // 配额满/隐私模式下要停在「未保存 · 存储不可用」，并给一次导出引导。
  UI.saveState = function (dirty) {
    const el = document.getElementById('saveState');
    if (!el) return;
    if (dirty === false) { el.textContent = '已保存'; el.className = 'save-idle'; return; }
    el.textContent = '未保存…';
    el.className = 'save-dirty';
    clearTimeout(saveTimer);
    saveTimer = setTimeout(function () {
      const okSaved = U.io.saveLocal();
      if (okSaved) {
        el.textContent = '已保存';
        el.className = 'save-idle';
      } else {
        el.textContent = '未保存 · 存储不可用';
        el.className = 'save-dirty';
        el.title = '浏览器拒绝写入本地存储（配额满/隐私模式）。请用「生成 JSON」导出，避免丢失。';
        UI.toast('无法写入本地存储 · 请用「生成 JSON」导出备份');
      }
    }, 700);
  };

  /* ─── 提交与流转（M6） ─── */
  UI.flowKey = 'ugc.flow.v1';
  UI.flow = null;

  UI.flowId = function () {
    const el = document.getElementById('plotId');
    const id = el && typeof el.value === 'string' ? el.value.trim() : '';
    return id || 'city-01/p-0001';
  };

  /* ─── 降级网关（M23）：缺资产 / 断网 / 超时 ─── */
  UI.resilience = null;
  UI.net = null;
  UI.offlineQueue = null;

  UI.loadResilience = function () {
    const R = U.plotResilience;
    if (!R) { UI.resilience = null; UI.net = null; UI.offlineQueue = null; return null; }
    UI.resilience = R;
    if (!UI.net) {
      UI.net = R.createNet({ now: function () { return Date.now(); } });
      if (typeof navigator !== 'undefined' && navigator.onLine === false) {
        UI.net.mark(false, { offline: true, error: 'offline' });
      }
    }
    if (!UI.offlineQueue) UI.offlineQueue = R.createQueue({ max: 32 });
    return R;
  };

  UI.netSnapshot = function () {
    if (!UI.loadResilience() || !UI.net) return { mode: 'online', online: true };
    return UI.net.snapshot();
  };

  UI.syncNetState = function () {
    const el = document.getElementById('netState');
    const snap = UI.netSnapshot();
    if (el) {
      const queued = UI.offlineQueue ? UI.offlineQueue.size() : 0;
      const label = snap.mode === 'offline' ? '离线' : (snap.mode === 'degraded' ? '降级' : '在线');
      el.textContent = label + (queued ? ' · ' + queued : '');
      el.className = 'net-state net-' + (snap.mode || 'online');
      el.title = UI.resilience ? UI.resilience.banner(snap) : '在线';
    }
    return snap;
  };

  UI.noteNet = function (ok, info) {
    if (!UI.loadResilience()) return null;
    const snap = UI.net.mark(ok, info || {});
    UI.syncNetState();
    return snap;
  };

  UI.degrade = function (kind) {
    const R = UI.loadResilience();
    if (!R) return null;
    return R.plan(kind, UI.netSnapshot());
  };

  // 恢复后把离线写按顺序补回本地仓库；失败留队，下次恢复再试。
  UI.flushOfflineQueue = function () {
    const store = UI.mineSvc();
    const R = UI.loadResilience();
    if (!R || !UI.offlineQueue || !UI.offlineQueue.size() || !store) return null;
    const result = R.flush(UI.offlineQueue, function (op) {
      if (op.kind !== 'save') return { ok: true };
      const M = U.plotMine;
      if (!M) return { ok: false, retry: true, code: 'E_MODULE' };
      let out = null;
      try { out = M.save(store, op.payload, { version: U.plotVersion }); }
      catch (e) { return { ok: false, retry: true, code: 'E_STORE' }; }
      return out && out.ok ? { ok: true } : { ok: false, retry: true, code: (out && out.code) || 'E_STORE' };
    });
    UI.syncNetState();
    if (result.done.length) UI.toast('恢复在线 · 已补写 ' + result.done.length + ' 条');
    return result;
  };

  /* ─── 校验服务（M9-3）：提交 → 机检 → 结果，超时转人工 ─── */
  UI.checkSvc = null;

  UI.loadCheckService = function () {
    const Svc = U.plotCheckService;
    if (!Svc) { UI.checkSvc = null; return null; }
    if (!UI.checkSvc) {
      UI.checkSvc = Svc.createService({
        validator: function () { return U.rules.check(); }
      });
    }
    return UI.checkSvc;
  };

  /**
   * 机检门：返回 { ok, manual, errors }。
   * 服务未加载 / 编号不合契约 / 工单表满时退回直连机检，行为与旧版一致。
   */
  UI.machineCheck = function (plot) {
    UI.expExpose('rework');
    UI.timerMark('check');
    const r = U.rules.check();
    const errs = r.list.filter(function (x) { return x.lvl === 'err'; });
    const fallback = {
      ok: errs.length === 0,
      manual: false,
      errors: errs.map(function (x) { return { code: x.code, msg: x.msg }; })
    };

    const route = UI.degrade('check');
    const Svc = U.plotCheckService;
    if (!Svc || !plot || !plot.id) return fallback;
    if (route && route.action !== 'service') return fallback;
    if (!UI.loadCheckService()) return fallback;

    try {
      const svc = UI.checkSvc;
      svc.sweep();
      const sub = svc.submit(plot, { source: 'editor' });
      if (!sub.ok) return fallback;

      let job = sub.job;
      if (sub.code !== 'REUSE') job = svc.run(job.id).job || job;
      let g = svc.gate(job.id);
      if (g.code === 'PENDING') {
        job = svc.run(job.id).job || job;
        g = svc.gate(job.id);
      }
      if (g.code === 'PASS') {
        UI.noteNet(true);
        return { ok: true, manual: false, errors: [] };
      }
      if (g.code === 'MANUAL') {
        UI.noteNet(false, { error: 'manual' });
        return { ok: true, manual: true, errors: [] };
      }
      if (g.code === 'PENDING') return fallback;

      const bad = (job.issues || [])
        .filter(function (x) { return x.level === 'error'; })
        .map(function (x) { return { code: x.code, msg: x.msg }; });
      return { ok: false, manual: false, errors: bad.length ? bad : fallback.errors };
    } catch (e) {
      UI.noteNet(false, { error: String(e && e.message || e) });
      return fallback;
    }
  };

  UI.loadFlow = function () {
    const F = U.submitFlow;
    if (!F) { UI.flow = null; return null; }
    let decoded = null;
    try { decoded = F.decode(localStorage.getItem(UI.flowKey)); } catch (e) { decoded = null; }
    UI.flow = decoded || F.createFlow();
    return UI.flow;
  };

  UI.saveFlow = function () {
    const F = U.submitFlow;
    if (!F || !UI.flow) return false;
    try {
      const raw = F.encode(UI.flow);
      if (!raw) return false;
      localStorage.setItem(UI.flowKey, raw);
      return true;
    } catch (e) { return false; }
  };

  UI.updateFlow = function (st) {
    const F = U.submitFlow;
    const el = document.getElementById('flowState');
    if (!el) return;
    const state = st || 'draft';
    el.textContent = '流转：' + (F ? F.label(state) : state);
    el.className = 'flow-state flow-' + state;
  };

  UI.syncFlow = function () {
    const F = U.submitFlow;
    if (!F) return null;
    if (!UI.flow) UI.loadFlow();
    const st = F.statusOf(UI.flow, UI.flowId()) || 'draft';
    UI.updateFlow(st);
    return st;
  };

  /* ─── 入世三步 & 世界状态 ─── */
  UI.updateQuest = function () {
    const F = U.submitFlow;
    let submitted = !!U.state.submitted;
    if (F && UI.flow) submitted = F.statusOf(UI.flow, UI.flowId()) === 'live';
    const steps = {
      place: U.state.objects.length >= 3,
      edge: !!U.state.edgeTouched,
      submit: submitted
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
    if (UI.checkSvc) UI.checkSvc.sweep();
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
