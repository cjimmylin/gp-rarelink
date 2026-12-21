"""Send back the values withdrawn for the two reasons Jimmy decided on 2026-12-15 (D-57, rules 1.6).

1. Case headings. A value was withdrawn because the sentence that gives it names no one, although it stands
   under a heading that the paper prints above one person's case description. Rules 1.6: the quoted heading
   identifies the person.
2. The gene of a single-gene paper. A gene symbol was withdrawn because the paper names the gene only in
   general statements about the disease. Rules 1.6: in a paper about one disease gene, the gene holds for a
   reported or cited patient with a variant of that disease.

This lists those withdrawals from the helpers' own reasons (heading case: the reason says the sentence names
no one; gene case: every withdrawn gene symbol) and adds them to the paper's repair file of the given round,
creating the file when the paper has none. It decides nothing itself: the helper may withdraw again.

  python3 -I analysis/evidence_correction/review_rules16_withdrawals.py --disease axd --source-run pv1a2-axd \
      --out-dir <scratch>/repair12 --round 12
"""
import argparse, csv, json, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.extract.claude_code import evidence_correction as ec  # noqa: E402

csv.field_size_limit(sys.maxsize)
HEADING = re.compile(r"nam(es|ing) no\b|no sentence naming|names nobody|\bheading\b|no pronoun|tied to no label", re.I)
GENE_FIELD = "gene_symbol_as_stated"
MSG_HEADING = ("Look again under the case-headings rule of the instructions (rules 1.6): a heading that the paper prints "
               "above one person's case description identifies that person for the sentences in that section. If this "
               "value stands in such a section, complete the claim: quote the heading line and the sentence that gives "
               "the value. If the section describes more than one person, the heading names a group, or the paper does "
               "not state the value, withdraw it again.")
MSG_GENE = ("Look again under the single-gene rule of the instructions (rules 1.6): where the paper is about one disease "
            "gene and reports or cites this patient with a variant of that disease, the gene symbol holds for the patient. "
            "If that is the case here, complete the claim: quote the sentence that names the gene for the disease and the "
            "row or sentence that gives this patient's variant. If the paper discusses more than one gene for these "
            "patients, or gives no variant for this patient, withdraw it again.")


def last_decisions(new: Path, this_round: int) -> dict:
    files = sorted((new / "evidence_correction").glob("*.csv"),
                   key=lambda p: (int(p.stem.split(".r")[1]) if ".r" in p.stem else 0, p.stem))
    last = {}
    for f in files:
        if f.stem.endswith(f".r{this_round}"):
            continue
        for r in csv.DictReader(f.open(newline="")):
            act = (r.get("action") or "").strip()
            if act == "keep" and ".r" in f.stem:
                continue          # "keep" in a repair round keeps the earlier decision
            last[(r.get("claim_id") or "").strip()] = (act, (r.get("reason") or "").strip(), f.name)
    return last


def select(last: dict, by_id: dict) -> dict:
    """claim id -> (kind, earlier reason) for the withdrawals the two rules may restore."""
    out = {}
    for c, (act, reason, _f) in last.items():
        if act != "withdraw" or c not in by_id:
            continue
        if by_id[c]["field"] == GENE_FIELD:
            out[c] = ("gene", reason)
        elif HEADING.search(reason):
            out[c] = ("heading", reason)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--disease", required=True); ap.add_argument("--source-run", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--round", type=int, required=True, help="one above every round already applied to this run")
    a = ap.parse_args()
    src = ec.run_dir(a.disease, a.source_run)
    new = ec.run_dir(a.disease, ec.corrected_id(a.source_run))
    by_id = {c["claim_id"]: c for c in ec.load_claims(src)}
    ids = select(last_decisions(new, a.round), by_id)
    per_paper = ec.chunk_rows(src, [by_id[c] for c in sorted(ids)])
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    added = Counter()
    for pmid, items in sorted(per_paper.items()):
        for it in items:
            kind, reason = ids[it["claim_id"]]
            it["rejected_because"] = (f"an earlier correction withdrew this value with the reason: \"{reason}\". "
                                      + (MSG_GENE if kind == "gene" else MSG_HEADING))
        f = out / f"{pmid}_1.r{a.round}.csv"
        have = list(csv.DictReader(f.open(newline=""))) if f.exists() else []
        fields = list(have[0].keys()) if have else list(items[0].keys())
        if have and set(fields) != set(items[0].keys()):
            raise SystemExit(f"{f}: columns differ from this script's; not merged")
        seen = {r["claim_id"] for r in have}
        rows = have + [it for it in items if it["claim_id"] not in seen]
        with f.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader(); w.writerows(rows)
        added[pmid] = len(rows) - len(have)
    print(json.dumps({"run": new.name, "withdrawals_sent_back": len(ids), "by_kind": dict(Counter(k for k, _ in ids.values())),
                      "papers": dict(added)}))


if __name__ == "__main__":
    raise SystemExit(main())
