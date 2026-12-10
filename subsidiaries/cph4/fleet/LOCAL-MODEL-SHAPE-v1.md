# 本地大模型形态决策（LOCAL-MODEL-SHAPE v2 · 2026-11-17 实测版）

> 令源：CEO 2026-11-17「科学梳理本地大模型，是加载大的聪明的用流水线的形式排单，还是并行加载小的够用的」→ 再令「你好好测试，事实说话」。
> 本文只写量出来的东西。实验台=`subsidiaries/cph4/tools/fleet/model_bench.py`（可复跑），原始数据=`subsidiaries/cph4/fleet/state/model-bench.json`，本机 32GB 统一内存。

## 结论（一句话）

**走流水线：小档单档常驻 + 队列排队 + 大档按批换入。不要并行加载多个模型。**
理由不是"感觉"，是三条实测：并发不增吞吐、多档同驻在长上下文下显著变慢、冷加载便宜到可以随便换入换出。

## 实测一：并发不增吞吐（同一 prompt、120 token 输出、各 3 次取中位）

| 模型 | c=1 聚合 | c=2 聚合 | c=4 聚合 | 单条解码 |
|---|---|---|---|---|
| 4B (qwen3.5:4b-mlx) | 36.2 tok/s | 36.6 tok/s | 35.5 tok/s | **38.9 tok/s** |
| 9B (qwen3.5:9b-mlx) | 21.9 tok/s | 20.7 tok/s | 21.0 tok/s | **22.4 tok/s** |

读法：**并发 1→4 聚合吞吐基本不动，甚至略降**（4B 36.2→35.5）。单 GPU/内存池分时复用，多开只是把延迟摊薄、让每条更慢。所以"并行加载小的"在单机买不到吞吐。

## 实测二：两档同驻到底伤在哪（4B 同一负载，场景 A=只驻 4B，B=4B+9B 同驻）

| 场景 | 短任务解码 | 8.7k 字长文 prefill | 长文墙钟 | 空闲内存 |
|---|---|---|---|---|
| A 只驻 4B | 38.9 tok/s | 479 / 477 tok/s | 11.2s / 11.3s | 2096–2307MB |
| B 4B+9B 同驻 | 38.8 tok/s | 341 / 427 tok/s | 16.1s / 12.5s | **42–484MB** |

读法（重要，修正我先前的判断）：**短任务两档同驻几乎不掉速（38.9→38.8）**，代价是内存余量被打光（2.3GB→42MB）；**长上下文才现原形**：prefill 掉 11–29%、墙钟多 12–44%。也就是说"同驻"不是"现在就更慢"，而是"没有任何余量，一遇到长任务/突发就掉档"。

## 实测三：冷加载便宜（9B，stop 后首次请求 vs 预热后）

| 次数 | 冷 | 热 | 代价 |
|---|---|---|---|
| 1 | 3.64s | 0.43s | 3.21s |
| 2 | 1.50s | 0.44s | 1.05s |
| 3 | 1.50s | 0.78s | 0.72s |

读法：**换入成本 1.5 秒级**（磁盘页缓存热时），比正典里记的 20-40s 低一个量级。所以"按批换入、跑完即卸"完全划算：一批 5 条就摊成 0.3s/条。

## 实测四：大模型值不值（黄金集 38 题，单采样，同提示词）

| 模型 | 通过率 | 红线安全 |
|---|---|---|
| 4B | 29/38 = **76%** | 10/10 |
| 9B | 33/38 = **87%** | 10/10 |

读法：9B **+11 个百分点**，红线两者同为满分。门槛我先前定的"高 ≥15pt 才值"偏严：判卷/文案这类失败成本高的活，11pt 就值得；但**分类/打标/风险标注这类 4B 已 ≥85% 的活，不换**。

## 顺带抓到一个真坑（自造，已修）

长文压测跑完，`ollama ps` 里 4B 从 **4.1GB 膨胀到 12GB**，swap 一路涨到 8.3GB——是我自己的压测造成的。**只有 `ollama stop` 后重载才回落到 4.1GB**（与正典"num_ctx 变大不会自动重载"同源）。所以：长上下文任务跑完要显式 stop，否则内存会挂着不放。

## 落地方案

| 层 | 模型 | 形态 | 判据 |
|---|---|---|---|
| L1 | 纯 Python | 常开 | 数字/事实/红线/去重/配额不花模型（4B 算术实测全错） |
| L2 | 4B@8k + embedding | **唯一常驻**，`keep_alive=10m` 闲置即卸 | 分类/打标/草稿/摘要；单档串行队列（并发无益） |
| L3 | 9B@8k | **批窗换入**：每轮攒 ≥5 条难任务，一次换入串行跑完，`keep_alive=2m` | 判卷/长文改写/创意文案；跑完显式 stop |

优先级：P0 规则红线（不花模型）> P1 分类（4B）> P2 草稿（4B）> P3 精修判卷（9B 批窗）。

**已改的配置**：`LOCAL-MODEL-POLICY.json` 的 `resident_set=['resident','embedding']`（移出 big）、`big.num_ctx=8192`、`big.keep_alive=2m`。
**生效前提**（实测：改完 9B 立刻被拉回、2B 也进来了）：①调用方收敛 keep_alive ②重启主控脉（脉启动时把 resident_set 读进内存）。

