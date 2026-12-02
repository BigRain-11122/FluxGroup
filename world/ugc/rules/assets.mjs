// 资产规则（A）：引用必须来自注册表，且授权可追溯
// 同时校验 content 与 rooms[*].items（由 ctx.items 提供）
export default {
  id: 'assets',
  rules: [
    {
      code: 'A301',
      requires: 'registry',
      check(p, ctx) {
        const reg = ctx.registry;
        if (!reg) return [];
        const items = ctx.items || (p.content || []).map((c, i) => ({ item: c, path: `content[${i}]` }));
        const out = [];
        for (const { item: c, path } of items) {
          if (!c || !c.asset) continue;
          if (!reg.has(c.asset)) {
            out.push({
              code: 'A301',
              level: 'error',
              msg: `资产未登记：${c.asset}`,
              path: `${path}.asset`
            });
          }
        }
        return out;
      }
    },
    {
      code: 'A302',
      requires: 'registry',
      check(p, ctx) {
        const reg = ctx.registry;
        if (!reg) return [];
        const items = ctx.items || (p.content || []).map((c, i) => ({ item: c, path: `content[${i}]` }));
        const out = [];
        for (const { item: c, path } of items) {
          if (!c || !c.asset) continue;
          const a = reg.get(c.asset);
          if (!a) continue;
          if (Array.isArray(c.tiles) && Array.isArray(a.tiles)
            && (c.tiles[0] !== a.tiles[0] || c.tiles[1] !== a.tiles[1])) {
            out.push({
              code: 'A302',
              level: 'warn',
              msg: `${c.asset} 占格 ${c.tiles.join('×')} 与注册表 ${a.tiles.join('×')} 不一致`,
              path: `${path}.tiles`
            });
          }
          if (!a.license) {
            out.push({
              code: 'A303',
              level: 'warn',
              msg: `${c.asset} 缺少授权声明`,
              path: `${path}.asset`
            });
          }
        }
        return out;
      }
    },
    {
      code: 'A304',
      requires: 'registry',
      check(p, ctx) {
        const reg = ctx.registry;
        if (!reg) return [];
        const items = ctx.items || (p.content || []).map((c, i) => ({ item: c, path: `content[${i}]`, where: 'plot' }));
        const out = [];
        for (const { item: c, path, where } of items) {
          if (!c || !c.asset || where === 'room') continue;
          const a = reg.get(c.asset);
          if (!a || !Array.isArray(a.place) || !a.place.includes('indoor')) continue;
          out.push({
            code: 'A304',
            level: 'error',
            msg: `${c.asset} 是室内家具，应放进 rooms[*].items 而不是地块 content`,
            path: `${path}.asset`
          });
        }
        return out;
      }
    },
    {
      code: 'A305',
      requires: 'registry',
      check(p, ctx) {
        const reg = ctx.registry;
        if (!reg) return [];
        const items = ctx.items || [];
        const out = [];
        for (const { item: c, path, where } of items) {
          if (!c || !c.asset || where !== 'room') continue;
          const a = reg.get(c.asset);
          if (!a) continue;   // 未登记由 A301 报，避免重复
          if (!Array.isArray(a.place) || !a.place.includes('indoor'))
            out.push({
              code: 'A305',
              level: 'error',
              msg: `${c.asset} 不是室内资产，不能放进房间`,
              path: `${path}.asset`
            });
        }
        return out;
      }
    }
  ]
};
