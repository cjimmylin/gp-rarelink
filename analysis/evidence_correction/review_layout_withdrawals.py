"""Send back the values a correction helper withdrew only because of how a table is laid out (D-56, rules 1.3).

The independent check never sees a withdrawn value, so a helper that withdraws too much goes unnoticed.
Three cases were found by reading the helpers' reasons: tables that print a value once for a block of rows
(merged cells), table cells whose text wraps onto the next lines of the converted table, and sentences that
name no one but stand in the paragraph that describes one patient (one helper quotes the paragraph as an
unbroken span from the sentence that names the patient; another withdraws). Before the merged-cell rule was written, some helpers quoted the printing row and the
claim's own row, and others withdrew the value as "not stated". This lists the withdrawals whose reason
names an empty cell or a missing label, and writes a repair claims file per paper (round 9) so that a
correction helper looks at them again under the rule. It decides nothing itself: the helper may withdraw
again.

  python3 -I analysis/evidence_correction/review_layout_withdrawals.py --disease lad1 --source-run pv1-lad1 --out-dir <scratch>/ec/lad1/pv1/repair9
"""
import argparse, csv, json, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.extract.claude_code import evidence_correction as ec  # noqa: E402

csv.field_size_limit(sys.maxsize)
PATTERN = re.compile(r"empty|no (patient |person )?label|unlabel|not labelled|merged|blank|wrap|names? no (patient|person|one|individual)\b|names nobody|no pronoun", re.I)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--disease", required=True); ap.add_argument("--source-run", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--round", type=int, default=9, help="round number of the repair files written; use one above every round already applied")
    ap.add_argument("--only-files", nargs="*", help="look only at withdrawals whose last decision is in these correction files (e.g. the files of one repair round)")
    a = ap.parse_args()
    ROUND = a.round
    src = ec.run_dir(a.disease, a.source_run)
    new = ec.run_dir(a.disease, ec.corrected_id(a.source_run))
    files = sorted((new / "evidence_correction").glob("*.csv"),
                   key=lambda p: (int(p.stem.split(".r")[1]) if ".r" in p.stem else 0, p.stem))
    last = {}
    for f in files:
        if f.stem.endswith(f".r{ROUND}"):
            continue
        for r in csv.DictReader(f.open(newline="")):
            act = (r.get("action") or "").strip()
            if act == "keep" and ".r" in f.stem:
                continue
            last[(r.get("claim_id") or "").strip()] = (act, (r.get("reason") or "").strip(), f.name)
    ids = {c: v for c, v in last.items() if v[0] == "withdraw" and PATTERN.search(v[1])
           and (not a.only_files or v[2] in a.only_files)}
    by_id = {c["claim_id"]: c for c in ec.load_claims(src)}
    per_paper = ec.chunk_rows(src, [by_id[c] for c in sorted(ids)])
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    for pmid, items in sorted(per_paper.items()):
        for it in items:
            it["rejected_because"] = ("an earlier correction withdrew this value with the reason: \"" + ids[it["claim_id"]][1] +
                                      "\". Look again. Under the merged-cells rule of the instructions, a value printed once for a block "
                                      "of table rows holds for the rows under it; and a cell whose text wraps onto the following "
                                      "line(s) of the converted table belongs to the row it starts in, so quote the row from its "
                                      "label through the wrapped lines as one unbroken span; and a sentence that names no one, standing "
                                      "in the paragraph or case section that describes one patient, can be tied to that patient by "
                                      "quoting one unbroken span of that paragraph from a sentence that names the patient, or that "
                                      "says \"he\", \"she\" or \"her\" (then also quote the sentence that says who that is), "
                                      "through the sentence with the finding. If one of these is the case here, complete the "
                                      "claim; if not, withdraw it again.")
        with (out / f"{pmid}_1.r{ROUND}.csv").open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(items[0].keys()))
            w.writeheader(); w.writerows(items)
    print(json.dumps({"run": new.name, "withdrawals_sent_back": len(ids), "papers": dict(Counter(by_id[c]["pmid"] for c in ids)),
                      "from_files": dict(Counter(v[2] for v in ids.values()))}))


if __name__ == "__main__":
    raise SystemExit(main())
