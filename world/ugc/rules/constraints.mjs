// 约束规则（C）：语义、边界、预算
// 注意：content 与 rooms[*].items 都要校验（flatten 后统一遍历）
import {
  PLOT_SIZE, MARGIN, MAX_TRIS, MAX_DRAWS, MAX_ITEMS, MAX_TILE,
  PALETTES, EDGE_KINDS, NEEDS_OFFSET, SIDE_LABEL, CONTENT_KINDS,
  DOOR_KINDS, PLOT_ADDR_PATTERN, WORLD_URI_PATTERN, MAX_DOOR_TO,
  MAX_ROOM_DOORS, SAFE_SCHEMES
} from './constants.mjs';

const E = (code, msg, path) => ({ code, level: 'error', msg, path });
const W = (code, msg, path) => ({ code, level: 'warn', msg, path });

const PLOT_ADDR_RE = new RegExp(PLOT_ADDR_PATTERN);
const WORLD_URI_RE = new RegExp(WORLD_URI_PATTERN, 'i');
const DOOR_ROOM_RE = /^[a-z0-9-]+\/p-[0-9]{4}#[a-z0-9-]{1,24}$/;

// 门地址分型：portal 允许地块地址（可带房间）或世界 URI；普通门必须落到具体房间
function portalTargetOk(v) {
  return typeof v === 'string' && v.length <= MAX_DOOR_TO
    && (WORLD_URI_RE.test(v) || PLOT_ADDR_RE.test(v));
}

