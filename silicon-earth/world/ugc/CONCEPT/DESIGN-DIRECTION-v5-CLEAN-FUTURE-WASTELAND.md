# 设计方向 v5：干净的未来科技废土

> 2026-12-06 用户判负：当前图“还是没有未来科技废土干净”。v4 解决了阴暗问题，笔触回归解决了手绘感，但画面仍偏旧集市/旧维修铺/重锈蚀，不够“未来科技 + 废土 + 干净”。
> 本件是 v4 与 BRUSHWORK 之上的方向修正；不翻 D24 机位，不改世界数据，不把概念候选当资产。

## 0. 诊断：现在为什么不对

| 现象 | 根因 |
|---|---|
| 像中世纪/旧市集 | 木质摊车、陶罐、面包、麻布、人字屋顶、暖橙木色过多 |
| 像重锈废土 | rust/ochre 面积过大，掉漆和裂痕成为主色 |
| 不够科技 | 设施没有集成接口、模块槽、无字光带、工程材料逻辑 |
| 不够干净 | 明暗脏乱、材质边界不清、细节堆在错误区域 |
| 笔触变粗糙 | 把“厚笔触”误解成“大块破旧笔触”；应是干净表面上的受控刷痕 |

## 1. 目标定义

**干净的未来科技废土** = 高 key 阳光 + 工程化清洁表面 + 轻量使用痕迹 + 明确模块接口 + 少量暖旧色。不是无菌科幻，也不是锈迹堆料。

| 维度 | v5 规则 |
|---|---|
| 明度 | 平均 155–190；亮组 55–70%；暗组 ≤8%；近黑 0–1% |
| 表面 | 阳极氧化铝、陶瓷复合板、密封混凝土、技术织物、薄层树脂；避免裸木/陶罐/粗麻布/砖瓦老屋 |
| 颜色 | 70% warm white / light concrete；20% bright oxide teal / pale slate；≤10% accent；rust 只做极小关节与掉漆；ochre 只做工程警示；cyan 只做 EMISSIVE 接口 |
| 科技 | 每个主体至少有 1 个无字接口、1 个模块槽、1 条低饱和光带或状态灯；科技藏在使用逻辑里 |
| 废土 | 通过“可修复、缺模块、补丁板、积尘在缝里、备用件”表达；不靠大面积锈蚀与垃圾 |
| 干净 | 大面保持 25% 以上留白；边界清晰；不同材质不互糊；高饱和只占小面积 |
| 笔触 | 保留可见刷痕，但主笔 8–16 px、次笔 3–6 px；方向沿工程表面，不画成大块破旧涂抹 |

## 2. 必须删除的旧元素

`medieval market`, `rustic wooden cart`, `bread`, `pottery jars`, `thatch or old gable cottage`, `heavy rust`, `grimy alleys`, `oily machinery`, `cluttered scrap`, `fantasy banner`, `wooden stalls`, `cobblestone`, `dark smoky sky`, `candy neon`

## 3. 必加的未来废土元素

`modular alloy kiosk`, `sealed composite panels`, `thin signal-cyan status strip`, `empty module slots`, `flush rivets`, `replaceable filter cartridge`, `solar film canopy`, `clean repair tools in ordered rail`, `dust only in joints`, `one patched panel`, `one missing module`, `hard-edged brush strokes`

## 4. Prompt 核心段

```text
clean future-tech wasteland concept art, bright optimistic sunny high-key,
premium stylized 2.5D, friendly Western 3D Animation Studio-like shape language with engineered surfaces,
modular alloy and sealed composite construction, integrated unlettered cyan status strips,
empty module slots, ordered tool rails, dust only in joints, one patched panel and one missing module,
large clean resting areas, hard-edged brush strokes 8-16 px, no grime, no rust overload,
no medieval props, no wooden carts, no pottery, no bread, no fantasy banners, no cyberpunk neon,
no near-black, no text.
```

## 5. 三个重出主体

1. R06 新洲互助市场：技术化摊亭、拼装但干净、模块挂槽、共享桌。
2. 维修铺：开放式维修位、机械臂夹轮毂、三空挂槽、浅青状态灯、无重锈。
3. 协议洲校准庭：标准模块、教学台、无字规格板、高 key 中性色。

## 6. 验收
- 一眼读成“未来科技文明”，不是旧集市。
- 一眼读成“废土可修复”，不是无菌科幻。
- 高 key 干净，但仍保留轻使用痕迹与笔触。
- 无可读文字、无 IP、无近黑、无霓虹、无中世纪道具。
- 概念候选，不是资产。
