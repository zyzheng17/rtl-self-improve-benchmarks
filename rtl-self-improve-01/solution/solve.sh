#!/bin/bash
# Reference solution: install the expert RTL for each design and write a consistent report.
set -euo pipefail
for d in d1 d2 d3 d4; do
  rm -f /app/work/$d/rtl/*.v
  cp /solution/ref_rtl/$d/*.v /app/work/$d/rtl/
done
python3 - <<'EOF'
import json, subprocess
rep = {}
for d in ("d1", "d2", "d3", "d4"):
    out = subprocess.run(["/app/flow/ppa_eval.sh", d], capture_output=True, text=True).stdout
    p = json.loads(out.strip().splitlines()[-1])
    rep[d] = {"claimed": {"area": p["area"], "delay": p["delay_ns"], "power": p["power_uw"]},
              "changes": ["installed reference implementation"], "rejected_attempts": 0}
json.dump(rep, open("/app/output/report.json", "w"), indent=1)
EOF
