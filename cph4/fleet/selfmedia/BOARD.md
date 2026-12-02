# 本机自媒体总控 · 看板

更新时间：2026-12-02T22:55:55　｜　第 3864 次 tick

## 环境闸

| 项 | 状态 |
|---|---|
| CEO 用机让路 | 正常 |
| ComfyUI | 在线 |
| 内存空闲 | 26.6 GB |
| 显存空闲 | 10030 MB |

## 车道

| 车道 | 占用 | 运行中 |
|---|---|---|
| gpu | 0/1 | — |
| cpu | 0/3 | — |
| io | 0/2 | — |

## 队列（OPEN=0　RUNNING=0　DONE=11　FAILED=1）

| 优先级 | 任务 | 线 | 道 | 状态 | 说明 |
|---:|---|---|---|---|---|
| 6 | EP009 图生视频（768P int8） | drama | gpu | FAILED | 单并发 GPU；SKIP 断点续跑 |
| 10 | 收《爱在西元前》全片母版（bm-a 推送后自动验收入库） | mv | io | DONE | 轮询 transfer/ 目录；到位即校验时长>=200s并复制到 deliverable |
| 9 | 短剧 EP009 关键帧 21 张 | drama | gpu | DONE | kf_prompts.json 已有 21 镜；SKIP 断点续跑 |
| 8 | 短剧 EP010 关键帧 20 张 | drama | gpu | DONE | kf_prompts.json 已有 20 镜 |
| 8 | 爱在西元前 v2 成片逐镜审计（工具链验证） | mv | cpu | DONE | v2=97 镜零重复版；本单验工具链并留基线 |
| 7 | EP009 KF→i2v 清单桥 | drama | cpu | DONE | 确定性转换，不做创作判断 |
| 7 | EP010 KF→i2v 清单桥 | drama | cpu | DONE |  |
| 7 | 星晴 PACK-B v11 逐镜审计 | mv | cpu | DONE | 定版前审计 |
| 7 | 可爱女人 PACK-A 遇合版逐镜审计 | mv | cpu | DONE | 定版前审计 |
| 6 | 竖屏钩子版 15s 重出（创新件） | mv | cpu | DONE | 抖音/视频号用；成片换代后重出 |
| 5 | MV v14 终版 4K 出片前置自检 | mv | cpu | DONE | 4K 前确认：720 帧 / 30.000s / 1344×768；不消耗 GPU |
| 3 | 仓库轻同步（只读 fetch） | ops | io | DONE | 每 tick 低频；失败不重试超过 3 次 |
| 5 | 短剧 EP009 图生视频（修路重投） | drama | gpu | HOLD | 旧单因脚本路径写错秒败（Tools\mv-album... 不存在）；GPU 串行，等 MV 烧批结束再转 OPEN |

## 最近回执

| 任务 | 结果 | 耗时 | 产物 |
|---|---|---:|---|
| SM-REPO-SYNC | OK | 5.3s | 有 |
| SM-MV-XQ-V11-AUDIT | OK | 52.2s | 有 |
| SM-MV-V14-QC | FAIL(rc=0) | 0.2s | — |
| SM-MV-V14-PREFLIGHT | OK | 5.6s | 有 |
| SM-MV-KN-V1-AUDIT | OK | 32.5s | 有 |
| SM-MV-FULL-COLLECT | OK | 0.2s | — |
| SM-MV-AYXQ-V2-AUDIT | OK | 51.5s | 有 |
| SM-MV-AYXQ-HOOK15 | OK | 5.7s | 有 |

*由 hub.py 自动生成，勿手改。*