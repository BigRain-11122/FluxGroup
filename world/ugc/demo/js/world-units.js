/* 自动生成，勿手改 —— 源：world.units.json (d6d4c8446773fbc5)
   重新生成：node tools/gen-units.mjs
   单一真源：任何模块要读尺寸/密度/机位，只从 U.worldUnits 读。 */
window.UGC = window.UGC || {};
window.UGC.worldUnits = {
  "schema": "flux.world-units/1",
  "note": "世界唯一单位表。任何模块要读尺寸/密度/机位，都从这里读，不许在代码里写死 64m/2m/32×32。",
  "world": {
    "tileMeters": 12,
    "voxel": {
      "structure": 0.25,
      "detail": 0.125,
      "mass": 0.5
    },
    "plotMeters": 64,
    "plotNote": "编辑器当前仍是 64m/32x32；M55 切到 48m（4x4 tile）。单位表是唯一真源，代码不得写死。",
    "plotMetersPlanned": 48
  },
  "camera": {
    "pitchDeg": 60,
    "yawDeg": 0,
    "projection": "orthographic",
    "fovDeg": null,
    "basis": "2026-12-03 CEO 定：正交投影、俯角 60°、正北朝上（yaw 0），资产贴片与引擎同机位。此前依据：星际 II CameraData.xml（pitch 56 / fov 27.8 / dist 34）与魔兽 III HiveWE 源码（0.977rad≈56°）；LoL/Dota 同族。56° 仍可用 node tools/voxel-gbuffer.mjs --pitch 56 随时重出对照。透视（perspective / fovDeg）只作编辑器预览选项（见 preview），不是资产口径。",
    "note": "游戏内不旋转；资产贴片按同一机位出图（正交 / 60° / yaw 0）。露侧面用的 16–20° 偏航与透视 fov 都只是预渲染 / 编辑器预览选项，不作为资产口径。",
    "preview": {
      "projection": "perspective",
      "fovDeg": 30,
      "note": "仅编辑器预览：core.js / render.js 读 camera.fovDeg，为空时回退到这里的 30；资产、G-buffer、Unity 导入一律按 camera.projection=orthographic / pitch 60 / yaw 0"
    }
  },
  "density": {
    "pixelsPerMeter": 96,
    "spritePixelsPerTile": 1152,
    "unityPPU": 192,
    "ppuNote": "本仓 PPU 以 2m 格为单位：PPU = px/m × 2；不要写成 96",
    "filter": "Trilinear",
    "mipmaps": true,
    "maxTextureSize": 4096,
    "compression": "BC7/ASTC（禁不压缩）"
  },
  "zoom": {
    "unit": "pixelsPerMeter @1080p 基准",
    "levels": [
      {
        "id": "close",
        "pxPerMeter": 96,
        "use": "对话/看细节"
      },
      {
        "id": "street",
        "pxPerMeter": 64,
        "use": "近看店铺"
      },
      {
        "id": "district",
        "pxPerMeter": 48,
        "use": "默认游玩",
        "default": true
      },
      {
        "id": "city",
        "pxPerMeter": 32,
        "use": "看几个街区"
      },
      {
        "id": "strategy",
        "pxPerMeter": 20,
        "use": "全城概览"
      }
    ],
    "defaultId": "district",
    "why": "1080p 默认 48px/m 时，12m tile=576px、一屏看约 2.5 个 tile、人(1.75m)≈84px 高；同比例到 4K 恰为 96px/m = 源图 1:1 不上采样"
  },
  "screen": {
    "reference": {
      "name": "1080p",
      "width": 1920,
      "height": 1080
    },
    "targets": [
      {
        "name": "27in-4K",
        "ppi": 163,
        "pxPerMeterAtDistrict": 63.2,
        "note": "最严苛档，源图 96px/m 时 1.52× 过采样"
      },
      {
        "name": "24in-2K",
        "ppi": 122,
        "pxPerMeterAtDistrict": 41,
        "note": "2.34× 过采样"
      }
    ]
  }
};
window.UGC.worldUnitsHash = 'd6d4c8446773fbc5';
