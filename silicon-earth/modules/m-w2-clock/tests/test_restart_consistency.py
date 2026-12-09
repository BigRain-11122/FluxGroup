"""Check that world advancement is independent of process restarts."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


CLOCK_MODULE = Path(__file__).resolve().parents[1]


def prepare_world(root):
    clock = root / "modules/m-w2-clock"
    (clock / "data").mkdir(parents=True)
    shutil.copyfile(CLOCK_MODULE / "engine.py", clock / "engine.py")
    inputs = {
        "m-w1-regions/data/regions.json": {
            "regions": [{"id": "R01", "name": "Region", "kind": "home"}],
        },
        "m-p1-resident/data/people.json": {
            "people": [
                {"id": "P0001", "called": "Resident A", "region_id": "R01"},
                {"id": "P0002", "called": "Resident B", "region_id": "R01"},
            ],
        },
    }
    for path, payload in inputs.items():
        target = root / "modules" / path
        target.parent.mkdir(parents=True)
        target.write_text(json.dumps(payload), encoding="utf-8")
    return clock


def advance(clock, *batches):
    for days in batches:
        result = subprocess.run(
            [sys.executable, "-B", str(clock / "engine.py"), str(days)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout)


class RestartConsistency(unittest.TestCase):
    def test_interrupted_advance_matches_continuous_advance(self):
        with tempfile.TemporaryDirectory(prefix="silicon-clock-") as directory:
            root = Path(directory)
            continuous = prepare_world(root / "continuous")
            restarted = prepare_world(root / "restarted")
            advance(continuous, 60)
            advance(restarted, 15)
            event_path = restarted / "data/events.jsonl"
            first_history = event_path.read_bytes()
            advance(restarted, 1, 12, 32)

            self.assertEqual(len(first_history.splitlines()), 15)
            restarted_history = event_path.read_bytes()
            self.assertTrue(restarted_history.startswith(first_history))
            self.assertEqual(len(restarted_history.splitlines()), 60)
            self.assertTrue(
                restarted_history == (continuous / "data/events.jsonl").read_bytes(),
                "the generated event stream changes when advancement is split",
            )
            self.assertEqual(
                (restarted / "data/time.json").read_bytes(),
                (continuous / "data/time.json").read_bytes(),
            )


if __name__ == "__main__":
    unittest.main()
