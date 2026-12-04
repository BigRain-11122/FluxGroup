/**
 * M35 首块计时器：从「进入」到「提交」的计时与漏斗（纯逻辑，UMD）
 *
 * 计时账是旁路账：只记毫秒时间戳，不写地块 JSON、不新增 schema 字段、不进导入导出。
 *
 * 四个里程碑：enter 进入 → place 放首件 → check 机检 → submit 提交。
 *
 * 口径：
 *  - 「首块」= 某个主体的第一次进入；同一主体之后的跑只记账，不进漏斗分母。
 *  - 同一里程碑重复标记幂等（REPEAT）；跳步允许，倒退不补（E_ORDER）。
 *  - 时钟回拨一律夹到上一个里程碑，负数不下发（clockBack 计数留痕）。
 *  - 刷新续跑：同一主体在时效（默认 2 小时）内再进入回 RESUMED，起点不变；超时封 abandoned。
 *  - 提交后：重复提交 / 继续放件回 IGNORED，不造幽灵样本。
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else {
    root.UGC = root.UGC || {};
    root.UGC.plotFirstTimer = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const SCHEMA = 'flux.first-timer/1';
  const STEPS = Object.freeze(['enter', 'place', 'check', 'submit']);
  const LABELS = Object.freeze({ enter: '进入', place: '放首件', check: '机检', submit: '提交' });
  const TARGET_MS = 3 * 60 * 1000;
  const DEFAULT_MAX = 20;
  const LIMIT_MAX = 200;
  const TTL_MS = 2 * 60 * 60 * 1000;
  const SUBJECT_MAX = 40;

  /* ── 纯工具 ─────────────────────────────────── */

  function num(v) {
    return (typeof v === 'number' && isFinite(v) && v >= 0) ? Math.floor(v) : null;
  }

  function subjectOf(v) {
    const s = typeof v === 'string' ? v.trim() : '';
    return (s ? s.slice(0, SUBJECT_MAX) : '') || 'local-player';
  }

  function stepOf(v) {
    return STEPS.indexOf(v);
  }

  function labelOf(v) {
    return LABELS[v] || '';
  }

  function format(ms) {
    const v = num(ms);
    if (v === null) return '—';
    const sec = Math.floor(v / 1000);
    if (sec < 60) return sec + 's';
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    if (m < 60) return s ? m + 'm ' + s + 's' : m + 'm';
    const h = Math.floor(m / 60);
    const mm = m % 60;
    return mm ? h + 'h ' + mm + 'm' : h + 'h';
  }

  function median(list) {
    const xs = (Array.isArray(list) ? list : [])
      .map(num)
      .filter(function (v) { return v !== null; })
      .sort(function (a, b) { return a - b; });
    const n = xs.length;
    if (!n) return null;
    const mid = Math.floor(n / 2);
    return n % 2 ? xs[mid] : (xs[mid - 1] + xs[mid]) / 2;
  }

  function mean(list) {
    const xs = (Array.isArray(list) ? list : [])
      .map(num)
      .filter(function (v) { return v !== null; });
    if (!xs.length) return null;
    let sum = 0;
    for (let i = 0; i < xs.length; i++) sum += xs[i];
    return Math.round(sum / xs.length);
  }

  function isSlow(ms) {
    const v = num(ms);
    return v !== null && v > TARGET_MS;
  }

  function clampMax(v) {
    const n = num(v);
    if (n === null || n < 1) return DEFAULT_MAX;
    return Math.min(n, LIMIT_MAX);
  }

  function clockOf(opts) {
    const src = opts && opts.now;
    return function () {
      let v = null;
      try { v = typeof src === 'function' ? src() : src; } catch (e) { v = null; }
      const t = num(v);
      return t === null ? Date.now() : t;
    };
  }

  /* ── 一跑的内部形状 ─────────────────────────── */

  function newRun(subject, at, plotId, first) {
    return {
      id: typeof plotId === 'string' ? plotId : '',
      subject: subject,
      startedAt: at,
      lastAt: at,
      marks: { enter: at },
      events: [{ step: 'enter', at: at, gap: 0 }],
      closed: null,
      first: !!first,
      clockBack: 0
    };
  }

  function lastStepOf(run) {
    return run && run.events.length ? run.events[run.events.length - 1].step : null;
  }

  function markRun(run, step, at, clock) {
    if (stepOf(step) < 0) return { ok: false, code: 'E_STEP', step: null };
    if (run.closed) return { ok: false, code: 'IGNORED', step: step };
    if (run.marks[step] !== undefined) {
      return { ok: true, code: 'REPEAT', step: step, at: run.marks[step], gap: null };
    }
    const last = lastStepOf(run);
    if (last && stepOf(step) < stepOf(last)) return { ok: false, code: 'E_ORDER', step: step };

    let t = num(at);
    if (t === null) t = clock();
    if (t < run.lastAt) { run.clockBack++; t = run.lastAt; }
    const gap = t - run.lastAt;
    run.marks[step] = t;
    run.events.push({ step: step, at: t, gap: gap });
    run.lastAt = t;
    if (step === 'submit') run.closed = 'submitted';
    return { ok: true, code: step === 'submit' ? 'SUBMITTED' : 'MARKED', step: step, at: t, gap: gap };
  }

  function elapsedOf(run, step) {
    if (!run || run.marks[step] === undefined) return null;
    return run.marks[step] - run.startedAt;
  }

  function prevAtOf(run, index) {
    for (let i = index - 1; i >= 0; i--) {
      if (run.marks[STEPS[i]] !== undefined) return run.marks[STEPS[i]];
    }
    return run.startedAt;
  }

  function timelineOf(run) {
    const out = [];
    for (let i = 0; i < STEPS.length; i++) {
      const step = STEPS[i];
      const at = run && run.marks[step] !== undefined ? run.marks[step] : null;
      out.push({
        step: step,
        label: labelOf(step),
        at: at,
        gap: at === null ? null : at - prevAtOf(run, i),
        elapsed: at === null ? null : at - run.startedAt
      });
    }
    return out;
  }

  function durationsOf(run) {
    return {
      place: elapsedOf(run, 'place'),
      check: elapsedOf(run, 'check'),
      submit: elapsedOf(run, 'submit'),
      placeToSubmit: (run && run.marks.place !== undefined && run.marks.submit !== undefined)
        ? run.marks.submit - run.marks.place
        : null
    };
  }

  function publicRun(run) {
    return {
      id: run.id,
      subject: run.subject,
      startedAt: run.startedAt,
      lastAt: run.lastAt,
      marks: Object.assign({}, run.marks),
      events: run.events.map(function (e) { return { step: e.step, at: e.at, gap: e.gap }; }),
      closed: run.closed,
      first: run.first,
      clockBack: run.clockBack
    };
  }

  function sanitizeRun(raw) {
    if (!raw || typeof raw !== 'object') return null;
    const startedAt = num(raw.startedAt);
    if (startedAt === null) return null;
    const subject = subjectOf(raw.subject);
    const src = raw.marks && typeof raw.marks === 'object' ? raw.marks : {};

    const marks = { enter: startedAt };
    let lastAt = startedAt;
    let clockBack = 0;
    for (let i = 1; i < STEPS.length; i++) {
      const step = STEPS[i];
      const v = num(src[step]);
      if (v === null) continue;
      let at = v;
      if (at < lastAt) { at = lastAt; clockBack++; }
      marks[step] = at;
      lastAt = at;
    }

    let closed = null;
    if (marks.submit !== undefined) closed = 'submitted';
    else if (raw.closed === 'abandoned') closed = 'abandoned';

    const events = [{ step: 'enter', at: startedAt, gap: 0 }];
    let prev = startedAt;
    for (let i = 1; i < STEPS.length; i++) {
      const step = STEPS[i];
      if (marks[step] === undefined) continue;
      events.push({ step: step, at: marks[step], gap: marks[step] - prev });
      prev = marks[step];
    }

    const savedBack = num(raw.clockBack);
    return {
      id: typeof raw.id === 'string' ? raw.id : '',
      subject: subject,
      startedAt: startedAt,
      lastAt: lastAt,
      marks: marks,
      events: events,
      closed: closed,
      first: raw.first === true,
      clockBack: savedBack === null ? clockBack : Math.max(savedBack, clockBack)
    };
  }

  function selfCheckTable() {
    const issues = [];
    if (STEPS.length !== 4) issues.push('STEPS');
    if (Object.keys(LABELS).length !== STEPS.length) issues.push('LABELS');
    STEPS.forEach(function (s) { if (!LABELS[s]) issues.push('LABEL:' + s); });
    if (!(TARGET_MS > 0)) issues.push('TARGET');
    return { ok: !issues.length, code: issues.length ? 'E_TABLE' : 'OK', steps: STEPS.length, issues: issues };
  }

  /* ── 单跑门面 ───────────────────────────────── */

  function createTimer(opts) {
    const o = opts || {};
    const clock = clockOf(o);
    const plotId = typeof o.id === 'string' ? o.id : '';
    let run = null;

    function restore(saved) {
      run = null;
      if (!saved || typeof saved !== 'object') return { ok: false, code: 'E_SAVED' };
      const raw = Array.isArray(saved.runs) ? saved.runs[0] : saved;
      run = sanitizeRun(raw);
      return { ok: !!run, code: run ? 'RESTORED' : 'E_SAVED' };
    }

    function enter(at) {
      if (run) return { ok: true, code: 'REPEAT', at: run.startedAt };
      let t = num(at);
      if (t === null) t = clock();
      run = newRun(subjectOf(o.subject), t, plotId, true);
      return { ok: true, code: 'STARTED', at: t };
    }

    function mark(step, at) {
      if (stepOf(step) < 0) return { ok: false, code: 'E_STEP', step: null };
      if (!run) return { ok: false, code: 'E_NO_RUN', step: step };
      return markRun(run, step, at, clock);
    }

    function summary() {
      const last = run ? lastStepOf(run) : null;
      const elapsed = run ? Math.max(0, run.lastAt - run.startedAt) : 0;
      return {
        ok: !!run,
        subject: run ? run.subject : subjectOf(o.subject),
        plotId: run ? run.id : plotId,
        startedAt: run ? run.startedAt : null,
        step: last,
        stepLabel: last ? labelOf(last) : '',
        elapsed: elapsed,
        slow: run ? isSlow(elapsed) : false,
        closed: run ? run.closed : null,
        clockBack: run ? run.clockBack : 0
      };
    }

    restore(o.saved);

    return {
      enter: enter,
      mark: mark,
      submit: function (at) { return mark('submit', at); },
      started: function () { return !!run; },
      finished: function () { return !!run && run.closed === 'submitted'; },
      get: function (step) {
        return run && run.marks[step] !== undefined ? run.marks[step] : null;
      },
      elapsed: function (step) { return elapsedOf(run, step); },
      span: function (from, to) {
        if (!run || run.marks[from] === undefined || run.marks[to] === undefined) return null;
        return run.marks[to] - run.marks[from];
      },
      timeline: function () { return timelineOf(run); },
      durations: function () { return durationsOf(run); },
      summary: summary,
      text: function () {
        const s = summary();
        if (!s.ok) return '还没有开始';
        return s.stepLabel + ' · ' + format(s.elapsed) + (s.closed ? ' · 已封账' : '');
      },
      dump: function () {
        return { schema: SCHEMA, runs: run ? [publicRun(run)] : [] };
      },
      state: function () {
        return { schema: SCHEMA, runs: run ? [publicRun(run)] : [] };
      },
      restore: restore,
      reset: function () { run = null; return { ok: true, code: 'RESET' }; }
    };
  }

  /* ── 多跑门面：漏斗 ─────────────────────────── */

  function createTimerKit(opts) {
    const o = opts || {};
    const clock = clockOf(o);
    const max = clampMax(o.max);
    const ttlNum = num(o.ttl);
    const ttl = ttlNum === null ? TTL_MS : ttlNum;
    let runs = [];

    function trim() {
      while (runs.length > max) runs.shift();
    }

    function restore(saved) {
      runs = [];
      let doc = saved;
      if (typeof doc === 'string') {
        try { doc = JSON.parse(doc); } catch (e) { doc = null; }
      }
      if (!doc || typeof doc !== 'object') return { ok: false, code: 'E_SAVED' };
      const list = Array.isArray(doc.runs) ? doc.runs : [];
      const seen = {};
      for (let i = 0; i < list.length; i++) {
        const run = sanitizeRun(list[i]);
        if (!run) continue;
        if (list[i] && list[i].first === undefined) run.first = !seen[run.subject];
        seen[run.subject] = true;
        runs.push(run);
      }
      trim();
      return { ok: true, code: 'RESTORED', count: runs.length };
    }

    function latestRun(subject) {
      for (let i = runs.length - 1; i >= 0; i--) {
        if (runs[i].subject === subject) return runs[i];
      }
      return null;
    }

    function openRun(subject) {
      for (let i = runs.length - 1; i >= 0; i--) {
        if (runs[i].subject === subject && !runs[i].closed) return runs[i];
      }
      return null;
    }

    function enter(subject, meta) {
      const s = subjectOf(subject);
      const at = clock();
      const cur = latestRun(s);
      if (cur && !cur.closed) {
        if (at - cur.lastAt <= ttl) return { ok: true, code: 'RESUMED', run: cur };
        cur.closed = 'abandoned';
      }
      const first = !runs.some(function (r) { return r.subject === s; });
      const run = newRun(s, at, meta && meta.plotId, first);
      runs.push(run);
      trim();
      return { ok: true, code: 'STARTED', run: run };
    }

    function mark(subject, step, at) {
      if (stepOf(step) < 0) return { ok: false, code: 'E_STEP', step: null };
      const run = latestRun(subjectOf(subject));
      if (!run) return { ok: false, code: 'E_NO_RUN', step: step };
      return markRun(run, step, at, clock);
    }

    function funnel() {
      const firsts = runs.filter(function (r) { return r.first; });
      const total = firsts.length;
      const counts = STEPS.map(function (step) {
        return firsts.filter(function (r) { return r.marks[step] !== undefined; }).length;
      });
      const rows = STEPS.map(function (step, i) {
        const count = counts[i];
        const prev = i === 0 ? total : counts[i - 1];
        return {
          step: step,
          label: labelOf(step),
          count: count,
          rate: total ? count / total : 0,
          fromPrev: prev ? count / prev : 0,
          dropped: i === 0 ? 0 : prev - count
        };
      });
      const done = firsts.filter(function (r) { return r.closed === 'submitted'; });
      const times = done.map(function (r) { return elapsedOf(r, 'submit'); })
        .filter(function (v) { return v !== null; });
      return {
        schema: SCHEMA,
        total: total,
        runs: runs.length,
        completed: done.length,
        abandoned: firsts.filter(function (r) { return r.closed === 'abandoned'; }).length,
        open: firsts.filter(function (r) { return !r.closed; }).length,
        rows: rows,
        median: median(times),
        mean: mean(times),
        fastest: times.length ? Math.min.apply(null, times) : null,
        slowest: times.length ? Math.max.apply(null, times) : null,
        slow: times.filter(isSlow).length,
        target: TARGET_MS
      };
    }

    restore(o.saved);

    return {
      schema: SCHEMA,
      enter: enter,
      mark: mark,
      submit: function (subject, at) { return mark(subject, 'submit', at); },
      runOf: function (subject) { return latestRun(subjectOf(subject)); },
      current: function (subject) { return openRun(subjectOf(subject)); },
      list: function () { return runs.map(publicRun); },
      funnel: funnel,
      text: function (subject) {
        const f = funnel();
        const bits = ['首块样本 ' + f.total, '完成 ' + f.completed];
        if (f.median !== null) bits.push('中位 ' + format(f.median));
        const head = bits.join(' · ');
        const run = subject ? openRun(subjectOf(subject)) : null;
        if (!run) return head;
        const live = Math.max(0, clock() - run.startedAt);
        return '当前 ' + format(live) + ' · ' + labelOf(lastStepOf(run)) + '｜' + head;
      },
      firstText: function () {
        const f = funnel();
        if (!f.completed) return '还没有完成的首块';
        return '完成 ' + f.completed + ' 块 · 中位 ' + format(f.median) + ' · 超 ' + format(TARGET_MS) + ' ' + f.slow + ' 块';
      },
      dump: function () { return { schema: SCHEMA, runs: runs.map(publicRun) }; },
      state: function () { return { schema: SCHEMA, runs: runs.map(publicRun) }; },
      restore: restore,
      reset: function () { runs = []; return { ok: true, code: 'RESET' }; },
      selfCheck: selfCheckTable
    };
  }

  return {
    SCHEMA: SCHEMA,
    STEPS: STEPS,
    LABELS: LABELS,
    TARGET_MS: TARGET_MS,
    TTL_MS: TTL_MS,
    DEFAULT_MAX: DEFAULT_MAX,
    LIMIT_MAX: LIMIT_MAX,
    stepOf: stepOf,
    labelOf: labelOf,
    format: format,
    median: median,
    mean: mean,
    isSlow: isSlow,
    subjectOf: subjectOf,
    createTimer: createTimer,
    createTimerKit: createTimerKit,
    selfCheck: selfCheckTable
  };
});
