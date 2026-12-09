# 硅基世界 · 美术管线思维导图 v1（2026-12-07 实况）

> 依据盘面正典与本机实测核对，不凭记忆复述。图例：**✅已实现** / 📐概念设计（G-DESIGN，非资产）/ ⛔未打通或 BLOCK。
> 权威链：`art-world-v1.json` > `style.json` > DECISIONS D24/D26/D27 > `WORLD-CLASS-BARS-v1.md` > `DESIGN/AESTHETIC-DEFINITION-v1.md` > 各建筑概念文档 > 工具默认。
> 管线正身=`DESIGN/PIPELINE-LOCK-v1.md`；产线正身=`CONCEPT/LOCAL-QUALITY/ART-LINE-CHARTER-v1.md`。

## 一、总览 Mermaid 思维导图

```mermaid
mindmap
  root((硅基世界美术管线))
    设计层 📐G-DESIGN
      美学定义
        AESTHETIC-DEFINITION-v1
        五类参考只取设计语言
          废土二次元
          未来科学
          赛博机体
          美式三维动画工作室
          欧美 3A 工作室
      风格圣经
        HAND-PAINTED-STYLE-BIBLE-v1
        手绘卡通写实
        青灰绿主+暖橙点缀+混凝土包边
        大色块三面分区+结构自阴影
        厚笔触逐字锁死+可复用固定段
      单体概念
        REPAIR-SHOP / CORNER-SHOP
        POWER-STATION / GABLE-HOUSE
        叙事锚+三件套剪影+材质分区
      六专家深研
        美式三维动画工作室美学 禁品牌词/形状语言/notan
        建筑结构 力传递可见/70-30留白
        色彩 hex三面/暖冷靠色相微移
        ComfyUI节点 两阶段链W1-W5
        LoRA ROI 本机无风格LoRA可用
        提示词工程 CFG1负面无效/权重语法无效
    生成层 ✅已实现
      主力链 Qwen-Image-2512
        UNET qwen_image_2512_fp8
        LoRA Wuli-Turbo-2steps
        AuraFlow shift3 + steps2/4 cfg1
        CLIP qwen_2.5_vl_7b qwen_image(device cpu)
        VAE qwen_image_vae
      两阶段超分 W1
        4步低分辨 → 4x-UltraSharp → 12步低降噪精修 → 2048²
      提示词规范
        CEILING-PROMPT-v1 六专家融合
        QWEN-PROMPT-MASTERY-v1 源码实证
        负面框留空/禁括号权重/强禁止写正面
      变体链 ⛔未打通
        Qwen-Edit三参考 只改光影不动结构
        ControlNet canny/depth权重已下 待测
        Z-Image/FLUX3-Klein/Krea2 TOP5 待下载实测
    后处理层 ⚠️部分
      rmbg_matte BRIA本地抠图 ✅
      v7_postprocess 三档 ⚠️B/C分色过曝 默认A档
      ColorTransfer/LayerStyle 已装未验证
      透明底 ⛔工作流未开isSegmentation
    产线层 ✅已实现 ⚠️当前空转
      art_line.py 单机自治闭环
        让路machine-state.flag → 领活 → 等卡空
        → 出图 → 机械质量门 → 过门入库 → 下一个
      art_line_watchdog.py 看门狗every5m自愈
      comfy_arbiter 单卡提交排队+空闲补位
      质量门 正负控标定 sat33收/sat55拒
      当前态 ⚠️已产4张G-DESIGN后idle-empty五轮
    质量闸层
      G-DESIGN 📐文档完成 落地NOT_ASSESSED
      G-TECH ⛔NOT_RUN T门BLOCK
        体素55/25/ortho13/PPU96/cameraDigest
        8通道同源 albedo不带光
        FluxShadowProjector旧60°常数已修
      G-ART ⛔NOT_ASSESSED
        一件Hero走完概念→体素→区域→AI albedo
        回写通道+团结实时阴影+动态环境截图矩阵
        六面盲评通过才准过
      G-PROD ⛔禁止先扩量
      G-SCALE ⛔S0 BLOCK
    验收门禁 ✅全绿
      judge pinOk=true 63组
      checkpoint 110pin
      mutation 13/13被拦
      art_world_check 16/16
      asset-check 33/33
      pkg-check 正例2/2+反例拒
      相机闸 beauty 55/25
      world_ops validate rc0
    对标层
      Seedream Pro云端基准 ✅用户满意
      云vs本地严格对比 ✅根因=长prompt遵循力非模型
      本地还原/超越 ⛔进行中 技巧测试图待评估
```

