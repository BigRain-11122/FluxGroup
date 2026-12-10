// SiliconToonCore.hlsl 鈥?纭呭熀涓栫晫鑷爺鍗￠€氭覆鏌撳叡鐢ㄥ簱
// 鐗堟潈锛氱鍩轰笘鐣屽師鍒涘疄鐜帮紝2026-12-08銆傚弬鑰?URP 瀹樻柟妗嗘灦涓庡叕寮€鍗￠€氭覆鏌撴妧鏈€濊矾锛屼笉澶嶅埗绗笁鏂逛唬鐮併€?
// 渚濊禆锛歎RP 14.2.0-t1 Core.hlsl锛堣皟鐢ㄦ柟宸插湪 HLSLPROGRAM 鍐?include锛夈€?

#ifndef SILICON_TOON_CORE_INCLUDED
#define SILICON_TOON_CORE_INCLUDED

// ---------------------------------------------------------------------------
// 澶╂皵绯荤粺鍏ㄥ眬鍙橀噺濂戠害锛圫iliconWeather 瀹夸富閫氳繃 Shader.SetGlobal* 鍐欏叆锛宊SW_ 鎴戞柟鍓嶇紑锛夈€?
// 鏈帴鍏ュぉ姘旂郴缁熸椂杩欎簺鍊间负 0锛屼笅闈㈠嚱鏁拌嚜鍔ㄥ洖閫€鍒版潗璐ㄦ湰鍦板弬鏁帮紝淇濊瘉 shader 鍗曠嫭鍙敤銆?
// ---------------------------------------------------------------------------
#ifndef SILICON_WEATHER_GLOBALS
#define SILICON_WEATHER_GLOBALS
float4   _SW_SunDir;        // xyz=鏂瑰悜 w=澶╂皵鍚敤鏃楁爣(鎭?锛岄潪澶槼楂樺害锛涘お闃抽珮搴﹁ _SW_LightColor 寮哄害)
half4    _SW_LightColor;    // rgb=涓诲厜棰滆壊 a=寮哄害
half     _SW_AmbientMin;    // 澶滄櫄鐜鎵樺簳 [0.18,0.25]锛岀櫧澶╂洿浣?
half     _SW_FogDensity;
half4   _SW_FogColor;
half4   _SiSeasonTint;   // 瀛ｈ妭鑹茶皟锛堝涓?SetGlobalColor 鍐欏叆锛涙湭鎺ョ嚎鏃朵负 0 鈫?鍑芥暟鍥為€€鍘熻壊锛?
float4  _SW_Season;      // 鍥涘鏉冮噸 (鏄?澶?绉?鍐?锛屽涓?SiliconAtmosphereHost 宸插啓锛泂hader 渚ф秷璐硅 SiliconSeasonTint
#endif

// 澶╂皵鏄惁鍚敤锛氬涓绘妸 _SW_SunDir.w 缃?1 琛ㄧず姝ｅ湪椹卞姩锛涘惁鍒欑敤鏉愯川/寮曟搸鑷韩鍏夌収銆?
half SiliconWeatherActive()
{
    return step(0.5h, _SW_SunDir.w);
}

