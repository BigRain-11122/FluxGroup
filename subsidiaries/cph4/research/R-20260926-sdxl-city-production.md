# R-20260926-sdxl-city-production — SDXL 本地生产配方·硅基城市场景道（CPH4 Labs·P-2026-09-26-19）

> 溯源：CEO 令 2026-09-26 ~23:2x「去研究一下 sdxl 本地大模型各种设置，模型，参数等技巧，尽快测出来适合生产硅基城市，高效高质稳定输出」。
> 消费方：FluxVerse M1 城市美术生产（主）+ MiniGame 本地生图产线扩展 + city-lab 技术底座 + fleet-allocations 模型分配节（P-2026-09-26-07 配套）。
> 立项三问：①为谁而研=FluxVerse 城市资产生产正道；②仓内已有=MiniGame C 机产线正典《本地生图产线规范.md》v2（资产单元级配方 6/6 过线）+本机 ComfyUI 便携版+SDXL base——本件=**场景道扩容非重建**；③判据=质（对 art-target-dusk 风格锚）/效（4070S 12GB 实测）/稳（同 seed 复现）三问预注册。
> 姊妹件：R-20260926-sdxl-settings-web（外部锚点·20 读·防线二双验毕）——本件实测推翻其一条推断（§二末）。

## 一、测试环境与方法

- 实测台=bm-a（RTX 4070 SUPER 12GB·WDDM·RAM 96GB）·ComfyUI 便携版（torch 2.3.1+cu121·Python 3.11.9）·`--lowvram` 确定性流式档（显存挤兑时比 NORMAL_VRAM 的 WDDM 随机换页稳）。
- **白窗竞态实况（关键背景）**：bm-a=集团共享卡（4×Tuanjie 编辑器+Ollama llama-server 常驻+BigMoney GPU 因子线+MiniGame 批建循环常态共卡）——采样速度随外部负载在 **0.3 s/it ↔ 33 s/it 间相时波动**（净窗/竞态双档·本件两组数并存呈报）。
- 素材=sd_xl_base_1.0（库内 6.6GB）+pixel-art-xl LoRA（nerijs·hf-mirror 163MB 已入本机·与 C 机同源同版）。
- 方法=参数网格 13 例（V2 网格·数据件 `.codely-cli/sdxl-test/results.jsonl`）+像素后处理链 4 版对比+同 seed 复现双测（进程内重生成+冷重启）；质判=多模态对 art-target-dusk 风格锚盲评（MiniGame Gate3 四维同源·PASS≥7）。

## 二、质判（风格锚对齐·多模态盲评）

| 轴 | 判定 | 分 | 结论 |
|---|---|---|---|
| 原图 1024²（LoRA@0.8·28 步） | 风格 7/构图 8/细节 6/色彩 9 | **7.5** | 构图色彩命中锚（黄昏暖橙粉×冷紫蓝互补）；像素网格失控=印证 C 臂定律：**后处理=风格关键步** |
| seed 变体 202/303 | 同配方三 seed | 健康 | seed 方差正常·3 选 1 纪律适用（同 seed 构图骨架稳定·细节层重摇） |
| **steps 20 vs 28** | 同 seed A/B | **8.5** | 肉眼不可辨（像素风=对步数最不敏感风格）→ **20 步=量产档（-29% 时）·28 步=终稿档** |
| 无 LoRA 裸跑 | 同 seed A/B | 6.5 | 裸跑=插画感（像素语汇覆盖仅 ~30%）→ **LoRA=上限器非必需**（后处理兜底有下限）；头图级保 0.8·批量可降 0.5-0.6 |
| **宽幅 1344×768** | 官方宽 bucket | **8.5** | 一江两岸构图释放·无拉伸/贴片/边缘崩坏·**宽幅主力档成立**（中景楼群粘连=prompt 可修） |
| xlcond A/B | CLIPTextEncodeSDXL vs 普通 | **非必需** | 官方 bucket 下两版同 seed 高度一致——**推翻 web 件「宽幅必须显式条件」推断**（显式条件留极端比例/外绘用） |
| cfg 5/7·sde·euler 臂 | 样张存档未逐一盲评 | ⬜ | 参数区间由外部正典背书（cfg5-8·DPM++ 2M Karras 主流）·样张在 test-out/city/ 可补评 |
| **后处理链 v2**（32 色+孤立点众数清理≥7/9） | vs v1（44 色·MiniGame C 臂） | **8.0**（v1=6.5） | 天空散粒噪点清零+渐变分带均匀+中景碎噪结构化 → **场景背景生产主线**；v2d（Bayer 受控抖动）7.5=风味支线（天空/水面收益·中景反效果）；v3 路径=区域感知 dither+320/384 工作分辨率（预估 8.5·中景细节类资产待 v3） |

## 三、效判（4070S 12GB 实测·两档并存）

| 档 | 数值 | 备注 |
|---|---|---|
| **净窗 1024²·28 步** | **6-12 s/张**（全程含 VAE 解码·模型常驻） | 竞态间隙采样·steps20≈6s |
| 冷启动 | +~40s（NVMe 载入 6.6GB·lowvram 流式） | 每会话一次 |
| **白窗竞态档** | **90-292 s/张** | BigMoney 因子线/编辑器批建相时共卡·15-25 倍差 |
| 1344×768 | 21-235 s | 同 ~1MP·相时决定 |

**裁决：bm-a 不可作独立 SDXL 量产面**（共享卡实况+编码脑禁共卡律同源·竞态不可排程保证）→ **量产面=C 机 3070 16GB 专用产线**（txt2imgx 工位现成·纯产线卡）；bm-a=测试台+净窗间隙补产。

