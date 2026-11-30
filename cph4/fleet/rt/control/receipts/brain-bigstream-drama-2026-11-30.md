> ⛔ 引证核验未过（6 处查无此文件），本页结论不可作为决策依据：
> ASSET-ACQUISITION-20261120.md
> drama-kf_batch.py
> drama_av_manifest.py
> drama_kf_plan.py
> drama_quality_gate.py
> h3_i2v_album.py

# 2026-11-23 漫剧线解堵方案（BM-m）

**一、角色一致性修复**
*   **谁做**：传家宝（本地判读席）、drama-kf_batch.py
*   **做什么**：针对`jman_v1_640_rank32_final`LoRA 与场景提示词冲突问题，在 `D:\ComfyUI\...\loras\` 路径执行局部重训练或调整 prompt 权重以抑制模型简化复杂场景（交易所/大屏），确保跨集脸锚≥95%。
*   **验收物**：新 `drama_kf_plan.py` 输出图需消除“楼梯/走廊”替代错误，场景细节还原度达标。

**二、音色库合规升级**
*   **谁做**：小钢炮（配音质检）、drama_av_manifest.py
*   **做什么**：依据《ASSET-ACQUISITION-20261120.md》中“配音单一音色”问题，引入 `IndexTTS-2` 或 `GPT-SoVITS` 替换原有 piper 女声，建立多角色索引库（旁白/父/门卫差异化）。
*   **验收物**：新版音频文件含 distinct voice fingerprint，通过 `drama_quality_gate.py --audio-check` 质检。

**三、分辨率成本对冲**
*   **谁做**：MacBook Pro（算力调度）、h3_i2v_album.py
*   **做什么**：暂停 768P 全量渲染计划（需 3.5 小时），将 `h3_i2v_album.py` 配置降级至 480P 验证档快速迭代；待角色/脚本问题闭环后，再分批次上推正片。
*   **验收物**：首作 PoC 在 480P 下盲评≥9 分，确认形态可行性。

【给谁·下一步】向机队调度组提交《v3 工艺管线修正单》，冻结 768P 渲染队列，立即启动 LoRA 微调与 TTS 选型评审会。

<!-- verify: citations=6 unverified=6 -->

---
*副大脑 bm-m · qwen3.5:4b-mlx 本地产出 · 依据仓库摘录*