// ---------------------------------------------------------------------------
// 鑹查樁閲忓寲锛氭妸杩炵画鐨?NdotL 鎵撴垚纭竟鑹插潡銆?
// 鐢?smoothstep 鐨勭獎杩囨浮鑰岄潪绾?step锛屾姉閿娇涓嬭竟缂樹笉浼氶敮榻块棯鐑侊紱
// _Transition 瓒婂皬瓒?纭?锛? 閫€鍖栦负绾?step銆?
// ---------------------------------------------------------------------------
half SiliconToonStep(half value, half bands, half transition)
{
    // 淇锛?026-12-08 瀹℃煡甯瑼锛夛細鏃у疄鐜版妸"妗ｄ綅褰掍竴鍊?褰?smoothstep 闃堝€煎幓姣斿師濮嬭緭鍏ワ紝
    // 浜х敓闈炲崟璋冮敮榻匡紙0.1->1銆?.25->0銆?.5->0锛夛紝缁濆ぇ澶氭暟鍍忕礌濉屽埌鏆楁。銆傛瑙?鍦ㄨ緭鍏ュ煙閲忓寲锛?
    // 鍙湪鏈。椤堕儴 transition 瀹藉害鍐呭钩婊戣烦鍒颁笅涓€妗ｏ紝淇濊瘉鍗曡皟銆佸彲 AA銆佹。鏁版纭€?
    half v = saturate(value);
    half bn = max(1.0h, bands - 1.0h);
    half x = v * bn;
    half base = floor(x);
    half f = x - base;
    half aa = max(1e-4h, fwidth(x) + transition);
    half s = smoothstep(1.0h - aa, 1.0h, f);
    return saturate((base + s) / bn);
}

// ---------------------------------------------------------------------------
// 鎶楅敮榻胯壊闃讹紙鍊熼壌 ChiliMilk 鐨?StepAntiAliasing 鎬濊矾锛岀嫭绔嬪疄鐜帮級锛?
// 鐢?fwidth 璁╄壊闃惰竟鐣屽湪杩滃涔熶笉閿娇闂儊銆俛tten=闃村奖琛板噺锛岄槾褰卞尯鑷劧钀芥殫娈点€?
// ---------------------------------------------------------------------------
half SiliconToonStepAA(half value, half transition)
{
    half w = fwidth(value) + 1e-4h;
    return saturate((value - transition) / w + 0.5h);
}

// ---------------------------------------------------------------------------
// 姝ｄ氦/閫忚鍙岃矾鎻忚竟澶栨墿閲忥紙鍊熼壌 ColinLeung 鐨勬浜よˉ鍋挎€濊矾锛岀嫭绔嬪疄鐜帮級锛?
// 姝ｄ氦鐩告満涓嬭窛绂讳笉褰卞搷鎶曞奖澶у皬锛岀敤 unity_OrthoParams.y 寰楀埌绛夊鎻忚竟锛?
// 閫忚鐩告満涓嬫寜瑙嗘繁脳FOV 琛ュ伩锛岃繙杩戞弿杈瑰睆骞曞搴︿竴鑷淬€?
// ---------------------------------------------------------------------------
half SiliconToonOutlineExpand(float3 positionWS)
{
    half3 posVS = TransformWorldToView(positionWS).xyz;
    half depth = abs(posVS.z);
    if (unity_OrthoParams.w > 0.5h)   // 姝ｄ氦锛歸=1
        return abs(unity_OrthoParams.y) * 0.0005h;
    return depth * 0.0012h;            // 閫忚锛氶殢娣卞害绾挎€цˉ鍋?
}

// ---------------------------------------------------------------------------
// NPR 鎵╁睍搴?v2 鐨勫墠缃０鏄庯紙瀹氫箟鍦ㄦ枃浠舵湯灏撅級銆?
// 涓轰粈涔堣鍓嶇疆锛欳ore 鍐呯殑 SiliconToonRampColor / SiliconToonPBR 鐜板湪瑕佽皟鐢?v2 鍑芥暟锛?
// HLSL 瑕佹眰琚皟鐢ㄥ嚱鏁板湪浣跨敤鍓嶅彲瑙併€傚０鏄庝笌瀹炵幇绛惧悕蹇呴』閫愬瓧涓€鑷达紝闈欐€侀椄浼氭牳楠屻€?
// ---------------------------------------------------------------------------
half3 SiliconToonRampLUT(half t, half3 shadowTint, half3 midTint, half3 lightTint);
half3 SiliconToonMatcap(half3 normalWS);
half3 SiliconToonAnisoSpec(half3 normalWS, half3 tangentWS, half3 viewWS, half3 lightWS, half power);

