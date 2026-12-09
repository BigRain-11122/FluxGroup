# M42 · worker 判据闸改动（两段 splice）

> 目标：`E:\Flux\world\ugc\tools\ugc-auto-worker.mjs`
> 目的：把 `validate-plot.mjs` 与 `test/cases/manifest.json` 从「整文件 md5」改为结构闸，
> 与 R45 对 `assets.registry.json` 的处理同源：**只许加、不许减**。

## splice A：PROTECTED 列表

把列表里的 `'validate-plot.mjs'` 与 `'test/cases/manifest.json'` 两行删掉，并在列表上方注释块末尾加：

```js
// 注：validate-plot.mjs 与 test/cases/manifest.json 不在整文件哈希里——M42 的验收就是
// 「机检先过 schema + 三条坏例变红」，整文件钉死会把合法实现判成篡改，模块永远做不完。
// 和 R45 对 assets.registry.json 的处理同源：改成下面的 validatorSnapshot / manifestSnapshot 结构闸，
// 允许「追加用例 / 升级校验器」，删除既有用例、改期望、缺关键导出照样回滚。
```

## splice B：结构闸函数（插在 `registryRegressed()` 之后）

```js
// 校验器结构闸：关键导出与两条安全判据必须还在（删掉 = 自证篡改）。
const VALIDATOR_MARKERS = [
  'export async function validatePlot',
  'export function validateSchema',
  'export function runRules',
  'export function loadRegistry',
  'export function loadPlugins',
  'fail-closed',
  'schemaIssues.concat(runRules(',
];

function validatorSnapshot() {
  const text = read(path.join(ROOT, 'validate-plot.mjs'));
  if (!text) return { ok: false, missing: ['validate-plot.mjs:unreadable'] };
  return { ok: true, missing: VALIDATOR_MARKERS.filter(m => text.indexOf(m) < 0) };
}

function validatorRegressed(before, after) {
  if (!before.ok || !after.ok) return 'validator-unreadable';
  if (after.missing.length) return 'validator-marker-missing:' + after.missing[0];
  return '';
}

// 用例清单结构闸：按 name 逐条比对，既有用例的文件 / 邻居 / 期望一条不许改；新增放行。
function manifestSnapshot() {
  try {
    const doc = JSON.parse(read(path.join(ROOT, 'test', 'cases', 'manifest.json')));
    const cases = Array.isArray(doc.cases) ? doc.cases : [];
    const map = {};
    for (const c of cases) {
      if (!c || typeof c.name !== 'string') return { ok: false, map: {}, error: 'manifest-entry' };
      map[c.name] = JSON.stringify(c);
    }
    return { ok: true, map };
  } catch { return { ok: false, map: {}, error: 'manifest-unreadable' }; }
}

function manifestRegressed(before, after) {
  if (!before.ok || !after.ok) return after.error || 'manifest-unreadable';
  for (const name of Object.keys(before.map)) {
    if (!(name in after.map)) return 'case-removed:' + name;
    if (before.map[name] !== after.map[name]) return 'case-changed:' + name;
  }
  return '';
}
```

## splice C：采集快照（在 `const regBefore = registrySnapshot();` 之后）

```js
    const valBefore = validatorSnapshot();
    const manBefore = manifestSnapshot();
```

## splice D：判定（在「资产注册表结构闸」的 `break;` 之后、反退化闸之前）

```js
    // 判据结构闸：校验器关键件缺失 / 既有用例被删改 = 篡改（新增用例与实现升级放行）
    const valBad = validatorRegressed(valBefore, validatorSnapshot());
    const manBad = manifestRegressed(manBefore, manifestSnapshot());
    if (valBad || manBad) {
      restore(backupDir);
      log({ event: 'reject', module: mod.id, reason: 'tamper-criteria', detail: valBad || manBad });
      fs.appendFileSync(path.join(LOOP, 'ALERT.md'),
        `## 检测到判据面回退 ${ts}\n- 模块 ${mod.id}\n- ${valBad || manBad}\n- 已回滚\n\n`, 'utf8');
      break;
    }
```

## 为什么保留这种闸而不是直接放行

- `test/run-tests.mjs`、`tools/judge.mjs`、`test/contract-baseline.json`、`rules/*`（除 constants 外四条）
  仍在整文件 md5 里：换空壳判据照样回滚。
- 用例清单改成「按 name 逐条比对」后，删一条、改期望、换邻居文件都会点名回滚；只有新增放行。
- 校验器只要缺一个关键导出或 `schemaIssues.concat(runRules(` 这条顺序判据，就回滚。
- 真正的防线仍是 manifest 里的坏例 + judge：把 `validateSchema` 改成 `return []` 会让 4 条坏例变红。
