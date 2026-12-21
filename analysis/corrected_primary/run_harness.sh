#!/usr/bin/env bash
# D-57: concordance (O2) and gap candidates (O3) for the corrected registered runs, and for the registered
# runs against the same snapshot, so the two are compared on one reference.
# Usage: run_harness.sh <snapshot-dir> <date>
# Writes analysis/corrected_primary/<date>/{o2_registered,o2_corrected,o3_registered,o3_corrected}.
# The o3 folders hold quotes of papers that are not openly licensed in candidates.csv (example_spans) and
# evidence_rows.jsonl; those two files are git-ignored and a quote-free candidates_public.csv is written.
set -euo pipefail
snap=$1; day=$2; O=analysis/corrected_primary/$day
mkdir -p "$O"
uv run python -m pipeline.harness.concordance_o2 --snapshot "$snap" --out "$O/o2_registered" --title "registered runs, snapshot $day" > "$O/o2_registered.log" 2>&1
uv run python -m pipeline.harness.concordance_o2 --snapshot "$snap" --run-prefix ec1-pv1 --out "$O/o2_corrected" --title "corrected runs, snapshot $day" > "$O/o2_corrected.log" 2>&1
uv run python -m pipeline.harness.gap_candidates --snapshot "$snap" --out "$O/o3_registered" > "$O/o3_registered.log" 2>&1
uv run python -m pipeline.harness.gap_candidates --snapshot "$snap" --run-prefix ec1-pv1 --verdict-file evidence_check_v1.csv --out "$O/o3_corrected" > "$O/o3_corrected.log" 2>&1
python3 -I - "$O" <<'PY'
import csv, sys
from pathlib import Path
O = Path(sys.argv[1])
for k in ("o3_registered", "o3_corrected"):
    rows = list(csv.DictReader((O / k / "candidates.csv").open(newline="")))
    cols = [c for c in rows[0] if c != "example_spans"]
    with (O / k / "candidates_public.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows({c: r[c] for c in cols} for r in rows)
    print(k, len(rows), "candidates")
PY
