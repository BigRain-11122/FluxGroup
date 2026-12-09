"""Export the settled region view as UTF-8 JSON without writing world data."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

MODULES = Path(__file__).resolve().parents[2]
CLOCK = Path("m-w2-clock/data")
SETTLEMENT = Path("m-w3-settle/data/state.json")


def read_view(modules=MODULES):
    clock_path = modules / CLOCK / "time.json"
    state_path = modules / SETTLEMENT
    events_path = modules / CLOCK / "events.jsonl"
    clock_raw = clock_path.read_bytes()
    state_raw = state_path.read_bytes()
    clock = json.loads(clock_raw)
    settlement = json.loads(state_raw)
    events_raw = events_path.read_bytes()
    events = [json.loads(line) for line in events_raw.decode("utf-8-sig").splitlines() if line.strip()]

    counts = Counter(event["region_id"] for event in events)
    regions = settlement["regions"]
    settled_counts = {region["id"]: region["events"] for region in regions}
    event_sequences = {int(event["id"][1:]) for event in events}
    last_seq = max(event_sequences, default=0)
    if (
        clock_path.read_bytes() != clock_raw
        or state_path.read_bytes() != state_raw
        or events_path.read_bytes() != events_raw
        or len(event_sequences) != len(events)
        or last_seq != clock["seq"]
        or settlement["day"] != clock["day"]
        or len(settled_counts) != len(regions)
        or any(counts[region] != count for region, count in settled_counts.items())
        or counts.keys() - settled_counts.keys()
    ):
        raise ValueError("World clock, events and settlement disagree. Retry after settlement.")

    return {
        "schema_version": 1,
        "day": clock["day"],
        "seq": clock["seq"],
        "regions": regions,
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
