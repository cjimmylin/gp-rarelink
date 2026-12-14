#!/usr/bin/env bash
# Restore a disease's supplementary text in a new container (D-56 restore step).
# Fetches the supplement files of every paper whose supplement was appended to its Markdown when the
# corpus was built (the "included" rows of the committed conversion.csv), one paper per call so one
# failure cannot lose the rest, then appends them again. The two tracked files the tools rewrite
# (manifest.csv, conversion.csv) are put back from git afterwards, so the registered record is not
# touched. Check the result with quotes_found.py.
#   bash analysis/evidence_correction/restore_supplements.sh lad1
set -u
d="$1"
cd "$(dirname "$0")/../.."
pmids=$(python3 -I -c "
import csv,sys
print(' '.join(sorted({r['pmid'] for r in csv.DictReader(open('data/literature/$d/supplementary/conversion.csv')) if r['status'].startswith('included')})))")
for p in $pmids; do
  .venv/bin/python -m pipeline.extract.corpus.fetch_supplementary --disease "$d" --pmid "$p" --fallback-pmc-cloud --max-file-mb 25 2>&1 | tail -1
  # the tool rewrites the tracked manifest on every call; put the registered one back at once
  git checkout -- "data/literature/$d/supplementary/manifest.csv"
done
git checkout -- "data/literature/$d/supplementary/manifest.csv"
.venv/bin/python -m pipeline.extract.corpus.supplementary_to_text --disease "$d" 2>&1 | tail -2
git diff --stat -- "data/literature/$d/supplementary/conversion.csv" | tail -1
git checkout -- "data/literature/$d/supplementary/conversion.csv"
echo "restore_supplements $d done"
