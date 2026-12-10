#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""硅基宇宙天气线静态闸（2026-12-10）。

只检查自研 SiliconWeather 的契约，不读第三方包，不碰世界权威天气函数。
五条硬闸：
  G1 clean-room：SiWeatherFrame / 测试 / 宿主接线不得出现第三方类型、CZY_ ID、POLYGON。
  G2 契约：五阶段枚举顺序、FX 权重总线、权威宿主 Tick→Dispatch→Apply、粒子/后处理接同一权重。
  G3 meta：新增脚本 meta 必须含 MonoImporter 且 GUID 长度为 60。
  G4 旧写入者收敛：SiliconAtmosphereHost 的 publishGlobals / driveSunlight 默认关，
     季节写入受总闸，阳光三件套受总闸+显式 opt-in 双重门控（SW-07）。
  G5 COZY 桥收敛：CozySiliconBridge 的 autoUpdate 默认关，OnEnable/Update 均受门控，
     手动 Apply() 仍保留（SW-08）。

用法：python engine/Tools/verify_weather_static.py [--self-test]
退出码：0 PASS / 1 FAIL / 2 环境错误。
"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "engine"
FRAME = ENGINE / "Assets/SiliconWeather/Runtime/SiWeatherFrame.cs"
HOST = ENGINE / "Assets/SiliconWeather/Runtime/SiWorldAtmosphere.cs"
LEGACY_HOST = ENGINE / "Assets/SiliconWeather/Runtime/SiliconAtmosphereHost.cs"
PARTICLES = ENGINE / "Assets/SiliconWeather/Runtime/SiliconWeatherParticles.cs"
VOLUME = ENGINE / "Assets/SiliconWeather/Runtime/SiAtmosphereVolumeDriver.cs"
COZY_BRIDGE = ENGINE / "Assets/SiliconWeather/Runtime/CozySiliconBridge.cs"
TESTS = ENGINE / "Assets/SiliconWeather/Tests/EditMode/SiWeatherFrameTests.cs"
METAS = [FRAME.with_suffix(".cs.meta"), TESTS.with_suffix(".cs.meta")]

FORBIDDEN = ["DistantLands", "CozyWeather", "CozySystem", "CZY_", "MISC-049", "POLYGON"]
STAGE_ORDER = ["Reset", "Decide", "Blend", "Propagate", "Dispatch"]


def read(path):
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        print("READ_ERROR=%s %s" % (path, exc))
        return None


def has_forbidden(text):
    upper = text.upper()
    return [token for token in FORBIDDEN if token.upper() in upper]


def enum_order_ok(text):
    block = re.search(r"enum\s+SiFrameStage\s*\{(.*?)\}", text, re.S)
    if not block:
        return False
    names = re.findall(r"\b[A-Z][A-Za-z]+\b", block.group(1))
    names = [n for n in names if n not in ("Range", "Tooltip")]
    return names[:5] == STAGE_ORDER


def check_g1():
    hits = []
    for path in (FRAME, HOST, PARTICLES, VOLUME, TESTS):
        text = read(path)
        if text is None:
            hits.append((str(path), "missing"))
            continue
        bad = has_forbidden(text)
        if bad:
            hits.append((str(path), "forbidden:" + ",".join(bad)))
    print("G1_CLEANROOM_HITS=%d" % len(hits))
    for path, why in hits:
        print("  G1_HIT %s <- %s" % (path, why))
    return hits


def check_g2():
    needed = {
        FRAME: [
            "interface ISiWeatherEffect", "class SiWeatherFxBus", "void Dispatch(",
            "void Tick(float deltaSeconds, SiWeatherRegion region)",
            "public static SiWeatherWeights FromRegion",
        ],
        HOST: ["_frame.Tick(Time.deltaTime, _region)", "_fx.Dispatch(_frame.Current)", "Apply();"],
        PARTICLES: ["ISiWeatherEffect", "_world.Fx.Register(this)", "ApplyWeather(SiWeatherWeights weights)"],
        VOLUME: ["atmosphere.Weights"],
        TESTS: ["CrossfadeIsMonotonicAndNormalized", "DominantChangeFiresOncePerTargetEdge", "FxBusDispatchesSameWeightsToAllEffects"],
    }
    hits = []
    frame_text = read(FRAME)
    if frame_text is None or not enum_order_ok(frame_text):
        hits.append((str(FRAME), "stage-order"))
    for path, needles in needed.items():
        text = read(path)
        if text is None:
            hits.append((str(path), "missing"))
            continue
        for needle in needles:
            if needle not in text:
                hits.append((str(path), "missing:" + needle))
    print("G2_CONTRACT_HITS=%d" % len(hits))
    for path, why in hits:
        print("  G2_HIT %s <- %s" % (path, why))
    return hits


def check_g3():
    hits = []
    for path in METAS:
        text = read(path)
        if text is None:
            hits.append((str(path), "missing"))
            continue
        guid = re.search(r"^guid:\s*(.+?)\s*$", text, re.M)
        if "MonoImporter:" not in text:
            hits.append((str(path), "no-MonoImporter"))
        if not guid or len(guid.group(1)) != 60:
            hits.append((str(path), "bad-guid-len"))
    print("G3_META_HITS=%d" % len(hits))
    for path, why in hits:
        print("  G3_HIT %s <- %s" % (path, why))
    return hits


