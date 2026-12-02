(function (U) {
  const W = U.world = {};
  let cv, ctx, dpr = 1;
  const N = 8;                       // 8×8 地块
  const OPP = { n: 's', s: 'n', e: 'w', w: 'e' };

  W.init = function () {
    cv = document.getElementById('cvWorld');
    ctx = cv.getContext('2d');
  };

  W.neighborEdge = function () { return 'road'; };

  W.joinOk = function (dir) {
    const mine = U.state.edges[dir];
    const theirs = W.neighborEdge(OPP[dir]);
    if (mine === 'open' || theirs === 'open') return true;
    return mine === theirs;
  };

  function rndFactory(a, b) {
    let s = ((a + 9) * 73856093) ^ ((b + 9) * 19349663);
    return function () { s = (s * 1103515245 + 12345) & 0x7fffffff; return s / 0x7fffffff; };
  }

  function sampleObjects(i, j) {
    const r = rndFactory(i, j);
    const kinds = ['res-01', 'shop-01', 'tree-01', 'tower-01', 'grass-01', 'res-02'];
    const out = [];
    const n = 5 + Math.floor(r() * 4);
    for (let k = 0; k < n; k++) {
      out.push({
        gx: 3 + Math.floor(r() * 26),
        gz: 3 + Math.floor(r() * 26),
        id: kinds[Math.floor(r() * kinds.length)]
      });
    }
    return out;
  }

  // 正俯视地图：无透视，看布局最准
  W.draw = function () {
    if (!cv) W.init();
    dpr = window.devicePixelRatio || 1;
    const rect = cv.getBoundingClientRect();
    cv.width = Math.max(1, Math.floor(rect.width * dpr));
    cv.height = Math.max(1, Math.floor(rect.height * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, rect.width, rect.height);

    const pad = 58;
    const size = Math.min(rect.width - pad * 2, rect.height - pad * 2);
    const cell = size / N;
    const ox = (rect.width - size) / 2;
    const oy = (rect.height - size) / 2;
    const ci = Math.floor(N / 2), cj = Math.floor(N / 2);

    for (let i = 0; i < N; i++) {
      for (let j = 0; j < N; j++) {
        const x = ox + i * cell, y = oy + j * cell;
        const isCenter = i === ci && j === cj;
        const objs = isCenter ? U.state.objects : sampleObjects(i, j);

        ctx.fillStyle = isCenter ? '#14282b' : '#121a23';
        ctx.fillRect(x, y, cell, cell);

        // 建筑点
        ctx.globalAlpha = isCenter ? 0.95 : 0.5;
        for (const o of objs) {
          const a = U.assetMap[o.id];
          if (!a) continue;
          const px = x + (o.gx / U.G) * cell;
          const py = y + (o.gz / U.G) * cell;
          const w = Math.max(2.5, (a.w / U.G) * cell);
          const h = Math.max(2.5, (a.d / U.G) * cell);
          ctx.fillStyle = a.top;
          ctx.fillRect(px, py, w, h);
        }
        ctx.globalAlpha = 1;

        ctx.strokeStyle = isCenter ? '#4fe3dc' : '#1f2a36';
        ctx.lineWidth = isCenter ? 2 : 1;
        ctx.strokeRect(x + 0.5, y + 0.5, cell - 1, cell - 1);

        // 中心地块四边契约：整条边着色
        if (isCenter) {
          const sides = {
            n: [[x, y], [x + cell, y]],
            e: [[x + cell, y], [x + cell, y + cell]],
            s: [[x + cell, y + cell], [x, y + cell]],
            w: [[x, y + cell], [x, y]],
          };
          ctx.lineCap = 'round';
          for (const k in sides) {
            const open = U.state.edges[k] === 'open';
            const ok = W.joinOk(k);
            const p1 = sides[k][0], p2 = sides[k][1];
            ctx.beginPath();
            ctx.moveTo(p1[0], p1[1]); ctx.lineTo(p2[0], p2[1]);
            ctx.strokeStyle = open ? '#374658' : (ok ? '#5fd08a' : '#ef6f76');
            ctx.lineWidth = 5;
            ctx.stroke();
          }
        }
      }
    }

    const fails = ['n', 'e', 's', 'w'].filter(k => !W.joinOk(k));
    ctx.font = '13px "Segoe UI","Microsoft YaHei",sans-serif';
    ctx.fillStyle = fails.length ? '#ef6f76' : '#5fd08a';
    const msg = fails.length
      ? 'JOIN FAIL：' + fails.map(k => ({ n: '北', e: '东', s: '南', w: '西' }[k])).join('/') + ' 与邻居契约不匹配'
      : 'JOIN OK：四边契约全部匹配';
    ctx.fillText(msg, 20, rect.height - 22);

    ctx.fillStyle = '#7d8b9f';
    ctx.fillText('世界地图 · 8×8 地块 · 中心为当前地块', 20, 26);
  };

  W.show = function (on) {
    const c = document.getElementById('cv');
    cv.style.display = on ? 'block' : 'none';
    c.style.display = on ? 'none' : 'block';
    U.state.worldMode = on;
    if (on) W.draw();
  };
})(window.UGC);
