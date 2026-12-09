# 第四批落实（2026-12-09 12:4x）

> 用户令："自己搞定 科学制定"。
> 科学排序原则：先做零产品风险的断言负控 → 再做产品可见性（附加光）→ 最后架构改造。

## 已完成并闭环（6 项）

| # | 项目 | 危害 | 修法 | 验证 |
|---|---|---|---|---|
| 32 | **性能基线 9/14 项恒真**（16:9 aspect 兜底：任何 16:9 请求都算过，即使模态列表为空） | 假绿：下游闸会把"配置检查"当性能达标 | 删兜底；无显示模式改 **SKIP**；verdict 改为 `CONFIG-ONLY` | 闭环 PASS |
| 33 | **E2E 确定性断言是自证**（两个同种子实例互比，Reseed 坏了也过） | 假绿 | 新增 `FORECAST_SEED_SENSITIVE` 负控：不同 seed 必须产生不同序列 | E2E 52→53 项全 PASS |
| 34 | **Simple 道具无附加光**（夜景路灯照不亮箱子/路障/招牌） | 产品可见性 | 加 `_ADDITIONAL_LIGHTS` + positionWS + 带距离/阴影衰减的光照循环 | shaderErr=0 |
| 35 | **Building 无附加光**（街区建筑夜景全黑） | 产品可见性 | 同上（含 `_SiWindowIntensity` 窗光共存） | shaderErr=0 |
| 36 | **Character 无附加光**（角色站在路灯下不变亮） | 产品可见性 | 同上 | shaderErr=0 |
| 37 | **Foliage 无附加光**（草树夜间不响应灯光） | 产品可见性 | 同上 | shaderErr=0 |

## 关键技术点

1. **附加光循环必须带衰减**：`add.color * add.distanceAttenuation * add.shadowAttenuation`，
   否则灯会均匀照亮整块表面（Ground 早期版本就是丢了这个）。
2. **Varyings 需要 positionWS**：Simple 原本没有，需补 `float3 positionWS : TEXCOORD4` 并在 Vert 赋值。
3. **断言负控才是真闸**：正向断言只能证明"同输入同输出"，负控才能证明"不同输入不同输出"。

## 最终闭环实测
```
cs=0  shaderErr=0
[SI-E2E] RUN=1/2/3  PASS=53 FAIL=0
[SIBATCH] FINAL verdict=PASS shaderErrors=0 passRuns=3
```

## 仍未做（诚实）

| 项 | 说明 |
|---|---|
| 双时钟统一（SiliconClock → SiliconChronos） | 需重构 SiliconWeatherSystem 驱动链 |
| asmdef 边界 | 改变程序集引用关系，需专门一轮 + 全量回归 |
| 描边像素等宽 | 需重写 Core 描边变换 + 双机位量测 |
| 色板抽 `SiliconPalette.hlsl` | 改 4 支默认值 + ΔE 量测 |
| Water/WaterSurface 附加光 | 水面已有高光/菲涅尔，附加光价值较低 |
| BuildPlayer 真构建验证 | 耗时长，需独立窗口 |
| 两套天气全局写入者仲裁 | 当前场景只挂 Bridge 无双写；需代码级仲裁 |
| Foliage 吃主光颜色 | 现在仍 `_BaseColor * ramp`，夜间草偏亮 |
| SiWaveSelfCheck 自证断言 | 上界由实现常量反推 |
