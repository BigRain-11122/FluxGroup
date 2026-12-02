# bm-m（MacBook M1 Pro）机队接管与本地模型优化备忘

> 记录日期：2026-10-29 · 机器：M1 Pro 10核/16核GPU · 32GB 统一内存 · macOS 27.2
> 目的：这台机器已作为 FluxGroup 机队唯一主控（control plane）运行，本文记录角色、优化与回退方法，供后续重装/新机器参照。

## 一、机队角色

- **角色**：bm-m = 集团唯一主控（control plane），只跑调度与轻文本任务，不装媒体/模型权重、不接 GPU 重活、不写大文件（>20GB/件）。
- **主控声明**：`~/FluxGroup/cph4/fleet/MASTER-NODE.json` → `"node": "bm-m"`（切回 bm-a 只需改回并 commit，后者下一轮自动转主控）。
- **总控脉**：launchd 服务 `com.fluxgroup.member`，每 **600 秒**跑一次 `tools-run-once.sh`（心跳 → 调度轮 → 车道），Mac 醒着就自动派活。
  - 安装命令（重装时）：`cd ~/FluxGroup && INSTALL_DAEMON=1 bash Tools/fleet/mac-setup/setup-mac.sh`
  - 手动跑一次：`bash ~/FluxGroup/tools-run-once.sh`
- **心跳**：NATS KV `FLEET_STATE.state.bm-m`，hub 100.110.185.62:4222（走 Tailscale tailnet）。
- **Tailscale**：以系统 TUN 模式运行（root，`brew services start tailscale`），本机名 `bm-m-1`、IP 100.75.133.10；机队节点：bm-a 100.110.185.62 / bm-b 100.82.175.0 / bm-c 100.123.74.104。

## 二、本地模型（机队 local-llm 车道）

- **模型**：`qwen3.5:35b-a3b`（MoE，21GB，Ollama 已装）。
- **关键优化**：车道配置 `think: false`（关思考链）——MoE 激活仅 3B，关思考后约 **36 tok/s、2.2-2.4s 出摘要**；开思考链首 token 需 26s（机队轻文本活不应等）。
- **后端**：Ollama 在 Apple Silicon 自动走 **MLX 后端**，`ollama ps` 显示 `PROCESSOR = 100% GPU`（35B 全量跑在 GPU 统一内存，上下文 32768）。
- **车道配置位置**：`~/FluxGroup/Tools/fleet/fleet_lane.py` 中 `LANES["bm-m"]["llm"]`：endpoint 127.0.0.1:11434、model qwen3.5:35b-a3b、think False、num_ctx 8192、keep_alive 5m。
- **职责边界**（MODEL-POLICY.json）：text-small（摘要/分类/抽取/改写）本地；judgment 仲裁走云端最强大脑；gpu-production（KF/i2v/渲染）本机无 CUDA 拒绝。

## 三、Ollama 加速参数（官方推荐，launchctl 级）

| 变量 | 值 | 作用 | 官方依据 |
|---|---|---|---|
| OLLAMA_FLASH_ATTENTION | 1 | 长上下文省内存 | docs.ollama.com/faq |
| OLLAMA_KV_CACHE_TYPE | q8_0 | KV 缓存 8-bit 量化，内存减半 | 官方"通常质量无感" |
| OLLAMA_NUM_PARALLEL | 2 | 每模型 2 路并行 | 官方 |
| OLLAMA_KEEP_ALIVE | 10m | 模型驻留内存 10 分钟 | 官方 |

设置命令（macOS 应用方式）：`launchctl setenv OLLAMA_FLASH_ATTENTION 1`（其余同理）→ 重启 Ollama 生效。

**验证命令**：
- `ollama ps` → 看 `100% GPU` / RUNNER=`mlx`
- `curl -s http://127.0.0.1:11434/api/version`
- 摘要实测：`cd ~/FluxGroup && python3 - <<'PY'`（用 fleet_lane.local_llm 计时）

**回退/恢复**：
- 撤加速：`launchctl unsetenv OLLAMA_FLASH_ATTENTION`（其余同理）→ 重启 Ollama。
- KV 若长上下文掉质量：改回 `launchctl setenv OLLAMA_KV_CACHE_TYPE f16`（Qwen 高 GQA 对量化略敏感，q8_0 一般无感）。

## 四、系统级设置

- **App Nap**：已全局关闭，防后台机队进程被挂起 `defaults write -g NSAppSleepDisabled -bool YES`（回退：`defaults delete -g NSAppSleepDisabled`）。
- **防休眠**：`caffeinate -dimsu &`（插电常驻；合盖会睡，需 `sudo pmset -c disablesleep 1` 才合盖不睡）。

## 五、接管时的代码改进（已在主仓）

- `master_agent.py`：交付物存在性判定改用运行节点身份 `--node`（替代写死 bm-a），Mac 当主控不再把 bm-a 的 D 盘交付物误判为 FAILED。
- `fleet_lane.py`：`local_llm` 支持车道级 `think` 参数；bm-m 车道固定 35B-a3b + think:false。

## 六、当前机队状态（2026-10-29 收尾核验）

- 主控：bm-m（唯一）；bm-a 转工作机（白天让路，19:00 后接收重活）。
- 队列：25 DONE / 5 INVALID / 0 OPEN（无积压）；漫剧线 BLOCKED（bm-b 工作树分叉，待机队侧处理）。
- 仓库：`~/FluxGroup` 稀疏检出约 7MB，工作树与 origin/main 一致。
- 待办/风险：仓库根目录缺 `.gitignore`，主控运行产生的状态文件（MASTER-STATE/MASTER-LOG/STAGE-CACHE/lanes/*）在远端有版本，长期会工作树脏；建议由派单侧补一份 ignore 规则。

## 七、常用操作速查

- 看主控日志：`tail -n 20 /tmp/fluxgroup-member.log`（期望 STANDBY→MASTER 行）
- 看心跳：读 NATS KV `state.bm-m`
- 重装全套：brew 装 git/tailscale/ollama → `ollama pull qwen3.5:35b-a3b` → 配 SSH key 到 GitHub → tailscale 登录 → `INSTALL_DAEMON=1 bash setup-mac.sh`