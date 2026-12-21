#!/usr/bin/env bash
# D-56: stage what may be committed from the corrected runs: the quote-free run files, the check verdict
# files, and (through public_files.py) the per-paper files of papers with an open licence. claims.csv and the
# per-paper files of other papers are never staged (D-46, D-51).
set -euo pipefail
for R in data/extracted/*/ec1-*; do
  for f in evidence_correction_prep.json evidence_correction_summary.json evidence_correction_log.csv evidence_correction_rejected.csv \
           span_check.json evidence_check_v1_chunks.json evidence_check_v1_prep.json evidence_check_v1_claims.csv evidence_check_v1.csv \
           evidence_check_v1_summary.json evidence_check_consistency_round1.json evidence_check_consistency_final.json \
           evidence_correction_check_repairs.json; do
    if [ -f "$R/$f" ]; then git add -f "$R/$f"; fi
  done
  if [ -d "$R/evidence_check_v1" ]; then git add -f "$R/evidence_check_v1" > /dev/null 2>&1; fi
done
python3 -I analysis/evidence_correction/public_files.py --add 2>&1 | tail -1
if git diff --cached --name-only | grep -q "/claims.csv$"; then echo "claims.csv is staged: stop"; exit 1; fi
git diff --cached --stat | tail -1
