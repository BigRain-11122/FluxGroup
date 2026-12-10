# 全仓体检台账

> 由 `subsidiaries/cph4/tools/repo_audit.py --scan` 生成，可随时复算。**本件只报事实，不自动删。**
> 判据写在器里；每条结论都能被负控推翻（见 --self-test）。

- 生成时间：2026-12-02T15:11:02
- 扫描文件：5992 个（不含语料大文件与二进制）

## 汇总

| 项 | 条数 |
|---|---|
| orphan_tools | 147 |
| superseded | 20 |
| duplicates | 248 |
| zero_byte | 18 |
| abs_path | 891 |
| stale_ref | 0 |
| dangling_link | 0 |
| orphan_high | 0 |
| orphan_stale | 0 |
| orphan_recent | 147 |

## 目录规模

| 目录 | 文件 | 体积 | 最新改动 |
|---|---|---|---|
| cph4 | 4082 | 38.3MB | 2026-12-02 |
| Tools | 1084 | 9.3MB | 2026-12-02 |
| 软著申请材料 | 239 | 6.3MB | 2026-12-02 |
| silicon-earth | 165 | 6.0MB | 2026-12-02 |
| docs | 139 | 5.9MB | 2026-12-02 |
| .codely-cli | 104 | 1.3MB | 2026-12-02 |
| house | 84 | 0.9MB | 2026-12-02 |
| AI-KB | 32 | 0.2MB | 2026-11-08 |
| (root) | 14 | 0.2MB | 2026-12-02 |
| quant | 21 | 0.1MB | 2026-12-02 |
| data | 1 | 0.1MB | 2026-12-02 |
| state | 2 | 0.1MB | 2026-11-04 |
| fleet-inbox | 8 | 0.0MB | 2026-12-02 |
| life | 10 | 0.0MB | 2026-10-16 |
| media | 3 | 0.0MB | 2026-12-02 |
| compute | 2 | 0.0MB | 2026-09-26 |
| domain | 1 | 0.0MB | 2026-09-27 |
| research | 1 | 0.0MB | 2026-10-18 |

## 零引用的 Tools 脚本（疑似过时，删前须再看一眼）

