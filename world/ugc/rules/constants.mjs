// 规则常量：所有规则与校验器共享的唯一事实来源
export const PLOT_SIZE = 64;          // 地块边长（米）
export const PLOT_CELLS = 32;         // 32×32 格
export const CELL_M = 2;              // 每格 2 米
export const MARGIN = 2;              // 内容退线（米）
export const MAX_TRIS = 30000;
export const MAX_DRAWS = 12;
export const MAX_ITEMS = 200;
export const MAX_TILE = 8;

export const PALETTES = ['warm', 'cool', 'neutral', 'neon', 'mono'];
export const EDGE_SIDES = ['n', 'e', 's', 'w'];
export const EDGE_KINDS = ['road', 'wall', 'water', 'open'];
export const NEEDS_OFFSET = ['road', 'wall', 'water'];   // open 不需要 offset
export const CONTENT_KINDS = ['building', 'prop', 'road', 'surface', 'landmark'];
export const RENDER_MODES = ['isometric2d', 'topdown2d', 'three2two'];
export const KNOWN_SCHEMAS = ['flux.plot/1', 'flux.plot/1.1'];
export const OPPOSITE = { n: 's', s: 'n', e: 'w', w: 'e' };
export const SIDE_LABEL = { n: '北', e: '东', s: '南', w: '西' };

export const MAX_RING = 200;            // 地块年轮上限（M8-1，与 schema maxItems 一致）
export const MAX_RING_AUTHOR = 32;
export const MAX_RING_NOTE = 120;
export const MAX_RING_OP = 64;
export const RING_ACTIONS = ['create', 'place', 'remove', 'move', 'edit', 'submit', 'publish', 'import', 'clear'];

// 门 / 传送门地址（M8-2）：地块地址（可带房间）或世界 URI
export const DOOR_KINDS = ['door', 'portal'];
export const PLOT_ADDR_PATTERN = '^[a-z0-9-]+/p-[0-9]{4}(#[a-z0-9-]{1,24})?$';
export const WORLD_URI_PATTERN = '^[a-z][a-z0-9+.-]*://\\S+$';
export const MAX_DOOR_TO = 200;
export const MAX_ROOM_DOORS = 8;        // 单房间门数上限（与 plot-portal.js 一致）
// 世界 URI 只允许这些协议：禁 javascript:/data: 之类会变成页面注入的去向
export const SAFE_SCHEMES = ['flux', 'ugc', 'world', 'ipfs', 'ipns', 'ar', 'https', 'http'];

export const LEVEL = { ERROR: 'error', WARN: 'warn', INFO: 'info' };
