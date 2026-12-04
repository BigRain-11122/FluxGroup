// 结构规则（S）：只校验形状与类型，不判断语义
import { KNOWN_SCHEMAS, PLOT_SIZE, PALETTES, RENDER_MODES, EDGE_SIDES, MAX_RING, MAX_RING_AUTHOR, MAX_RING_NOTE, MAX_RING_OP, RING_ACTIONS } from './constants.mjs';

const E = (code, msg, path) => ({ code, level: 'error', msg, path });

export default {
  id: 'structural',
  rules: [
    {
      code: 'S001',
      check(p) {
        if (!p || typeof p !== 'object' || Array.isArray(p)) return [E('S001', '地块必须是 JSON 对象')];
        if (!KNOWN_SCHEMAS.includes(p.schema)) return [E('S001', `schema 不受支持：${String(p.schema)}（支持 ${KNOWN_SCHEMAS.join(' / ')}）`, 'schema')];
        return [];
      }
    },
    {
      code: 'S002',
      check(p) {
        if (typeof p.id !== 'string' || !/^[a-z0-9-]+\/p-\d{4}$/.test(p.id))
          return [E('S002', 'id 必须形如 <domain>/p-XXXX（domain 用小写字母数字连字符，序号 4 位）', 'id')];
        return [];
      }
    },
    {
      code: 'S003',
      check(p) {
        const out = [];
        if (!p.author || typeof p.author !== 'object' || Array.isArray(p.author)) {
          out.push(E('S003', '缺少 author 对象', 'author'));
        } else {
          if (typeof p.author.id !== 'string' || !p.author.id.trim()) out.push(E('S003', 'author.id 不能为空', 'author.id'));
          if (typeof p.author.name === 'string' && p.author.name.length > 32) out.push(E('S003', 'author.name 超过 32 字', 'author.name'));
        }
        return out;
      }
    },
    {
      code: 'S004',
      check(p) {
        if (!Number.isInteger(p.version) || p.version < 1) return [E('S004', 'version 必须是 ≥1 的整数', 'version')];
        return [];
      }
    },
    {
      code: 'S005',
      check(p) {
        if (!p.size || p.size.w !== PLOT_SIZE || p.size.h !== PLOT_SIZE)
          return [E('S005', `size 必须是 ${PLOT_SIZE}×${PLOT_SIZE}`, 'size')];
        return [];
      }
    },
    {
      code: 'S006',
      check(p) {
        if (!p.origin || !Number.isInteger(p.origin.x) || !Number.isInteger(p.origin.z)
          || p.origin.x % PLOT_SIZE !== 0 || p.origin.z % PLOT_SIZE !== 0)
          return [E('S006', `origin 必须是 ${PLOT_SIZE} 的整数倍`, 'origin')];
        return [];
      }
    },
    {
      code: 'S007',
      check(p) {
        if (!PALETTES.includes(p.palette)) return [E('S007', `palette 必须是 ${PALETTES.join(' / ')}`, 'palette')];
        return [];
      }
    },
    {
      code: 'S008',
      check(p) {
        if (!p.edges || typeof p.edges !== 'object' || Array.isArray(p.edges))
          return [E('S008', '缺少 edges 对象', 'edges')];
        const out = [];
        for (const k of EDGE_SIDES) if (!Array.isArray(p.edges[k])) out.push(E('S008', `edges.${k} 必须是数组`, `edges.${k}`));
        return out;
      }
    },
    {
      code: 'S009',
      check(p) {
        if (!Array.isArray(p.content)) return [E('S009', 'content 必须是数组', 'content')];
        return [];
      }
    },
    {
      code: 'S010',
      check(p) {
        if (p.render && !RENDER_MODES.includes(p.render.mode))
          return [E('S010', `render.mode 必须是 ${RENDER_MODES.join(' / ')}`, 'render.mode')];
        return [];
      }
    },
    {
      code: 'S011',
      check(p) {
        if (p.extensions !== undefined && (typeof p.extensions !== 'object' || p.extensions === null || Array.isArray(p.extensions)))
          return [E('S011', 'extensions 必须是对象（第三方扩展位）', 'extensions')];
        return [];
      }
    },
    {
      code: 'S012',
      check(p) {
        if (p.history === undefined) return [];
        if (!Array.isArray(p.history)) return [E('S012', 'history 必须是数组（地块年轮）', 'history')];
        const out = [];
        if (p.history.length > MAX_RING) out.push(E('S012', `history 最多 ${MAX_RING} 笔`, 'history'));
        let lastAt = -1;
        const ops = new Set();
        p.history.forEach(function (h, i) {
          const at = `history[${i}]`;
          if (!h || typeof h !== 'object' || Array.isArray(h)) {
            out.push(E('S012', '年轮条目必须是对象', at));
            return;
          }
          if (typeof h.author !== 'string' || !h.author.trim() || h.author.length > MAX_RING_AUTHOR)
            out.push(E('S012', `history.author 必须是 1..${MAX_RING_AUTHOR} 字的字符串`, at + '.author'));
          if (!Number.isInteger(h.at) || h.at < 0) {
            out.push(E('S012', 'history.at 必须是 ≥0 的整数时间戳', at + '.at'));
          } else {
            if (h.at < lastAt) out.push(E('S012', 'history.at 必须按落笔顺序单调不减', at + '.at'));
            lastAt = Math.max(lastAt, h.at);
          }
          if (typeof h.action !== 'string' || RING_ACTIONS.indexOf(h.action) < 0)
            out.push(E('S012', `history.action 不在枚举内：${String(h.action)}`, at + '.action'));
          if (h.note !== undefined && (typeof h.note !== 'string' || h.note.length > MAX_RING_NOTE))
            out.push(E('S012', `history.note 最多 ${MAX_RING_NOTE} 字`, at + '.note'));
          if (h.op !== undefined) {
            if (typeof h.op !== 'string' || h.op.length > MAX_RING_OP)
              out.push(E('S012', `history.op 最多 ${MAX_RING_OP} 字`, at + '.op'));
            else if (h.op) {
              if (ops.has(h.op)) out.push(E('S012', `history.op 不能重复：${h.op}`, at + '.op'));
              ops.add(h.op);
            }
          }
        });
        return out;
      }
    }
  ]
};
