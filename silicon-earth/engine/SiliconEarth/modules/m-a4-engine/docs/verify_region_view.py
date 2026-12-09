"""Verify the first-street Windows build shows the settled region view.

One command, one exit code: runs the built player in headless self-check mode,
compares what it loaded with the world export, then proves a bad snapshot is
rejected by corrupting a copy and restoring it.
"""
import json
import subprocess
import tempfile
from pathlib import Path
import sys

MODULE = Path(__file__).resolve().parents[1]
BUILD = MODULE.parents[1] / "engine" / "Build" / "Windows"
EXE = BUILD / "SiliconEarth.exe"
SNAPSHOT = BUILD / "region-view.json"
TIMEOUT = 120


def self_check(log):
    completed = subprocess.run(
        [str(EXE), "-batchmode", "-nographics", "-selfcheck", "-logFile", str(log)],
        timeout=TIMEOUT,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    return completed.returncode, text


def main():
    problems = []

    for path in (EXE, SNAPSHOT):
        if not path.exists():
            problems.append("missing " + str(path))
    if problems:
        print("REGION-VIEW FAIL " + "; ".join(problems))
        return 1

    view = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "selfcheck.log"
        code, text = self_check(log)
        if code != 0:
            problems.append("selfcheck exited " + str(code))
        if "SELFCHECK OK" not in text:
            problems.append("selfcheck did not report OK")
        if "schema=1" not in text:
            problems.append("selfcheck schema mismatch")
        if "day=" + str(view["day"]) not in text:
            problems.append("selfcheck day differs from snapshot")
        if "regions=" + str(len(view["regions"])) not in text:
            problems.append("selfcheck region count differs from snapshot")

        backup = SNAPSHOT.read_text(encoding="utf-8")
        try:
            broken = dict(view)
            broken["schema_version"] = 99
            SNAPSHOT.write_text(json.dumps(broken, ensure_ascii=False), encoding="utf-8")
            log = Path(tmp) / "negative.log"
            code, text = self_check(log)
            if code == 0:
                problems.append("bad schema exited 0")
            if "SELFCHECK FAIL" not in text:
                problems.append("bad schema was not rejected")
        finally:
            SNAPSHOT.write_text(backup, encoding="utf-8")

    if problems:
        print("REGION-VIEW FAIL " + "; ".join(problems))
        return 1

    print("REGION-VIEW OK day={0} regions={1} snapshot={2}".format(
        view["day"], len(view["regions"]), SNAPSHOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
