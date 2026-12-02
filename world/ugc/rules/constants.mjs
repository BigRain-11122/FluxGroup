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

export const LEVEL = { ERROR: 'error', WARN: 'warn', INFO: 'info' };