def legacy_writer_ok(text):
    if "public bool publishGlobals = false;" not in text:
        return False
    if "public bool driveSunlight = false;" not in text:
        return False
    if "if (publishGlobals && driveSunlight)" not in text:
        return False
    return text.count("if (publishGlobals) Shader.SetGlobalFloat(SID_Season,") >= 2


def check_g4():
    hits = []
    text = read(LEGACY_HOST)
    if text is None:
        return [(str(LEGACY_HOST), "missing")]
    if "public bool publishGlobals = false;" not in text:
        hits.append((str(LEGACY_HOST), "master-gate-not-default-off"))
    if "public bool driveSunlight = false;" not in text:
        hits.append((str(LEGACY_HOST), "sunlight-opt-in-not-default-off"))
    if "if (publishGlobals && driveSunlight)" not in text:
        hits.append((str(LEGACY_HOST), "sunlight-not-double-gated"))
    season_gated = text.count("if (publishGlobals) Shader.SetGlobalFloat(SID_Season,")
    if season_gated < 2:
        hits.append((str(LEGACY_HOST), "season-writes-ungated:%d" % season_gated))
    print("G4_LEGACY_WRITER_HITS=%d" % len(hits))
    for path, why in hits:
        print("  G4_HIT %s <- %s" % (path, why))
    return hits


def cozy_bridge_ok(text):
    if "public bool autoUpdate = false;" not in text:
        return False
    if text.count("if (autoUpdate) Apply();") < 2:
        return False
    return True


def check_g5():
    hits = []
    text = read(COZY_BRIDGE)
    if text is None:
        return [(str(COZY_BRIDGE), "missing")]
    if "public bool autoUpdate = false;" not in text:
        hits.append((str(COZY_BRIDGE), "autoupdate-not-default-off"))
    gated = text.count("if (autoUpdate) Apply();")
    if gated < 2:
        hits.append((str(COZY_BRIDGE), "apply-not-double-gated:%d" % gated))
    print("G5_COZY_BRIDGE_HITS=%d" % len(hits))
    for path, why in hits:
        print("  G5_HIT %s <- %s" % (path, why))
    return hits


def self_test():
    clean = "public sealed class SiWeatherFrame { }"
    bad = has_forbidden("// CZY_FogIntensity and DistantLands.Cozy")
    ok_clean = not has_forbidden(clean)
    ok_enum_good = enum_order_ok("enum SiFrameStage { Reset, Decide, Blend, Propagate, Dispatch }")
    ok_enum_bad = not enum_order_ok("enum SiFrameStage { Reset, Propagate, Decide, Blend, Dispatch }")
    g4_good_text = ("public bool publishGlobals = false; public bool driveSunlight = false; "
                    "if (publishGlobals) Shader.SetGlobalFloat(SID_Season, 0); "
                    "if (publishGlobals) Shader.SetGlobalFloat(SID_Season, 0); "
                    "if (publishGlobals && driveSunlight) { }")
    ok_g4_good = legacy_writer_ok(g4_good_text)
    ok_g4_bad = not legacy_writer_ok(g4_good_text.replace("publishGlobals = false",
                                                          "publishGlobals = true"))
    g5_good_text = ("public bool autoUpdate = false; "
                    "void OnEnable(){ if (autoUpdate) Apply(); } "
                    "void Update(){ if (autoUpdate) Apply(); }")
    ok_g5_good = cozy_bridge_ok(g5_good_text)
    ok_g5_bad = not cozy_bridge_ok(g5_good_text.replace("autoUpdate = false",
                                                        "autoUpdate = true"))
    ok_g5_bad_gate = not cozy_bridge_ok(g5_good_text.replace("if (autoUpdate) Apply();",
                                                             "Apply();"))
    ok = (bool(bad) and ok_clean and ok_enum_good and ok_enum_bad and
          ok_g4_good and ok_g4_bad and ok_g5_good and ok_g5_bad and ok_g5_bad_gate)
    print("SELFTEST=%s negative=%s clean=%s enum_good=%s enum_bad=%s g4_good=%s g4_bad=%s "
          "g5_good=%s g5_bad=%s g5_bad_gate=%s" %
          ("PASS" if ok else "FAIL", bool(bad), ok_clean, ok_enum_good, ok_enum_bad,
           ok_g4_good, ok_g4_bad, ok_g5_good, ok_g5_bad, ok_g5_bad_gate))
    return 0 if ok else 1


def main():
    if "--self-test" in sys.argv:
        return self_test()
    print("== SILICON WEATHER STATIC GATE ==")
    hits = check_g1() + check_g2() + check_g3() + check_g4() + check_g5()
    verdict = "PASS" if not hits else "FAIL"
    print("VERDICT=%s" % verdict)
    return 0 if not hits else 1


if __name__ == "__main__":
    sys.exit(main())
