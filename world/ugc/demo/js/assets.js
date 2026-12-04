(function (U) {
  // 资产库：等距 2D 的程序化占位件（未来可换成文生图精灵）
  U.assets = [
    // 地面
    { id: 'plaza-01', name: '广场', cat: '地面', w: 3, d: 3, h: 0, top: '#b3ab9d', left: '#a0968a', right: '#8b8176', tris: 400 },
    { id: 'grass-01', name: '草地', cat: '地面', w: 3, d: 3, h: 0, top: '#5f7a52', left: '#54704a', right: '#475f3e', tris: 60 },
    { id: 'water-01', name: '水面', cat: '地面', w: 3, d: 3, h: 0, top: '#3f6f86', left: '#376175', right: '#2f5466', tris: 120 },

    // 建筑
    { id: 'res-01',   name: '住宅', cat: '建筑', w: 2, d: 2, h: 3, top: '#e3d6c1', left: '#b9a888', right: '#8c7a60', tris: 600 },
    { id: 'res-02',   name: '联排宅', cat: '建筑', w: 2, d: 3, h: 2, top: '#dccdb6', left: '#b0a084', right: '#847460', tris: 550 },
    { id: 'shop-01',  name: '商店', cat: '建筑', w: 2, d: 3, h: 2, top: '#cdd8e4', left: '#a3b1c1', right: '#77879a', tris: 500 },
    { id: 'tower-01', name: '塔楼', cat: '建筑', w: 2, d: 2, h: 6, top: '#cfe0d8', left: '#a7bdb3', right: '#77897f', tris: 900 },

    // 道具
    { id: 'tree-01',  name: '树',   cat: '道具', w: 1, d: 1, h: 2, top: '#8fbf7a', left: '#6a9a58', right: '#4d7540', tris: 180 },
    { id: 'lamp-01',  name: '路灯', cat: '道具', w: 1, d: 1, h: 2, top: '#f4e6a8', left: '#cfc38c', right: '#9b9066', tris: 80 },
    { id: 'bench-01', name: '长椅', cat: '道具', w: 1, d: 1, h: 1, top: '#b98f5e', left: '#94714a', right: '#6f5537', tris: 90 },
    { id: 'sign-01',  name: '招牌', cat: '道具', w: 1, d: 1, h: 3, top: '#efcf3f', left: '#c9ab35', right: '#9b8228', tris: 70 },

    // 居民（生命层）：可以摆，但不会动——世界的"人味"来自他们
    { id: 'npc-res',    name: '居民',     cat: '居民', w: 1, d: 1, h: 1, top: '#e8c9a0', left: '#c9a780', right: '#9b7f60', tris: 120 },
    { id: 'npc-shop',   name: '店员',     cat: '居民', w: 1, d: 1, h: 1, top: '#f0d9b5', left: '#cfb894', right: '#a08e70', tris: 120 },
    { id: 'npc-bot',    name: '服务机器人', cat: '居民', w: 1, d: 1, h: 1, top: '#bcd7e0', left: '#9dbac4', right: '#76919a', tris: 120 },
    { id: 'npc-walker', name: '路人',     cat: '居民', w: 1, d: 1, h: 1, top: '#d6c7e0', left: '#b6a7c0', right: '#8a7d96', tris: 120 },

    // 家具（室内，M4）：8 类，覆盖四种剪影尺度
    { id: 'bed-01',     name: '床',     cat: '家具', w: 2, d: 1, h: 1, top: '#d8c7b0', left: '#b8a790', right: '#8a7c68', tris: 200 },
    { id: 'table-01',   name: '桌',     cat: '家具', w: 1, d: 1, h: 1, top: '#c9a878', left: '#a98a60', right: '#7d6544', tris: 150 },
    { id: 'chair-01',   name: '椅',     cat: '家具', w: 1, d: 1, h: 1, top: '#b08a5e', left: '#906f48', right: '#6a5234', tris: 100 },
    { id: 'cabinet-01', name: '柜',     cat: '家具', w: 1, d: 1, h: 2, top: '#a8835a', left: '#886646', right: '#634a32', tris: 180 },
    { id: 'shelf-01',   name: '书架',   cat: '家具', w: 1, d: 1, h: 3, top: '#9a7a52', left: '#7a5e3e', right: '#58442c', tris: 220 },
    { id: 'lamp-02',    name: '落地灯', cat: '家具', w: 1, d: 1, h: 3, top: '#f2e3a8', left: '#cbbd85', right: '#9a8f63', tris: 90 },
    { id: 'rug-01',     name: '地毯',   cat: '家具', w: 2, d: 2, h: 0, top: '#a86a6a', left: '#885254', right: '#683c3e', tris: 60 },
    { id: 'plant-01',   name: '绿植',   cat: '家具', w: 1, d: 1, h: 2, top: '#7fa86a', left: '#5f8a4e', right: '#456639', tris: 140 },
  ];

  // 无原型对象：查询 assetMap["constructor"] / "__proto__" 时直接 undefined，天然挡掉原型链注入
  U.assetMap = Object.create(null);
  for (const a of U.assets) {
    if (a.cat === '家具') a.place = ['indoor'];   // M4：家具只在房间里出现，地块由 A304 拦截
    U.assetMap[a.id] = a;
  }

  // 图片资产（文生图接入点）：可带 asset-pipeline 的资产护照
  U.addImageAsset = function (name, dataUrl, w, d, h, extra) {
    const ex = extra || {};
    const id = ex.id && /^[a-z0-9][a-z0-9-]{1,39}$/.test(ex.id) ? ex.id : 'img-' + Date.now().toString(36);
    const a = { id, name: name || '自定义', cat: '自定义', w: w || 2, d: d || 2, h: h == null ? 2 : h, img: dataUrl, tris: 200 };
    if (ex.passport) a.passport = ex.passport;
    U.assets.push(a);
    U.assetMap[id] = a;
    if (U.ui && U.ui.renderAssets) U.ui.renderAssets();
    return a;
  };

  U.categories = function () {
    const cats = [];
    for (const a of U.assets) if (!cats.includes(a.cat)) cats.push(a.cat);
    return cats;
  };
})(window.UGC);
