// SiliconToonInput.hlsl — 硅基世界自研卡通渲染统一属性布局。
// 版权：硅基世界原创实现，2026-12-08。
// 目的（借鉴 Delt06 CBUFFER 宏化思路，独立实现）：所有 shader/pass 共用同一份
// UnityPerMaterial 布局，避免手工复制导致的 SRP Batcher 合批失效与跨 pass 漂移。
// 用法：各 shader 的 CBUFFER 段替换为 SILICON_TOON_CBUFFER + 自己的扩展钩子。

#ifndef SILICON_TOON_INPUT_INCLUDED
#define SILICON_TOON_INPUT_INCLUDED

// 各 shader 在 include 本文件前定义 SILICON_TOON_EXTRA_PROPERTIES（可选扩展）。
#define SILICON_TOON_CBUFFER_START CBUFFER_START(UnityPerMaterial)
#define SILICON_TOON_CBUFFER_END   CBUFFER_END

// 通用基础属性：所有不透明卡通 shader 共有（URP/Lit 同名同义，零映射迁移）。
// 注意：贴图与 sampler 必须放 CBUFFER 外（SRP Batcher 要求）。
#define SILICON_TOON_BASE_PROPERTIES \
    float4 _BaseMap_ST; \
    half4  _BaseColor; \
    half   _Cutoff; \
    half   _BumpScale; \
    half4  _EmissionColor; \
    half   _Surface; half _Blend; half _SrcBlend; half _DstBlend; half _ZWrite; half _Cull; \
    half   _ReceiveShadows; \
    half   _Metallic; half _Smoothness; half4 _SiSpecTint; \
    half   _SiBands; half _SiBandSoftness; half _SiSpecBands; \
    half4  _SiShadowTint; half4 _SiMidTint; half4 _SiLightTint; \
    half   _SiAmbientMin; \
    half   _SiOutlineWidth; half4 _SiOutlineColor

// 纹理/采样器声明（CBUFFER 外）。BumpMap 若已由 SurfaceInput.hlsl 声明则不重复。
#define SILICON_TOON_DECLARE_OCCLUSION \
    TEXTURE2D(_OcclusionMap); SAMPLER(sampler_OcclusionMap); half _OcclusionStrength

#endif // SILICON_TOON_INPUT_INCLUDED