- `subsidiaries/cph4/tools/subsidiaries/cph4/agents/contract_render.py`（6447 字节）
- `subsidiaries/cph4/tools/subsidiaries/cph4/agents/portfolio_archive.py`（3981 字节）
- `subsidiaries/cph4/tools/subsidiaries/cph4/agents/rule_auditor.py`（14168 字节）
- `subsidiaries/cph4/tools/duanju_ep01_d3.py`（5660 字节）
- `subsidiaries/cph4/tools/face_build_all.py`（3184 字节）
- `subsidiaries/cph4/tools/face_fill_gaps.py`（4054 字节）
- `subsidiaries/cph4/tools/face_material_quality_study.py`（4651 字节）
- `subsidiaries/cph4/tools/face_natural_collect.py`（6496 字节）
- `subsidiaries/cph4/tools/face_natural_score.py`（7104 字节）
- `subsidiaries/cph4/tools/face_recurate_all.py`（3556 字节）
- `subsidiaries/cph4/tools/face_video_fill.py`（4606 字节）
- `subsidiaries/cph4/tools/fleet/biggame_onepager.py`（1836 字节）
- `subsidiaries/cph4/tools/fleet/bmc_pipeline_evolution.py`（4509 字节）
- `subsidiaries/cph4/tools/fleet/bmc_review_feedback_loop.py`（4311 字节）
- `subsidiaries/cph4/tools/fleet/check_local_llm.py`（6261 字节）
- `subsidiaries/cph4/tools/fleet/gzh_panel2.py`（21491 字节）
- `subsidiaries/cph4/tools/fleet/gzh_render.py`（7417 字节）
- `subsidiaries/cph4/tools/fleet/gzh_theme.py`（9855 字节）
- `subsidiaries/cph4/tools/fleet/gzh_visual_check.py`（10946 字节）
- `subsidiaries/cph4/tools/fleet/harvest_weread.py`（15414 字节）
- `subsidiaries/cph4/tools/fleet/practice_experience.py`（7523 字节）
- `subsidiaries/cph4/tools/fleet/seg_propose.py`（9564 字节）
- `subsidiaries/cph4/tools/fleet/silence-hook/install_silence_hook.py`（2664 字节）
- `subsidiaries/cph4/tools/fleet/taste_dims.py`（13101 字节）
- `subsidiaries/cph4/tools/fleet/train_showcase.py`（5224 字节）
- `subsidiaries/cph4/tools/gsv_zero_shot.py`（2282 字节）
- `subsidiaries/cph4/tools/house/cash_balance.py`（7651 字节）
- `subsidiaries/cph4/tools/house/ck_probe.py`（2108 字节）
- `subsidiaries/cph4/tools/house/down_payment_lab.py`（9153 字节）
- `subsidiaries/cph4/tools/house/equal_principal.py`（6773 字节）
- `subsidiaries/cph4/tools/house/ke_cookie.py`（5982 字节）
- `subsidiaries/cph4/tools/house/ke_cookie2.py`（5618 字节）
- `subsidiaries/cph4/tools/house/ke_login.py`（2918 字节）
- `subsidiaries/cph4/tools/house/parse_ke_sector.py`（4893 字节）
- `subsidiaries/cph4/tools/house/probe_chengjiao.py`（1653 字节）
- `subsidiaries/cph4/tools/house/probe_city_links.py`（1031 字节）
- `subsidiaries/cph4/tools/house/probe_clf_query.py`（1541 字节）
- `subsidiaries/cph4/tools/house/probe_deals.py`（2373 字节）
- `subsidiaries/cph4/tools/house/probe_ke_sector.py`（1824 字节）
- `subsidiaries/cph4/tools/house/probe_missing_cities.py`（1767 字节）
- `subsidiaries/cph4/tools/house/probe_yinshanhu.py`（1996 字节）
- `subsidiaries/cph4/tools/house/probe_zfcj_links.py`（1249 字节）
- `subsidiaries/cph4/tools/house/scrape_city_prices.py`（3417 字节）
- `subsidiaries/cph4/tools/house/selfuse_calc.py`（4005 字节）
- `subsidiaries/cph4/tools/house/selfuse_cost.py`（4672 字节）
- `subsidiaries/cph4/tools/mv_assembly.py`（7465 字节）
- `subsidiaries/cph4/tools/mv_cuneiform_glow.py`（4552 字节）
- `subsidiaries/cph4/tools/mv_cuneiform_stele_v2.py`（12577 字节）
- `subsidiaries/cph4/tools/mv_hei_animatic.py`（3265 字节）
- `subsidiaries/cph4/tools/mv_hei_d2_v2.py`（9210 字节）
- `subsidiaries/cph4/tools/mv_hei_kf_plan.py`（6663 字节）
- `subsidiaries/cph4/tools/mv_lyrics_srt.py`（5102 字节）
- `subsidiaries/cph4/tools/mv_words_anchor.py`（2411 字节）
- `subsidiaries/cph4/tools/selfsubsidiaries/media/beat_grid.py`（2477 字节）
- `subsidiaries/cph4/tools/selfsubsidiaries/media/build_pool_board.py`（5024 字节）
- `subsidiaries/cph4/tools/selfsubsidiaries/media/chain_train_cast.py`（1395 字节）
- `subsidiaries/cph4/tools/selfsubsidiaries/media/esrgan_batch.py`（7975 字节）
- `subsidiaries/cph4/tools/selfsubsidiaries/media/fix_tail.py`（1672 字节）
- `subsidiaries/cph4/tools/selfsubsidiaries/media/harvest_faces.py`（2274 字节）
- `subsidiaries/cph4/tools/selfsubsidiaries/media/make_caustics.py`（1528 字节）
- ……另 87 条见 JSON

## 同名多版本的低版本（被高版本取代候选）

