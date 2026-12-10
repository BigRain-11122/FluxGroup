"""Export the settled region view as UTF-8 JSON without writing world data."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

MODULES = Path(__file__).resolve().parents[2]
CLOCK = Path("m-w2-clock/data")
SETTLEMENT = Path("m-w3-settle/data/state.json")

# 天气是世界的规则而不是表现层的发明：模型只住在 m-w2-clock（时间域）一处，
# 这里按路径引用同一份实现，避免出现第二套公式与第二套真相。
if str(MODULES / "m-w2-clock") not in sys.path:
    sys.path.insert(0, str(MODULES / "m-w2-clock"))
import weather as silicon_weather  # noqa: E402


def read_view(modules=MODULES):
    clock_path = modules / CLOCK / "time.json"
    state_path = modules / SETTLEMENT
    events_path = modules / CLOCK / "events.jsonl"
    clock_raw = clock_path.read_bytes()
    state_raw = state_path.read_bytes()
    clock = json.loads(clock_raw)
    settlement = json.loads(state_raw)
    events_raw = events_path.read_bytes()
    events = [
        json.loads(line) for line in events_raw.decode("utf-8-sig").split("\n")
        if line.strip()
    ]

    counts = Counter(event["region_id"] for event in events)
    regions = settlement["regions"]
    settled_counts = {region["id"]: region["events"] for region in regions}
    sequences = {int(event["id"][1:]) for event in events}
    last_seq = max(sequences, default=0)
    if (
        clock_path.read_bytes() != clock_raw
        or state_path.read_bytes() != state_raw
        or events_path.read_bytes() != events_raw
        or len(sequences) != len(events)
        or last_seq != clock["seq"]
        or settlement["day"] != clock["day"]
        or len(settled_counts) != len(regions)
        or any(counts[region] != count for region, count in settled_counts.items())
        or counts.keys() - settled_counts.keys()
    ):
        raise ValueError("World clock, events and settlement disagree. Retry after settlement.")

    # 加法式扩展：weather 只按 day+region 复算，不读、不写任何世界状态。
    # 客户端缺这一块时照旧渲染（RegionView 用 JsonUtility，未知字段是容忍的）。
    return {
        "schema_version": 1,
        "day": clock["day"],
        "seq": clock["seq"],
        "regions": regions,
        "weather": silicon_weather.weather_for(clock["day"], [region["id"] for region in regions]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        payload = json.dumps(read_view(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Region export failed: {exc}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(payload.encode("utf-8") + b"\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
