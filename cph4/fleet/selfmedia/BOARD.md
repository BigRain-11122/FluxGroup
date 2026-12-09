# 本机自媒体总控 · 看板

更新时间：2026-12-07T15:40:54　｜　第 1275 次 tick

## 环境闸

| 项 | 状态 |
|---|---|
| CEO 用机让路 | 正常 |
| ComfyUI | 在线 |
| 内存空闲 | 35.6 GB |
| 显存空闲 | 12931 MB |

## 车道

| 车道 | 占用 | 运行中 |
|---|---|---|
| gpu | 0/1 | — |
| cpu | 0/3 | — |
| io | 0/2 | — |

## 队列（OPEN=0　RUNNING=0　DONE=3　FAILED=0）

| 优先级 | 任务 | 线 | 道 | 状态 | 说明 |
|---:|---|---|---|---|---|
| 10 | 《爱在西元前》v8 2160p60 母版交付闸 | mv | cpu | DONE | 交付闸 PASS：14051帧/0复读/0冻结/234.243s/60fps/有音轨 |
| 6 | 竖版钩子 15s v2（从 30s v18 取段） | mv | cpu | DONE | 抖音/视频号版；1080x1920 |
| 3 | 仓库轻同步（只读 fetch） | ops | io | DONE | 每 tick 低频；失败不重试超过 3 次 |

## 最近回执

| 任务 | 结果 | 耗时 | 产物 |
|---|---|---:|---|
| SM-REPO-SYNC | OK | 5.9s | — |
| SM-MV-XQ-V11-AUDIT | OK | 52.2s | 有 |
| SM-MV-V14-QC | FAIL(rc=0) | 0.2s | — |
| SM-MV-V14-PREFLIGHT | OK | 5.6s | 有 |
| SM-MV-KN-V1-AUDIT | OK | 32.5s | 有 |
| SM-MV-FULL-COLLECT | OK | 0.2s | — |
| SM-MV-AYXQ-V8-AUDIT | FAIL(rc=1) | 0.8s | — |
| SM-MV-AYXQ-V2-AUDIT | OK | 51.5s | 有 |

*由 hub.py 自动生成，勿手改。*