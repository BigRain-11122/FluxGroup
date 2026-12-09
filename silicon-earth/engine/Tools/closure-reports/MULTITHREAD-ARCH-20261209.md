# CPU 多线程架构基线（2026-12-09）

CEO 令：「现在大家都是 CPU 多线程，技术架构底层都要给我弄好，不要只用一个核，其他围观」。
本文是**技术底座契约**，不是优化建议。任何新增生成类系统（地形/植被/寻路/流送/差分）必须按本文分层。

---

## 一、实测事实（本机 32 逻辑核）

| 项目 | 结果 |
|---|---|
| 逻辑核 / 物理核可用度 | 32 逻辑核，`maxDeg=16`（留 1 核给主线程与系统，封顶 16） |
| 地形块纯数据计算（5×5=25 块） | 串行 **817ms** → 并行 **67ms** = **12.19×** |
| 同项复测（首跑） | 816ms → 79ms = **10.33×** |
| 并行 vs 串行内容哈希 | `01585ECB92AD2391` == `01585ECB92AD2391`（逐位一致） |
| 两次独立进程运行哈希 | 相同（跨进程也确定） |
| 3×3 块生成落盘 | 9/9 块，wall 10.6s（其中绝大部分是 AssetDatabase 导入/写盘，不是计算） |

命令与闸：
```
-executeMethod SiliconEarth.EditorTools.SiTerrainBlockGenerator.DeterminismCheck
判据：exit=0 且日志含 "[SIPAR] DETERMINISM PASS" 且 CS_ERRORS=0
```

> 诚实说明：25 块基准证明的是**纯计算**能吃到 12×；生成 9 块资产的 10.6s 里计算占比很小，
> 瓶颈是 AssetDatabase 导入。这正好说明分层目的——并行只负责「算」，不负责「提交」。

---

## 二、三层模型（强制）

```
[1] 纯数据计算层（可并行，工作线程）
        SiWorldGen / SiHeightField / SiTerrainBlockData / (未来) SiVegetationPlan / SiNavGridBuild
        输入：seed + 坐标 + 参数      输出：数组（顶点/权重/布局/通行位）
                              ↓
[2] 主线程提交层（单线程，Unity API）
        Mesh / Texture2D / Material / GameObject / AssetDatabase / Physics
                              ↓
[3] 帧预算层（游戏运行时）
        生成放后台，提交与实例化分帧摊薄（每帧上限），绝不一次性卡住主线程
```

铁律：**跨层调用只有一条方向**（1→2→3）。第 1 层不得出现任何 `UnityEngine` 资产 API。

---

## 三、`SiParallel` 契约（Assets/Scripts/World/SiParallel.cs）

1. 只并行纯数据：写入**互不相交的索引**、纯函数、无共享可变状态。
2. Unity API 只在主线程调用（Mesh/Texture2D/GameObject/Transform/Physics/AssetDatabase）。
3. 并行算完 → 主线程一次性提交。
4. **输出必须与单线程逐位一致**（禁止依赖执行顺序、禁止累加浮点求和）。
5. 小任务不并行：低于 `MinItemsToParallelize=256` 走串行，避免调度开销大于收益。

### 已踩过的坑（写死在文档里，防复发）

- **假并行**：把 33 行的顶点循环丢给 `For(0,33,…)`，33 < 256 直接被阈值判为串行——
  代码看起来是并行的，实际全部单核。正法：二维遍历用 `For2D(width,height)`，
  阈值按 `width*height` 判定（顶点 1089、splat 16384 才真正并行）。
- **行数太少**：行并行时并行度上限 = 行数。128 行 splat 只能给 128 个任务，足够；
  若某系统只有 2–4 个任务，需要改成一维任务切分，而不是硬塞给 `Parallel.For`。
- **浮点归约**：并行累加是顺序相关，必须改成「每项独立 → 主线程按固定顺序合并」，否则确定性闸必红。

---

## 四、当前已并行 / 仍串行（普查）

| 系统 | 状态 | 位置 |
|---|---|---|
| 地形块顶点采样 | ✅ 并行（`For2D`） | `SiTerrainBlockData.Compute` |
| 地形块 splat 权重（含 4 次高度采样+3 阶 FBM） | ✅ 并行（`For2D`） | 同上 |
| 三角形索引 | 串行（极轻，无需并行） | 同上 |
| 资产提交（Mesh/PNG/Material） | 主线程（设计如此） | `SiTerrainBlockGenerator.BuildBlock` |
| 植被散布 | ⏳ 待接入（`SiVegetationSpawner`） | 待建 |
| 寻路网格构建（2m A*） | ⏳ 待接入（`SiNavGrid`） | 待建 |
| chunk 流送 / AOI 差分 | ⏳ 待接入（`SiChunkStreamer` / `SiSnapshotDiff`） | 待建 |

---

## 五、必须留在主线程的 API（违反即崩）

`Mesh`、`Texture2D`、`Material`、`GameObject`/`Transform`、`Physics`/`Collider`、
`AssetDatabase`、`Shader`、`RenderSettings`、`Camera`、`Object.Instantiate`。
工作线程只允许：纯数学（`Mathf` 静态纯函数可）、`System.Collections.Generic` 数组操作、
`SiWorldSeed` 的哈希/噪声。

---

## 六、为什么暂不引入 Burst / Jobs

- 当前 `Packages/manifest.json` **无** `com.unity.burst` / `com.unity.collections` / `com.unity.jobs`。
- 现有瓶颈是**资产提交与导入**，不是纯算力；`System.Threading.Tasks` 已能拿到 12×，再加 Burst 收益边际小。
- Burst 需要 `NativeArray` + 受约束 C#，与「服务端复用同一份纯 C# 逻辑」冲突（MMO 双端一致性优先）。
- 结论：**保持纯 C# 实现**，把 Burst/Jobs 列为「当单帧生成耗时成为实测瓶颈时」的候选，而非现在就上。

---

## 七、验收判据（任何新增并行的必须件）

1. `DeterminismCheck` 风格自检：同输入下 parallel 哈希 == serial 哈希，exit=0。
2. 基准数字：串行 ms / 并行 ms / 提速比，写进报告（不许只写「已优化」）。
3. 编译零错误（`error CS` 计数 = 0）——首轮导入顺序导致的 CS0103 必须复跑确认清零。
4. 与 `SiliconBatchTest.Run` 联动：`verdict=PASS shaderErrors=0 passRuns=3`。

> 2026-12-09 本次收口实况：DeterminismCheck exit=0 / CS=0 / PASS / 12.19×；
> blocks 9/9；closure `verdict=PASS shaderErrors=0 passRuns=3`。