- `subsidiaries/cph4/fleet/COMMAND-CADENCE-v1.json` → 已被 `subsidiaries/cph4/fleet/COMMAND-CADENCE-v3.json` 取代
- `subsidiaries/cph4/fleet/COMMAND-CADENCE-v2.json` → 已被 `subsidiaries/cph4/fleet/COMMAND-CADENCE-v3.json` 取代
- `subsidiaries/cph4/fleet/COMMAND-CADENCE-v1.md` → 已被 `subsidiaries/cph4/fleet/COMMAND-CADENCE-v3.md` 取代
- `subsidiaries/cph4/fleet/COMMAND-CADENCE-v2.md` → 已被 `subsidiaries/cph4/fleet/COMMAND-CADENCE-v3.md` 取代
- `subsidiaries/cph4/fleet/MODEL-MONITOR-MATRIX-v1.json` → 已被 `subsidiaries/cph4/fleet/MODEL-MONITOR-MATRIX-v2.json` 取代
- `subsidiaries/cph4/fleet/TEST-PLAN-v1.md` → 已被 `subsidiaries/cph4/fleet/TEST-PLAN-v2.md` 取代
- `subsidiaries/cph4/fleet/mv-album-001-original/.assembly-plan-v2.json` → 已被 `subsidiaries/cph4/fleet/mv-album-001-original/.assembly-plan-v4.json` 取代
- `subsidiaries/cph4/fleet/mv-album-001-original/DELIVERY-STONE-FINAL-v1.md` → 已被 `subsidiaries/cph4/fleet/mv-album-001-original/DELIVERY-STONE-FINAL-v4.md` 取代
- `subsidiaries/cph4/fleet/mv-album-001-original/PANEL-REVIEW-v7.md` → 已被 `subsidiaries/cph4/fleet/mv-album-001-original/PANEL-REVIEW-v8.md` 取代
- `subsidiaries/cph4/fleet/mv-album-001-original/PIPELINE-DIRECTOR-FLOW-v1.md` → 已被 `subsidiaries/cph4/fleet/mv-album-001-original/PIPELINE-DIRECTOR-FLOW-v2.md` 取代
- `subsidiaries/cph4/fleet/mv-album-001-original/PRODUCTION-SYSTEM-v1.md` → 已被 `subsidiaries/cph4/fleet/mv-album-001-original/PRODUCTION-SYSTEM-v2.md` 取代
- `subsidiaries/cph4/fleet/mv-album-001-original/build_stone_final_v1.py` → 已被 `subsidiaries/cph4/fleet/mv-album-001-original/build_stone_final_v4.py` 取代
- `subsidiaries/cph4/fleet/mv-album-001-jay/星晴-SHOTLIST-v2.md` → 已被 `subsidiaries/cph4/fleet/mv-album-001-jay/星晴-SHOTLIST-v3.md` 取代
- `subsidiaries/cph4/fleet/mv-album-001-jay/黑色幽默-D2-SHOTLIST-v1.md` → 已被 `subsidiaries/cph4/fleet/mv-album-001-jay/黑色幽默-D2-SHOTLIST-v2.md` 取代
- `subsidiaries/cph4/fleet/social/AGENT-SPEC-v1.json` → 已被 `subsidiaries/cph4/fleet/social/AGENT-SPEC-v2.json` 取代
- `subsidiaries/cph4/fleet/voicebank/discover/discover_v01.json` → 已被 `subsidiaries/cph4/fleet/voicebank/discover/discover_v08.json` 取代
- `subsidiaries/cph4/fleet/voicebank/discover/discover_v02.json` → 已被 `subsidiaries/cph4/fleet/voicebank/discover/discover_v08.json` 取代
- `subsidiaries/cph4/fleet/voicebank/discover/discover_v07.json` → 已被 `subsidiaries/cph4/fleet/voicebank/discover/discover_v08.json` 取代
- `subsidiaries/cph4/fleet/voicebank/discover/jobs_v01.txt` → 已被 `subsidiaries/cph4/fleet/voicebank/discover/jobs_v02.txt` 取代
- `subsidiaries/cph4/research/R-20260924-silicon-watch-v5.md` → 已被 `subsidiaries/cph4/research/R-20260924-silicon-watch-v6.md` 取代