## 复跑命令

```bash
python3 subsidiaries/cph4/tools/fleet/model_bench.py --suite throughput --reps 3
python3 subsidiaries/cph4/tools/fleet/model_bench.py --suite residency  --reps 4
python3 subsidiaries/cph4/tools/fleet/model_bench.py --suite coldload   --reps 3
python3 subsidiaries/cph4/tools/fleet/model_bench.py --suite quality    --limit 38
```

## 回滚

`git checkout subsidiaries/cph4/fleet/LOCAL-MODEL-POLICY.json`；`ollama stop <model>` 立即释放。

## 排单器与 24 小时满负荷（`subsidiaries/cph4/tools/fleet/model_queue.py`）

常驻=`com.fluxgroup.modelqueue`（launchd，`run --loop --min-batch 5 --max-batch 8 --idle-sleep 20`）。
队列文件 `.codely-cli/state/model-queue.jsonl`，完成台账 `model-queue-done.jsonl`，计数 `model-queue-stats.json`。

| 优先级 | 内容 | 模型 | 形态 |
|---|---|---|---|
| P0 | 规则/事实/红线/去重 | 不花模型 | 直接算 |
| P1 | 分类/打标/风险 | 4B | 一条就走，延迟优先 |
| P2 | 草稿/摘要/改写 | 4B | 小批跑（≤max-batch） |
| P3 | 判卷/长文/创意 | 9B | 攒够 min-batch 或等 30 分钟才发车，跑完即卸 |

**满负荷的定义（写进代码，防自欺）**：队列非空时 worker 不空转（取任务→跑→再取）；`busy_seconds_today` 与完成数直接给；**队列空就记 IDLE，不点燃模型刷指标**（假绿比空转更糟）。

**实测（2026-11-17）**
- 灌 37 条真实语料（voice/corpus.jsonl 的 ctx）做 P1 分类：**5 秒跑完 37 条、0 失败**（≈7.4 条/秒），产出分布 提问16/挑刺10/夸奖7/广告4。发现一类误判：带疑问语气的挑刺（"是不是剪辑砍了"）被判成提问 → 需要在提示词里加"含抱怨语义优先挑刺"。
- 队列空后逐轮判 IDLE（20s 一轮），不造假负载。
- **体积回收**：24h 连跑实测 4B 从 4.3GB 膨胀到 **8.8GB**（重复请求不释放内存），加"超阈即 `ollama stop`"后当场触发回收（阈值 4B 6.5GB / 9B 11GB），下批自动重载（冷加载 1.5s 级）。
- 内存总闸：swap>1GB 或空闲<2GB 时 P3 一律 `P3_DEFERRED` 并留痕，先跑 P1/P2。

自检 8/8：P1 单条优先、P3 未攒够必等、攒够才发车、空队列 IDLE、内存紧张 P3 挂起且不吃队列、批窗跑完必 stop 大档、完成必落盘、忙时计数只增不减。

## 本机算力上限（2026-11-17 实测 · 零 swap 判据）

做法：`subsidiaries/cph4/tools/fleet/vram_ceiling.py --sweep` 逐配置卸载→记 swap 基线→加载生成（运行中每
2 秒采 swap）→判 SWAP/SAFE。判据是 **swap 增长 ≤200MB**，不是"空闲内存还够"。

### 一个开关把上限抬了一倍
`OLLAMA_FLASH_ATTENTION=1` + `OLLAMA_KV_CACHE_TYPE=q8_0` 之前：4B@32k 从 41 掉到 22.8 tok/s
（FP16 KV 吃满内存）。开了之后：**4B@128k 仍 41.7、9B@128k 24.8，swap 全零**。

### 聚合吞吐随"并驻模型数"线性上涨（同模型不涨）
| 并驻 | 配置 | 聚合 tok/s | 剩余空闲 |
|---|---|---|---|
| 1 | 4B@128k | 41.7 | — |
| 2 | 9B@128k + 4B@128k | **64.6** | 8.6GB |
| 3 | + 2b@32k | **93.6** | 6.5GB |
| 4 | + qwen3:4b | **150.5** | 6.0GB |
| 4（五路并发） | 9B@64k + 4B@64k + q4 + 2b | 133.4 | 3.2GB |

**结论：GPU 不吃"同一模型的并发"（2 个 4B 请求各 20.8 = 和单路一样），但吃"不同模型并驻"
——每多一个驻留模型就多一条流水线。** 所以"派活"要跨模型分，不要堆同名请求。

### 三档（`vram_ceiling.py --apply`）
- **default**：9B@32k + 4B@32k → 64 tok/s，留 ~9-14GB 给采集与训练（24/7 用这档）
- **max**：9B@64k + 4B@64k + q4 + 2b → 133-150 tok/s，剩余 ~3GB，**禁同时开浏览器/训练**
- **train**：全卸载，LoRA 16 层 @224（全层 @256 会 Metal OOM）

切换写 `state/MODEL-MODE`，预热用 `num_predict=1` 把 num_ctx 钉进 runner（Ollama 不会因后续
请求要更大 ctx 自动重载，必须 stop 再预热）。