// ---------------------------------------------------------------------------
// Ramp 鏌ュ€硷細鎶婅壊闃剁粨鏋滄槧灏勫埌 3 娈靛喎鈫掓殩鑹诧紙鏆楅儴涓嶆榛戯級銆?
// 杩欐槸銆愮函绋嬪簭鍖栧熀绾裤€戯紝淇濇寔鏃犺创鍥俱€佹棤閫掑綊锛汼iliconToonRampLUT 鍦ㄥ叾涔嬩笂鍙犲姞璐村浘瑕嗙洊銆?
// 璋侀渶瑕?鎵嬬粯娓愬彉"鑳藉姏锛屽氨鍦ㄨ皟鐢ㄧ偣鏀圭敤 SiliconToonRampLUT锛坃SiRampOn=0 鏃剁瓑浠蜂簬鏈嚱鏁帮級銆?
// ---------------------------------------------------------------------------
half3 SiliconToonRampColor(half t, half3 shadowTint, half3 midTint, half3 lightTint)
{
    half3 lo = lerp(shadowTint, midTint, saturate(t * 2.0h));
    return lerp(lo, lightTint, saturate(t * 2.0h - 1.0h));
}

// ---------------------------------------------------------------------------
// 瀛ｈ妭鑹茶皟锛氬涓荤敤 Shader.SetGlobalColor("_SiSeasonTint", c) 椹卞姩锛堟槬/澶?绉?鍐悇涓€鑹诧級銆?
// 鏈帴绾挎椂鍏ㄥ眬鍊间负 0锛屾鏃惰繑鍥炲師鑹茶€屼笉鏄箻 0 鈥斺€?鍚﹀垯妞嶈浼氭暣鐗囧彉榛戙€?
// ---------------------------------------------------------------------------
half3 SiliconSeasonTint(half3 albedo)
{
    // 鍙岄€氶亾鍏煎锛氫紭鍏堢敤瀹夸富宸插湪鍐欑殑 _SW_Season 鍥涘鏉冮噸鏄犲皠瀛ｈ妭鑹诧紙淇鏂摼锛夛紝
    // 鏃?_SiSeasonTint 鑻ヨ鏄惧紡璁剧疆鍒欒鐩栥€備袱鑰呴兘鏈帴绾挎椂杩斿洖鍘熻壊锛堥浂鍥炲綊锛夈€?
    // 鐢ㄦ爣閲?lerp 閾捐€岄潪 const 鏁扮粍鈥斺€斿吋瀹?target 2.5 鐨勮€佺紪璇戝櫒銆?
    half4 w = saturate(_SW_Season);
    half seasonSum = dot(w, half4(1.0h, 1.0h, 1.0h, 1.0h));
    if (seasonSum > 1e-3h)
    {
        w /= seasonSum;
        half3 spring = lerp(half3(1.02h, 1.00h, 0.94h), half3(0.88h, 1.05h, 0.92h), w.x); // 澶忊啋鏄?
        half3 autumn = lerp(half3(0.86h, 0.94h, 1.08h), half3(1.06h, 0.90h, 0.72h), w.z); // 鍐啋绉?
        half3 mapped = lerp(spring, autumn, saturate(w.z + w.w));
        return albedo * mapped;
    }
    half3 t = _SiSeasonTint.rgb;
    half active = step(1e-3h, dot(t, half3(1.0h, 1.0h, 1.0h)));
    return lerp(albedo, albedo * t, active);
}

// ---------------------------------------------------------------------------
// 杞粨妫€娴嬶細灞忓箷绌洪棿瀵兼暟娉曪紙涓嶉澶栫敾涓€閬嶈儗闈紝鐪佷竴涓?pass锛夈€?
// 娣卞害浜岄樁瀵?+ 娉曠嚎涓€闃跺缁勫悎锛屼刊瑙嗚寤虹瓚鐨勮浆瑙掑拰椤堕潰杈圭紭閮借兘妫€鍑恒€?
// ---------------------------------------------------------------------------
half SiliconToonEdge(half3 normalWS, half depthEye, half normalStrength, half depthStrength)
{
    half3 dn = fwidth(normalWS);
    half nEdge = saturate(dot(dn, dn) * normalStrength);
    half dEdge = saturate(abs(fwidth(depthEye)) * depthStrength);
    return saturate(max(nEdge, dEdge));
}

