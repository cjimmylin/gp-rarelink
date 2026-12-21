#!/usr/bin/env bash
# D-56: the script steps that follow a run's correction helpers (or a repair round):
# apply, span check, check-prep and the check helpers' task files.
# Usage: after_correction.sh <disease> <source-run> <scratch-dir> [round]
# <scratch-dir> is the run's own scratch folder; round is the number of the next repair round (default 2).
set -euo pipefail
d=$1; run=$2; S=$3; round=${4:-2}
schema=pipeline/extract/claude_code/schema_${d}_v5.json
mkdir -p "$S"
uv run python -m pipeline.extract.claude_code.evidence_correction apply --disease "$d" --source-run "$run" \
  --schema "$schema" --repair-dir "$S/repair$round" --round "$round" 2>&1 | grep -v UV_NATIVE > "$S/apply$((round-1)).log"
uv run python -m pipeline.extract.claude_code.span_check --disease "$d" --run-id "ec1-$run" --schema "$schema" 2>&1 \
  | grep -v UV_NATIVE > "$S/span$((round-1)).log"
uv run python -m pipeline.extract.claude_code.evidence_correction check-prep --disease "$d" --run-id "ec1-$run" \
  --out-dir "$S/check" 2>&1 | grep -v UV_NATIVE > "$S/checkprep$((round-1)).log"
python3 -I analysis/evidence_correction/make_launch.py --stage check --disease "$d" --source-run "$run" --scratch "$S" \
  > "$S/launch_check$((round-1)).log" 2>&1
python3 -I - "$d" "$run" "$S" "$round" <<'PY'
import json, sys
d, run, S, rnd = sys.argv[1:5]
R = f"data/extracted/{d}/ec1-{run}"
s = json.load(open(f"{R}/evidence_correction_summary.json"))
sp = json.load(open(f"{R}/span_check.json"))
cp = json.load(open(f"{R}/evidence_check_v1_prep.json"))
keys = lambda o: {k: o[k] for k in o if not isinstance(o[k], (list, dict)) or k in ("actions", "withdraw_reasons")}
print(run, d, "| apply:", json.dumps(keys(s))[:420])
print("  span:", json.dumps({k: v for k, v in sp.items() if not isinstance(v, (list, dict))})[:260])
print("  check-prep:", json.dumps({k: v for k, v in cp.items() if not isinstance(v, (list, dict))})[:260])
PY
echo "  rejected-claim files: $(find "$S/repair$round" -type f 2>/dev/null | wc -l)"
echo "  check task files: $(find "$S/launch_check" -type f 2>/dev/null | wc -l)"
