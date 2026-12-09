/* 自动生成，勿手改 —— 源：world.units.json (3ee7db53ebc54663)
   重新生成：node tools/gen-units.mjs
   单一真源：任何模块要读尺寸/密度/机位，只从 U.worldUnits 读。 */
window.UGC = window.UGC || {};
window.UGC.worldUnits = {
  "schema": "flux.world-units/1",
  "note": "世界唯一单位表。任何模块要读尺寸/密度/机位，都从这里读，不许在代码里写死 64m/2m/32×32。",
  "world": {
    "tileMeters": 12,
    "terrain": {
      "cellM": 0.5,
      "cellsPerBlock": 24,
      "vertsPerSide": 25,
      "heightSnapM": 0.05,
      "note": "art-world-v1.json 定版的兼容投影：48m 域 = 4×4×12m 块，每块 24×24 个 0.5m 地形格、25×25 顶点。"
    },
    "voxel": {
      "structure": 0.25,
      "detail": 0.125,
      "mass": 0.5
    },
    "plotMeters": 48,
    "plotNote": "工坊编辑域 48m = 4×4 个 12m 装配块（art-world-v1.json 定版）。旧 64m 地块只作参考，首发不做兼容。",
    "plotMetersPlanned": 48,
    "artWorld": {
      "params": "silicon-earth/CONTRACTS/art-world-v1.json",
      "note": "唯一参数源；本文件是它的兼容投影，冲突以 art-world-v1.json 为准"
    }
  },
  "camera": {
    "pitchDeg": 55,
    "yawDeg": 25,
    "projection": "orthographic",
    "fovDeg": null,
    "orthoSizeM": 13,
    "cameraDistanceM": 44,
    "unitMeters": 1,
    "groundFootprintM": {
      "widthM": 46.22,
      "depthM": 31.74,
      "note": "地面覆盖 = 视平面 46.22×26.0 m 经 sin55° 压缩后的纵深（26 / sin55 = 31.74）。26 m 是屏幕上高度，不是地面纵深。"
    },
    "basis": "2026-12-04 CEO 最终拍板：固定正交斜俯视，俯角 55°、偏转 25°、正交半高 13 米、相机距地面跟随点 44 米；已在团结引擎同场景对照跑过，正式游戏与 UGC 交付预览共用同一配置。取代 2026-12-03 的 60°/yaw 0（其资产须重烘）。",
    "note": "游戏内不旋转、不缩放；相机可跟随与平移，角度与比例固定。工坊仅允许辅助查看模式，交付预览必须切回本机位并记录 cameraDigest。",
    "preview": {
      "projection": "perspective",
      "fovDeg": 30,
      "note": "仅编辑器预览：core.js / render.js 读 camera.fovDeg，为空时回退到这里的 30；资产、G-buffer、Unity 导入一律按 camera.projection=orthographic / pitch 55 / yaw 25"
    }
  },
  "density": {
    "pixelsPerMeter": 96,
    "spritePixelsPerTile": 1152,
    "unityPPU": 96,
    "ppuNote": "1 引擎单位 = 1 米：PPU = px/m = 96。12m tile = 1152px = 12 单位。此前 192 是「2m 格」口径，已废弃——正交半高 13 米只有在 1 单位=1 米时成立。",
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
    "why": "正式机位固定为 13 米半高（26 m 视高，1080p 下 41.5 px/m）；这里的档位只描述编辑器/工坊辅助查看的参考密度，不作为正式镜头的缩放。"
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
        "pxPerMeterAtDistrict": 83.1,
        "note": "4K 下 26 m 视高 = 83.1 px/m，源图 96px/m 为 1.16× 过采样（永不上采样）"
      },
      {
        "name": "24in-2K",
        "ppi": 122,
        "pxPerMeterAtDistrict": 55.4,
        "note": "1440p 下 55.4 px/m"
      }
    ]
  }
};
window.UGC.worldUnitsHash = '3ee7db53ebc54663';