function plotAddr(v) {
  if (typeof v !== 'string' || v.length > MAX_DOOR_TO) return null;
  const m = v.match(/^([a-z0-9-]+\/p-[0-9]{4})(?:#([a-z0-9-]{1,24}))?$/);
  return m ? { plotId: m[1], roomId: m[2] || null } : null;
}

// 世界 URI 的协议与地址：从路径里尽力还原地块/房间，用于自环与协议白名单判定
function worldParts(v) {
  if (typeof v !== 'string' || v.length > MAX_DOOR_TO) return null;
  const m = v.match(/^([a-z][a-z0-9+.-]*):\/\/(\S+)$/i);
  if (!m) return null;
  const scheme = m[1].toLowerCase();
  const rest = m[2];
  const pm = rest.match(/([a-z0-9-]+\/p-[0-9]{4})(?:\/([a-z0-9-]{1,24}))?/);
  let roomId = pm ? (pm[2] || null) : null;
  const hm = rest.match(/#([a-z0-9-]{1,24})$/);
  if (hm) roomId = hm[1];
  return { scheme: scheme, plotId: pm ? pm[1] : null, roomId: roomId };
}

// 统一取待校验项：地块 content + 各房间 items
function itemsOf(p, ctx) {
  if (ctx && Array.isArray(ctx.items)) return ctx.items;
  return (p.content || []).map((c, i) => ({ item: c, path: `content[${i}]`, where: 'plot' }));
}

const ROOM_MARGIN = 0.25;
const MAX_ROOMS = 4;
const MAX_ROOM_ITEMS = 300;
const DOOR_CLEAR = 0.75;   // 门洞两侧各 0.75m，合计 1.5m 通行带
const DOOR_DEPTH = 1;      // 门内侧 1m 净空，家具不得占

// 门贴在哪面墙：按到四边的距离取最近的一边
function doorSide(d, w, h) {
  const x = (d.pos && d.pos[0]) || 0;
  const z = (d.pos && d.pos[2]) || 0;
  const dists = [['w', x], ['e', w - x], ['n', z], ['s', h - z]];
  dists.sort((a, b) => a[1] - b[1]);
  return dists[0][0];
}

function doorZone(d, w, h) {
  const x = (d.pos && d.pos[0]) || 0;
  const z = (d.pos && d.pos[2]) || 0;
  const side = doorSide(d, w, h);
  if (side === 'w') return { x0: 0, x1: DOOR_DEPTH, z0: z - DOOR_CLEAR, z1: z + DOOR_CLEAR };
  if (side === 'e') return { x0: w - DOOR_DEPTH, x1: w, z0: z - DOOR_CLEAR, z1: z + DOOR_CLEAR };
  if (side === 'n') return { z0: 0, z1: DOOR_DEPTH, x0: x - DOOR_CLEAR, x1: x + DOOR_CLEAR };
  return { z0: h - DOOR_DEPTH, z1: h, x0: x - DOOR_CLEAR, x1: x + DOOR_CLEAR };
}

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
          let loX = MARGIN, hiX = PLOT_SIZE - MARGIN;
          let loZ = MARGIN, hiZ = PLOT_SIZE - MARGIN;
          if (where === 'room') {
            const w = (roomSize && roomSize.w) || 8;
            const h = (roomSize && roomSize.h) || 8;
            loX = ROOM_MARGIN; hiX = w - ROOM_MARGIN;
            loZ = ROOM_MARGIN; hiZ = h - ROOM_MARGIN;
          }
          if (!(x >= loX && x <= hiX && z >= loZ && z <= hiZ))
            out.push(E('C107', `${path} 越界或压线（${x},${z}），需在 x ${loX}~${hiX} / z ${loZ}~${hiZ}`, `${path}.pos`));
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
            if (!d) continue;
            if (d.kind !== undefined && DOOR_KINDS.indexOf(d.kind) < 0)
              out.push(E('C116', `房间 ${rid} 门 kind 非法：${d.kind}`, `rooms.${rid}.doors`));
            if (d.kind === 'portal') {
              // M8-2：传送门指向他地（地块地址，可带房间）或世界 URI
              if (!portalTargetOk(d.to))
                out.push(E('C116', `房间 ${rid} 传送门地址非法：${d.to}`, `rooms.${rid}.doors`));
            } else if (typeof d.to !== 'string' || !DOOR_ROOM_RE.test(d.to)) {
              out.push(E('C116', `房间 ${rid} 门地址非法：${d.to}`, `rooms.${rid}.doors`));
            }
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
    },
    {
      code: 'C119',
      check(p) {
        const out = [];
        for (const rid of Object.keys(p.rooms || {})) {
          const room = p.rooms[rid] || {};
          for (const d of room.doors || []) {
            if (!d || d.kind === 'portal') continue;   // M8 的世界门不受地块归属约束
            const want = `${p.id}#${rid}`;
            if (d.to !== want)
              out.push(E('C119', `房间 ${rid} 的门应返回所属地块 ${want}（当前 ${d.to}）`, `rooms.${rid}.doors`));
          }
        }
        return out;
      }
    },
    {
      code: 'C120',
      check(p) {
        const out = [];
        for (const rid of Object.keys(p.rooms || {})) {
          const room = p.rooms[rid] || {};
          const w = (room.size && room.size.w) || 8;
          const h = (room.size && room.size.h) || 8;
          const boxes = [];
          (room.items || []).forEach((c, i) => {
            if (!c || !Array.isArray(c.pos)) return;
            const t = Array.isArray(c.tiles) && c.tiles.length === 2 ? c.tiles : [1, 1];
            const x = c.pos[0], z = c.pos[2];
            if (!(x >= 0 && z >= 0 && x + t[0] <= w + ROOM_MARGIN && z + t[1] <= h + ROOM_MARGIN)) {
              out.push(E('C120', `房间 ${rid} 家具 ${i} 超出 ${w}×${h} 内墙（${x},${z} + ${t.join('×')}）`, `rooms.${rid}.items[${i}].pos`));
            }
            boxes.push({ i, x, z, w: t[0], h: t[1] });
          });
          for (let a = 0; a < boxes.length; a++) {
            for (let b = a + 1; b < boxes.length; b++) {
              const A = boxes[a], B = boxes[b];
              const apart = A.x + A.w <= B.x + 1e-9 || B.x + B.w <= A.x + 1e-9
                || A.z + A.h <= B.z + 1e-9 || B.z + B.h <= A.z + 1e-9;
              if (!apart) out.push(E('C120', `房间 ${rid} 家具 ${A.i} 与 ${B.i} 重叠`, `rooms.${rid}.items[${A.i}]`));
            }
          }
        }
        return out;
      }
    },
    {
      code: 'C121',
      check(p) {
        const out = [];
        for (const rid of Object.keys(p.rooms || {})) {
          const room = p.rooms[rid] || {};
          (room.items || []).forEach((c, i) => {
            if (c && c.kind !== 'prop')
              out.push(E('C121', `房间 ${rid} 的第 ${i + 1} 件必须是家具（kind=prop），当前 ${c.kind}`, `rooms.${rid}.items[${i}].kind`));
          });
        }
        return out;
      }
    },
    {
      code: 'C122',
      check(p) {
        const out = [];
        for (const rid of Object.keys(p.rooms || {})) {
          const room = p.rooms[rid] || {};
          const w = (room.size && room.size.w) || 8;
          const h = (room.size && room.size.h) || 8;
          const zones = (room.doors || [])
            .filter(d => d && Array.isArray(d.pos) && d.pos.length === 3 && d.pos.every(Number.isFinite))
            .map(d => doorZone(d, w, h));
          if (!zones.length) continue;
          (room.items || []).forEach((c, i) => {
            if (!c || !Array.isArray(c.pos) || c.pos.length !== 3) return;
            const t = Array.isArray(c.tiles) && c.tiles.length === 2 ? c.tiles : [1, 1];
            const x0 = c.pos[0], z0 = c.pos[2], x1 = x0 + t[0], z1 = z0 + t[1];
            const hit = zones.some(z => x0 < z.x1 - 1e-9 && z.x0 < x1 - 1e-9
              && z0 < z.z1 - 1e-9 && z.z0 < z1 - 1e-9);
            if (hit)
              out.push(E('C122', `房间 ${rid} 家具 ${i} 挡住了门（门口需留 ${DOOR_DEPTH}m 净空）`, `rooms.${rid}.items[${i}].pos`));
          });
        }
        return out;
      }
    },
    {
      code: 'C123',
      check(p) {
        const out = [];
        for (const rid of Object.keys(p.rooms || {})) {
          const room = p.rooms[rid] || {};
          if (!Array.isArray(room.doors) || !room.doors.length)
            out.push(W('C123', `房间 ${rid} 没有门，进得去出不来`, `rooms.${rid}.doors`));
        }
        return out;
      }
    },
    {
      code: 'C124',
      check(p) {
        const out = [];
        for (const rid of Object.keys(p.rooms || {})) {
          const room = p.rooms[rid] || {};
          for (const d of room.doors || []) {
            if (!d || d.kind !== 'portal') continue;
            const t = plotAddr(d.to);
            const w = t ? null : worldParts(d.to);
            const dest = t || w;
            if (dest && dest.plotId === p.id && dest.roomId === rid)
              out.push(E('C124', `房间 ${rid} 的传送门指向自身：${d.to}`, `rooms.${rid}.doors`));
          }
        }
        return out;
      }
    },
    {
      code: 'C125',
      check(p) {
        const out = [];
        for (const rid of Object.keys(p.rooms || {})) {
          const room = p.rooms[rid] || {};
          for (const d of room.doors || []) {
            if (!d || d.kind !== 'portal') continue;
            if (plotAddr(d.to)) continue;
            const w = worldParts(d.to);
            if (w && SAFE_SCHEMES.indexOf(w.scheme) < 0)
              out.push(E('C125', `房间 ${rid} 的传送门协议不在白名单：${w.scheme}://（仅 ${SAFE_SCHEMES.join('/')}）`, `rooms.${rid}.doors`));
          }
        }
        return out;
      }
    },
    {
      code: 'C126',
      check(p) {
        const out = [];
        for (const rid of Object.keys(p.rooms || {})) {
          const room = p.rooms[rid] || {};
          const n = Array.isArray(room.doors) ? room.doors.length : 0;
          if (n > MAX_ROOM_DOORS)
            out.push(W('C126', `房间 ${rid} 有 ${n} 个门，超过上限 ${MAX_ROOM_DOORS}`, `rooms.${rid}.doors`));
        }
        return out;
      }
    }
  ]
};
