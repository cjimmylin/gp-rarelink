#!/usr/bin/env bash
# D-56: the script steps that follow a run's check helpers: merge the verdicts, look for groups judged two
# ways, and write the repair claim files and task files for the next round.
# Usage: after_check.sh <disease> <source-run> <scratch-dir> <next-round> [min-claims]
# With next-round 0 it only merges and writes the final consistency file (no repair round).
set -euo pipefail
d=$1; run=$2; S=$3; round=$4; min=${5:-5}
R=data/extracted/$d/ec1-$run
uv run python -m pipeline.extract.claude_code.evidence_correction check-merge --disease "$d" --run-id "ec1-$run" 2>&1 \
  | grep -v UV_NATIVE > "$S/merge_before$round.log"
tag=$([ "$round" = 0 ] && echo final || echo "round$((round-1))")
python3 -I analysis/evidence_correction/check_consistency.py --disease "$d" --run-id "ec1-$run" \
  --out "$R/evidence_check_consistency_$tag.json" --ids "$S/consistency_ids_$tag.json" > "$S/consistency_$tag.log" 2>&1
python3 -I - "$R" "$S/consistency_$tag.log" <<'PY'
import json, sys
R, log = sys.argv[1:3]
d = json.load(open(f"{R}/evidence_check_v1_summary.json"))
v = d["verdicts"]; bad = v.get("partially_supported", 0) + v.get("unsupported", 0) + v.get("span_not_found", 0)
print(d["run_id"], "| judged", d["judged"], "| not supported", bad, f"({100 * bad / max(d['judged'], 1):.2f}%)", {k: v[k] for k in v if k != "not_judged"}, "| missing", d["missing"])
print("  consistency:", open(log).read().strip().splitlines()[-1][:200])
PY
if [ "$round" != 0 ]; then
  uv run python -m pipeline.extract.claude_code.evidence_correction repair-prep --disease "$d" --source-run "$run" \
    --out-dir "$S/repair$round" --round "$round" --min-claims "$min" --extra "$S/consistency_ids_$tag.json" 2>&1 \
    | grep -v UV_NATIVE > "$S/repairprep$round.log"
  tail -1 "$S/repairprep$round.log" | cut -c1-300
  python3 -I analysis/evidence_correction/make_launch.py --stage correct --disease "$d" --source-run "$run" --scratch "$S" \
    --round "$round" > "$S/launch_correct$round.log" 2>&1 || true
  echo "  repair task files: $(find "$S/launch_correct$round" -type f 2>/dev/null | wc -l)"
fi
