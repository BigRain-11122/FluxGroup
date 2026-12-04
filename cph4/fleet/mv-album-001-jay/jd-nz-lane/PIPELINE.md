# 视觉自循环 · 单一驱动说明（2026-12-04 立）

> 位置：`cph4/fleet/mv-album-001-jay/jd-nz-lane/pipeline.py`
> 原则：**一个驱动、一条有序队列、一把锁、每件机械判据**。旧的多驱动（lane.py / run_all.py / 手工清单）已收编，避免互相踩。

## 一、怎么跑

```powershell
python cph4\fleet\mv-album-001-jay\jd-nz-lane\pipeline.py --status     # 看七站
python cph4\fleet\mv-album-001-jay\jd-nz-lane\pipeline.py --drain      # 跑完全部未完成站
python cph4\fleet\mv-album-001-jay\jd-nz-lane\pipeline.py --run 5 --force
```

计划任务：**`JD-NZ-Pipeline`**（every:5m，隐藏链；旧 `JD-NZ-Lane-Tick` 已禁用）。

## 二、七站（顺序＝依赖）

| # | 站 | 道 | 干什么 | 判据 |
|---|---|---|---|---|
| 1 | NZ-EVID-KF | gpu | 娘子物证补镜 4 张（铜钱×2 / 柳枝×2） | 4 个 PNG >150KB |
| 2 | NZ-EVID-B | gpu | 上述 4 镜尾帧（One beat later） | 4 个 `*_B.png` |
| 3 | NZ-EVID-I2V | gpu | 4 条 3s/480P | 4 个 mp4 |
| 4 | JD-SUBS | cpu | 简单爱歌词字卡 30 条 `.ass`（6s/镜） | 事件数 = 30 |
| 5 | JD-V3 | cpu | 提亮提暖 + 烧字卡 → 母本 v3 | mp4 生成 rc=0 |
| 6 | PROBE-768 | gpu | 两片各 1 镜 768P 试烧 | 2 个 mp4 |
| 7 | GATE | cpu | 交付闸（黑帧/冻结/规格） | 两份全 0 |

## 三、三条运行纪律

1. **幂等**：每站先看产物在不在，齐了就 SKIP；重跑安全。
2. **单飞**：文件锁 + pid 校验；两个 tick 撞上时后来的直接退出。
3. **让路**：`pending>3` 或 `running>1` 才让（单任务在跑时照常排队，避免为等别人一条活停住整条线）。

## 四、当前状态（首次整轮）

- 站 1 完成 4/4（60 秒）· 站 2 完成 4/4（93 秒）· 站 3 在跑（4 条 i2v）
- 台账：`pipeline-state.json`（运行时，不入库）· 日志 `pipeline.log`

## 五、加新活的规矩

新增一站＝在 `TASKS` 里加一行 `(序号, 站名, 道, 函数)`，函数里自己做「SKIP 判定 + 执行 + 返回 (ok, note)」。
**不要**再新建第二个计划任务；把活加进这条队列，靠 `--drain` 自动接上。