// ---------------------------------------------------------------------------
// 闈㈡姇褰?UV锛氬/鍦伴潰鎸変笘鐣屽潗鏍囦富杞存姇褰憋紝鎷兼帴澶勭汗鐞嗕笉鏂紳銆?
// normalWS 鐨勪富杞村喅瀹氱敤 XZ锛堝湴闈級杩樻槸 XY/ZY锛堝闈級銆?
// ---------------------------------------------------------------------------
float2 SiliconToonTriplanarUV(float3 positionWS, half3 normalWS, half scale)
{
    half3 a = abs(normalWS);
    if (a.y >= a.x && a.y >= a.z)
        return positionWS.xz * scale;   // 鍦伴潰
    if (a.x >= a.z)
        return positionWS.zy * scale;   // 澧欓潰锛堟湞 X锛?
    return positionWS.xy * scale;       // 澧欓潰锛堟湞 Z锛?
}

// ===========================================================================
// 鍗￠€?PBR锛圫tylized PBR / PBR-based NPR锛夆€斺€?纭呭熀涓栫晫鐨勬牳蹇冨厜鐓фā鍨?
// 鐗╃悊鍐呮牳淇濈暀锛歮etallic/roughness銆丟GX 楂樺厜鍒嗗竷銆丼chlick Fresnel銆佽兘閲忓畧鎭掞紱
// 椋庢牸鍖栧彧鍦?琛ㄧ幇灞?锛氭妸 NdotL 涓庨珮鍏夊己搴﹀仛鑹查樁鍖?+ 鍐锋殩 ramp锛屽緱鍒板共鍑€鑹插潡鑰岄潪鐓х墖鍐欏疄銆?
// 杩欏氨鏄?鍗￠€?PBR 椋庢牸鍖?锛屽尯鍒簬绾?toon锛堟棤鐗╃悊鍩虹锛変笌绾?PBR锛堟棤椋庢牸鍖栵級銆?
// ===========================================================================

// GGX/Trowbridge-Reitz 娉曠嚎鍒嗗竷锛圲RP 瀹樻柟 BRDF 鐨勭瓑浠峰疄鐜帮紝鐙珛鍐欏嚭閬垮厤渚濊禆鍐呴儴鍑芥暟锛夈€?
half SiliconGGX(half ndh, half roughness)
{
    half a = roughness * roughness;
    half a2 = a * a;
    half d = ndh * ndh * (a2 - 1.0h) + 1.0h;
    return a2 / max(3.14159265h * d * d, 1e-5h);
}

// Schlick Fresnel锛欶0 鐢?metallic 鍐冲畾锛堢數浠嬭川 0.04锛岄噾灞炲彇 albedo锛夈€?
half3 SiliconFresnelSchlick(half cosTheta, half3 f0)
{
    return f0 + (1.0h - f0) * pow(1.0h - cosTheta, 5.0h);
}

