"""硅基世界 · 天气与四季（权威侧纯函数）

为什么在世界侧而不是客户端：天气会被居民行为消费（weather 改机会、改行为），
所以它必须是世界状态的一部分，由权威侧按 day 复算，客户端只读不发明。

设计约束
- 纯函数：weather_for(day, region) 只依赖 (day, region) 与常量，无随机源、无时钟、无 I/O。
- 可复算：同一 day 任何进程、任何机器重跑，字节一致。
- 无新轮子：随机内核沿用世界既有的 xorshift32 语义（与 C# SiRandom 同构），不自造第二套。
- 不写世界：本模块只计算，不落盘；落盘只有 m-w2-clock/m-w3-settle 的既有 writer 能做。

口径（与 DESIGN/WORLD-REFERENCES-v1 的九区结构位对齐，不指涉现实地理）
  九区气候基座按结构位给温差与湿润度偏置：产能洲炎热干燥、能量洲高纬度偏冷、
  法规洲多雾、新洲多变、烂地三区干湿极端。
"""
from __future__ import annotations

import argparse
import json
import math
import sys

DAYS_PER_YEAR = 365
SEASON_DAYS = 91
SEASONS = ("spring", "summer", "autumn", "winter")
WORLD_SEED = 20261209
UINT32 = 0xFFFFFFFF

# 九个结构区（R01..R09）。temperature_offset 单位 °C，wetness_bias 每单位 0..1 偏移。
REGION_CLIMATE = {
    "R01": (-1.0, 0.10),   # 产能洲：大而忙、热、干
    "R02": (-0.5, 0.05),   # 协议洲：标准化、温和
    "R03": (0.5, 0.00),    # 资本洲：写字楼、温和
    "R04": (0.0, 0.18),    # 法规洲：档案与审查、多雾
    "R05": (-2.0, -0.05),  # 能量洲：高纬度、冷而干
    "R06": (1.2, 0.08),    # 新洲：临时街区、热而潮
    "R07": (1.5, -0.20),   # 裂谷
    "R08": (-0.8, 0.02),   # 封锁区
    "R09": (1.8, -0.12),   # 边境
}

# 逐季天气权重（和为 1）。冬季只出 snow 不出 rain，因为均温在冰点附近。
SEASON_WEATHER = {
    "spring": (("clear", 0.34), ("cloudy", 0.28), ("rain", 0.22), ("storm", 0.05), ("fog", 0.11)),
    "summer": (("clear", 0.52), ("cloudy", 0.24), ("rain", 0.14), ("storm", 0.07), ("fog", 0.03)),
    "autumn": (("clear", 0.22), ("cloudy", 0.28), ("rain", 0.26), ("storm", 0.04), ("fog", 0.20)),
    "winter": (("clear", 0.12), ("cloudy", 0.28), ("snow", 0.38), ("storm", 0.02), ("fog", 0.20)),
}

SEASON_MEAN_TEMPERATURE = {"spring": 17.0, "summer": 27.0, "autumn": 15.0, "winter": 2.0}


def _xorshift32(state: int) -> int:
    x = state & UINT32
    x ^= (x << 13) & UINT32
    x ^= x >> 17
    x ^= (x << 5) & UINT32
    return x & UINT32


def seed_of(day: int, region: str, salt: int = 0) -> int:
    """(day, region, salt) -> 非零 32 位种子。

    用 FNV-1a 把字面量揉进种子再走两次 xorshift 打散；同一输入在任何语言里都能复现，
    因为只依赖 32 位整数运算与 UTF-8 字节序。
    """
    h = 2166136261
    for byte in f"{int(day)}|{region}|{int(salt)}".encode("utf-8"):
        h ^= byte
        h = (h * 16777619) & UINT32
    h = _xorshift32(h ^ WORLD_SEED)
    h = _xorshift32(h)
    return h or 1


def next01(state: int) -> tuple[float, int]:
    """xorshift 一步 + 归一化到 [0,1)。返回 (值, 新状态)。"""
    nxt = _xorshift32(state)
    return nxt / 4294967296.0, nxt


