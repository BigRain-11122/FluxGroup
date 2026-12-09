# 完整街区出片索引（2026-12-09）

101 个资产实例（山/水/城市/农场/道路/植被/人/动物），4 时段 × 4 天气 = 16 张全景 + 1 张低机位特写。
全部 1280×720，团结 URP，带图形设备 batchmode 真渲染。

**相机**：透视 3D 视角（非正交俯视），15° 掠射 3/4 角，能看到建筑立面/纵深，机位不再定死在顶视。
**材质**：全部资产统一用自研 SiliconToon shader（Ground/Building/Character/Foliage/WaterSurface），
贴图属性（`_BaseMap`/`_BumpMap`）同名保留，不用 POLYGON 原材质。水面在全景里移出视锥（避免淹没街区），
单独在低机位特写 `feature_water_close.png` 里呈现。

**24h + 天气真生效（2026-12-09 修复假绿）**：初版只写 `_SW_*` 数值，clear/fog 四时段 MD5 完全相同
（雾没做任何东西）、雨雪无粒子、夜间只是天空黑。已修：
- 雾：`RenderSettings.fog = true` + ExponentialSquared 真雾（density 0.012）。
- 雨雪：程序化 ParticleSystem（SiliconToon/Particle shader），`Simulate()` 推进保证离屏可见——雨是快速雨丝+地面积水变暗，雪是飘落雪花+地表冷白。
- 24h：光照强度/环境光/背景色 + CPU 像素曝光调色（night ×0.26 冷蓝、dusk ×0.68 暖橙、dawn ×0.82），
  因该工程 URP asset 后处理在 batchmode 离屏不生效，改用读回像素处理，100% 可见。
- 验收：16/16 张 MD5 全唯一（4 时段 × 4 天气），肉眼确认晨昏夜色调、雨雪粒子、雾的纵深。

## 时段 × 天气矩阵

| | 晴 clear | 雨 rain | 雪 snow | 雾 fog |
|---|---|---|---|---|
| 晨 dawn | dawn_clear.png | dawn_rain.png | dawn_snow.png | dawn_fog.png |
| 午 noon | noon_clear.png | noon_rain.png | noon_snow.png | noon_fog.png |
| 昏 dusk | dusk_clear.png | dusk_rain.png | dusk_snow.png | dusk_fog.png |
| 夜 night | night_clear.png | night_rain.png | night_snow.png | night_fog.png |

## 特写

- feature_water_close.png — 低机位街道视角，真人 + 狼 + 卡通水面 + 斑马线 + 建筑 + 树。

## 场景内容（data-driven，`Assets/Editor/SiFullDistrictBuilder.cs`）

- 山：11 座（AD-001 山脉，背景带）
- 岩石：8 处（AD-001）
- 城市：18 栋（AD-022 公寓/商店/车站 + AD-021 教堂，3 排 × 6 列密集街区）
- 农场：谷仓 + 鸡舍（AD-023）
- 道路：主干道 + 十字路口（AD-022）
- 植被：12 行道树 + 8 公园树 + 12 灌木（AD-015）
- 人：12 个城市角色（AD-042）
- 动物：狗/狐狸/狼（AD-003）+ 马（AD-043）
- 水：卡通水面（SiliconWaterSurface shader）

## 复现命令

```
D:\Tuanjie\Editors\2022.3.62t19\Editor\Tuanjie.exe -batchmode -quit \
  -projectPath D:\FluxGroup\silicon-earth\engine \
  -executeMethod SiliconEarth.EditorTools.SiFullDistrictShot.Run \
  -logFile <log>
```
注意：不能加 -nographics（Null GfxDevice 下 URP cam.Render() 会 SIGSEGV）。