// 鍗￠€?PBR 涓诲厜鐫€鑹诧細PBR 楠ㄦ灦 + 鑹查樁鍖栨极鍙嶅皠 + 鑹查樁鍖栭珮鍏夈€?
// albedo 鍩虹鑹?/ metallic 閲戝睘搴?/ roughness 绮楃硻搴?/ specularTint 楂樺厜鑹插亸锛堥鏍煎寲鐢級銆?
// bands/transition 鎺у埗婕弽灏勮壊闃讹紱specBands 鎺у埗楂樺厜鑹查樁锛堝彲鏇村皯锛岄珮鍏夎鍒╄惤锛夈€?
half3 SiliconToonPBR(
    half3 albedo, half metallic, half roughness,
    half3 normalWS, half3 viewDirWS, half3 lightDirWS, half3 lightColor,
    half shadowAtten,
    half bands, half transition, half specBands,
    half3 shadowTint, half3 midTint, half3 lightTint,
    half3 specularTint, half ambientMin)
{
    // 澶╂皵鎺ョ锛氭樇澶滆壊娓╀笌鍏夊悜瑕嗙洊锛堟牳蹇冨簱鍞竴鐨勫ぉ姘旇€﹀悎鐐癸級銆?
    half active = SiliconWeatherActive();
    lightDirWS = lerp(lightDirWS, normalize(_SW_SunDir.xyz), active);
    lightColor = lerp(lightColor, _SW_LightColor.rgb * _SW_LightColor.a, active);
    ambientMin = lerp(ambientMin, _SW_AmbientMin, active);

    half3 n = normalize(normalWS);
    half3 v = normalize(viewDirWS);
    half3 l = normalize(lightDirWS);
    half3 h = normalize(v + l);

    half ndl = dot(n, l);
    half ndh = saturate(dot(n, h));
    half vdh = saturate(dot(v, h));

    // --- 婕弽灏勶細Lambert 鐗╃悊椤癸紝浣嗙敤鑹查樁+ramp 椋庢牸鍖栵紙鍘荤収鐗囨劅锛?---
    // 闃村奖琛板噺骞跺叆鑹查樁杈撳叆锛堝€熼壌楂樻槦瀹炶返锛夛細闃村奖鍖鸿嚜鐒惰惤鍒?ramp 鏆楁锛屼笉琚暣浣撲箻榛戝悶鎺夈€?
    half lit = ndl * 0.5h + 0.5h;                     // half-lambert 淇濇殫闈㈠彲璇?
    lit *= lerp(1.0h, saturate(shadowAtten * 1.6h), 0.65h);
    half stepped = SiliconToonStep(lit, bands, transition);
    // 绫冲搱娓哥骇 Ramp锛歘SiRampOn=0 鏃?RampLUT 鍐呴儴鍥為€€绋嬪簭鍖栦笁娈佃壊锛堥浂鍥炲綊锛夛紱
    // 瀹夸富缁戝畾鎵嬬粯 _SiRampTex 骞舵墦寮€寮€鍏冲悗锛屽叏閮?PBR 鐗╀欢鑷姩鍒囧埌娓愬彉鏌ヨ〃銆?
    half3 ramp = SiliconToonRampLUT(stepped, shadowTint, midTint, lightTint);
    half3 kd = albedo * (1.0h - metallic);             // 閲戝睘鏃犳极鍙嶅皠锛堣兘閲忓畧鎭掞級
    half3 diffuse = kd * ramp * lightColor;

    // --- 楂樺厜锛欸GX * Fresnel锛屽啀鍋氳壊闃跺寲锛堝崱閫氶珮鍏?骞插噣浜潡锛?---
    half3 f0 = lerp(half3(0.04h, 0.04h, 0.04h), albedo, metallic);
    half3 fresnel = SiliconFresnelSchlick(vdh, f0);
    half D = SiliconGGX(ndh, max(0.08h, roughness));
    half specRaw = saturate(D * saturate(ndl) * specularTint.r);
    half specStepped = SiliconToonStep(specRaw, specBands, transition);
    half3 specular = fresnel * specStepped * lightColor * specularTint.rgb;

    // --- 鐜鎵樺簳锛氬鏅氫笉姝婚粦锛屽喎鏆栫敱 shadowTint 鍐冲畾 ---
    half3 ambient = kd * lerp(shadowTint, half3(1.0h, 1.0h, 1.0h), ambientMin);

    // 绫冲搱娓哥骇 Matcap锛氶噾灞?鐜荤拑鐨勭幆澧冪悆鍙嶅皠锛屾寜 metallic 鏉冮噸鍙犲姞銆?
    // _SiMatcapStrength 榛樿 0 鈫?杩欎竴椤规亽涓?0锛堥浂鍥炲綊锛夈€?
    half3 matcap = SiliconToonMatcap(n) * saturate(metallic) * saturate(_SiMatcapStrength);
    return diffuse + specular + ambient + matcap;
}

