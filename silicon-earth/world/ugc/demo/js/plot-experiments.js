/* plot-experiments.js — M34 A/B 埋点（门牌 / 校验返修两组实验开关 + 统计）
 *
 * 两组实验，一本旁路账：
 *   1. 门牌页（doorplate）：完整年轮 / 留言（control）vs 精简首屏（compact）。
 *      主指标 like，辅指标 message / open。
 *   2. 校验返修（rework）：一次列全部问题（control）vs 先给第一条（focus）。
 *      主指标 fail，辅指标 pass / manual。
 *
 * 分组是纯函数：hash32(实验 + '|' + 主体) % 10000 / 10000，主体 = 作者名。
 * 同一玩家跨刷新、跨机都落在同一组；split 默认 0.5，可注入以满足不同分流比。
 *
 * 账本只记曝光与转化：曝光按主体去重，转化按主体 + 指标去重（同人多次点赞只算一次）。
 * 实验账是旁路账：不写地块 JSON、不进导入导出、不新增 schema 字段；删掉本模块游戏照常运行。
 * 不碰 DOM、不读文件、不 require；浏览器挂 UGC.plotExperiments，Node 用 require 同源。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotExperiments = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const SCHEMA = 'flux.experiments/1';
  const KEY = 'ugc.exp.v1';
  const DEFAULT_SUBJECT = 'local-player';
  const MAX_SUBJECT = 64;
  const SPLIT_DEFAULT = 0.5;
  const BUCKETS = 10000;
  const MIN_SAMPLE = 40;
  const Z_CRIT = 1.96;
  const SRM_CRIT = 10.828;

  // 实验表：新增实验只需加一条，并把 id 同步进 KINDS（自检会双向点名）
  const EXPERIMENTS = [
    {
      id: 'doorplate',
      name: '门牌页信息密度',
      question: '完整年轮 / 留言，还是精简首屏？',
      primary: 'like',
      metrics: ['like', 'message', 'open'],
      control: 'control',
      variants: [
        { id: 'control', label: '完整', ringLimit: 8, bookLimit: 10 },
        { id: 'compact', label: '精简', ringLimit: 3, bookLimit: 5 }
      ]
    },
    {
      id: 'rework',
      name: '校验返修提示',
      question: '一次列全部问题，还是先给第一条？',
      primary: 'fail',
      metrics: ['fail', 'pass', 'manual'],
      control: 'control',
      variants: [
        { id: 'control', label: '全列', hint: 'list' },
        { id: 'focus', label: '先给第一条', hint: 'first' }
      ]
    }
  ];

  // 实验 id 清单：与 EXPERIMENTS 双向对齐，防「加了表忘了登记」
  const KINDS = ['doorplate', 'rework'];

  function isObj(v) { return !!v && typeof v === 'object' && !Array.isArray(v); }

  function trimTo(v, n) {
    if (typeof v !== 'string') return '';
    return v.trim().slice(0, n);
  }

  // 空主体回落到本地玩家；显式传入的空串由各接口判 E_SUBJECT
  function subjectOf(v) { return trimTo(v, MAX_SUBJECT) || DEFAULT_SUBJECT; }

  function hash32(str) {
    const s = typeof str === 'string' ? str : String(str);
    let h = 2166136261 >>> 0;
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    // 收尾雪崩：相邻编号的主体也能均匀散开
    h ^= h >>> 15;
    h = Math.imul(h, 2246822507) >>> 0;
    h ^= h >>> 13;
    h = Math.imul(h, 3266489909) >>> 0;
    h ^= h >>> 16;
    return h >>> 0;
  }

  function defOf(expId) {
    for (const d of EXPERIMENTS) if (d.id === expId) return d;
    return null;
  }

  function hasVariant(d, variantId) {
    if (!d || typeof variantId !== 'string' || !variantId) return false;
    for (const v of d.variants) if (v.id === variantId) return true;
    return false;
  }

  function hasMetric(d, metric) {
    if (!d || typeof metric !== 'string') return false;
    return d.metrics.indexOf(metric) >= 0;   // 原型链成员（constructor 等）不在数组里
  }

  function variantIds(expId) {
    const d = defOf(expId);
    return d ? d.variants.map(function (v) { return v.id; }) : [];
  }

  function labelOf(expId, variantId) {
    const d = defOf(expId);
    if (!d) return '';
    for (const v of d.variants) if (v.id === variantId) return v.label;
    return '';
  }

  // 只读快照：调用方改不到实验表
  function experimentOf(expId) {
    const d = defOf(expId);
    if (!d) return null;
    return {
      id: d.id,
      name: d.name,
      question: d.question,
      primary: d.primary,
      control: d.control,
      metrics: d.metrics.slice(),
      variants: d.variants.map(function (v) { return Object.assign({}, v); })
    };
  }

  function configOf(expId, variantId) {
    const d = defOf(expId);
    if (!d) return null;
    const vid = trimTo(variantId, 24) || d.control;
    for (const v of d.variants) {
      if (v.id !== vid) continue;
      const out = { experiment: d.id, id: v.id, label: v.label, primary: d.primary };
      if (typeof v.ringLimit === 'number') out.ringLimit = v.ringLimit;
      if (typeof v.bookLimit === 'number') out.bookLimit = v.bookLimit;
      if (typeof v.hint === 'string') out.hint = v.hint;
      return out;
    }
    return null;
  }

  function splitOf(v) {
    if (v === undefined || v === null || v === '') return SPLIT_DEFAULT;
    const n = typeof v === 'number' ? v : Number(v);
    if (!isFinite(n)) return SPLIT_DEFAULT;
    return Math.min(1, Math.max(0, n));
  }

  function bucketOf(subject, expId) {
    const d = defOf(expId);
    if (!d) return null;
    return (hash32(d.id + '|' + subjectOf(subject)) % BUCKETS) / BUCKETS;
  }

  /**
   * 纯分组：桶值 < split 进对照，否则进变体。
   * split=0 → 全变体，split=1 → 全对照；越界夹取。
   */
  function variantOf(subject, expId, opts) {
    const d = defOf(expId);
    if (!d) return null;
    const o = isObj(opts) ? opts : {};
    const b = (hash32(d.id + '|' + subjectOf(subject)) % BUCKETS) / BUCKETS;
    if (b < splitOf(o.split)) return d.control;
    for (const v of d.variants) if (v.id !== d.control) return v.id;
    return d.control;
  }

  function rateOf(count, n) {
    return n > 0 ? count / n : 0;
  }

  function round4(v) {
    return Math.round(v * 10000) / 10000;
  }

  // 双比例 z：返回 (变体率 - 对照率) / 合并标准误
  function zOf(n1, c1, n2, c2) {
    if (!(n1 > 0) || !(n2 > 0)) return 0;
    const p = (c1 + c2) / (n1 + n2);
    const se = Math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2));
    if (!(se > 0)) return 0;
    return round4((c2 / n2 - c1 / n1) / se);
  }

  // SRM：按 50/50 期望做卡方；样本不足不判
  function srmOf(n1, n2) {
    const total = n1 + n2;
    if (total < MIN_SAMPLE) return null;
    const e = total / 2;
    const chi2 = ((n1 - e) * (n1 - e)) / e + ((n2 - e) * (n2 - e)) / e;
    return { chi2: round4(chi2), threshold: SRM_CRIT, balanced: chi2 < SRM_CRIT };
  }

  function blankState() {
    return {
      schema: SCHEMA,
      enabled: { doorplate: true, rework: true },
      forced: {},
      exposed: {},   // 实验 → 变体 → 曝光人数
      seen: {},      // 实验 → 主体 → 变体（曝光去重）
      conv: {}       // 实验 → 变体 → 指标 → 主体 → 1
    };
  }

  function sanitizeInto(target, raw) {
    if (!isObj(raw)) return false;

    if (isObj(raw.enabled)) {
      for (const d of EXPERIMENTS) {
        const on = raw.enabled[d.id];
        if (typeof on === 'boolean') target.enabled[d.id] = on;
      }
    }

    if (isObj(raw.forced)) {
      for (const d of EXPERIMENTS) {
        const vid = trimTo(raw.forced[d.id], 24);
        if (vid && hasVariant(d, vid)) target.forced[d.id] = vid;
      }
    }

    if (isObj(raw.exposed)) {
      for (const d of EXPERIMENTS) {
        const src = isObj(raw.exposed[d.id]) ? raw.exposed[d.id] : null;
        if (!src) continue;
        const out = target.exposed[d.id] || (target.exposed[d.id] = {});
        for (const v of d.variants) {
          const n = Number(src[v.id]);
          if (isFinite(n) && n > 0) out[v.id] = Math.floor(n);
        }
      }
    }

    if (isObj(raw.seen)) {
      for (const d of EXPERIMENTS) {
        const src = isObj(raw.seen[d.id]) ? raw.seen[d.id] : null;
        if (!src) continue;
        const out = target.seen[d.id] || (target.seen[d.id] = {});
        for (const key of Object.keys(src)) {
          const sub = trimTo(key, MAX_SUBJECT);
          const vid = trimTo(src[key], 24);
          if (!sub || !hasVariant(d, vid)) continue;
          out[sub] = vid;
        }
      }
    }

    if (isObj(raw.conv)) {
      for (const d of EXPERIMENTS) {
        const src = isObj(raw.conv[d.id]) ? raw.conv[d.id] : null;
        if (!src) continue;
        for (const v of d.variants) {
          const byMetric = isObj(src[v.id]) ? src[v.id] : null;
          if (!byMetric) continue;
          for (const m of d.metrics) {
            const bySub = isObj(byMetric[m]) ? byMetric[m] : null;
            if (!bySub) continue;
            const expOut = target.conv[d.id] || (target.conv[d.id] = {});
            const vOut = expOut[v.id] || (expOut[v.id] = {});
            const mOut = vOut[m] || (vOut[m] = {});
            for (const key of Object.keys(bySub)) {
              const sub = trimTo(key, MAX_SUBJECT);
              if (!sub) continue;
              mOut[sub] = 1;
            }
          }
        }
      }
    }

    return true;
  }

  function createHub(opts) {
    const o = isObj(opts) ? opts : {};
    let state = blankState();

    function enabled(expId) {
      const d = defOf(expId);
      if (!d) return false;
      return state.enabled[d.id] !== false;
    }

    function setEnabled(expId, on) {
      const d = defOf(expId);
      if (!d) return { ok: false, code: 'E_EXPERIMENT' };
      state.enabled[d.id] = !!on;
      return {
        ok: true,
        code: state.enabled[d.id] ? 'ON' : 'OFF',
        experiment: d.id,
        enabled: state.enabled[d.id]
      };
    }

    function force(expId, variantId) {
      const d = defOf(expId);
      if (!d) return { ok: false, code: 'E_EXPERIMENT' };
      if (variantId === null || variantId === undefined || variantId === '') {
        delete state.forced[d.id];
        return { ok: true, code: 'CLEARED', experiment: d.id, forced: null };
      }
      const vid = trimTo(variantId, 24);
      if (!hasVariant(d, vid)) return { ok: false, code: 'E_VARIANT' };
      state.forced[d.id] = vid;
      return { ok: true, code: 'FORCED', experiment: d.id, forced: vid };
    }

    function variant(subject, expId) {
      const d = defOf(expId);
      if (!d || state.enabled[d.id] === false) return null;
      if (state.forced[d.id]) return state.forced[d.id];
      return variantOf(subject, d.id, { split: o.split });
    }

    function assign(subject, expId) {
      const d = defOf(expId);
      if (!d) return { ok: false, code: 'E_EXPERIMENT' };
      const s = trimTo(subject, MAX_SUBJECT);
      if (!s) return { ok: false, code: 'E_SUBJECT' };
      const forced = state.forced[d.id] || null;
      if (state.enabled[d.id] === false) {
        return {
          ok: true, code: 'DISABLED', experiment: d.id, subject: s,
          variant: null, bucket: bucketOf(s, d.id), forced: forced, enabled: false
        };
      }
      const v = forced || variantOf(s, d.id, { split: o.split });
      return {
        ok: true, code: forced ? 'FORCED' : 'ASSIGNED', experiment: d.id, subject: s,
        variant: v, bucket: bucketOf(s, d.id), forced: forced, enabled: true
      };
    }

    function expose(subject, expId) {
      const a = assign(subject, expId);
      if (!a.ok) return a;
      if (a.code === 'DISABLED') {
        return { ok: false, code: 'DISABLED', experiment: a.experiment, subject: a.subject };
      }
      const rows = state.seen[a.experiment] || (state.seen[a.experiment] = {});
      if (rows[a.subject]) {
        return {
          ok: true, code: 'REPEAT', experiment: a.experiment, subject: a.subject,
          variant: rows[a.subject], exposed: countOf(a.experiment, rows[a.subject])
        };
      }
      rows[a.subject] = a.variant;
      const counts = state.exposed[a.experiment] || (state.exposed[a.experiment] = {});
      counts[a.variant] = (counts[a.variant] || 0) + 1;
      return {
        ok: true, code: 'EXPOSED', experiment: a.experiment, subject: a.subject,
        variant: a.variant, exposed: counts[a.variant]
      };
    }

    function track(subject, expId, metric) {
      const d = defOf(expId);
      if (!d) return { ok: false, code: 'E_EXPERIMENT' };
      const s = trimTo(subject, MAX_SUBJECT);
      if (!s) return { ok: false, code: 'E_SUBJECT' };
      const m = trimTo(metric, 16);
      if (!hasMetric(d, m)) return { ok: false, code: 'E_METRIC' };
      if (state.enabled[d.id] === false) return { ok: false, code: 'DISABLED' };

      // 转化归属跟曝光一致；没曝光过的先补一笔曝光
      const seenMap = state.seen[d.id] || (state.seen[d.id] = {});
      let autoExposed = false;
      let v = seenMap[s];
      if (!v) {
        v = state.forced[d.id] || variantOf(s, d.id, { split: o.split });
        seenMap[s] = v;
        const counts = state.exposed[d.id] || (state.exposed[d.id] = {});
        counts[v] = (counts[v] || 0) + 1;
        autoExposed = true;
      }

      const byVariant = state.conv[d.id] || (state.conv[d.id] = {});
      const byMetric = byVariant[v] || (byVariant[v] = {});
      const bySub = byMetric[m] || (byMetric[m] = {});
      if (bySub[s]) {
        return {
          ok: true, code: 'REPEAT', experiment: d.id, variant: v, metric: m,
          subject: s, autoExposed: autoExposed
        };
      }
      bySub[s] = 1;
      return {
        ok: true, code: 'TRACKED', experiment: d.id, variant: v, metric: m,
        subject: s, autoExposed: autoExposed
      };
    }

    function countOf(expId, variantId) {
      const counts = state.exposed[expId] || {};
      const n = Number(counts[variantId]);
      return isFinite(n) && n > 0 ? Math.floor(n) : 0;
    }

    function stats(expId) {
      const d = defOf(expId);
      if (!d) return { ok: false, code: 'E_EXPERIMENT' };
      const counts = state.exposed[d.id] || {};
      const conv = state.conv[d.id] || {};

      const rows = d.variants.map(function (v) {
        const n = countOf(d.id, v.id);
        const metrics = {};
        for (const m of d.metrics) {
          const bySub = (conv[v.id] && conv[v.id][m]) || {};
          const c = Object.keys(bySub).length;
          metrics[m] = { count: c, rate: rateOf(c, n) };
        }
        return {
          id: v.id,
          label: v.label,
          exposed: n,
          metrics: metrics,
          rate: metrics[d.primary] ? metrics[d.primary].rate : 0
        };
      });

      let control = null;
      let treated = null;
      for (const r of rows) {
        if (r.id === d.control) control = r;
        else if (!treated) treated = r;
      }
      if (!control) control = rows[0];
      if (!treated) treated = rows[rows.length - 1];

      const total = rows.reduce(function (acc, r) { return acc + r.exposed; }, 0);
      const lift = control.rate > 0 ? treated.rate / control.rate : null;
      const z = zOf(control.exposed, control.metrics[d.primary].count,
        treated.exposed, treated.metrics[d.primary].count);
      const significant = Math.abs(z) >= Z_CRIT
        && control.exposed >= MIN_SAMPLE
        && treated.exposed >= MIN_SAMPLE;

      return {
        ok: true,
        code: 'OK',
        experiment: d.id,
        name: d.name,
        primary: d.primary,
        enabled: state.enabled[d.id] !== false,
        total: total,
        variants: rows,
        control: control,
        variant: treated,
        lift: lift === null ? null : round4(lift),
        z: z,
        significant: significant,
        srm: srmOf(control.exposed, treated.exposed)
      };
    }

    function panel() {
      return EXPERIMENTS.map(function (d) {
        const s = stats(d.id);
        return {
          id: d.id,
          name: d.name,
          question: d.question,
          primary: d.primary,
          enabled: s.enabled,
          total: s.total,
          rows: s.variants.map(function (r) {
            return {
              id: r.id,
              label: r.label,
              exposed: r.exposed,
              rate: round4(r.rate),
              primary: r.metrics[d.primary].count
            };
          }),
          lift: s.lift,
          z: s.z,
          significant: s.significant,
          srm: s.srm ? s.srm.balanced : null
        };
      });
    }

    function pct(rate) {
      return (Math.round(rate * 1000) / 10).toFixed(1) + '%';
    }

    function text(expId) {
      const s = stats(expId);
      if (!s.ok) return '未知实验：' + expId;
      const m = s.primary;
      const parts = s.variants.map(function (v) {
        return v.label + ' 曝光 ' + v.exposed + ' · ' + m + ' ' + v.metrics[m].count
          + '（' + pct(v.metrics[m].rate) + '）';
      });
      const lift = s.lift === null ? '对照零转化' : '提升 ' + s.lift + '×';
      const sig = s.significant ? '显著' : '样本不足';
      const split = s.srm ? (s.srm.balanced ? '分流正常' : '分流失衡') : '分流样本不足';
      return s.name + '［' + (s.enabled ? '开' : '关') + '］' + parts.join(' · ')
        + ' · ' + lift + ' · ' + sig + '（z=' + s.z + '，' + split + '）';
    }

    function dump() {
      return JSON.parse(JSON.stringify(state));
    }

    function restore(saved) {
      let raw = saved;
      if (typeof raw === 'string') {
        try { raw = JSON.parse(raw); } catch (e) { return { ok: false, code: 'E_SAVE' }; }
      }
      if (!isObj(raw)) return { ok: false, code: 'E_SAVE' };
      const fresh = blankState();
      sanitizeInto(fresh, raw);
      state = fresh;
      return { ok: true, code: 'RESTORED' };
    }

    function reset(expId) {
      if (expId === undefined || expId === null || expId === '') {
        const fresh = blankState();
        state = fresh;
        return { ok: true, code: 'RESET_ALL', experiments: EXPERIMENTS.map(function (d) { return d.id; }) };
      }
      const d = defOf(expId);
      if (!d) return { ok: false, code: 'E_EXPERIMENT' };
      delete state.forced[d.id];
      delete state.exposed[d.id];
      delete state.seen[d.id];
      delete state.conv[d.id];
      return { ok: true, code: 'RESET', experiment: d.id };
    }

    function snapshot() {
      return dump();
    }

    // 初始化：外部存档优先，坏存档不抛错
    if (o.saved) restore(o.saved);

    return {
      SCHEMA: SCHEMA,
      enabled: enabled,
      setEnabled: setEnabled,
      force: force,
      variant: variant,
      assign: assign,
      expose: expose,
      track: track,
      stats: stats,
      panel: panel,
      text: text,
      dump: dump,
      restore: restore,
      reset: reset,
      state: snapshot
    };
  }

  function issue(code, msg, at) {
    return { code: code, level: 'error', msg: msg, at: at };
  }

  function selfCheck() {
    const issues = [];
    const ids = [];

    if (!(SPLIT_DEFAULT > 0 && SPLIT_DEFAULT < 1)) issues.push(issue('X100', '默认分流比越界', 'split'));
    if (!(MIN_SAMPLE >= 30)) issues.push(issue('X100', '样本门槛过低', 'sample'));

    for (const d of EXPERIMENTS) {
      if (!d || typeof d.id !== 'string' || !d.id) {
        issues.push(issue('X101', '实验缺 id', 'table'));
        continue;
      }
      if (ids.indexOf(d.id) >= 0) issues.push(issue('X101', '实验 id 重复：' + d.id, 'table'));
      ids.push(d.id);

      if (!Array.isArray(d.variants) || d.variants.length < 2) {
        issues.push(issue('X102', '实验至少两个分支：' + d.id, 'variants'));
        continue;
      }

      const vids = [];
      for (const v of d.variants) {
        if (!v || typeof v.id !== 'string' || !v.id) {
          issues.push(issue('X102', '分支缺 id：' + d.id, 'variants'));
          continue;
        }
        if (vids.indexOf(v.id) >= 0) issues.push(issue('X102', '分支 id 重复：' + d.id + '/' + v.id, 'variants'));
        vids.push(v.id);
        if (typeof v.label !== 'string' || !v.label) {
          issues.push(issue('X102', '分支缺标签：' + d.id + '/' + v.id, 'variants'));
        }
      }
      if (vids.indexOf(d.control) < 0) {
        issues.push(issue('X102', '对照组不在分支表：' + d.id, 'variants'));
      }

      if (!Array.isArray(d.metrics) || d.metrics.length < 2) {
        issues.push(issue('X103', '指标表至少两项：' + d.id, 'metrics'));
      } else {
        const seen = [];
        for (const m of d.metrics) {
          if (typeof m !== 'string' || !m) issues.push(issue('X103', '指标名非法：' + d.id, 'metrics'));
          else if (seen.indexOf(m) >= 0) issues.push(issue('X103', '指标重复：' + d.id + '/' + m, 'metrics'));
          else seen.push(m);
        }
        if (seen.indexOf(d.primary) < 0) {
          issues.push(issue('X103', '主指标不在指标表：' + d.id, 'metrics'));
        }
      }
    }

    for (const k of KINDS) {
      if (ids.indexOf(k) < 0) issues.push(issue('X104', 'KINDS 多出实验：' + k, 'kinds'));
    }
    for (const id of ids) {
      if (KINDS.indexOf(id) < 0) issues.push(issue('X104', '实验未登记 KINDS：' + id, 'kinds'));
    }

    return {
      ok: issues.length === 0,
      code: issues.length === 0 ? 'OK' : 'E_EXPERIMENT_SELF',
      experiments: EXPERIMENTS.length,
      kinds: KINDS.length,
      issues: issues
    };
  }

  return {
    SCHEMA: SCHEMA,
    KEY: KEY,
    DEFAULT_SUBJECT: DEFAULT_SUBJECT,
    MAX_SUBJECT: MAX_SUBJECT,
    SPLIT_DEFAULT: SPLIT_DEFAULT,
    MIN_SAMPLE: MIN_SAMPLE,
    Z_CRIT: Z_CRIT,
    SRM_CRIT: SRM_CRIT,
    EXPERIMENTS: EXPERIMENTS,
    KINDS: KINDS,
    hash32: hash32,
    subjectOf: subjectOf,
    splitOf: splitOf,
    bucketOf: bucketOf,
    variantOf: variantOf,
    variantIds: variantIds,
    labelOf: labelOf,
    experimentOf: experimentOf,
    configOf: configOf,
    rateOf: rateOf,
    zOf: zOf,
    srmOf: srmOf,
    createHub: createHub,
    selfCheck: selfCheck
  };
});