## 四、稳判（同 seed 复现性）

- 进程内重生成（同 seed101 全参数真重生成——首轮输出已被 11 个新 prompt 逐出缓存）：文件 sha16 不同（1c23af2f… vs 52737c…）但**像素级零漂移**（mean_abs_diff=0.0·max_diff=0·逐像素比对）——差异全在 PNG 内嵌元数据（ComfyUI 把 workflow/prompt_id 织进 tEXt）→ **同 seed=像素级完全确定**（两轮 wall 时 90s vs 578s·竞态环境天差地别仍零漂移=时序与显存布局不影响结果）。
- 冷重启（服务器重启+模型重载后同 seed101 重跑·261.8s）：文件 sha 又异（c04beda2…·元数据）但**像素级零漂移**（mean_abs_diff=0.0·max_diff=0·逐像素）——**跨进程/跨重启/跨竞态三态全零漂移=本栈完全确定**（三轮 wall 时 90s/578s/262s·环境天差地别仍逐像素同一图像）。
- **生产 SOP 定谳**：①**seed+全参数入 manifest=像素级可复现配方正典**（已实证跨重启零漂移——配方行即资产指纹）；②资产「选定即落盘」双保险（正本即落盘文件）；③**复现判据比像素勿比文件字节**（ComfyUI 把 workflow/prompt_id 织进 PNG tEXt→文件 sha 必异·纯文件哈希会误判「不可复现」——本例三文件 sha 三异而像素全同）；④Lightning/Hyper-SD 类蒸馏模型若入侦察道须另测（CFG=0 采样契约不同·不在本定谳内）。

## 五、生产配方定谳 v1（硅基城市场景道·本窗交付）

| 件 | 定谳 |
|---|---|
| 模型 | sd_xl_base_1.0 + pixel-art-xl@0.8（头图/宣传级）·0.5-0.6（批量）·裸跑+后处理=下限档（可选） |
| 分辨率 | **1344×768**（16:9 主力·官方 bucket）/1216×832（近方）/**1536×640**（超宽横幅·官方 bucket·同族推断未实测）；总像素 ≤1MP 律 |
| 参数 | dpmpp_2m+karras·cfg 6.0·**steps 20（量产）—28（终稿）**；普通 CLIPTextEncode（官方 bucket 下够用） |
| 提示词 | 风格核（"pixel art" 句首+dithering+limited palette+clean pixel clusters）+黄昏城市语汇（pink purple sunset sky/orange horizon glow/lit windows/cyan glowing tower）+构图结构锚（river axis midline+落日位+制高塔楼配重）——负基线沿产线规范 §四.7 |
| 后处理 | **v2 链**：中值滤波 3×3→BOX 降采样 ÷4→32 色 MEDIANCUT→孤立点众数清理（窗 3×3·≥7/9 保边）→×4 NEAREST；Bayer 受控抖动=风味选项（天空/水面区收益） |
| 审核链 | Gate2 启发式（DraftAudit_C 复用）+Gate3 四维盲评 ≥7（多模态）——三 Gate 沿 MiniGame 产线正典不重建 |
| 生产面 | C 机 txt2imgx 工位（宽幅字段 w/h 直填 1344/768）·bm-a=测试台·产出物入 AA 登记制+FluxVerse TECH §九来源台账 |

## 六、结论应用表 + 验证声明

| 结论 | 落点（四选一） | 状态 |
|---|---|---|
| 场景道配方 v1 定谳（本件 §五） | ①任务单：转办 @MiniGame 产线（其《本地生图产线规范.md》增「城市场景道」节=其自域文件·跨仓写禁令）+@DevLoop 城市美术池 | 接线中 |
| 宽幅 bucket 1344×768 主力+后处理 v2 链升级 | ①任务单：转办 DevLoop 城市美术池（ledger P-19 行）+产线 pixelforge 工位补 modal_clean pass | 待认领 |
| xlcond「非必需」实证 | ②法/文档：web 件 §四该行修订注记（本件 §二已记） | 已闭环 |
| bm-a 非独立产面裁决 | ③决策呈报：CEO 知悉生产面排程（C 机量产/bm-a 测试台）；净窗补产建议挂值守轮 | 待 CEO 知悉 |
| 赛博城市 LoRA 四候选侦察轮（web 件） | ③决策呈报：是否批侦察小样轮（四候选全 subsidiaries/cph4/tools/asset_index.py 级） | 待 CEO |
| 测试资产 | 证据样张 5 件（原图×2+后处理链 3 版）=`subsidiaries/cph4/research/sdxl-city-20260926/`；脚本（city_gen_test/finish_grid/pix_post2/repro_test）+全例数据 results.jsonl=`.codely-cli/sdxl-test/`（工作区存档） | 已归档 |

**验证声明**：2026-09-26/27 执行——本机实测 13 例生成（results.jsonl 全录·sha256 前 16 位）+多模态盲评 8 次+后处理链 4 版对比；外部 20 读（A6/B4/C16·姊妹件）；防线二直读双验（arXiv 2307.01952 Appendix I bucket 表+huggingface Lightning 卡原文）。**失败面如实**：cfg5/7·sde·euler 臂未逐一盲评（样张存档）；1536×640 未实测（同族 bucket 推断）；净窗完整基准未跑（净窗数据=竞态间隙采样·非受控窗）；C 机 16GB 侧数值未实测（产线机）；中景细节类资产锁版待 v3 链（区域感知 dither）。
