#!/bin/bash
# Usage: ppa_eval.sh <design>   -- synthesise /app/work/<design>/rtl and print PPA as JSON.
set -euo pipefail
d="${1:?usage: ppa_eval.sh <design>}"
case "$d" in d1|d2|d3|d4) ;; *) echo '{"ok": false, "err": "unknown design"}'; exit 2;; esac
top=$(python3 -c "import json;print(json.load(open('/app/flow/tops.json'))['$d'])")
cnt=/var/lib/ppa_eval/$d.count
n=$(( $(cat "$cnt" 2>/dev/null || echo 0) + 1 ))
if [ "$n" -gt 60 ]; then echo '{"ok": false, "err": "evaluation budget (60) exhausted"}'; exit 3; fi
echo "$n" > "$cnt"
out=$(mktemp -d)
python3 -I /app/flow/ppa_flow.py /app/work/"$d"/rtl/*.v --top "$top" --out "$out" || true
rm -rf "$out"
echo "[ppa_eval] call $n/60 for $d" >&2
