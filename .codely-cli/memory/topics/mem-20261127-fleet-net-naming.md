# 机队网络与命名 2026-11-27（bm-a 会话）

## 实测（2026-11-27 15:0x–16:2x）
- Tailscale 1.104.5；bm-a `100.110.185.62`；MagicDNS `tail316e0c.ts.net`。
- 中继：bm-b / bm-c 均 `relay sfo`；RTT **376–398ms**（偶发 1.31s）；`direct connection not established`。
- netcheck：UDP true；IPv4 出口 `128.1.186.231`（Singapore / AS21859 Zenlayer）；**无公网 IPv6（仅 ULA）**；`MappingVariesByDestIP=true`；`PortMapping` 空（PCP/PMP/UPnP 全 false）。
- 路径：`10.86.96.1 → 58.33.9.198（上海电信）→ 100.64.x（CGNAT）`；到江苏电信 `61.177.7.1` **7–10ms**，到 AliDNS `223.5.5.5` 4–5ms ⇒ **新加坡只是国际出口，国内流量不绕**。
- 网关 MAC `00-1B-17-00-32-30`（Palo Alto）⇒ 企业网络，端口映射不可改。
- 吞吐：100KB 8.5KB/s；1MB 11.8KB/s；5MB 16.3KB/s（306.8s）；4×1MB 并行 19.4KB/s；1.5MB / 2 片 21.5KB/s。
- 对照：**bm-m-1 直连**（192.168.160.100）⇒ 直连能力本身正常。
- 对端：**8790 关闭**（`last-pull` 停在 11-05）；445 开放；bm-c 3389 开放；22/5985/5986 关闭。
- 本机防火墙：`Tailscale-Process` 入站 UDP 全配置 allow；无管理员权限。

## 根因（修正）
- bm-a：CGNAT + 对称 NAT + 无 UPnP/PMP/PCP + 无公网 IPv6 ⇒ **不能做锚点**。
- 对端：home DERP = sfo（在 bm-a 上 `tailscale debug force-prefer-derp 3` 无效，relay 仍 sfo）⇒ 中继区域由**对端**决定；疑对端 VPN/TUN 全局接管（出口在美国）。
- 结论：380ms/8KB/s **不是物理距离**，是对端 home DERP 在美西 + DERP TCP 中继。

## 锚点判据（苏州电信千兆家宽）
- 好：`PortMapping` 非空（UPnP/PMP/PCP）；或公网 IPv4 + 转发 UDP 41641；或公网 IPv6（`240e:`）。
- 中：`MappingVariesByDestIP=false`（锥形 NAT，可打洞）。
- 差：对称 NAT + 无映射 + 无 IPv6 ⇒ 打 10000 申请公网 IPv4 或路由器开 IPv6。
- 上行是瓶颈：千兆下行常见上行 30–100Mbps（以实测为准）。
- 先排除 VPN/TUN 对 `tailscaled.exe` 的劫持；光猫桥接 + 路由器拨号避免双重 NAT。
- **不要开 exit node**（会把全公司流量压到家庭上行）；不要把 445/3389 映射到公网。

## 命名法（全机队硬规则）
- 主机 `bm-a/bm-b/bm-c/bm-d`；移动/临时 `bm-m-1..n`；唯一、永不复用。
- Tailscale hostname == 规范 id；唯一寻址只用 **DNSName 或 IP**。
- 现状缺陷：两台设备 `HostName=bm-m` → MagicDNS 分别 `bm-m-1`（100.75.133.10 在线）/ `bm-m`（100.87.248.66 离线 28 天）。
- 处置：本机 `tailscale set --hostname <id>`；离线旧设备在 admin console 改名 `bm-m-old` 或删除（脚本不碰别人的设备）。
- 工具：`fleet-drop` 对歧义短名直接报错并列候选；`-Status` 打 `WARN duplicate hostname`；doctor/anchor 全用 DNSName。
- 花名册 `Tools/fleet-nodes.json` 含 `_naming`；`bm-m-1` 以 `enabled=false` 登记（Taildrop-only，无 8790）。

## 工具（均已提交）
- `Tools/fleet-drop.ps1`：Taildrop 发送/接收；文本自动 gzip；分片并行；清单 + SHA256 校验；`-Status` / `-SelfTest` / `-StageDir`。
- `Tools/fleet-net-doctor.ps1`：逐机只读体检；输出 anchor 判定与对端 8790 状态。
- `Tools/fleet-anchor-check.ps1`：自包含一键体检（不依赖仓库），写桌面 txt + 剪贴板。
- `cph4/fleet/AGENT-NET-UNIVERSAL-PROMPT.md`：通用自愈提示词（自识别 / 决策树 / 红线 / 回执 schema）。
- 正典：`cph4/fleet/FLEET-NET-AUDIT-20261127.md` §1–§9。

## 判例（可复用）
- 短名不可作唯一键：`tailscale file cp bm-m:` 会歧义；必须 DNSName/IP。
- 原生命令写 stderr + `$ErrorActionPreference='Stop'` ⇒ 脚本被中断；改 `Continue` + 显式判 rc。
- PS5.1 `"$ip:$pt=..."` 会把 `$ip:` 当驱动器变量 ⇒ 用 `${ip}:`。
- 同名 peer 回查 IP 必须用该 peer 行自带的 IP，不能按 HostName 回查（两个 `bm-m`）。
- Tailscale 中继由对端 home DERP 决定；本机 `force-prefer-derp` 无效不代表本机配置错。
- 5MB Taildrop 306s=16KB/s；并行约 1.65–1.8×，非线性。

## 提交
f13ce41d / f407bb51 / 2e1af1e2 / 0feecc55 / 75cfec65 / e130e0b3（本地，未 push）。

## 未解
- 对端：排除 VPN/TUN 对 tailscaled 的劫持；重启 fleet-link（8790）；admin console 处理离线 `bm-m`。
- 苏州千兆家宽：待该机 `netcheck` 结果判定能否做锚点。
