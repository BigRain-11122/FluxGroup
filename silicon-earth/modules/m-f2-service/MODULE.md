# m-f2-service · 服务与 API

当前接口是只读区域视图。返回 JSON v1，包含 schema_version、day、seq 和 regions。它用于团结接入区域状态，世界快照封套另见 CONTRACTS/snapshot.schema.json。

运行：python modules/m-f2-service/src/region_view.py

成功时 stdout 是一份 UTF-8 JSON。时钟、事件与结算不一致时，返回 1 并在 stderr 说明原因。调用方等结算完成后再试。导出器不推进世界，不改动输入数据。

后续工作：客户端验证版本并读取区域视图。HTTP 暴露方式随部署方案确定。
