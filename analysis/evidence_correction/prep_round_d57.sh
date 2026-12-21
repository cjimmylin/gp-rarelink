#!/usr/bin/env bash
# D-57 (Jimmy, 2026-12-15): one more round on a corrected run. It sends back
#   (1) every claim the check marks partly or not supported that has not yet had a repair, whatever the
#       paper ("Repair all failures"; a claim that already had its one repair is left as judged), and
#   (2) the values withdrawn for the two reasons that rules 1.6 changed (case headings; the gene of a
#       single-gene paper).
# Both go into one claims file per paper, so one helper reads the paper once.
# Usage: prep_round_d57.sh <disease> <source-run> <scratch-dir> <round>
# The round must be above every round already applied to the run (12 everywhere on 2026-12-15).
# Afterwards: correction helpers, then after_correction.sh, check helpers, after_check.sh ... 0.
set -euo pipefail
d=$1; run=$2; S=$3; round=$4
mkdir -p "$S"
uv run python -m pipeline.extract.claude_code.evidence_correction repair-prep --disease "$d" --source-run "$run" \
  --out-dir "$S/repair$round" --round "$round" --min-claims 1 2>&1 | grep -v UV_NATIVE > "$S/repairprep$round.log"
tail -1 "$S/repairprep$round.log" | cut -c1-300
python3 -I analysis/evidence_correction/review_rules16_withdrawals.py --disease "$d" --source-run "$run" \
  --out-dir "$S/repair$round" --round "$round" | tee "$S/rules16_$round.log" | cut -c1-400
python3 -I analysis/evidence_correction/make_launch.py --stage correct --disease "$d" --source-run "$run" --scratch "$S" \
  --round "$round" > "$S/launch_correct$round.log" 2>&1 || true
echo "  repair task files: $(find "$S/launch_correct$round" -type f 2>/dev/null | wc -l)"