// ---------------------------------------------------------------------------
// 鏃х増绾崱閫氬厜鐓э紙淇濈暀缁?Sky/Particle 绛夐潪 PBR 鍒嗘敮锛屾垨闇€瑕佹瀬绠€琛ㄧ幇鏃剁敤锛夈€?
// ---------------------------------------------------------------------------
half3 SiliconToonLighting(
    half3 albedo, half3 normalWS, half3 lightDirWS, half3 lightColor,
    half bands, half transition, half3 shadowTint, half3 midTint, half3 lightTint, half ambientMin)
{
    half active = SiliconWeatherActive();
    lightDirWS = lerp(lightDirWS, normalize(_SW_SunDir.xyz), active);
    lightColor = lerp(lightColor, _SW_LightColor.rgb * _SW_LightColor.a, active);
    ambientMin = lerp(ambientMin, _SW_AmbientMin, active);
    half ndl = dot(normalize(normalWS), normalize(lightDirWS));
    half lit = ndl * 0.5h + 0.5h;
    half stepped = SiliconToonStep(lit, bands, transition);
    half3 ramp = SiliconToonRampLUT(stepped, shadowTint, midTint, lightTint);
    half3 ambient = lerp(shadowTint, half3(1.0h, 1.0h, 1.0h), ambientMin);
    return albedo * lerp(ambient, ramp, stepped) * lightColor;
}

// ===========================================================================
// 绫冲搱娓哥骇 NPR 鎵╁睍搴?v2锛?026-12-10锛夈€傝璁″師鍒欙細鍏ㄩ儴銆屼腑鎬ч粯璁?= 闆跺洖褰掋€嶃€?
// ramp / matcap / rim 璧?**鍏ㄥ眬 uniform**锛堢敱 SiToonExtensionDriver 缁?Shader.SetGlobal*
// 椹卞姩锛屽悓 _SW_* 澶╂皵閫氶亾鍙ｅ緞锛夛紝**涓嶈繘 UnityPerMaterial CBUFFER** 鈥斺€?杩欐牱鎺ョ嚎闆?CBUFFER
// 鏀瑰姩銆侀浂璺?pass 涓€鑷存€ч闄┿€傛湭椹卞姩鏃跺叏灞€鍊间负 0锛屽嚱鏁拌嚜鍔ㄥ洖閫€/鍏抽棴銆?
// ===========================================================================
#ifndef SILICON_TOON_EXT_GLOBALS
#define SILICON_TOON_EXT_GLOBALS
TEXTURE2D(_SiRampTex);       SAMPLER(sampler_SiRampTex);
TEXTURE2D(_SiMatcapTex);     SAMPLER(sampler_SiMatcapTex);
half  _SiRampOn;             // 0=鍏?绋嬪簭鍖栦笁娈佃壊)锛?=鏌?ramp 璐村浘
half  _SiMatcapStrength;     // matcap 鍙犲姞寮哄害
half4 _SiRimColorG;          // 鍏ㄥ眬杈圭紭鍏夎壊锛堟敞鎰忓悗缂€ G锛岄伩鍏嶄笌 Character 鏉愯川绾?_SiRimColor 鍐茬獊锛?
half  _SiRimPowerG;          // 杈圭紭鍏夐攼搴︼紙瓒婂ぇ瓒婄獎锛?
half  _SiRimSizeG;           // 杈圭紭鍏夊搴﹂伄缃?
half  _SiRimStrengthG;       // 杈圭紭鍏夋€诲己搴︼紙0=鏃狅級
half  _SiAnisoPower;         // 鍚勫悜寮傛€ч珮鍏夐攼搴?
half  _SiAnisoStrength;      // 鍚勫悜寮傛€ч珮鍏夊己搴︼紙0=鏃狅級
half  _SiDitherOn;           // 鎶栧姩婧惰В寮€鍏筹紙0=纭鍒囬浂鍥炲綊锛?
#endif

