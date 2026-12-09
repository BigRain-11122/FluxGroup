// Synty mask角色 -> URP卡通复刻。基于AD-011自带 CustomCharacter 的mask混合逻辑,
// 翻译成URP HLSL, 保留全部颜色参数, 加3档硬边卡通光照。原创实现,仅复刻数学逻辑。
Shader "CharacterPipeline/SyntyToon"
{
    Properties
    {
        _Texture ("Texture", 2D) = "white" {}
        _Mask_01 ("Mask 01", 2D) = "white" {}
        _Mask_02 ("Mask 02", 2D) = "white" {}
        _Mask_03 ("Mask 03", 2D) = "white" {}
        _Mask_04 ("Mask 04", 2D) = "white" {}
        _Mask_05 ("Mask 05", 2D) = "white" {}
        [HDR]_Color_Primary ("Primary", Color) = (0.24,0.42,0.62,1)
        [HDR]_Color_Secondary ("Secondary", Color) = (0.82,0.64,0.30,1)
        _Color_Leather_Primary ("LeatherPrimary", Color) = (0.28,0.21,0.16,1)
        _Color_Leather_Secondary ("LeatherSecondary", Color) = (0.37,0.33,0.28,1)
        _Color_Metal_Primary ("MetalPrimary", Color) = (0.60,0.61,0.63,1)
        _Color_Metal_Secondary ("MetalSecondary", Color) = (0.35,0.38,0.40,1)
        _Color_Metal_Dark ("MetalDark", Color) = (0.18,0.20,0.22,1)
        _Color_Hair ("Hair", Color) = (0.26,0.21,0.13,1)
        _Color_Skin ("Skin", Color) = (1,0.80,0.68,1)
        _Color_Stubble ("Stubble", Color) = (0.30,0.24,0.20,1)
        _Color_Scar ("Scar", Color) = (0.75,0.45,0.40,1)
        _Color_Eyes ("Eyes", Color) = (0.10,0.20,0.30,1)
        _Color_BodyArt ("BodyArt", Color) = (0.20,0.30,0.45,1)
        _BodyArt_Amount ("BodyArt Amount", Range(0,1)) = 0
        _Emission ("Emission", Range(0,4)) = 0
        _Bands ("Toon Bands", Range(2,6)) = 3
        _ShadowTint ("Shadow Tint", Color) = (0.45,0.50,0.60,1)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            struct Attributes { float4 positionOS:POSITION; float2 uv:TEXCOORD0; float3 normalOS:NORMAL; };
            struct Varyings { float4 positionCS:SV_POSITION; float2 uv:TEXCOORD0; float3 normalWS:TEXCOORD1; };
            TEXTURE2D(_Texture); SAMPLER(sampler_Texture);
            TEXTURE2D(_Mask_01); SAMPLER(sampler_Mask_01);
            TEXTURE2D(_Mask_02); SAMPLER(sampler_Mask_02);
            TEXTURE2D(_Mask_03); SAMPLER(sampler_Mask_03);
            TEXTURE2D(_Mask_04); SAMPLER(sampler_Mask_04);
            TEXTURE2D(_Mask_05); SAMPLER(sampler_Mask_05);
            CBUFFER_START(UnityPerMaterial)
                float4 _Color_Primary,_Color_Secondary,_Color_Leather_Primary,_Color_Leather_Secondary;
                float4 _Color_Metal_Primary,_Color_Metal_Secondary,_Color_Metal_Dark,_Color_Hair;
                float4 _Color_Skin,_Color_Stubble,_Color_Scar,_Color_Eyes,_Color_BodyArt,_ShadowTint;
                float _BodyArt_Amount,_Emission,_Bands;
            CBUFFER_END
            Varyings vert(Attributes a)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(a.positionOS.xyz);
                o.uv = a.uv;
                o.normalWS = TransformObjectToWorldNormal(a.normalOS);
                return o;
            }
            half4 frag(Varyings i) : SV_Target
            {
                float4 m1=SAMPLE_TEXTURE2D(_Mask_01,sampler_Mask_01,i.uv);
                float4 m2=SAMPLE_TEXTURE2D(_Mask_02,sampler_Mask_02,i.uv);
                float4 m3=SAMPLE_TEXTURE2D(_Mask_03,sampler_Mask_03,i.uv);
                float4 m4=SAMPLE_TEXTURE2D(_Mask_04,sampler_Mask_04,i.uv);
                float4 m5=SAMPLE_TEXTURE2D(_Mask_05,sampler_Mask_05,i.uv);
                float4 col=SAMPLE_TEXTURE2D(_Texture,sampler_Texture,i.uv);
                // 复刻原shader的 step阈值 lerp链
                col=lerp(col,_Color_Primary,step(m1.r,0.5));
                col=lerp(col,_Color_Secondary,step(m1.g,0.5));
                col=lerp(col,_Color_Leather_Primary,step(m4.r,0.5));
                col=lerp(col,_Color_Leather_Secondary,step(m4.g,0.5));
                col=lerp(col,_Color_Metal_Primary,step(m2.r,0.5));
                col=lerp(col,_Color_Metal_Secondary,step(m2.g,0.5));
                col=lerp(col,_Color_Metal_Dark,step(m2.b,0.5));
                col=lerp(col,_Color_Hair,step(m4.b,0.5));
                col=lerp(col,_Color_Skin,step(m3.r,0.5));
                col=lerp(col,_Color_Stubble,step(m3.b,0.5));
                col=lerp(col,_Color_Scar,step(m3.g,0.5));
                col=lerp(_Color_Eyes,col,m5.r);
                col=lerp(_Color_BodyArt,col,lerp(m1.b,1,1-_BodyArt_Amount));
                // 3档卡通光照
                Light mainLight=GetMainLight(TransformWorldToShadowCoord(i.normalWS));
                float ndl=dot(normalize(i.normalWS),mainLight.direction)*0.5+0.5;
                float band=floor(ndl*_Bands)/max(_Bands-1,1);
                float3 lit=col.rgb*lerp(_ShadowTint.rgb,float3(1,0.96,0.90),band);
                lit+=col.rgb*(1-m5.r)*_Emission*0.2;
                return half4(lit,1);
            }
            ENDHLSL
        }
    }
    FallBack "Universal Render Pipeline/Lit"
}
