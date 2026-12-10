# ComfyUI 单卡提交仲裁总控 v1

> 2026-12-06 立。机检正身=`subsidiaries/cph4/tools/fleet/comfy_arbiter.py`。状态面=`subsidiaries/cph4/fleet/state/comfy-arbiter.json` + `comfy-backlog.jsonl` + `comfy-arbiter-events.jsonl`。
> 本件解决的是**提交排队与空闲补位**，不是 GPU 进程互斥（那由 `gpu_lease.py` / `comfy_guard.py` / `bmc-gpu-governor.ps1` 负责）。

## 一、根因（2026-12-06 实测）

bm-c 只有一张 3070 / 一个 ComfyUI 8188。多个产线各自直接 `POST /prompt`，无统一排队：

| 现象 | 实测证据 | 根因 |
|---|---|---|
| H3 批跑完后 GPU 空转 28 分钟 | 21:11 最后一片 `album_v22_i2v_00331_.mp4`，队列空到 21:39 无人补位 | 没有人监视"队列空且 backlog 非空" |
| 硅基美术 Qwen 批一直 PENDING | 21:39 提交，21:41 被 H3 runner 新单片挤到队尾，21:46 仍 pending | 各 runner 都能往同一 FIFO 塞，缺优先级仲裁 |
| 不是恶意插队 | `h3_i2v_album.py` L7 注释「FIFO 共服不动他窗队列项」 | 生产者守规矩，但缺仲裁层 |

## 二、职责边界（不重复造轮子）

| 已有轮子 | 职责 | 本件不碰 |
|---|---|---|
| `gpu_lease.py` | POSIX flock + TTL，抢不到就让路（训练/嵌入互斥） | Windows ComfyUI 提交排队 |
| `comfy_guard.py` | 服务保活 + 单个 BURN-ZONE 批次补位 + CEO 让路 | 它服务的在飞批次 |
| `bmc-gpu-governor.ps1` | gen/llm 模式互斥 + VRAM floor | 模式切换本身 |
| `local_dispatcher.py` | 本机模型在白名单里挑任务（派单） | 派单决策 |

本件只做：**多产线统一 backlog + 优先级 + 队列空闲时补下一个 + 产物回收 + 状态可观测**。

## 三、机制

1. **登记**：`--enqueue --owner <产线> --key <去重键> --wf <wf.json> --prefix <前缀> --outdir <目录> --priority <数>`。同一 `(key)` 在 `queued`/`running` 态只允许一条。
2. **仲裁一跳**：`--tick`（供计划任务每分钟调用）：
   - 读 `machine-state.flag`，非 `resumed` → `STAND-DOWN`（CEO 让路/暂停铁律）。
   - 探测 ComfyUI `/queue` 与 `/system_stats`；`vram_free < 3000MB` → `VRAM-GATE` 不提交。
   - 先推进 `running` 项：从 `/history` 拉产物到 `outdir`；history 被 ComfyGuard 清掉时扫 `D:\ComfyUI\ComfyUI\output` 兜底；完成标 `done`，失败标 `failed`，超时标 `stale`。
   - ComfyUI `running+pending > 0` → `BUSY`，本跳不动（在飞产线拥有 GPU）。
   - 队列空 → 取 backlog 中优先级最高的 `queued` 项提交，标 `running`，记 pid。
3. **一次只补一个**：补完即返回，下一跳再判断，避免瞬间灌满队列。
4. **不杀在飞任务**：只提交队首、回收产物、记录状态；不 interrupt / clear 别人的队列。

## 四、优先级约定

| 优先级 | 产线 | 说明 |
|---|---|---|
| 90 | 硅基世界美术攻坚（Qwen/Krea 概念候选） | CEO 明确点名、当前卡点 |
| 50 | MV 关键帧 / i2v（`h3_i2v_album` 等在飞批） | 常规产线 |
| 30 | PulID / 探针 / 一致性测试 | 验证性质 |
| 10 | 冒烟 / 环境验证 | 最低 |

> 在飞任务永远优先于 backlog（仲裁器只在队列空时补位），优先级只决定 backlog 内部顺序。

## 五、接入方式

新产线不要再直接 `POST /prompt` 抢卡，改为：

```bash
# 1. 把 wf 写成 json 文件（就是 /prompt 的 prompt 对象）
# 2. 登记
python subsidiaries/cph4/tools/fleet/comfy_arbiter.py --enqueue \
  --owner silicon-art --key v4-qwen-repair \
  --wf <wf.json> --prefix V4Q-REPAIR \
  --outdir silicon-earth/world/ugc/subsidiaries/media/silicon-art/local-quality-test/v4-qwen-turbo \
  --priority 90
# 3. 计划任务每分钟 --tick 自动补位并收图
```

在飞的旧 runner（如当前 `h3_i2v_album.py`）保持原样，不强行迁移；其产线的新批次再走仲裁器。

## 六、验证判据

- `python subsidiaries/cph4/tools/fleet/comfy_arbiter.py --self-test` → `SELFTEST PASS`（去重/优先级/让路/隔离）。
- `--status` 能看到 backlog 各项状态与 ComfyUI 快照。
- 队列空且 backlog 非空时，≤1 分钟内有任务被提交（消除 28 分钟空转）。
- CEO 暂停旗标置位时，`--tick` 返回 2 且写 `STAND-DOWN` 事件。

## 七、让路合规

- 读 `K:\Fluxgroup\.codely-cli\machine-state.flag`，非 `resumed` 一律不动。
- 本件注册为隐藏计划任务（InvisibleRunner / wscript //B），符合机队静默律。
- 不 spawn 可见控制台窗口。
