#!/bin/bash
# One work session on the Mac (bm-m): heartbeat, one full master tick (with lane push),
# then claim jobs in a loop until none are left. Launched every 60s while awake.
set -uo pipefail
cd "$(dirname "$0")"
NODE="${NODE:-bm-m}"
python3 Tools/fleet/fleet_hb.py --node "$NODE" --root "$PWD" || true
python3 Tools/fleet/master_agent.py --node "$NODE" --root "$PWD" || true
for i in 1 2 3 4 5; do
  OUT=$(python3 Tools/fleet/lane_agent.py --node "$NODE" --root "$PWD" --no-fetch 2>&1)
  echo "$OUT"
  [ -n "$OUT" ] || break
  echo "$OUT" | grep -qE "claim|RUNNING|returncode|job|lanes" || break
done
