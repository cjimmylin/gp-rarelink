"""Proof that restored paper text is the text a run read: re-find every quote of the run.

Reads a run's claims.csv (written by span_check when the run was made) and searches each
quote in the Markdown now in the container, with span_check's own two matching levels.
Writes nothing into the run folder.

  uv run python analysis/evidence_correction/quotes_found.py --disease tangier --run-id pv1-tangier
"""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from pipeline.extract.claude_code.span_check import norm_exact, norm_lenient

csv.field_size_limit(sys.maxsize)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--disease", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--md-dir")
    a = ap.parse_args()
    md_dir = Path(a.md_dir) if a.md_dir else Path("data/literature") / a.disease / "fulltext_md"
    rd = Path("data/extracted") / a.disease / a.run_id
    texts, c, per = {}, Counter(), defaultdict(Counter)
    for cl in csv.DictReader((rd / "claims.csv").open(newline="")):
        if not cl["span"]:
            continue
        p = cl["pmid"]
        if p not in texts:
            f = md_dir / f"{p}.md"
            texts[p] = (norm_exact(f.read_text()), norm_lenient(f.read_text())) if f.exists() else None
        if texts[p] is None:
            c["no_text"] += 1; per[p]["no_text"] += 1
            continue
        for q in cl["span"].split(" || "):
            ok = norm_exact(q) in texts[p][0] or norm_lenient(q) in texts[p][1]
            was = cl["found"] != "not_found"
            k = "found" if ok else ("lost" if was else "not_found_then_either")
            c[k] += 1; per[p][k] += 1
    bad = {p: dict(v) for p, v in per.items() if v["lost"] or v["no_text"]}
    print(json.dumps({"run": a.run_id, "quotes": dict(c), "papers": len(per), "papers_with_lost_quotes_or_no_text": bad}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