def season_of(day: int) -> tuple[str, int, int]:
    """day(从 1 起) -> (季节名, 季节序号 0..3, 本季第几天 1..91)。"""
    day_of_year = (max(1, int(day)) - 1) % DAYS_PER_YEAR
    index = min(3, day_of_year // SEASON_DAYS)
    return SEASONS[index], index, day_of_year - index * SEASON_DAYS + 1


def solar(day: int) -> tuple[float, float]:
    """(sunrise, sunset) 小时。赤道附近 12h 基准 + 季节偏摆 4h（春分/秋分 12h）。"""
    day_of_year = (max(1, int(day)) - 1) % DAYS_PER_YEAR
    phase = day_of_year / DAYS_PER_YEAR
    declination = -math.cos(2.0 * math.pi * phase)
    daylight = 12.0 + 4.0 * declination
    return round(12.0 - daylight / 2.0, 2), round(12.0 + daylight / 2.0, 2)


def _pick_weather(season: str, state: int) -> tuple[str, float, int]:
    table = SEASON_WEATHER[season]
    roll, state = next01(state)
    acc = 0.0
    chosen = table[-1][0]
    for kind, weight in table:
        acc += weight
        if roll < acc:
            chosen = kind
            break
    strength, state = next01(state)
    return chosen, strength, state


def _derive_channels(kind: str, strength: float) -> dict:
    """把 (种类, 强度) 摊成渲染/模拟都吃的通道值，全部 0..1。"""
    s = float(strength)
    channels = {"clear": 0.0, "cloud": 0.0, "rain": 0.0, "snow": 0.0, "fog": 0.0, "storm": 0.0}
    if kind == "clear":
        channels["clear"] = 1.0
        channels["cloud"] = 0.10 + 0.12 * s
    elif kind == "cloudy":
        channels["cloud"] = 0.55 + 0.35 * s
    elif kind == "rain":
        channels["cloud"] = 0.75 + 0.20 * s
        channels["rain"] = 0.35 + 0.55 * s
    elif kind == "snow":
        channels["cloud"] = 0.78 + 0.18 * s
        channels["snow"] = 0.40 + 0.55 * s
    elif kind == "fog":
        channels["cloud"] = 0.45 + 0.30 * s
        channels["fog"] = 0.45 + 0.50 * s
    elif kind == "storm":
        channels["cloud"] = 0.90 + 0.10 * s
        channels["storm"] = 0.50 + 0.50 * s
        channels["rain"] = 0.60 + 0.40 * s
    return {key: round(min(1.0, max(0.0, value)), 4) for key, value in channels.items()}


def region_weather(day: int, region: str) -> dict:
    """单区单日天气。纯函数，可任意重算。"""
    season, season_index, day_of_season = season_of(day)
    offset_temp, wetness_bias = REGION_CLIMATE.get(region, (0.0, 0.0))

    state = seed_of(day, region, 0)
    kind, strength, state = _pick_weather(season, state)
    noise, state = next01(state)
    channels = _derive_channels(kind, strength)

    base_temp = SEASON_MEAN_TEMPERATURE[season]
    temperature = base_temp + offset_temp + (noise - 0.5) * 8.0
    if channels["rain"] > 0.0:
        temperature -= 2.0
    if channels["snow"] > 0.0:
        temperature = min(temperature, 0.5)
    if channels["fog"] > 0.0:
        temperature -= 1.0

    wetness = round(min(1.0, max(0.0, channels["rain"] * 0.9 + channels["storm"] * 0.6 + wetness_bias)), 4)
    snow_cover = round(
        min(1.0, max(0.0, channels["snow"] * 1.1 - max(0.0, temperature) * 0.12)), 4
    )
    wind = round(min(1.0, max(0.0, 0.12 + channels["cloud"] * 0.25 + channels["storm"] * 0.55)), 4)

    return {
        "region": region,
        "season": season,
        "season_index": season_index,
        "day_of_season": day_of_season,
        "kind": kind,
        "intensity": round(strength, 4),
        "cloud": channels["cloud"],
        "rain": channels["rain"],
        "snow": channels["snow"],
        "fog": channels["fog"],
        "storm": channels["storm"],
        "wind": wind,
        "temperature_c": round(temperature, 1),
        "wetness": wetness,
        "snow_cover": snow_cover,
    }


def weather_for(day: int, regions) -> dict:
    """整世界的当日天气。regions 只用于取编号集合，不读其状态。"""
    season, season_index, day_of_season = season_of(day)
    sunrise, sunset = solar(day)
    ids = sorted({str(region) for region in regions})
    per_region = [region_weather(day, region) for region in ids]
    temperatures = [entry["temperature_c"] for entry in per_region] or [0.0]
    return {
        "model": "silicon-weather-v1",
        "seed": WORLD_SEED,
        "day": int(day),
        "season": season,
        "season_index": season_index,
        "day_of_season": day_of_season,
        "sunrise": sunrise,
        "sunset": sunset,
        "daylight_hours": round(sunset - sunrise, 2),
        "temperature_c": {
            "min": round(min(temperatures), 1),
            "mean": round(sum(temperatures) / len(temperatures), 1),
            "max": round(max(temperatures), 1),
        },
        # 数组而不是字典：客户端用 Unity JsonUtility 解析，它不支持字典键。
        "regions": per_region,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="打印某一日九区天气（只读，不写盘）")
    parser.add_argument("day", type=int, nargs="?", default=1)
    parser.add_argument("--regions", default=",".join(sorted(REGION_CLIMATE)))
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args(argv)
    regions = [part for part in args.regions.split(",") if part]
    payload = weather_for(args.day, regions)
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2 if args.pretty else None)
    sys.stdout.buffer.write(text.encode("utf-8") + b"\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
