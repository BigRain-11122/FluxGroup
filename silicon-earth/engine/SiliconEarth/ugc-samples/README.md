# UGC 样例包（契约参考实现）

> 契约：`../CONTRACTS/ugc-package.schema.json`（v1，D18）。校验：`python tools/ugc_package_check.py`（默认扫本目录全部 package.json）。
> 创作工具（小钢炮）导出的每个作品包 = 一个目录 + `package.json` + 资产（预制体/精灵/数据）。**包里不许有代码**；行为只走白名单组件与配置。

## 一个包长什么样
```
ugc-samples/<id>/
├── package.json     清单（契约 v1）：id/version/type/entry/deps/affects/sandbox/moderation
├── sandbox.txt      沙箱试跑证据（通过/失败、测试了什么）
└── assets/          入口资产及其依赖（导入引擎后路径=entry）
```

## 三态与采用
- `pending`（待审）→ `approved`（可被采用）/ `rejected`。采用前 `sandbox.passed` 必须为 true 且 `moderation.status=approved`。
- **采用不是客户端动作**：由世界权威记事件（采用者权限、版本、后果=`affects`），客户端只呈现"谁采用了什么、变了什么"。
- 运行时加载：Addressables（B27）落地前，用 StreamingAssets/AssetBundle 过渡；清单读取与校验已在 `engine/Assets/UGC/`。

## 样例：低算力维修扳手（`ugc-tool-wrench-001`）
对应 ROADMAP 首街第 4 步的参考案例：一位居民想维护一台只在低负荷时段能开的设备，创作者做出改进工具，试跑比较采用前后的交期与成本，由店主选择使用。

## 采用记录（`adoption.sample.json`）
> 契约：`../CONTRACTS/adoption.schema.json`（ugc-adoption v1，D18 / B27 step 1）。校验：`python tools/adoption_check.py`（默认扫本目录下以 `adoption` 开头的 json）。

- 一条采用记录 = **世界权威记的事件**，客户端只读：谁 `adopter`（kind∈resident/player/org + id）· 第几天 `day`（≥1）· 哪个区 `scope.region_id`（R01–R09）· 采用哪个包的哪个版本 `package_id`/`package_version` · 后果 `affects`（cost/lead_days/power）· 依据 `evidence`（沙箱证据路径）· 谁记的 `source`（≤64 字）；可选 `derived_from`（≤8 个包 id，署名/追溯）。
- 样例：居民 `P0202` 在 R02 第 1 天采用 `low-power-wrench-001@1.0.0`，`affects` 取自该包 `sandbox.txt` 的试跑差值（成本 −0.12 / 交期 −0.5 / 功耗 −0.3）。
- **跨检（防"采用未审包"）**：`package_id` 必须能在本目录某包的 `package.json` 里找到、`package_version` 与该清单 `version` 完全一致，且该包 `sandbox.passed=true` 且 `moderation.status=approved`；任一不满足 rc=1。
- 包清单可选字段 `region`（R01–R09，2026-12-04 加）：登记包适用的区，省略＝不限定区；采用记录的 `scope.region_id` 记的是实际生效的区，两者不是一回事。同样，可采用包的 `deps` 指向的已知包也必须可采用（`ugc_package_check` 跨检）。
- 负控自测：`python tools/adoption_check.py --selftest`、`python tools/ugc_package_check.py --selftest`（坏 api / 版本不一致 / 引用未审包 各判红，rc=0 才算自测通过）。
- 后续：本契约随 B27 进 `world.schema.json`（B26 契约评审）；在那之前先作为独立契约落地，字段与 D18 生命周期一一对应。