## 内容完全重复

- 305 字节：`subsidiaries/cph4/tools/fleet/fill_loop2.sh` · `subsidiaries/cph4/tools/fleet/fill_loop3.sh`
- 8565 字节：`subsidiaries/cph4/tools/fleet/patrol_local.py` · `subsidiaries/cph4/tools/fleet/patrol_seats.py`
- 2437 字节：`subsidiaries/cph4/fleet/CAPABILITY-BRIEF.md` · `subsidiaries/cph4/fleet/archive/group/20261110/fab9b4cd-CAPABILITY-BRIEF.md`
- 1169 字节：`subsidiaries/cph4/fleet/DAILY-BRIEF.md` · `subsidiaries/cph4/fleet/reports/morning-digest-20261111.md`
- 2266 字节：`subsidiaries/cph4/fleet/SITREP-142521.md` · `subsidiaries/cph4/fleet/archive/group/20261110/3f9d67cd-SITREP-142521.md`
- 2554 字节：`subsidiaries/cph4/fleet/T0-ORDER-NET-SELFHEAL-20261127.md` · `subsidiaries/cph4/docs/T0-ORDER-NET-SELFHEAL-20261127.md` · `fleet-inbox/T0-ORDER-NET-SELFHEAL-20261127.md`
- 311 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261107/25510469-vault-verify-20261107.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261108/25510469-vault-verify-20261107.json`
- 571 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261107/33ece8ff-asset-face-2026-11-07.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261108/33ece8ff-asset-face-2026-11-07.json`
- 335 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261107/3c9d8a2d-asset-gen-props-2026-11-07.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261108/3c9d8a2d-asset-gen-props-2026-11-07.json`
- 1595 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261107/7b79adf5-voice-corpus-bm-c-2026-11-07.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261108/7b79adf5-voice-corpus-bm-c-2026-11-07.json`
- 496 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261107/7c79c7b9-asset-caption-2026-11-07.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261108/7c79c7b9-asset-caption-2026-11-07.json`
- 5126 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261107/90316304-asset-index-2026-11-07.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261108/90316304-asset-index-2026-11-07.json`
- 723 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261107/94ba3bc4-voice-corpus-2026-11-07.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261108/94ba3bc4-voice-corpus-2026-11-07.json`
- 262 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261107/a50bddd5-quality-asset-lib-2026-11-07.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261108/a50bddd5-quality-asset-lib-2026-11-07.json`
- 1094 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261107/c5ba6c73-char-gen-plan-2026-11-07.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261108/c5ba6c73-char-gen-plan-2026-11-07.json`
- 3158 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261107/d87c7ff8-asset-library-2026-11-07.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261108/d87c7ff8-asset-library-2026-11-07.json`
- 269 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261109/932a6c59-comfy-bm-c.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261110/932a6c59-comfy-bm-c.json`
- 819 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261109/d70e7b1b-asset-voice-2026-11-09.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261110/d70e7b1b-asset-voice-2026-11-09.json`
- 262 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261110/295960af-quality-asset-lib-2026-11-10.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261111/295960af-quality-asset-lib-2026-11-10.json`
- 1400 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261110/347757d4-GAP-ASSETLIB-P0-20261110.md` · `subsidiaries/cph4/fleet/archive/asset-lib/20261111/347757d4-GAP-ASSETLIB-P0-20261110.md` · `subsidiaries/cph4/fleet/repairs/GAP-ASSETLIB-P0-20261110.md`
- 2116 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261110/38912ee1-asset-lib-face-dataset-2026-11-08.md` · `subsidiaries/cph4/fleet/repairs/asset-lib-face-dataset-2026-11-08.md`
- 75 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261110/52fcf987-asset-lib-asset-gen-2026-11-10-unblock.md` · `subsidiaries/cph4/fleet/repairs/asset-lib-asset-gen-2026-11-10-unblock.md`
- 1801 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261110/5334e04b-GAP-CHARGEN-PROBE-20261110.md` · `subsidiaries/cph4/fleet/archive/asset-lib/20261111/5334e04b-GAP-CHARGEN-PROBE-20261110.md` · `subsidiaries/cph4/fleet/repairs/GAP-CHARGEN-PROBE-20261110.md`
- 1970 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261110/7e7f91d1-asset-lib-library-check-2026-11-08.md` · `subsidiaries/cph4/fleet/repairs/asset-lib-library-check-2026-11-08.md`
- 2250 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261110/98863c33-asset-lib-face-dataset-2026-11-10.md` · `subsidiaries/cph4/fleet/repairs/asset-lib-face-dataset-2026-11-10.md`
- 42 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261110/9b9b22c4-asset-lib-face-dataset-2026-11-10-unblock.md` · `subsidiaries/cph4/fleet/archive/asset-lib/20261111/9b9b22c4-asset-lib-face-dataset-2026-11-10-unblock.md` · `subsidiaries/cph4/fleet/repairs/asset-lib-face-dataset-2026-11-10-unblock.md`
- 534 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261110/c3261e46-triage-asset-lib-20261111.md` · `subsidiaries/cph4/fleet/archive/asset-lib/20261111/c3261e46-triage-asset-lib-20261111.md` · `subsidiaries/cph4/fleet/reports/triage-asset-lib-20261111.md`
- 2343 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261110/d3da5e73-GAP-ASSETLIB-CAP-20261111.md` · `subsidiaries/cph4/fleet/archive/asset-lib/20261111/d3da5e73-GAP-ASSETLIB-CAP-20261111.md` · `subsidiaries/cph4/fleet/repairs/GAP-ASSETLIB-CAP-20261111.md`
- 4574 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261110/e97bd8d3-asset-index-2026-11-10.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261111/e97bd8d3-asset-index-2026-11-10.json`
- 1817 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261110/f0641574-GAP-ASSETLIB-AUDIT-20261110.md` · `subsidiaries/cph4/fleet/archive/asset-lib/20261111/f0641574-GAP-ASSETLIB-AUDIT-20261110.md` · `subsidiaries/cph4/fleet/repairs/GAP-ASSETLIB-AUDIT-20261110.md`
- 534 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261111/00730d54-triage-asset-lib-20261111c.md` · `subsidiaries/cph4/fleet/reports/triage-asset-lib-20261111c.md`
- 1931 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261111/279448f5-GAP-ASSETLIB-C-20261111.md` · `subsidiaries/cph4/fleet/repairs/GAP-ASSETLIB-C-20261111.md`
- 72 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261111/58cac3de-asset-lib-voice-assemble-2026-11-11-unblock.md` · `subsidiaries/cph4/fleet/repairs/asset-lib-voice-assemble-2026-11-11-unblock.md`
- 534 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261111/65281a4d-triage-asset-lib-20261111b.md` · `subsidiaries/cph4/fleet/reports/triage-asset-lib-20261111b.md`
- 2206 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261111/f161b4b1-asset-lib-env-check-2026-11-11.md` · `subsidiaries/cph4/fleet/repairs/asset-lib-env-check-2026-11-11.md`
- 81 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261111/f4ebc27d-asset-lib-face-caption-2026-11-10-unblock.md` · `subsidiaries/cph4/fleet/repairs/asset-lib-face-caption-2026-11-10-unblock.md`
- 345 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261114/5fe3c02a-comfy-probe-bm-c-20261112.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261115/5fe3c02a-comfy-probe-bm-c-20261112.json`
- 1412 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261115/1991fd83-asset-env-2026-11-15.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261116/1991fd83-asset-env-2026-11-15.json`
- 3047 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261115/bcfe5082-asset-library-2026-11-15.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261116/bcfe5082-asset-library-2026-11-15.json`
- 819 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261115/f19b57b5-asset-voice-2026-11-15.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261116/f19b57b5-asset-voice-2026-11-15.json`
- 438 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261116/aacd9e4b-voice-corpus-2026-11-16.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261117/aacd9e4b-voice-corpus-2026-11-16.json`
- 1070 字节：`subsidiaries/cph4/fleet/archive/asset-lib/20261117/ae4a9c00-char-gen-plan-2026-11-17.json` · `subsidiaries/cph4/fleet/archive/asset-lib/20261118/ae4a9c00-char-gen-plan-2026-11-17.json`
- 345 字节：`subsidiaries/cph4/fleet/archive/bigsubsidiaries/compute/20261109/04e0c8a4-triage-bigcompute-20261109.md` · `subsidiaries/cph4/fleet/archive/bigsubsidiaries/compute/20261110/04e0c8a4-triage-bigcompute-20261109.md`
- 1157 字节：`subsidiaries/cph4/fleet/archive/bigsubsidiaries/compute/20261111/fc139b1b-R-PLAN-BIGCOMPUTE-20261111.md` · `subsidiaries/cph4/fleet/repairs/R-PLAN-BIGCOMPUTE-20261111.md`
- 445 字节：`subsidiaries/cph4/fleet/archive/bigsubsidiaries/domain/20261107/507f7040-triage-bigdomain-20261107.md` · `subsidiaries/cph4/fleet/archive/bigsubsidiaries/domain/20261108/507f7040-triage-bigdomain-20261107.md` · `subsidiaries/cph4/fleet/archive/fleet-ops/20261107/507f7040-triage-bigdomain-20261107.md` · `subsidiaries/cph4/fleet/archive/fleet-ops/20261108/507f7040-triage-bigdomain-20261107.md`
- 199 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/0161ea18-_已封存_盛永康旧软著.json` · `subsidiaries/cph4/fleet/audits/soft/_已封存_盛永康旧软著.json`
- 117 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/025f084e-G26_ExileFarm.json` · `subsidiaries/cph4/fleet/audits/soft/G26_ExileFarm.json`
- 118 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/06e3f826-P05_NightWatch.json` · `subsidiaries/cph4/fleet/audits/soft/P05_NightWatch.json`
- 6329 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/0a723f14-game-packs-2026-11-07.json` · `subsidiaries/cph4/fleet/archive/biggame/20261108/0a723f14-game-packs-2026-11-07.json`
- 119 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/14e87f2b-G16_CrazyEstate.json` · `subsidiaries/cph4/fleet/audits/soft/G16_CrazyEstate.json`
- 802 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/1813713c-triage-biggame-20261107.md` · `subsidiaries/cph4/fleet/archive/biggame/20261108/1813713c-triage-biggame-20261107.md` · `subsidiaries/cph4/fleet/archive/fleet-ops/20261107/1813713c-triage-biggame-20261107.md` · `subsidiaries/cph4/fleet/archive/fleet-ops/20261108/1813713c-triage-biggame-20261107.md`
- 118 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/30b273a7-G20_MonsterInn.json` · `subsidiaries/cph4/fleet/audits/soft/G20_MonsterInn.json`
- 117 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/34cb3486-G06_ArrowRush.json` · `subsidiaries/cph4/fleet/audits/soft/G06_ArrowRush.json`
- 181 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/450f12b7-__pycache__.json` · `subsidiaries/cph4/fleet/audits/soft/__pycache__.json`
- 116 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/60125680-G09_GimmeAll.json` · `subsidiaries/cph4/fleet/archive/biggame/20261108/60125680-G09_GimmeAll.json` · `subsidiaries/cph4/fleet/audits/soft/G09_GimmeAll.json`
- 127 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/71365b8b-G13_我想有个农场.json` · `subsidiaries/cph4/fleet/archive/biggame/20261108/71365b8b-G13_我想有个农场.json` · `subsidiaries/cph4/fleet/audits/soft/G13_我想有个农场.json`
- 560 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/784c8578-quality-biggame-2026-11-07.json` · `subsidiaries/cph4/fleet/archive/biggame/20261108/784c8578-quality-biggame-2026-11-07.json`
- 141 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/7b37e9a1-G16_我有一栋楼_CCPC提交格式.json` · `subsidiaries/cph4/fleet/archive/biggame/20261108/7b37e9a1-G16_我有一栋楼_CCPC提交格式.json` · `subsidiaries/cph4/fleet/audits/soft/G16_我有一栋楼_CCPC提交格式.json`
- 139 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/8696d994-_报审提交区.json` · `subsidiaries/cph4/fleet/audits/soft/_报审提交区.json`
- 118 字节：`subsidiaries/cph4/fleet/archive/biggame/20261107/86e80282-G12_LineRescue.json` · `subsidiaries/cph4/fleet/audits/soft/G12_LineRescue.json`
- ……另 188 条见 JSON

## 空文件

- `subsidiaries/cph4/fleet/production/logs/PROD-DRAMA-EP002.err.log`
- `subsidiaries/cph4/fleet/production/logs/PROD-DRAMA-EP003.err.log`
- `subsidiaries/cph4/fleet/production/logs/PROD-DRAMA-EP004.err.log`
- `subsidiaries/cph4/fleet/production/logs/PROD-DRAMA-EP005.err.log`
- `subsidiaries/cph4/fleet/production/logs/PROD-DRAMA-EP006.err.log`
- `subsidiaries/cph4/fleet/production/logs/PROD-DRAMA-EP007.err.log`
- `subsidiaries/cph4/fleet/production/logs/PROD-DRAMA-EP008.err.log`
- `subsidiaries/cph4/fleet/production/logs/PROD-DRAMA-EP009.err.log`
- `subsidiaries/cph4/fleet/production/supervisor.cmd.log`
- `subsidiaries/cph4/fleet/voicebank/discover/jobs_v01.txt`
- `subsidiaries/cph4/fleet/voicebank/discover/jobs_v02.txt`
- `subsidiaries/cph4/docs/audits/fused-scan-30d.err`
- `subsidiaries/cph4/docs/audits/model-pull.log`
- `subsidiaries/cph4/docs/audits/pull-27b.log`
- `软著申请材料/G15_萌宠开店啦_CCPC提交格式/提交材料/.gitkeep`
- `软著申请材料/G19_我的小花园_CCPC提交格式/提交材料/.gitkeep`
- `软著申请材料/_gen_r996.err.log`
- `软著申请材料/_已封存_盛永康旧软著/P01_镇魂师/提交材料/.gitkeep`

## 硬编码本机绝对路径（换机器就断）

- `.codely-cli/memory/backup-20261120-memory.md`（2 处）
- `.codely-cli/memory/backup-20261123-memory-b2.md`（2 处）
- `.codely-cli/memory/backup-20261123-memory-b3.md`（2 处）
- `.codely-cli/memory/backup-20261123-memory.md`（2 处）
- `.codely-cli/memory/cleanup-gate-2026-11-15/CODELY-pre.md`（3 处）
- `.codely-cli/memory/mem-20261017-o-001.md`（1 处）
- `.codely-cli/memory/topics/fleet-dispatcher.md`（1 处）
- `.codely-cli/memory/topics/game-dev.md`（4 处）
- `.codely-cli/memory/topics/git-surgery.md`（1 处）
- `.codely-cli/memory/topics/governance-council.md`（1 处）
- `.codely-cli/memory/topics/mem-20261111-fleet-arch-audit.md`（2 处）
- `.codely-cli/memory/topics/mem-20261115-bm-m-disk-cleanup.md`（1 处）
- `.codely-cli/memory/topics/mv-production.md`（4 处）
- `.codely-cli/memory/topics/quant-backtest.md`（2 处）
- `.codely-cli/memory/topics/repo-audit-sync-20261125.md`（1 处）
- `.codely-cli/memory/topics/train-concurrency-segment-acceptance.md`（1 处）
- `subsidiaries/cph4/docs/AI-KB/00-identity/01-who-we-are.md`（1 处）
- `subsidiaries/cph4/docs/AI-KB/90-machine/facts.json`（6 处）
- `subsidiaries/cph4/docs/AI-KB/INDEX.json`（1 处）
- `CODELY.md`（2 处）
- `REMOTE-EXEC-FIX.cmd`（1 处）
- `REPO-MAP.md`（1 处）
- `subsidiaries/cph4/tools/SilentShimRunner.vbs`（1 处）
- `subsidiaries/cph4/tools/_pin_v730.py`（2 处）
- `subsidiaries/cph4/tools/_pin_v730_fix.py`（1 处）
- `subsidiaries/cph4/tools/_r1552_pin_card.py`（1 处）
- `subsidiaries/cph4/tools/subsidiaries/cph4/agents/build_fold.ps1`（2 处）
- `subsidiaries/cph4/tools/subsidiaries/cph4/agents/register_game_loops.ps1`（1 处）
- `subsidiaries/cph4/tools/ai_smell_gate.py`（2 处）
- `subsidiaries/cph4/tools/aigc_label.py`（3 处）
- `subsidiaries/cph4/tools/asset_index.py`（5 处）
- `subsidiaries/cph4/tools/audit-sentinel.ps1`（1 处）
- `subsidiaries/cph4/tools/automation_health.py`（4 处）
- `subsidiaries/cph4/tools/banned_waste.py`（1 处）
- `subsidiaries/cph4/tools/bench_coder.py`（1 处）
- `subsidiaries/cph4/tools/bili/bili_repurpose.py`（3 处）
- `subsidiaries/cph4/tools/bmd-bootstrap.ps1`（1 处）
- `subsidiaries/cph4/tools/cloud-off-gate.ps1`（1 处）
- `subsidiaries/cph4/tools/coder-serve.ps1`（3 处）
- `subsidiaries/cph4/tools/comfy_mode.py`（3 处）
- `subsidiaries/cph4/tools/decisions-arch-certify.py`（1 处）
- `subsidiaries/cph4/tools/decisions_split_once.py`（1 处）
- `subsidiaries/cph4/tools/decisions_trim_20261027.py`（1 处）
- `subsidiaries/cph4/tools/delivery-watch.ps1`（1 处）
- `subsidiaries/cph4/tools/director.py`（2 处）
- `subsidiaries/cph4/tools/duanju_ep01_d3.py`（1 处）
- `subsidiaries/cph4/tools/face_build_all.py`（2 处）
- `subsidiaries/cph4/tools/face_fill_gaps.py`（1 处）
- `subsidiaries/cph4/tools/face_lora_train.py`（3 处）
- `subsidiaries/cph4/tools/face_material_quality_study.py`（2 处）
- `subsidiaries/cph4/tools/face_natural_collect.py`（1 处）
- `subsidiaries/cph4/tools/face_natural_score.py`（1 处）
- `subsidiaries/cph4/tools/face_recurate_all.py`（2 处）
- `subsidiaries/cph4/tools/face_source_batch.py`（2 处）
- `subsidiaries/cph4/tools/face_source_collect.py`（2 处）
- `subsidiaries/cph4/tools/face_video_collect.py`（3 处）
- `subsidiaries/cph4/tools/face_video_fill.py`（2 处）
- `subsidiaries/cph4/tools/fleet-agent-c.cmd`（2 处）
- `subsidiaries/cph4/tools/fleet-align.ps1`（4 处）
- `subsidiaries/cph4/tools/fleet-anchor-bmc.ps1`（2 处）
- ……另 831 条见 JSON

## 引用了不存在的文件

（无）

## 断链软链

（无）

---

## 怎么用这份台账

1. 先看**硬编码绝对路径**与**断链**：这两类是错误，不是风格问题，优先修。
2. 再看**零引用**与**低版本**：这是「过时」的候选，但删前必须人看一眼（动态调用识别不到）。
3. 清理一律**移到 `_archive-YYYYMMDD/` 并写台账**，不硬删——可回滚比省空间重要。
