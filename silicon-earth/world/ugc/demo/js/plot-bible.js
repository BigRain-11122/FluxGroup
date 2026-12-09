/* plot-bible.js — M31 地块圣经卡（纯数据 + 校验输入；浏览器 / Node 同源）
 *
 * 每种地块一张卡：允许什么 / 禁止什么 / 必带哪三处「人气痕迹」。
 * 卡不是文案：check(plot, card) 直接产出与 validate-plot 同形的 issues，
 * 也可以 plugin(card) 挂进 validatePlot 的 plugins 数组，作为一条校验输入。
 *
 * 四张卡与 M30 的四种骨架母题同名（residential / commercial / civic / park），
 * 角色仍写在地块的 extensions 里，本模块不改 schema、不改资产注册表。
 * 不碰 DOM、不读文件；返回的卡与样本都是副本，调用方就地修改不会污染内置卡。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotBible = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const CARD_IDS = ['residential', 'commercial', 'civic', 'park'];
  const TRACE_COUNT = 3;
  const CONTENT_KINDS = ['building', 'prop', 'road', 'surface', 'landmark'];
  const EDGE_KINDS = ['road', 'wall', 'open', 'water'];
  const SIDES = ['n', 'e', 's', 'w'];
  const PLOT_SIZE = 64;

  // 样本预算用：只读查找表，测试会与 assets.registry.json 逐项比对，防漂移
  const ASSET_TRIS = {
    'plaza-01': 400,
    'grass-01': 60,
    'water-01': 120,
    'res-01': 600,
    'res-02': 550,
    'shop-01': 500,
    'tower-01': 900,
    'tree-01': 180,
    'lamp-01': 80,
    'bench-01': 90,
    'sign-01': 70,
    'npc-res': 120,
    'npc-shop': 120,
    'npc-bot': 120,
    'npc-walker': 120
  };

  // 四张卡：允许 / 禁止 / 必带 3 痕迹 / 一张能过卡的样本
  const CARDS = [
    {
      id: 'residential',
      name: '住宅地块',
      hint: '有人住过的院子：一栋宅子、一处能坐下的地方、一块写名字的牌。',
      allow: {
        kinds: ['surface', 'building', 'prop'],
        assets: ['plaza-01', 'grass-01', 'res-01', 'res-02', 'tree-01',
          'bench-01', 'lamp-01', 'sign-01', 'npc-res', 'npc-walker'],
        edges: ['road', 'wall', 'open']
      },
      ban: {
        kinds: ['landmark'],
        assets: ['shop-01', 'tower-01', 'water-01', 'npc-shop']
      },
      traces: [
        { id: 'shelter', label: '栖身痕迹', assets: ['res-01', 'res-02'] },
        { id: 'life', label: '生活痕迹', assets: ['bench-01', 'tree-01'] },
        { id: 'name', label: '门牌痕迹', assets: ['sign-01'] }
      ],
      sample: [
        { kind: 'surface', asset: 'plaza-01', tiles: [3, 3], pos: [1, 0, 1] },
        { kind: 'building', asset: 'res-01', tiles: [2, 2], pos: [10, 0, 10] },
        { kind: 'building', asset: 'res-02', tiles: [2, 3], pos: [30, 0, 10] },
        { kind: 'prop', asset: 'tree-01', tiles: [1, 1], pos: [8, 0, 30] },
        { kind: 'prop', asset: 'bench-01', tiles: [1, 1], pos: [12, 0, 30] },
        { kind: 'prop', asset: 'lamp-01', tiles: [1, 1], pos: [20, 0, 6] },
        { kind: 'prop', asset: 'sign-01', tiles: [1, 1], pos: [16, 0, 42] },
        { kind: 'prop', asset: 'npc-res', tiles: [1, 1], pos: [44, 0, 40] }
      ]
    },
    {
      id: 'commercial',
      name: '商业地块',
      hint: '做买卖的街面：橱窗、招牌、来来往往的人。',
      allow: {
        kinds: ['surface', 'building', 'prop'],
        assets: ['plaza-01', 'grass-01', 'shop-01', 'res-02', 'tree-01',
          'bench-01', 'sign-01', 'lamp-01', 'npc-shop', 'npc-walker'],
        edges: ['road', 'wall', 'open']
      },
      ban: {
        kinds: ['landmark'],
        assets: ['tower-01', 'water-01', 'res-01', 'npc-res', 'npc-bot']
      },
      traces: [
        { id: 'trade', label: '经营痕迹', assets: ['shop-01'] },
        { id: 'sign', label: '招牌痕迹', assets: ['sign-01'] },
        { id: 'crowd', label: '人流痕迹', assets: ['npc-shop', 'npc-walker'] }
      ],
      sample: [
        { kind: 'surface', asset: 'plaza-01', tiles: [3, 3], pos: [1, 0, 1] },
        { kind: 'building', asset: 'shop-01', tiles: [2, 3], pos: [10, 0, 8] },
        { kind: 'building', asset: 'shop-01', tiles: [2, 3], pos: [26, 0, 8] },
        { kind: 'building', asset: 'shop-01', tiles: [2, 3], pos: [42, 0, 8] },
        { kind: 'prop', asset: 'sign-01', tiles: [1, 1], pos: [20, 0, 26] },
        { kind: 'prop', asset: 'lamp-01', tiles: [1, 1], pos: [14, 0, 26] },
        { kind: 'prop', asset: 'npc-shop', tiles: [1, 1], pos: [34, 0, 30] },
        { kind: 'prop', asset: 'npc-walker', tiles: [1, 1], pos: [46, 0, 30] }
      ]
    },
    {
      id: 'civic',
      name: '市政地块',
      hint: '公共空间：一块广场、一个服务点、一座能被认出来的地标。',
      allow: {
        kinds: ['surface', 'building', 'prop', 'landmark'],
        assets: ['plaza-01', 'grass-01', 'tower-01', 'res-01', 'res-02', 'tree-01',
          'bench-01', 'lamp-01', 'sign-01', 'npc-bot', 'npc-walker'],
        edges: ['road', 'wall', 'open']
      },
      ban: {
        kinds: [],
        assets: ['shop-01', 'water-01', 'npc-shop']
      },
      traces: [
        { id: 'commons', label: '公共空间痕迹', assets: ['plaza-01', 'grass-01'] },
        { id: 'service', label: '服务痕迹', assets: ['npc-bot'] },
        { id: 'landmark', label: '地标痕迹', assets: ['tower-01'] }
      ],
      sample: [
        { kind: 'surface', asset: 'plaza-01', tiles: [3, 3], pos: [1, 0, 1] },
        { kind: 'surface', asset: 'grass-01', tiles: [3, 3], pos: [24, 0, 1] },
        { kind: 'landmark', asset: 'tower-01', tiles: [2, 2], pos: [28, 0, 28] },
        { kind: 'prop', asset: 'lamp-01', tiles: [1, 1], pos: [18, 0, 18] },
        { kind: 'prop', asset: 'lamp-01', tiles: [1, 1], pos: [38, 0, 18] },
        { kind: 'prop', asset: 'lamp-01', tiles: [1, 1], pos: [18, 0, 38] },
        { kind: 'prop', asset: 'lamp-01', tiles: [1, 1], pos: [38, 0, 38] },
        { kind: 'prop', asset: 'sign-01', tiles: [1, 1], pos: [30, 0, 22] },
        { kind: 'prop', asset: 'npc-bot', tiles: [1, 1], pos: [26, 0, 34] },
        { kind: 'prop', asset: 'bench-01', tiles: [1, 1], pos: [12, 0, 44] }
      ]
    },
    {
      id: 'park',
      name: '公园地块',
      hint: '留白的绿地：树、水、能坐下来的长椅，人影比建筑多。',
      allow: {
        kinds: ['surface', 'prop'],
        assets: ['grass-01', 'plaza-01', 'water-01', 'tree-01', 'bench-01',
          'lamp-01', 'sign-01', 'npc-walker'],
        edges: ['road', 'wall', 'open']
      },
      ban: {
        kinds: ['building', 'landmark', 'road'],
        assets: ['shop-01', 'tower-01', 'res-01', 'res-02', 'npc-res', 'npc-shop', 'npc-bot']
      },
      traces: [
        { id: 'grow', label: '生长痕迹', assets: ['tree-01', 'grass-01'] },
        { id: 'rest', label: '停留痕迹', assets: ['bench-01'] },
        { id: 'crowd', label: '人气痕迹', assets: ['npc-walker', 'sign-01'] }
      ],
      sample: [
        { kind: 'surface', asset: 'grass-01', tiles: [3, 3], pos: [1, 0, 1] },
        { kind: 'surface', asset: 'grass-01', tiles: [3, 3], pos: [24, 0, 24] },
        { kind: 'surface', asset: 'water-01', tiles: [3, 3], pos: [40, 0, 6] },
        { kind: 'prop', asset: 'tree-01', tiles: [1, 1], pos: [6, 0, 6] },
        { kind: 'prop', asset: 'tree-01', tiles: [1, 1], pos: [14, 0, 8] },
        { kind: 'prop', asset: 'tree-01', tiles: [1, 1], pos: [8, 0, 20] },
        { kind: 'prop', asset: 'tree-01', tiles: [1, 1], pos: [20, 0, 14] },
        { kind: 'prop', asset: 'bench-01', tiles: [1, 1], pos: [12, 0, 12] },
        { kind: 'prop', asset: 'npc-walker', tiles: [1, 1], pos: [30, 0, 30] },
        { kind: 'prop', asset: 'sign-01', tiles: [1, 1], pos: [44, 0, 44] }
      ]
    }
  ];

  function issue(code, level, msg, path) {
    const out = { code: code, level: level, msg: msg };
    if (path) out.path = path;
    return out;
  }

  function error(code, msg, path) { return issue(code, 'error', msg, path); }

  function deepClone(value) { return JSON.parse(JSON.stringify(value)); }

  function internalCard(id) {
    for (let i = 0; i < CARDS.length; i++) {
      if (CARDS[i].id === id) return CARDS[i];
    }
    return null;
  }

  function cardOf(id) {
    const card = internalCard(id);
    return card ? deepClone(card) : null;
  }

  function cards() {
    return CARD_IDS.map(function (id) { return cardOf(id); });
  }

  // 允许清单支持尾部通配（如 npc-*），为后续资产扩展留位
  function assetMatches(pattern, id) {
    if (typeof pattern !== 'string' || typeof id !== 'string') return false;
    if (pattern === id) return true;
    const star = pattern.charAt(pattern.length - 1);
    if (star === '*' && pattern.length > 1) {
      return id.slice(0, pattern.length - 1) === pattern.slice(0, pattern.length - 1);
    }
    return false;
  }

  function anyAsset(list, id) {
    for (let i = 0; i < list.length; i++) {
      if (assetMatches(list[i], id)) return true;
    }
    return false;
  }

  function itemsOf(plot) {
    return plot && Array.isArray(plot.content) ? plot.content : [];
  }

  function traceHit(plot, trace) {
    const list = itemsOf(plot);
    for (let i = 0; i < list.length; i++) {
      const c = list[i];
      if (c && typeof c.asset === 'string' && anyAsset(trace.assets, c.asset)) return true;
    }
    return false;
  }

  function budgetOf(content) {
    let tris = 0;
    const draws = new Set();
    const list = Array.isArray(content) ? content : [];
    for (let i = 0; i < list.length; i++) {
      const c = list[i];
      if (!c || typeof c.asset !== 'string') continue;
      if (Object.prototype.hasOwnProperty.call(ASSET_TRIS, c.asset)) tris += ASSET_TRIS[c.asset];
      draws.add(c.asset);
    }
    return { tris: tris, draws: draws.size };
  }

  function resolveCard(card) {
    if (typeof card === 'string') return internalCard(card);
    if (card && typeof card === 'object' && !Array.isArray(card) && typeof card.id === 'string') {
      return internalCard(card.id);
    }
    return null;
  }

  function report(plot, card, issues, hit, missing) {
    const errors = issues.filter(function (i) { return i.level === 'error'; });
    const warns = issues.filter(function (i) { return i.level === 'warn'; });
    return {
      ok: errors.length === 0,
      code: errors.length === 0 ? 'OK' : 'E_BIBLE',
      card: card ? card.id : '',
      plotId: (plot && typeof plot.id === 'string') ? plot.id : '(无 id)',
      issues: issues,
      errors: errors,
      warns: warns,
      traces: {
        total: card ? card.traces.length : 0,
        hit: hit,
        missing: missing
      }
    };
  }

  /**
   * 用一张卡校验一块地。
   * card 可以是卡 id，也可以是卡对象（取自 cards() / cardOf()）；
   * 未知卡返回 P301，不猜。
   */
  function check(plot, card) {
    const target = resolveCard(card);
    const issues = [];
    if (!target) {
      issues.push(error('P301', '没有这张圣经卡：' + String(card), 'card'));
      return report(plot, null, issues, [], []);
    }
    if (!plot || typeof plot !== 'object' || Array.isArray(plot)) {
      issues.push(error('P301', '地块必须是对象', 'plot'));
      return report(plot, target, issues, [], target.traces.map(function (t) { return t.id; }));
    }

    const items = Array.isArray(plot.content) ? plot.content : null;
    if (!items) issues.push(error('P301', 'content 必须是数组', 'content'));
    const list = items || [];

    for (let i = 0; i < list.length; i++) {
      const c = list[i];
      const at = 'content[' + i + ']';
      if (!c || typeof c !== 'object' || Array.isArray(c)) {
        issues.push(error('P302', '内容项必须是对象', at));
        continue;
      }
      if (typeof c.kind !== 'string' || CONTENT_KINDS.indexOf(c.kind) < 0) {
        issues.push(error('P302', '内容项 kind 非法：' + String(c.kind), at + '.kind'));
      } else if (target.ban.kinds.indexOf(c.kind) >= 0) {
        issues.push(error('P303', target.name + '禁止 ' + c.kind + '（' + target.id + '）', at + '.kind'));
      } else if (target.allow.kinds.indexOf(c.kind) < 0) {
        issues.push(error('P302', target.name + '不允许 ' + c.kind + '（' + target.id + '）', at + '.kind'));
      }
      if (c.asset !== undefined) {
        if (typeof c.asset !== 'string' || !c.asset) {
          issues.push(error('P302', 'asset 必须是非空字符串', at + '.asset'));
        } else if (anyAsset(target.ban.assets, c.asset)) {
          issues.push(error('P303', target.name + '禁止资产 ' + c.asset, at + '.asset'));
        } else if (!anyAsset(target.allow.assets, c.asset)) {
          issues.push(error('P302', '资产不在白名单：' + c.asset, at + '.asset'));
        }
      }
    }

    const edges = (plot.edges && typeof plot.edges === 'object' && !Array.isArray(plot.edges))
      ? plot.edges : null;
    for (let s = 0; s < SIDES.length; s++) {
      const side = SIDES[s];
      const sideList = (edges && Array.isArray(edges[side])) ? edges[side] : [];
      for (let i = 0; i < sideList.length; i++) {
        const e = sideList[i];
        if (e && typeof e.kind === 'string' && EDGE_KINDS.indexOf(e.kind) < 0) continue; // 交给 C101
        if (e && typeof e.kind === 'string' && target.allow.edges.indexOf(e.kind) < 0) {
          issues.push(error('P304', target.name + '不允许 ' + side + ' 边 ' + e.kind,
            'edges.' + side + '[' + i + '].kind'));
        }
      }
    }

    const hit = [];
    const missing = [];
    for (let i = 0; i < target.traces.length; i++) {
      const t = target.traces[i];
      if (traceHit(plot, t)) {
        hit.push(t.id);
      } else {
        missing.push(t.id);
        issues.push(error('P305', '必带痕迹缺失：' + t.label
          + '（任选 ' + t.assets.join(' / ') + '）', 'content'));
      }
    }

    return report(plot, target, issues, hit, missing);
  }

  // 由内容反推地块类型：只认能站得住的证据，推不出就 null（不瞎猜）
  function classify(plot) {
    const list = itemsOf(plot);
    let civic = false;
    let commercial = false;
    let residential = false;
    let park = false;
    let trees = 0;
    for (let i = 0; i < list.length; i++) {
      const c = list[i];
      if (!c || typeof c !== 'object') continue;
      if (c.kind === 'landmark' || c.asset === 'tower-01') civic = true;
      if (c.asset === 'shop-01') commercial = true;
      if (c.asset === 'res-01' || c.asset === 'res-02') residential = true;
      if (c.asset === 'water-01') park = true;
      if (c.asset === 'tree-01') trees++;
    }
    if (civic) return 'civic';
    if (commercial) return 'commercial';
    if (residential) return 'residential';
    if (park || trees >= 2) return 'park';
    return null;
  }

  // 一份能过本卡的完整地块（origin / edges / budget 齐全），供测试与示例使用
  function samplePlot(cardId, opts) {
    const card = internalCard(cardId);
    if (!card) return null;
    const o = opts || {};
    const content = deepClone(card.sample);
    return {
      schema: 'flux.plot/1',
      id: typeof o.id === 'string' ? o.id : 'bible-' + card.id + '/p-0001',
      author: { id: 'worldgen', name: '圣经卡样本' },
      version: 1,
      size: { w: PLOT_SIZE, h: PLOT_SIZE },
      origin: { x: 0, z: 0 },
      terrain: { type: 'flat', elevation: 0 },
      edges: {
        n: [{ kind: 'road', offset: 28, width: 8 }],
        e: [{ kind: 'wall', offset: 32 }],
        s: [{ kind: 'open' }],
        w: [{ kind: 'road', offset: 28, width: 8 }]
      },
      render: { mode: 'isometric2d', pxPerMeter: 8 },
      palette: 'neutral',
      budget: budgetOf(content),
      content: content
    };
  }

  /**
   * 校验输入：返回一条 validate-plot 插件。
   *   plugins: [...await loadPlugins(), UGC.plotBible.plugin()]
   * 不传卡 → 按内容 classify；推不出就只发一条 info，不拦合法地块。
   */
  function plugin(card) {
    return {
      id: 'bible',
      rules: [
        {
          code: 'P300',
          check: function (plot, ctx) {
            const explicit = card || (ctx && ctx.bibleCard);
            const target = explicit ? resolveCard(explicit) : resolveCard(classify(plot));
            if (!target) {
              return [issue('P300', 'info', '未归属地块类型，跳过圣经卡校验', 'content')];
            }
            return check(plot, target.id).issues;
          }
        }
      ]
    };
  }

  function normalizeIds(ids) {
    if (!ids) return null;
    if (Array.isArray(ids)) return new Set(ids);
    if (typeof ids.has === 'function') return ids;
    return null;
  }

  function listOf(set) {
    const out = [];
    if (set && typeof set.forEach === 'function') {
      set.forEach(function (value, key) {
        out.push(typeof key === 'string' ? key : value);
      });
    }
    return out;
  }

  function prefixOf(pattern) {
    if (typeof pattern !== 'string') return '';
    return pattern.charAt(pattern.length - 1) === '*' ? pattern.slice(0, -1) : pattern;
  }

  function patternsOverlap(a, b) {
    if (typeof a !== 'string' || typeof b !== 'string') return false;
    if (a === b) return true;
    const aStar = a.indexOf('*') >= 0;
    const bStar = b.indexOf('*') >= 0;
    const pa = prefixOf(a);
    const pb = prefixOf(b);
    if (!aStar && !bStar) return false;
    if (!aStar) return a.indexOf(pb) === 0;
    if (!bStar) return b.indexOf(pa) === 0;
    return pa.indexOf(pb) === 0 || pb.indexOf(pa) === 0;
  }

  // 卡自身自检：三痕迹 / 允许禁止不打架 / 自带样本过卡 / 引用资产已登记
  function selfCheck(assetIds) {
    const reg = normalizeIds(assetIds);
    const issues = [];
    const seenMsg = new Set();

    function push(it) {
      const key = it.code + '|' + it.msg;
      if (seenMsg.has(key)) return;
      seenMsg.add(key);
      issues.push(it);
    }

    const seenIds = {};
    for (let i = 0; i < CARDS.length; i++) {
      const card = CARDS[i];
      if (!card.name) push(error('P306', '卡缺少名称：' + card.id, 'card'));
      if (seenIds[card.id]) push(error('P306', '卡 id 重复：' + card.id, 'card'));
      seenIds[card.id] = true;

      if (!card.allow || !Array.isArray(card.allow.kinds) || !card.allow.kinds.length)
        push(error('P306', card.id + ' 缺少允许内容类型', 'allow.kinds'));
      if (!card.ban || !Array.isArray(card.ban.assets))
        push(error('P306', card.id + ' 缺少禁止资产清单', 'ban.assets'));

      if (!Array.isArray(card.traces) || card.traces.length !== TRACE_COUNT) {
        push(error('P306', card.id + ' 必带痕迹不是 ' + TRACE_COUNT + ' 条', 'traces'));
      }

      const traceIds = {};
      for (let t = 0; t < (card.traces || []).length; t++) {
        const trace = card.traces[t];
        if (!trace || typeof trace.id !== 'string' || !trace.id) {
          push(error('P306', card.id + ' 第 ' + (t + 1) + ' 条痕迹缺少 id', 'traces'));
          continue;
        }
        if (traceIds[trace.id]) push(error('P306', card.id + ' 痕迹 id 重复：' + trace.id, 'traces'));
        traceIds[trace.id] = true;
        if (!Array.isArray(trace.assets) || !trace.assets.length)
          push(error('P306', card.id + ' 痕迹 ' + trace.id + ' 没有资产', 'traces'));
      }

      const allow = (card.allow && card.allow.assets) || [];
      const ban = (card.ban && card.ban.assets) || [];
      for (let a = 0; a < allow.length; a++) {
        for (let b = 0; b < ban.length; b++) {
          if (patternsOverlap(allow[a], ban[b])) {
            push(error('P306', card.id + ' 允许与禁止冲突：' + allow[a] + ' / ' + ban[b], 'assets'));
          }
        }
      }

      const sample = samplePlot(card.id);
      const result = check(sample, card.id);
      if (!result.ok) {
        push(error('P306', card.id + ' 自带样本过不了本卡：'
          + result.issues.map(function (x) { return x.msg; }).join('；'), 'sample'));
      }

      if (reg) {
        const refs = [];
        for (let a = 0; a < allow.length; a++) refs.push(allow[a]);
        for (let b = 0; b < ban.length; b++) refs.push(ban[b]);
        for (let t = 0; t < (card.traces || []).length; t++) {
          const list = (card.traces[t] && card.traces[t].assets) || [];
          for (let a = 0; a < list.length; a++) refs.push(list[a]);
        }
        for (let i2 = 0; i2 < (card.sample || []).length; i2++) {
          const c = card.sample[i2];
          if (c && typeof c.asset === 'string') refs.push(c.asset);
        }
        for (let r = 0; r < refs.length; r++) {
          const ref = refs[r];
          if (typeof ref !== 'string') continue;
          if (ref.charAt(ref.length - 1) === '*') {
            const ids = listOf(reg);
            let hit = false;
            for (let k = 0; k < ids.length; k++) {
              if (assetMatches(ref, ids[k])) { hit = true; break; }
            }
            if (!hit) push(error('P306', '通配资产在注册表里没有命中：' + ref, 'assets'));
          } else if (!reg.has(ref)) {
            push(error('P306', '未登记资产：' + ref, 'assets'));
          }
        }
      }
    }

    const errors = issues.filter(function (it) { return it.level === 'error'; });
    return {
      ok: errors.length === 0,
      code: errors.length === 0 ? 'OK' : 'E_SELFCHECK',
      cards: CARDS.length,
      issues: issues
    };
  }

  function summary(id) {
    const card = internalCard(id);
    if (!card) return '';
    return card.name + ' · ' + card.id + ' · 允许 ' + card.allow.assets.length
      + ' 类资产 · 禁止 ' + card.ban.assets.length + ' 类资产 · 必带 '
      + card.traces.map(function (t) { return t.label; }).join(' / ');
  }

  return {
    CARD_IDS: CARD_IDS,
    TRACE_COUNT: TRACE_COUNT,
    CONTENT_KINDS: CONTENT_KINDS,
    EDGE_KINDS: EDGE_KINDS,
    PLOT_SIZE: PLOT_SIZE,
    ASSET_TRIS: ASSET_TRIS,
    cards: cards,
    cardOf: cardOf,
    classify: classify,
    check: check,
    samplePlot: samplePlot,
    plugin: plugin,
    selfCheck: selfCheck,
    budgetOf: budgetOf,
    summary: summary,
    format: summary
  };
});
