# M42 · validate-plot.mjs 插入件（R50 备份）

> 目标文件：`E:\Flux\world\ugc\validate-plot.mjs`
> 本文件是**插入件**：原文件在 worker 回滚后仍是旧版，按下面三段 splice 即可得到 R50 的版本。
> 与 R-20261203-1600 归档时的根目录文件逐字节同源（代码部分）。

## splice 1：头部注释补一行

在文件头注释块（`规则插件在 ./rules/*.mjs ...` 之后）加：

```js
 * M42：先过 plot.schema.json 的子集校验（required / additionalProperties / enum / maximum），再跑规则插件。
```

## splice 2：PLUGIN_FILES 之后

```js
const SCHEMA_FILE = path.join(__dirname, 'plot.schema.json');
// schema 子集只认这四个关键字：它们拦的是「形状不对」而不是「设计不好」，语义留给规则插件。
const SCHEMA_CODES = { required: 'S100', additionalProperties: 'S101', enum: 'S102', maximum: 'S103' };
let schemaCache = null;
```

## splice 3：`loadPlugins()` 之后、`flattenItems()` 之前，整段插入

```js
/** 读 schema：BOM 与超大体量同注册表口径，结构不合理就抛（fail-closed）。 */
export function loadSchema(file) {
  const f = file || SCHEMA_FILE;
  const raw = fs.readFileSync(f, 'utf8');
  if (raw.length > 512 * 1024) throw new Error('plot.schema.json 超过 512KB，拒绝加载');
  const text = raw.charCodeAt(0) === 0xFEFF ? raw.slice(1) : raw;
  const doc = JSON.parse(text);
  if (!doc || typeof doc !== 'object' || Array.isArray(doc) || doc.type !== 'object'
    || !doc.properties || typeof doc.properties !== 'object') {
    throw new Error('plot.schema.json 结构不可用：拒绝机检（fail-closed）');
  }
  return doc;
}

// 默认 schema 只读一次盘：机检是热路径（stability 一轮 50 次调用），每次 re-read 没有必要。
function defaultSchema() {
  if (!schemaCache) schemaCache = loadSchema();
  return schemaCache;
}

function sameJson(a, b) {
  if (a === b) return true;
  if (a === null || b === null || typeof a !== 'object' || typeof b !== 'object') return false;
  try { return JSON.stringify(a) === JSON.stringify(b); } catch { return false; }
}

function shortValue(v) {
  try {
    const s = typeof v === 'string' ? v : JSON.stringify(v);
    const out = s === undefined ? String(v) : s;
    return out.length > 40 ? out.slice(0, 40) + '…' : out;
  } catch { return String(v); }
}

/**
 * schema 子集校验（draft-07 的 required / additionalProperties / enum / maximum 四个关键字）。
 *
 * 为什么是子集而不是全量：本项目的判据面是「零依赖、可直读、可复用」，
 * 全量 JSON-Schema 引擎会引入依赖与版本差异，而真正会把地块搞坏的就是这四类。
 * 未覆盖的 type / minimum / pattern / const 仍由 rules/structural.mjs 与 constraints 负责，
 * 所以不会出现「schema 放过、规则也放过」的空档。
 *
 * 契约：**永不抛异常**。机检是外部输入的第一道闸（robustness 用例），
 * 校验器自己崩掉等于白屏；坏数据只会少报，不会中断整份校验。
 */
export function validateSchema(plot, schema) {
  const issues = [];
  const root = schema && typeof schema === 'object' && !Array.isArray(schema) ? schema : null;
  if (!root) return issues;
  const defs = (root.definitions && typeof root.definitions === 'object' && !Array.isArray(root.definitions))
    ? root.definitions : {};
  const push = (keyword, msg, p) => {
    const code = SCHEMA_CODES[keyword];
    if (!code) return;
    issues.push({ code, level: 'error', msg, path: p });
  };
  const label = (p) => (p ? p : '根');

  const walk = (value, node, p, depth) => {
    if (!node || typeof node !== 'object' || Array.isArray(node) || depth > 32) return;

    // $ref 只认同文档定义（#/definitions/xxx），认不出就不外扩——宁可少报也不猜。
    if (typeof node.$ref === 'string') {
      const ref = node.$ref;
      if (ref.indexOf('#/definitions/') === 0) {
        const name = ref.slice('#/definitions/'.length);
        if (Object.prototype.hasOwnProperty.call(defs, name)) walk(value, defs[name], p, depth + 1);
      }
      return;
    }

    const isObj = value !== null && typeof value === 'object' && !Array.isArray(value);
    const props = (node.properties && typeof node.properties === 'object' && !Array.isArray(node.properties))
      ? node.properties : null;

    if (isObj) {
      if (Array.isArray(node.required)) {
        for (const key of node.required) {
          if (typeof key !== 'string') continue;
          if (!Object.prototype.hasOwnProperty.call(value, key) || value[key] === undefined) {
            push('required', `缺少必填字段 ${key}`, p ? p + '.' + key : key);
          }
        }
      }
      const ap = node.additionalProperties;
      const extras = [];
      if (ap === false || (ap && typeof ap === 'object' && !Array.isArray(ap))) {
        for (const key of Object.keys(value)) {
          if (props && Object.prototype.hasOwnProperty.call(props, key)) continue;
          extras.push(key);
        }
      }
      if (ap === false) {
        for (const key of extras) push('additionalProperties', `不允许的字段 ${key}`, p ? p + '.' + key : key);
      } else if (ap && typeof ap === 'object' && !Array.isArray(ap)) {
        // additionalProperties 写成 schema 的形态（如 rooms：key=roomId），逐个按该 schema 往下走
        for (const key of extras) walk(value[key], ap, p ? p + '.' + key : key, depth + 1);
      }
      if (props) {
        for (const key of Object.keys(props)) {
          if (Object.prototype.hasOwnProperty.call(value, key) && value[key] !== undefined) {
            walk(value[key], props[key], p ? p + '.' + key : key, depth + 1);
          }
        }
      }
    } else if (Array.isArray(value) && node.items && typeof node.items === 'object' && !Array.isArray(node.items)) {
      for (let i = 0; i < value.length; i++) walk(value[i], node.items, p + '[' + i + ']', depth + 1);
    }

    if (Array.isArray(node.enum)) {
      let hit = false;
      for (const opt of node.enum) { if (sameJson(opt, value)) { hit = true; break; } }
      if (!hit) push('enum', `${label(p)} 取值不在枚举内：${shortValue(value)}`, p);
    }

    if (typeof node.maximum === 'number' && typeof value === 'number' && Number.isFinite(value) && value > node.maximum) {
      push('maximum', `${label(p)} 超过上限 ${node.maximum}（当前 ${value}）`, p);
    }
  };

  try {
    walk(plot, root, '', 0);
  } catch {
    // 校验器自身不许把机检搞崩：坏数据只会少报，不会抛（robustness 契约）
  }
  return issues;
}
```