// 1D Ramp 娓愬彉璐村浘鏌ヨ〃锛歵鈭圼0,1] 鏄犲皠鍒版墜缁樻笎鍙橈紝_SiRampOn=0 鍥為€€绋嬪簭鍖栦笁娈佃壊銆?
half3 SiliconToonRampLUT(half t, half3 shadowTint, half3 midTint, half3 lightTint)
{
    half3 proc = SiliconToonRampColor(t, shadowTint, midTint, lightTint);
    half3 tex  = SAMPLE_TEXTURE2D(_SiRampTex, sampler_SiRampTex, float2(saturate(t), 0.5h)).rgb;
    return lerp(proc, tex, saturate(_SiRampOn));
}

// Matcap 鐜鐞冭创鍥撅紙閲戝睘/鐜荤拑鍙嶅皠锛屾寜瑙嗗浘绌洪棿娉曠嚎鍙?UV锛夈€?
half3 SiliconToonMatcap(half3 normalWS)
{
    half3 vn = normalize(mul((float3x3)UNITY_MATRIX_V, normalWS));
    float2 uv = vn.xy * 0.5h + 0.5h;
    return SAMPLE_TEXTURE2D(_SiMatcapTex, sampler_SiMatcapTex, uv).rgb * saturate(_SiMatcapStrength);
}

// 鍏ㄥ眬杈圭紭鍏夛紙Fresnel 鑳屽厜鍒嗙锛夛細淇瑙掍笅璁╃墿浣撲粠琛楁櫙閲屽垎绂诲嚭鏉ャ€?
half3 SiliconToonRimG(half3 normalWS, half3 viewWS)
{
    half ndv  = saturate(dot(normalize(normalWS), normalize(viewWS)));
    half fres = pow(1.0h - ndv, max(0.5h, _SiRimPowerG));
    half mask = smoothstep(1.0h - saturate(_SiRimSizeG), 1.0h, fres);
    return _SiRimColorG.rgb * (mask * saturate(_SiRimStrengthG));
}

// 鎶栧姩婧惰В锛圠OD 娣″嚭 / 閫忔槑杩囨浮锛孏enshin 杩滄櫙鐢級锛氳繑鍥炲甫鍣０闃堝€肩殑 alpha銆?
half SiliconToonDither(float2 screenPos, half alpha)
{
    half ign = frac(sin(dot(screenPos, float2(12.9898h, 78.233h))) * 43758.5453h);
    return alpha - ign;
}

// Alpha 瑁佸垏鍖呰锛歘SiDitherOn=0 鏃剁瓑浠蜂簬纭?clip(alpha-cutoff)锛堥浂鍥炲綊锛夛紱
// 鎵撳紑鍚庣敤鎶栧姩闃堝€煎仛杞竟婧惰В銆傛斁鍦?Core锛屽洓鏀笉閫忔槑 shader 鍏辩敤锛岄伩鍏嶅悇鑷疄鐜版紓绉汇€?
void SiliconToonAlphaClip(float2 screenPos, half alpha, half cutoff)
{
    half a = lerp(alpha - cutoff, SiliconToonDither(screenPos, alpha) - cutoff,
                  saturate(_SiDitherOn));
    clip(a);
}

// 鍚勫悜寮傛€ч珮鍏夛紙澶村彂 / 鎷変笣閲戝睘锛夈€?
half SiliconToonAnisoSpec(half3 normalWS, half3 tangentWS, half3 viewWS, half3 lightWS, half power)
{
    half3 t  = normalize(tangentWS - normalWS * dot(normalWS, tangentWS));
    half3 h  = normalize(viewWS + lightWS);
    half  th = dot(t, h);
    return pow(saturate(sqrt(max(0.0h, 1.0h - th * th))), max(1.0h, power));
}

#endif // SILICON_TOON_CORE_INCLUDED
