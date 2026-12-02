# 引擎版本清理 2026-12-02 16:07:02

保留：团结 2022.3.62t17（正在运行）、2022.3.62t15（MoneyViz/BakeSpike 工程引用）

| 目标 | 结果 |
|---|---|
| C:\Program Files\Tuanjie\Hub\Editor\2022.3.55t4 | 已删除 |
| C:\Program Files\Tuanjie\Hub\Editor\2022.3.61t4 | 已删除 |
| C:\Program Files\Tuanjie\Hub\Editor\2022.3.62t12 | 已删除 |
| C:\Program Files\Tuanjie\Hub\Editor\2022.3.62t14 | 已删除 |
| C:\Program Files\Tuanjie\Hub\Editor\2022.3.61t12 | 已删除 |
| C:\Program Files\Tuanjie 2022.3.62t13 | 不存在，跳过 |
| C:\Program Files\Unity\Hub\Editor\2022.3.55f1c1 | 已删除 |
| C:\Program Files\Unity\Hub\Editor\2022.3.62f3c1 | 已删除 |

## 保留

- C:\Program Files\Tuanjie\Hub\Editor\2022.3.62t17（当前帧在跑，3 个 Tuanjie.exe 进程）
- C:\Program Files\Tuanjie\Hub\Editor\2022.3.62t15（quant/bigmoney/MoneyViz + labbench/city3d-bake-spike 引用）

## 依据

- 全盘扫描 15 个引擎工程的 ProjectVersion.txt，只出现 62t17 与 62t15 两个版本。
- 其余版本零工程引用，且非当前运行版本。