## splice 4：`validatePlot()` 整体替换

```js
/**
 * 校验一块地。
 * opts: { registry?: Map, neighbor?: plot, plugins?: [], schema?: object|null }
 *   schema 缺省读 plot.schema.json；显式传 null 才跳过 schema 前置（只跑规则）。
 */
export async function validatePlot(plot, opts = {}) {
  const plugins = opts.plugins || await loadPlugins();
  const registry = Object.prototype.hasOwnProperty.call(opts, 'registry') ? opts.registry : loadRegistry();
  // 安全正典 §2-#8：注册表缺失时资产规则会整体变成空操作（fail-open），等于把判据关掉。
  if (!registry || typeof registry.size !== 'number' || registry.size === 0) {
    throw new Error('资产注册表缺失或为空：拒绝机检（fail-closed）');
  }
  // M42：先过 schema 子集，再跑规则插件；schema 读不到同样 fail-closed。
  const schema = Object.prototype.hasOwnProperty.call(opts, 'schema') ? opts.schema : defaultSchema();
  const schemaIssues = schema ? validateSchema(plot, schema) : [];
  const ctx = {
    registry,
    schema,
    neighbor: opts.neighbor || null,
    items: flattenItems(plot || {}),
  };
  // schema 问题在前、规则问题在后：排障时先看到「形状不对」，再看到「设计不合规」。
  const issues = schemaIssues.concat(runRules(plot, ctx, plugins));
  const errors = issues.filter(i => i.level === 'error');
  const warns = issues.filter(i => i.level === 'warn');
  const infos = issues.filter(i => i.level === 'info');
  return {
    ok: errors.length === 0,
    plotId: (plot && plot.id) || '(无 id)',
    issues, errors, warns, infos
  };
}
```
