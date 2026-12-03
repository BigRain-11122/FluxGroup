/* 自动生成，勿手改 —— 源：world.units.json (eab3e204c3ce695f)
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
    "fovDeg": 30,
    "yawDeg": 0,
    "basis": "2026-12-03 CEO 改定 60°。此前依据：星际 II CameraData.xml（pitch 56 / fov 27.8 / dist 34）与魔兽 III HiveWE 源码（0.977rad≈56°）；LoL/Dota 同族。56° 仍可用 node tools/voxel-gbuffer.mjs --pitch 56 随时重出对照。",
    "projection": "perspective",
    "note": "游戏内不旋转；资产贴片为露侧面可用 16–20°，那是预渲染视角"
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
window.UGC.worldUnitsHash = 'eab3e204c3ce695f';
