/**
 * D16 A1–A10 证据探针：只探测证据物是否存在/可机读，不把「探测成功」当「验收通过」。
 * 输出逐项 PASS / MISSING / NOT_ASSESSED，报告里的证据表直接引用本结果文件。
 */
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { IntegrationSuite, ROOT } from './lib/harness.mjs';

const suite = new IntegrationSuite('a1-a10-evidence', 'D16 A1–A10 证据探针');
const abs = (rel) => path.join(ROOT, rel);
const has = (rel) => fs.existsSync(abs(rel));
const RECEIPT = 'receipts/accept-first-street.json';
const EVENTS = '../../silicon-earth/modules/m-w2-clock/data/events.jsonl';
const PEOPLE = '../../silicon-earth/modules/m-p1-resident/data/people.json';
const MEMORY = '../../silicon-earth/modules/m-p1-resident/data/memory.json';
const TIME = '../../silicon-earth/modules/m-w2-clock/data/time.json';
const STATE = '../../silicon-earth/modules/m-w3-settle/data/state.json';

// A1 包自检退出码 0
if (has('build/win64/FluxStreet.exe')) {
  suite.assert('A1', '包自检退出码 0', () => {
    const r = spawnSync(abs('build/win64/FluxStreet.exe'), ['--selftest'], { cwd: ROOT, encoding: 'utf8', timeout: 120000 });
    return { ok: r.status === 0, evidence: { rc: r.status, outTail: ((r.stdout || '') + (r.stderr || '')).slice(-400) } };
  });
} else {
  suite.missing('A1', '包自检退出码 0', 'build/win64/FluxStreet.exe 不存在，无法取 selftest rc', { checked: ['world/ugc/build/win64/FluxStreet.exe'] });
}

// A2 只有一份真人存档
suite.missing('A2', '只有一份真人存档',
  'Windows 包与存档清单均不存在；module data 里的 day-573 数据不是真人存档',
  { checked: ['world/ugc/build/win64/saves', RECEIPT] });

// A3 外部工坊入口关闭
suite.missing('A3', '外部工坊入口关闭',
  '无 build/win64 配置与 meta.json.saveCount，workshop.enabled=false 只能见诸文档，无法机检',
  { checked: ['world/ugc/build/win64/meta.json', RECEIPT] });

// A4 随包内容 >=2 件可用
if (has('examples/pkg')) {
  suite.assert('A4', '随包内容 ≥2 件可用', () => {
    const pkgs = fs.readdirSync(abs('examples/pkg'), { withFileTypes: true }).filter(d => d.isDirectory()).map(d => d.name);
    return { ok: pkgs.length >= 2, evidence: { pkgs } };
  });
} else {
  suite.missing('A4', '随包内容 ≥2 件可用',
    'examples/pkg 不存在；samples/first-street 与 samples/repair-shop 是 art-sample，不是 flux.ugc-package/1',
    { checked: ['world/ugc/examples/pkg'], presentButNotEquivalent: ['samples/first-street/sample.json', 'samples/repair-shop/assets.json'] });
}

// A5 同一存档三次进入 + 三次回访
suite.missing('A5', '同一存档三次进入 + 三次回访',
  '缺会话脚本 tools/session.mjs、脚本输入与回执；module events.jsonl 是日流，不是三进三出会话记录',
  { checked: ['world/ugc/tools/session.mjs', 'scripts/three-visits.json', RECEIPT] });

// A6 三次分别 live/operate/create
suite.missing('A6', '三次分别体验 live / operate / create',
  '无会话回执与模式标记；events.jsonl 无 live/operate/create 字段',
  { checked: [EVENTS, RECEIPT] });

// A7 离线 world.tick 至少一批且与墙钟对得上
if (has(EVENTS)) {
  const text = fs.readFileSync(abs(EVENTS), 'utf8');
  const lines = text.split(/\r?\n/).filter(Boolean);
  const offline = lines.filter(l => /offline/i.test(l)).length;
  const lastDay = JSON.parse(lines[lines.length - 1] || '{}').day;
  const timeDoc = has(TIME) ? JSON.parse(fs.readFileSync(abs(TIME), 'utf8')) : null;
  suite.notAssessed('A7', '离线 world.tick 至少一批且与墙钟差对得上',
    `module data 有 ${lines.length} 条事件、末日 day=${lastDay}，但 offline 标记 ${offline} 条，缺墙钟对照与 tick 回执`,
    { eventsLines: lines.length, lastDay, offlineMarkers: offline, time: timeDoc, checked: [EVENTS, TIME] });
} else {
  suite.missing('A7', '离线 world.tick 至少一批且与墙钟差对得上', 'events.jsonl 不存在', { checked: [EVENTS] });
}

// A8 居民自主处置 + reason.chain 可追溯
if (has(MEMORY) && has(PEOPLE)) {
  const mem = fs.readFileSync(abs(MEMORY), 'utf8');
  const hits = (mem.match(/reason[._]?chain/gi) || []).length;
  suite.notAssessed('A8', '≥1 名居民自主处置且 reason.chain 可追溯',
    `memory.json/people.json 在盘，但 reason.chain 命中 ${hits}，且无针对同一动作的跨系统对照`,
    { peopleBytes: fs.statSync(abs(PEOPLE)).size, memoryBytes: mem.length, reasonChainHits: hits, checked: [PEOPLE, MEMORY, STATE] });
} else {
  suite.missing('A8', '≥1 名居民自主处置且 reason.chain 可追溯', '居民数据缺失', { checked: [PEOPLE, MEMORY] });
}

// A9 作品 需求→试用→回馈 + 带 reason 的拒绝样本
suite.missing('A9', '≥1 件作品走完需求→试用→回馈，另 ≥1 个拒绝样本带 reason',
  '无 works.json、无 adoption 回执、无 refused 样本；契约 schema 在盘但无运行时数据',
  { checked: ['works.json', 'contracts/adoption.schema.json', RECEIPT] });

// A10 第三次进入时 plan.json 由世界状态派生
const planCandidates = ['../../silicon-earth/PLAN.json', 'plan.json', 'receipts/plan.json'];
const planFound = planCandidates.filter(has);
if (planFound.length) {
  suite.notAssessed('A10', 'plan.json{who,next,why} 由世界状态派生',
    '找到名为 plan.json 的文件，但未证明它由第三次进入时的世界状态派生（无派生日志/回执）',
    { found: planFound });
} else {
  suite.missing('A10', 'plan.json{who,next,why} 由世界状态派生',
    '无第三次进入点的 plan.json 与派生来源记录', { checked: planCandidates });
}

suite.finish();
