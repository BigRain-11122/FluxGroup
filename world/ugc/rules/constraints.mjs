// 约束规则（C）：语义、边界、预算
// 注意：content 与 rooms[*].items 都要校验（flatten 后统一遍历）
import {
  PLOT_SIZE, MARGIN, MAX_TRIS, MAX_DRAWS, MAX_ITEMS, MAX_TILE,
  PALETTES, EDGE_KINDS, NEEDS_OFFSET, SIDE_LABEL, CONTENT_KINDS
} from './constants.mjs';

const E = (code, msg, path) => ({ code, level: 'error', msg, path });
const W = (code, msg, path) => ({ code, level: 'warn', msg, path });

// 统一取待校验项：地块 content + 各房间 items
function itemsOf(p, ctx) {
  if (ctx && Array.isArray(ctx.items)) return ctx.items;
  return (p.content || []).map((c, i) => ({ item: c, path: `content[${i}]`, where: 'plot' }));
}

const ROOM_MARGIN = 0.25;
const MAX_ROOMS = 4;
const MAX_ROOM_ITEMS = 300;

export default {
  id: 'constraints',
  rules: [
    {
      code: 'C101',
      check(p) {
        const out = [];
        for (const side of ['n', 'e', 's', 'w']) {
          for (const e of p.edges?.[side] || []) {
            if (!e || !EDGE_KINDS.includes(e.kind))
              out.push(E('C101', `${SIDE_LABEL[side]}边接口 kind 非法：${e && e.kind}`, `edges.${side}`));
          }
        }
        return out;
      }
    },
    {
      code: 'C102',
      check(p) {
        const out = [];
        for (const side of ['n', 'e', 's', 'w']) {
          for (const e of p.edges?.[side] || []) {
            if (!e || !NEEDS_OFFSET.includes(e.kind)) continue;
            if (!(typeof e.offset === 'number' && e.offset >= 0 && e.offset <= PLOT_SIZE))
              out.push(E('C102', `${SIDE_LABEL[side]}边 ${e.kind} 缺少合法 offset(0~${PLOT_SIZE})`, `edges.${side}`));
          }
        }
        return out;
      }
    },
    {
      code: 'C103',
      check(p) {
        const out = [];
        for (const side of ['n', 'e', 's', 'w']) {
          for (const e of p.edges?.[side] || []) {
            if (e && e.width != null && !(e.width > 0 && e.width <= PLOT_SIZE))
              out.push(E('C103', `${SIDE_LABEL[side]}边 width 非法：${e.width}`, `edges.${side}`));
          }
        }
        return out;
      }
    },
    {
      code: 'C104',
      check(p) {
        const b = p.budget || {};
        if (!Number.isInteger(b.tris) || b.tris < 0 || b.tris > MAX_TRIS)
          return [E('C104', `budget.tris 必须是 0~${MAX_TRIS} 的整数`, 'budget.tris')];
        return [];
      }
    },
    {
      code: 'C105',
      check(p) {
        const b = p.budget || {};
        if (!Number.isInteger(b.draws) || b.draws < 0 || b.draws > MAX_DRAWS)
          return [E('C105', `budget.draws 必须是 0~${MAX_DRAWS} 的整数`, 'budget.draws')];
        return [];
      }
    },
    {
      code: 'C106',
      check(p) {
        const c = p.content || [];
        if (c.length > MAX_ITEMS) return [E('C106', `content 超过 ${MAX_ITEMS} 项`, 'content')];
        return [];
      }
    },
    {
      code: 'C107',
      check(p, ctx) {
        const out = [];
        for (const { item: c, path, where, roomSize } of itemsOf(p, ctx)) {
          if (!c || c.kind === 'road' || c.kind === 'surface') continue;
          const pos = c.pos;
          if (!Array.isArray(pos) || pos.length !== 3 || !pos.every(Number.isFinite)) {
            out.push(E('C107', `${path} pos 必须是三个有限数`, `${path}.pos`));
            continue;
          }
          const [x, , z] = pos;
          let lo = MARGIN, hi = PLOT_SIZE - MARGIN;
          if (where === 'room') {
            const w = (roomSize && roomSize.w) || 8;
            const h = (roomSize && roomSize.h) || 8;
            lo = ROOM_MARGIN; hi = Math.min(w, h) - ROOM_MARGIN;
          }
          if (!(x >= lo && x <= hi && z >= lo && z <= hi))
            out.push(E('C107', `${path} 越界或压线（${x},${z}），需在 ${lo}~${hi}`, `${path}.pos`));
        }
        return out;
      }
    },
    {
      code: 'C108',
      check(p, ctx) {
        const out = [];
        for (const { item: c, path, where } of itemsOf(p, ctx)) {
          if (!c || !c.tiles) continue;
          const maxT = where === 'room' ? 4 : MAX_TILE;
          if (!Array.isArray(c.tiles) || c.tiles.length !== 2 || !c.tiles.every(n => Number.isInteger(n) && n >= 1 && n <= maxT))
            out.push(E('C108', `${path} tiles 必须是 1~${maxT} 的两个整数`, `${path}.tiles`));
        }
        return out;
      }
    },
    {
      code: 'C109',
      check(p) {
        const out = [];
        (p.content || []).forEach((c, i) => {
          if (!c || c.kind !== 'road') return;
          if (!Array.isArray(c.points) || c.points.length < 2) {
            out.push(E('C109', `content[${i}] 道路至少需要两个点`, `content[${i}].points`));
            return;
          }
          for (const pt of c.points) {
            const ok = Array.isArray(pt) && pt.length === 2 && pt[0] >= 0 && pt[0] <= PLOT_SIZE && pt[1] >= 0 && pt[1] <= PLOT_SIZE;
            if (!ok) { out.push(E('C109', `content[${i}] 道路点越界`, `content[${i}].points`)); break; }
          }
        });
        return out;
      }
    },
    {
      code: 'C110',
      check(p, ctx) {
        const out = [];
        for (const { item: c, path } of itemsOf(p, ctx)) {
          if (c && c.palette && !PALETTES.includes(c.palette))
            out.push(E('C110', `${path} palette 不在白名单`, `${path}.palette`));
        }
        return out;
      }
    },
    {
      code: 'C111',
      check(p) {
        const used = new Set();
        (p.content || []).forEach(c => { if (c && c.palette) used.add(c.palette); });
        if (used.size > 1) return [W('C111', `地块内出现 ${used.size} 种配色（${[...used].join('/')}），观感可能不统一`, 'content')];
        return [];
      }
    },
    {
      code: 'C112',
      check(p) {
        const n = (p.content || []).length;
        if (n < 3) return [W('C112', `内容过少（${n} 件），世界会很空`, 'content')];
        return [];
      }
    },
    {
      code: 'C113',
      check(p, ctx) {
        const out = [];
        for (const { item: c, path } of itemsOf(p, ctx)) {
          if (c && c.kind && !CONTENT_KINDS.includes(c.kind))
            out.push(E('C113', `${path} kind 不在白名单：${c.kind}`, `${path}.kind`));
        }
        return out;
      }
    },
    {
      code: 'C114',
      check(p) {
        const out = [];
        const rooms = p.rooms || {};
        (p.content || []).forEach((c, i) => {
          if (c && c.room && !rooms[c.room])
            out.push(E('C114', `content[${i}] 引用了不存在的房间：${c.room}`, `content[${i}].room`));
        });
        return out;
      }
    },
    {
      code: 'C115',
      check(p) {
        const out = [];
        for (const id of Object.keys(p.rooms || {})) {
          const r = p.rooms[id];
          if (!r || !r.size) continue;
          if (r.size.w !== 8 || r.size.h !== 8)
            out.push(W('C115', `房间 ${id} 尺寸 ${r.size.w}×${r.size.h}，M4 标准为 8×8`, `rooms.${id}.size`));
        }
        return out;
      }
    },
    {
      code: 'C116',
      check(p) {
        const out = [];
        const idSet = new Set();
        for (const rid of Object.keys(p.rooms || {})) {
          const room = p.rooms[rid] || {};
          const w = (room.size && room.size.w) || 8;
          const h = (room.size && room.size.h) || 8;
          for (const d of room.doors || []) {
            if (!d || typeof d.to !== 'string' || !/^[a-z0-9-]+\/p-\d{4}#[a-z0-9-]{1,24}$/.test(d.to))
              out.push(E('C116', `房间 ${rid} 门地址非法：${d && d.to}`, `rooms.${rid}.doors`));
            if (d && d.id) {
              const key = rid + '/' + d.id;
              if (idSet.has(key)) out.push(E('C116', `房间 ${rid} 门 id 重复：${d.id}`, `rooms.${rid}.doors`));
              idSet.add(key);
            }
            if (d && Array.isArray(d.pos)) {
              const [x, , z] = d.pos;
              const nearWall = x <= 0.5 || x >= w - 0.5 || z <= 0.5 || z >= h - 0.5;
              if (!nearWall) out.push(W('C116', `房间 ${rid} 门 ${d.id} 未贴墙`, `rooms.${rid}.doors`));
            }
          }
        }
        return out;
      }
    },
    {
      code: 'C117',
      check(p) {
        const out = [];
        (p.content || []).forEach((c, i) => {
          if (c && c.room) {
            const r = c.rot == null ? 0 : c.rot;
            if (![0, 90, 180, 270].includes(r))
              out.push(E('C117', `content[${i}] 带房间的建筑 rot 必须是 0/90/180/270（当前 ${r}）`, `content[${i}].rot`));
          }
        });
        return out;
      }
    },
    {
      code: 'C118',
      check(p) {
        const out = [];
        const rooms = p.rooms || {};
        const ids = Object.keys(rooms);
        if (ids.length > MAX_ROOMS) out.push(E('C118', `房间数 ${ids.length} 超过上限 ${MAX_ROOMS}`, 'rooms'));
        let total = 0;
        for (const id of ids) total += ((rooms[id] && rooms[id].items) || []).length;
        if (total > MAX_ROOM_ITEMS) out.push(E('C118', `房间内家具总数 ${total} 超过 ${MAX_ROOM_ITEMS}`, 'rooms'));
        return out;
      }
    }
  ]
};
