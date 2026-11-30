# 本机活代码里“已删模型名”局面清单（2026-11-30）

> 触发：小模型下线（qwen3.5:4b-mlx / 9b-mlx / 2b / 4b / qwen3:4b-instruct / glm4:9b / qwen2.5:0.5b 已删）后，多个工具仍写死旧名。
> 判据：写出的是**已不在盘上**的名字即算一条。扫描范围=Tools/**.py（活代码）。
> 机队级配置（STATIONS / AI-ENV-SPEC / MAC-MODEL-ALLOCATION）写的是别的机器的档位，不按本机删改；聊天存档与 memory 属历史记录，不改。

## 一、已修（本轮）

| 文件 | 改法 |
|---|---|
| `Tools/fleet/social_collect.py` | 改为按策略/实装解析 |
| `Tools/fleet/resource_governor.py` | 改为按策略/实装解析 |
| `Tools/fleet/model_watch.py` | 改为按策略/实装解析 |
| `Tools/fleet/taste_dims.py` | 改为按策略/实装解析 |
| `Tools/fleet/social_comment_gen.py` | 改为按策略/实装解析 |
| `Tools/fleet/practice_tick.py` | 改为按策略/实装解析 |
| `Tools/fleet/practice_10.py` | 改为按策略/实装解析 |
| `Tools/fleet/seg_policy.py` | 改为按策略/实装解析 |
| `Tools/fleet/compute_alloc.py` | 改为按策略/实装解析 |
| `Tools/fleet/fleet_lane.py` | 改为按策略/实装解析 |
| `Tools/fleet/gzh_write.py` | 改为按策略/实装解析 |
| `cph4/fleet/MODEL-POLICY.json` | 改为按策略/实装解析 |
| `cph4/fleet/LOCAL-MODEL-POLICY.json` | 改为按策略/实装解析 |

## 二、待修（仍写死旧名）

| 文件 | 行 | 旧名 | 说明 |
|---|---:|---|---|
| `Tools/chunk_vote_gate.py` | 21 | `qwen3:8b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/face_lora_train.py` | 89 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/final_audit_local.py` | 13 | `qwen3:8b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/final_audit_local.py` | 14 | `qwen3:14b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/asset_caption.py` | 7 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/asset_caption.py` | 31 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/asset_prompts.py` | 16 | `qwen3:8b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/asset_prompts.py` | 79 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/autowork.py` | 27 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/brain_service.py` | 6 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/brain_stress.py` | 490 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/cadence_build.py` | 203 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/check_local_llm.py` | 18 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/codely_bridge.py` | 236 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/compute_meter.py` | 44 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/condition_matrix.py` | 42 | `qwen3:8b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/condition_matrix.py` | 45 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/condition_matrix.py` | 85 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/condition_matrix.py` | 86 | `qwen3:8b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/deep_reason.py` | 22 | `deepseek-r1:14b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/digest_agent.py` | 24 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/dr_check.py` | 46 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/drama_prompt_critic.py` | 14 | `qwen3.5:4b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/drama_prompt_critic.py` | 70 | `qwen3.5:4b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/dsh_brain.py` | 13 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/dsh_brain.py` | 14 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/dsh_brain.py` | 15 | `deepseek-r1:14b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/dsh_brain.py` | 46 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/dsh_brain.py` | 47 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/dsh_brain.py` | 50 | `deepseek-r1:14b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/dsh_local.py` | 41 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/dsh_local.py` | 410 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/env_align.py` | 216 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/fleet_selfcheck.py` | 92 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/gpu_squeeze.py` | 54 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/gpu_squeeze.py` | 55 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/gpu_squeeze.py` | 56 | `qwen3.5:2b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/gpu_squeeze.py` | 57 | `qwen3:8b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/gpu_squeeze.py` | 58 | `qwen3:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/gzh_loop.py` | 725 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/gzh_loop.py` | 739 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/judge_bench.py` | 13 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/judge_bench.py` | 13 | `qwen3:8b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/judge_bench.py` | 68 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/judge_bench.py` | 68 | `qwen3:8b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/kb_build.py` | 18 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/llm_client.py` | 670 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/llm_client.py` | 672 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/llm_client.py` | 694 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/llm_client.py` | 698 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/llm_client.py` | 698 | `qwen3.5:9b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/llm_client.py` | 698 | `qwen3.5:2b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/llm_selftest.py` | 19 | `qwen3:1` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/llm_selftest.py` | 36 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/llm_selftest.py` | 36 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/llm_selftest.py` | 36 | `qwen3:35b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/llm_selftest.py` | 62 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_ai_business.py` | 11 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_ai_business.py` | 12 | `qwen3.5:35b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_ai_business.py` | 45 | `qwen3.5:35b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_ai_business.py` | 47 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_ai_business.py` | 47 | `qwen3.5:35b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_analyst.py` | 25 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_auditor.py` | 27 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_brief.py` | 37 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 17 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 17 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 136 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 136 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 136 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 137 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 138 | `qwen3.5:2b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 139 | `qwen3:8b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 140 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 143 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 143 | `qwen3:8b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 144 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 144 | `deepseek-r1:14b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_capacity_bench.py` | 157 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_decide.py` | 65 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_decide.py` | 67 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_judge.py` | 26 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_judge.py` | 125 | `qwen3:8b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_llm_bench.py` | 17 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_llm_bench.py` | 123 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_llm_bench.py` | 123 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_llm_bench.py` | 123 | `qwen3.5:2b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_model.py` | 188 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_planner.py` | 14 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_reviewer.py` | 12 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/local_worker.py` | 29 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/mac_loadout.py` | 101 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/master_pulse.py` | 891 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/master_pulse.py` | 892 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/mem_gate.py` | 34 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/mlx_bench.py` | 25 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/model_bench.py` | 43 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/model_bench.py` | 44 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/model_names.py` | 5 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/model_plan.py` | 116 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/model_plan.py` | 117 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/model_plan.py` | 119 | `qwen3.5:2b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/model_plan.py` | 127 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/model_policy.py` | 13 | `qwen3.5:35b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/model_queue.py` | 48 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/model_queue.py` | 49 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/model_radar.py` | 17 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/model_radar.py` | 17 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/parallel_sim.py` | 207 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/patrol.py` | 144 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/patrol_local.py` | 34 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/patrol_seats.py` | 34 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/prompt_en.py` | 24 | `qwen3.5:4b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/regression.py` | 570 | `qwen3.5:35b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/regression.py` | 570 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/repo_deep.py` | 23 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/repo_map.py` | 21 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/repo_map.py` | 445 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/repo_rag.py` | 36 | `qwen3:8b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/resilience.py` | 246 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/resilience.py` | 281 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/router.py` | 11 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/router.py` | 12 | `qwen3.5:35b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/router.py` | 29 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/router.py` | 30 | `qwen3.5:35b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/router.py` | 32 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/router.py` | 32 | `qwen3.5:35b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/semantic_dupes.py` | 6 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/semantic_dupes.py` | 7 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/session_brief.py` | 89 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/session_brief.py` | 90 | `qwen3:8b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/skill_eval.py` | 10 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/skill_eval.py` | 28 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/skill_eval.py` | 28 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/soak_watch.py` | 167 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/social_drafts.py` | 41 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/station_agent.py` | 159 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/tri_lane_probe.py` | 54 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/vram_ceiling.py` | 36 | `qwen3.5:4b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/vram_ceiling.py` | 37 | `qwen3.5:9b-mlx` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/vram_ceiling.py` | 230 | `qwen3.5:2b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/vram_ceiling.py` | 232 | `qwen3.5:2b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/vram_ceiling.py` | 233 | `qwen3:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/web_ai.py` | 16 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/web_ai.py` | 16 | `qwen3.5:35b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/web_ai.py` | 20 | `qwen3.5:4b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/web_ai.py` | 22 | `qwen3.5:35b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/fleet/web_ai.py` | 24 | `qwen3.5:35b-` | 兜底或主用；策略读不到时才会踩 |
| `Tools/gds/panel_review_local.py` | 21 | `qwen3.5:9b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/local_coding_bench.py` | 169 | `qwen3:8b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/local_gate_llm.py` | 13 | `qwen3:8b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/model-lane-smoke.py` | 11 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/model-lane-smoke.py` | 23 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/model-whitelist-probe.py` | 9 | `qwen3:4b-instruct` | 兜底或主用；策略读不到时才会踩 |
| `Tools/model_slot.py` | 36 | `qwen2.5:7b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/model_slot_bench.py` | 19 | `qwen2.5:7b` | 兜底或主用；策略读不到时才会踩 |
| `Tools/mv_panel.py` | 283 | `qwen3.5:4b-` | 兜底或主用；策略读不到时才会踩 |

## 三、不改（不是本机口径）

- `cph4/fleet/STATIONS.json`、`AI-ENV-SPEC-v1.json`、`MAC-MODEL-ALLOCATION-v1.json`、`LOCAL-MODEL-CEILING-v1.json`：覆盖多台机器与历史档位，照本机改等于造假。
- `.codely-cli/auto-saves/**`、`cph4/fleet/state/**`、memory：历史记录与运行时产物。
