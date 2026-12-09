// FluxShadowProjector — 体素贴片「地面投影」：把遮罩轮廓沿太阳方向斜切拉伸到地面，半透明深色，画在地面之上、物体之下。
// 用法：SpriteRenderer(sprite=mask, 与贴片同位置) + 本材质；sortingOrder 介于地面与物体之间。
// 几何：贴片里高度 h = posOS.y - _BaseY 的像素，在世界 XZ 上沿 -sunXZ 剪切 h/sin(el)；
//      pitch/yaw 不写进 shader，由定版相机矩阵负责最终投影（4 顶点线性斜切即可，无需细分）。
Shader "Flux/ShadowProjector"
{
    Properties
    {
        _MaskTex("遮罩 Mask (A=轮廓)", 2D) = "white" {}
        _ShadowColor("影子颜色 (A=不透明度)", Color) = (0.03, 0.05, 0.09, 0.6)
        _SunAzimuth("太阳方位角 (0=北/屏幕上方, 90=东/右, 180=南/下, 270=西/左)", Range(0, 360)) = 240
        _SunElevation("太阳高度角", Range(2, 89)) = 20
        _ShadowLength("影长倍率 (1=物理长度 h/tan(el))", Range(0, 1)) = 0.35
        _Squash("轮廓保留高度 (0=完全贴地, 1=纯斜切)", Range(0, 1)) = 0.25
        _BaseY("地面线 (物体空间 Y, 对应 gb.originPx)", Float) = -3.38
        _SpriteSize("贴片尺寸 (单位)", Vector) = (12, 12, 0, 0)
        _Softness("边缘柔化 (UV)", Range(0, 0.02)) = 0.003
        _FadeWithHeight("远端淡出", Range(0, 1)) = 0.5
        [HideInInspector] _Color("Tint", Color) = (1,1,1,1)
    }

    SubShader
    {
        Tags {"Queue" = "Transparent" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" }

        Blend SrcAlpha OneMinusSrcAlpha
        Cull Off
        ZWrite Off

        Pass
        {
            Tags { "LightMode" = "Universal2D" }

            HLSLPROGRAM
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/Core2D.hlsl"

            #pragma vertex ShadowProjectVertex
            #pragma fragment ShadowProjectFragment

            struct Attributes
            {
                float3 positionOS   : POSITION;
                float4 color        : COLOR;
                float2 uv           : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4  positionCS      : SV_POSITION;
                half4   color           : COLOR;
                float2  uv              : TEXCOORD0;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            TEXTURE2D(_MaskTex);
            SAMPLER(sampler_MaskTex);

            CBUFFER_START(UnityPerMaterial)
                half4 _MaskTex_ST;
                half4 _ShadowColor;
                half4 _Color;
                half _SunAzimuth;
                half _SunElevation;
                half _ShadowLength;
                half _Squash;
                half _BaseY;
                float4 _SpriteSize;
                half _Softness;
                half _FadeWithHeight;
            CBUFFER_END

            Varyings ShadowProjectVertex(Attributes v)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);

                SetUpSpriteInstanceProperties();
                float3 posOS = UnityFlipSprite(v.positionOS, unity_SpriteProps.xy);

                // 太阳方向（世界，指向太阳）：方位角 0=北(+Z, 屏幕上方) 90=东(+X, 右) 180=南(-Z, 下) 270=西(-X, 左)
                float az = radians(_SunAzimuth);
                float el = radians(_SunElevation);
                float sinEl = max(sin(el), 0.05);
                float2 sunXZ = float2(sin(az), cos(az)) * cos(el);

                // 地面影长方向是世界 XZ 上的 -sunXZ；不再把任何 pitch/yaw 或旧机位常数写进 shader。
                float h = posOS.y - _BaseY;
                float3 shearWorld = float3(-sunXZ.x, 0.0, -sunXZ.y) * (_ShadowLength * h / sinEl);
                float3 squashWorld = float3(0.0, 0.5 * _Squash * h, 0.0);

                // 世界位移转回 sprite 对象空间（保留长度，不做归一化），最终投影交给定版相机矩阵。
                posOS += TransformWorldToObjectDir(shearWorld + squashWorld, false);

                o.positionCS = TransformObjectToHClip(posOS);
                o.uv = TRANSFORM_TEX(v.uv, _MaskTex);
                o.color = v.color * _Color * unity_SpriteColor;
                return o;
            }

            half4 ShadowProjectFragment(Varyings i) : SV_Target
            {
                float2 uv = i.uv;
                half a;
                if (_Softness > 0.0001h)
                {
                    // 4 点对角柔化
                    half2 o1 = half2(_Softness, _Softness);
                    half2 o2 = half2(_Softness, -_Softness);
                    a = SAMPLE_TEXTURE2D(_MaskTex, sampler_MaskTex, uv + o1).a
                      + SAMPLE_TEXTURE2D(_MaskTex, sampler_MaskTex, uv - o1).a
                      + SAMPLE_TEXTURE2D(_MaskTex, sampler_MaskTex, uv + o2).a
                      + SAMPLE_TEXTURE2D(_MaskTex, sampler_MaskTex, uv - o2).a;
                    a *= 0.25h;
                }
                else
                {
                    a = SAMPLE_TEXTURE2D(_MaskTex, sampler_MaskTex, uv).a;
                }

                // 高度权重：地面线以上才算「有高度的投影体」，远端按高度淡出
                float baseUvY = (_BaseY + 0.5 * _SpriteSize.y) / max(_SpriteSize.y, 0.001);
                float hN = saturate((uv.y - baseUvY) / max(1.0 - baseUvY, 0.01));
                half fade = lerp(1.0h, 1.0h - _FadeWithHeight, hN);

                half4 c = _ShadowColor;
                c.a *= a * fade * i.color.a;
                return c;
            }
            ENDHLSL
        }
    }
}
