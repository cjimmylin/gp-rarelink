#!/usr/bin/env bash
# D-56: once a run's repair round is checked, write the two withdrawal reviews' claim files and task files:
# round 8 (withdrawal_consistency.py, run once per run) and round 9 (review_layout_withdrawals.py).
# Usage: after_repair_reviews.sh <disease> <source-run> <scratch-dir>
set -euo pipefail
d=$1; run=$2; S=$3
python3 -I analysis/evidence_correction/withdrawal_consistency.py --disease "$d" --source-run "$run" --out-dir "$S/repair8" 2>&1 | tail -1 | cut -c1-300
python3 -I analysis/evidence_correction/review_layout_withdrawals.py --disease "$d" --source-run "$run" --out-dir "$S/repair9" --round 9 2>&1 | tail -1 | cut -c1-300
for r in 8 9; do
  if [ -n "$(find "$S/repair$r" -type f 2>/dev/null | head -1)" ]; then
    python3 -I analysis/evidence_correction/make_launch.py --stage correct --disease "$d" --source-run "$run" --scratch "$S" --round "$r" > "$S/launch_correct$r.log" 2>&1
  fi
  echo "  round $r task files: $(find "$S/launch_correct$r" -type f 2>/dev/null | wc -l)"
done