## 二、文字树（无 Mermaid 渲染时读这版）

```
硅基世界美术管线
├─ 设计层【📐 G-DESIGN 概念，非资产】
│  ├─ 美学定义：AESTHETIC-DEFINITION-v1（五类参考只取设计语言）
│  ├─ 风格圣经：HAND-PAINTED-STYLE-BIBLE-v1（手绘卡通写实/青灰绿+暖橙/大色块三面/厚笔触固定段）
│  ├─ 单体概念：四栋建筑 CONCEPT-v1（叙事锚+三件套剪影+材质分区）
│  └─ 六专家深研：美式三维动画工作室/建筑/色彩/节点/LoRA/提示词（EXPERT-*-v1）
├─ 生成层【✅ 已实现】
│  ├─ 主力：Qwen-Image-2512_fp8 + Wuli-Turbo-2steps + AuraFlow shift3 + steps2/4 cfg1
│  ├─ 两阶段超分 W1：4步→4x-UltraSharp→12步精修→2048²
│  ├─ 提示词：CEILING-PROMPT-v1 + QWEN-PROMPT-MASTERY-v1（负面留空/禁括号权重）
│  └─ 变体【⛔ 待测】：Qwen-Edit三参考、ControlNet、Z-Image/FLUX3/Krea2 TOP5
├─ 后处理层【⚠️ 部分】
│  ├─ rmbg_matte BRIA本地抠图 ✅
│  ├─ v7_postprocess 三档（默认A档，B/C分色过曝）⚠️
│  ├─ ColorTransfer/LayerStyle 装了未验证
│  └─ 透明底：工作流未开 isSegmentation ⛔
├─ 产线层【✅ 已实现，⚠️ 当前空转五轮】
│  ├─ art_line.py 单机自治闭环（让路→领活→等卡空→出图→质量门→入库→下一个）
│  ├─ art_line_watchdog.py 看门狗 every5m 自愈
│  ├─ comfy_arbiter 单卡提交排队 + 空闲补位
│  ├─ 质量门：sat33收/sat55拒，正负控标定
│  └─ 当前：已产4张 G-DESIGN 后 idle-empty，需补活
├─ 五道阶段闸【PIPELINE-LOCK-v1】
│  ├─ G-DESIGN 📐 文档完成，落地 NOT_ASSESSED
│  ├─ G-TECH ⛔ NOT_RUN（T门BLOCK；体素/8通道/相机/引擎接口部分在档）
│  ├─ G-ART ⛔ NOT_ASSESSED（一件Hero全链+动态环境矩阵+六面盲评未做）
│  ├─ G-PROD ⛔ 未过表现闸禁止扩量
│  └─ G-SCALE ⛔ S0 BLOCK
├─ 验收门禁【✅ 全绿，巡查实证】
│  └─ judge pinOk / checkpoint 110pin / mutation 13/13 / art 16/16 /
│     asset 33/33 / pkg 2/2 / 相机55/25 / world_ops rc0
└─ 对标层
   ├─ Seedream Pro 云端基准 ✅ 用户满意
   ├─ 云vs本地严格对比 ✅ 根因=长prompt遵循力
   └─ 本地还原/超越 ⛔ 进行中（技巧测试图待评估）
```

## 三、一句话当前态

**设计已完成（文档级），本地单张生成与无人产线已打通，但整条管线停在 G-DESIGN：G-TECH 未锁、G-ART 未过、产能与规模冻结；本机出的图还是概念候选，尚未变成游戏资产。**

## 四、关键断点（下一步优先级）
1. **G-TECH**：定版场景编译 + 实机截图 + Profiler（B5 唯一 BLOCK）。
2. **G-ART**：选维修铺做一件 Hero 样件，走完 概念→体素→材质区域→AI albedo→回写→团结阴影/动态环境→六面盲评。
3. **产线空转**：art_line 队列 idle-empty 五轮未消，需生产席补活（否则 7×24 名存实亡）。
4. **本地品质对标**：技巧测试图评估 + TOP5 开源模型实测，目标本地 ≥ 云端 Seedream Pro。
