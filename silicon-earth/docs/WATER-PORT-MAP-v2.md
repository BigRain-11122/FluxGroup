# 水体移植：对标全链路理解（v2，2026-12-10）

> 目的：把 SW2 的实现**完整读通**再动手。本文件记录读到的真实管线，不是推测。

## 一、入口与 Pass

\`StylizedWater2_Standard.watershader\`（471 行）：
- Pass「ForwardLit」include 顺序：URP → Input → Common → Fog → Waves → Lighting → Reflections →
  UnderwaterFog/UnderwaterShading → Features → Foam → Caustics → DynamicEffects → Vertex → Tesselation → ForwardPass
- Pass「Depth or Displacement」：同一套 Vertex/Waves 用于深度与位移（水面参与深度，折射/泡沫才正确）

## 二、颜色链（ForwardPass.hlsl，行号已核）

\`\`\`
water.fog = GetWaterDensity(scene, vertexColor.g, _DepthHorizontal, _DepthVertical, _DepthExp);  // :433
baseColor = lerp(_ShallowColor, _BaseColor, water.fog);                                          // :436
baseColor.rgb += saturate(_WaveTint * water.offset.y);
water.fog *= baseColor.a;   water.alpha = baseColor.a;
若 COLOR_ABSORPTION && _REFRACTION：
    baseColor.rgb = GetWaterColor(scene, baseColor.rgb, water.fog, _ColorAbsorption * vFace);     // :443
water.albedo.rgb = baseColor.rgb;
\`\`\`

\`GetWaterDensity\`（:139）：
\`\`\`
depthAttenuation  = 1 - exp(-viewDepth * _DepthHorizontal * 0.1)
heightAttenuation = saturate(lerp(vDepth*_DepthVertical, 1-exp(-vDepth*_DepthVertical), exponential))
density = saturate(max(depthAttenuation, heightAttenuation) - mask)   // mask=顶点色绿
\`\`\`

**结论**：SW2 水色 = 浅/深两色按 density 插值；density 由垂直深度主导（_DepthVertical=8 → 约 4m 即接近 1）；
alpha 取 _BaseColor.a(0.9647)。深水就是 _BaseColor 本色，没有额外提亮项。

## 三、合成顺序（:700 起）

1. 泡沫 = smoothstep(foamMask, foamMask+1, foamTex) × _FoamColor.a，覆盖 albedo
2. 反射权重 = _ReflectionStrength × pow(1.000293-cos, _ReflectionFresnel)，**再减去泡沫/交线**
3. \`albedo = lerp(albedo, lerp(albedo, reflections, mask), _ReflectionLighting)\`
4. 加焦散/高光 → ApplyLighting → 若 _REFRACTION：\`final=lerp(scene.color, final, fog+intersection+foam)\`，且 alpha=edgeFade
5. ApplyFog（水下按 fogMask 屏蔽背面）

## 四、差异对齐表

| 项 | SW2 | 我方 | 状态 |
|---|---|---|---|
| 颜色 | density 插值浅/深 | 已改为同公式 | 已对齐 |
| 深度 | 垂直深度主导 | 已改（\|toCam.y\| 近似） | 已对齐 |
| alpha | _BaseColor.a | 已改 | 已对齐 |
| 反射 | 探针 + 菲涅尔 - 泡沫 | 同 | 已对齐 |
| 泡沫 | 贴图 + mask | 程序化双频 | 结构对齐，贴图待补 |
| 平面反射 | 默认关 | 已关 | 一致 |

## 五、当前阻塞（如实）

现象：把 frag 首行改成 \`return half4(_SiBaseCol.rgb,1)\`，水面仍白；同位置返回常量洋红**能正常显示**。
说明 shader 在跑、float 类 uniform（_DebugDepth）能进，但**颜色(float4)属性没进 shader**。
待查：HDR 颜色在 CBUFFER 的打包、或场景里材质是实例而非资产。

下一步（机械排查）：
1. 输出 \`_SiBaseCol.a\` 灰度图 —— 判断"整体没绑"还是"rgb 被清零"。
2. 用 \`Shader.SetGlobalColor\` 试点 —— 全局能进而材质不能，即确认材质绑定问题。
3. 通了之后按 §二 出图，用平均色对齐 57/125/166，再补泡沫贴图与边缘淡出。
