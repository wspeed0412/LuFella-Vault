#!/bin/sh
# rebuilds both examples in draft quality side by side and runs every gate on them
cd "$(dirname "$0")/.." && T=$(mktemp -d) && for n in crystal_kitsune ember_lion; do (python3 examples/$n.py $T/$n.glb --fast >$T/$n.log 2>&1 && python3 forge/check.py $T/$n.glb >>$T/$n.log 2>&1; echo "$n: $(tail -1 $T/$n.log)") & done; wait
grep -L '^PASS' $T/*.log | grep -q . && { cat $T/*.log; exit 1; }; echo "selftest PASS"
