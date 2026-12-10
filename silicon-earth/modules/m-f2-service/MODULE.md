# m-f2-service · 服务与 API

对外只读接口。当前两份视图，都不写世界、不改输入数据：

## 区域视图 region_view.py

返回 JSON v1，包含 schema_version、day、seq 和 regions。它用于团结接入区域状态，世界快照封套另见 CONTRACTS/snapshot.schema.json。

运行：python modules/m-f2-service/src/region_view.py

成功时 stdout 是一份 UTF-8 JSON。时钟、事件与结算不一致时，返回 1 并在 stderr 说明原因。调用方等结算完成后再试。

## 当日视图 today.py（B5 · /today）

给客户端/外部一个「当天世界」的只读视图，摊平成一份可直接读的 JSON：

    {day, seq,
     regions:[{id,name,state,positivity}],
     events_today:[{id,type,text,region_id}],
     counts:{events,regions,growing,stalled},
     generated_from:{time_sha8,state_sha8}}

数据来源（全部只读）：time.json（day/seq）、events.jsonl（只取 day==今天 的行）、
state.json（九区 positivity/state）。today() 是纯函数：只读、无时间戳、同输入逐字节一致；
数据缺失/损坏时返回 {"error": "..."}，绝不抛栈。

运行：
    python modules/m-f2-service/src/today.py               # 打印 JSON（默认）
    python modules/m-f2-service/src/today.py --json        # 同上
    python modules/m-f2-service/src/today.py --serve --port 8765
        # 只读 HTTP：GET /today → 200 JSON（Cache-Control: no-store）；
        # 其余路径 404；非 GET 方法 405。绑定 127.0.0.1，只读、不落盘。

--root <dir> 可指定世界根目录（默认项目根；测试用临时副本）。

后续工作：客户端验证版本并读取区域视图；HTTP 暴露方式随部署方案确定（当前 today 自带最简只读服务）。

区域视图一致性验证（2026-12-10）：实际九区与天气导出通过。隔离副本中重复事件序号会拒绝导出，导出期间事件日志发生变化也会拒绝输出。
