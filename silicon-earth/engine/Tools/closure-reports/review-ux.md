# UX 审查结论（2026-12-08）

> 独立审查席输出，只读审查，未改文件。

## 1 首启硬伤
- Awake 只 LoadPrefs 不 Apply（DisplaySettings.cs:52-58）；保存的分辨率/VSync/帧率重启后不生效。
- 交互死锁：Assets 全目录无 EventSystem；Builder 只建 Canvas+GraphicRaycaster（SiliconEarthSceneBuilder.cs:64-66），设置页同样（DisplaySettings.cs:109-116）→ 所有 uGUI 按钮点不动。
- 仅旧 Input.GetKeyDown(F10/Esc)（:66），无手柄 Cancel/Submit；Esc 随时开关面板会打断游戏。
- 可读性：旧 Text+LegacyRuntime.ttf（:156,189-190）与 4K SDF 要求冲突；设置页 CanvasScaler 固定 0.5（:116），32:9 下逻辑面板被裁（UIScaleAdapter 只挂主 Canvas，Builder:66）。

## 2 回滚/分辨率/VSync 不可靠
- 四个“切换”只改字段+标签（:194-217），从不调 Apply；Apply 仅由“恢复默认”触发（:238,265）。
- “应用并保留”只 SavePrefs+关面板（:230-236），不 Apply → 存的值与画面不一致。
- 首启标记只在 Confirm 写（:283），Esc/关闭退出每次重弹。
- Rollback 只还原分辨率/模式（:251-255），不还原 vSyncCount/targetFrameRate（:245-246）、不刷新标签 → 半回滚；倒计时中 Esc 可隐藏面板致静默回滚。
- VSync 开时 targetFrameRate=-1（:246）但标签仍显示 60（:226）→ 误导。

## 3 相机三档/超宽
- SetFraming→Apply 瞬时跳位（TopDownCameraRig.cs:42,72），320/110/24m 无过渡。
- clampHorizontal=false 默认（:23），32:9 水平 FOV≈112° 超 90° 上限（:78-84），与文档相反。
- 每档写全局 QualitySettings.shadowDistance 与共享 URP asset（:61-67），覆盖预设 High 120m/Ultra 150m → 低配总览掉帧、阴影跳变。
- Screen.safeArea 未落地（md:71 vs UIScaleAdapter.cs:32-43）。

## 4 最高优先级
1. Apply() 接入四个切换并让 Confirm 真正应用；Rollback 恢复四项+刷标签，倒计时禁止 Esc 隐藏。
2. 补 EventSystem + 手柄/键盘 Submit/Cancel；启动即 Apply 已存设置，首启确认/关闭都写 pc_first_run_done。
3. 相机切档加 tween、aspect>2.1 默认开 clampHorizontal、停止改全局/URP 阴影距离；设置页挂 UIScaleAdapter+SDF+safeArea。
