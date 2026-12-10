# 夜间切片修复收口报告 · 2026-12-09 05:00

## 结论：BLOCKED（客观门槛未过，已回滚）

1. **前置锁检查通过**：`Get-CimInstance Win32_Process -Filter "name='Tuanjie.exe'"` 只发现 PID 29472（`Tuanjie Cowork hub --tjhub-rpc-host`），**不是本工程 batchmode**；未等待、未杀任何进程。
2. **本次启动进程**：PID 48864，`Start-Process -PassThru` + `WaitForExit(900000s)` 同步等待（规避 `-Wait` 等整棵进程树的假卡坑），`EXE_RC=0`，墙钟约 25s。
3. **只改了取景块**（`SiToonPlaySlices.cs`）：取景前 `Physics.SyncTransforms()`；`orthographicSize` 改由包围盒 8 角在相机右/上轴的投影跨度计算（最大水平/垂直半跨度 ×1.15，按 960:540 宽高比取大）；相机距离由 `radius*3` 改为 `radius*2`；其余逻辑（实例化、材质克隆、天气、写盘）未动。
4. **编译与执行正常**：日志无 `error CS`；L335 唯一 `warning CS0168` 来自 `Assets\Editor\AssetBulkImporter.cs`，与本次改动无关；L604–L1072 实例化 35 个 prefab、`skipped=0`、`swapped=143`、`skinned=80`；L1082 `SUMMARY ... shots=3 VERDICT=PASS`（脚本自评，**不代表视觉验收**）。
5. **PNG 客观验证失败**（stdlib zlib 解码，亮度方差阈值 >25，文件 >80KB）：

| 切片 | 字节 | 尺寸 | 亮度均值 | 亮度方差 | 唯一色数 | 判定 |
|---|---|---|---|---|---|---|
| A 首街维修店 | 10,357 | 960×540 | 28.186 | **19.120** | 94 | FAIL（方差过小 + 文件过小） |
| B 能量方断供日 | 62,972 | 960×540 | 46.573 | 1477.711 | 1598 | FAIL（方差达标但文件 <80KB） |
| C 边境记忆黑市 | 15,728 | 960×540 | 32.445 | 445.783 | 250 | FAIL（方差达标但文件 <80KB） |

6. **肉眼复核（只作诊断，不作验收）**：A 是深蓝空背景，物体挤在右下角不足 3% 画面，与方差 19 一致；B 画面有完整场景与角色，方差/色数证明**不是纯色假绿**，小体积是卡通色块压缩效率高所致；C 有内容但偏暗。按任务硬规则（三张均须 >80KB 且方差达标）整体判失败。
7. **回滚已完成**：`SiToonPlaySlices.cs` 已由 `.bak` 恢复，`RESTORE_MATCH=True`，SHA256 双方均为 `FD1B4CB349E0C6FA0F8FDA51398E06D7964C77E47A5499B9202B19834A09E577`。
8. **未做（硬约束）**：未 advance `SLICE-A-REPAIR` / `SLICE-B-BLACKOUT` / `SLICE-C-MEMORY-MARKET`（台账仍为 blocked）、未上传、未 git push、未动 CEO 编辑器实例。
9. **下次修复线索**：A 的画面主体偏到右下角，说明 `frame.center` 被某个异常大的 renderer bounds 拉偏（怀疑 SkinnedMeshRenderer 或超大 ground 件），投影跨度公式本身未解决 center 污染；下次应剔除异常 bounds 的 renderer 或对取景中心改用更鲁棒的估计，再做验证。

## 涉及文件（完整路径）

- 修复尝试与回滚：`D:\FluxGroup\silicon-earth\engine\Assets\Editor\SiToonPlaySlices.cs`
- 备份保留：`D:\FluxGroup\silicon-earth\engine\Assets\Editor\SiToonPlaySlices.cs.bak`
- 本轮日志：`D:\FluxGroup\silicon-earth\engine\Logs\night-slice.log`
- 产物 A（不作验收）：`D:\FluxGroup\silicon-earth\engine\Assets\SiliconToon\Showcase\Slices\slice_A.png`
- 产物 B（不作验收）：`D:\FluxGroup\silicon-earth\engine\Assets\SiliconToon\Showcase\Slices\slice_B.png`
- 产物 C（不作验收）：`D:\FluxGroup\silicon-earth\engine\Assets\SiliconToon\Showcase\Slices\slice_C.png`
- 客观验证器（临时）：`C:\Users\sjs20\.codely-cli\tmp\verify_slice_png.py`
- 本报告：`D:\FluxGroup\silicon-earth\engine\subsidiaries\cph4\tools\closure-reports\night-20261209-slice\SUMMARY.md`
