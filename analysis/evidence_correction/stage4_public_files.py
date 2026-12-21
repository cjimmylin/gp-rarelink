"""Stage the Stage 4 outputs of the corrected runs (ec1-*) that may be public (D-46, D-51, D-57).

Public for every corrected run: the quote-free files (summaries, logs, the reconciliation, normalization and
binding tables, the source run's HPO model bindings copied in). A phenopacket carries its evidence quotes, so
it is public only when every paper it cites is openly licensed (public_files.licence); the others stay local
and go to Jimmy in the private package.

  python3 -I analysis/evidence_correction/stage4_public_files.py           # report
  python3 -I analysis/evidence_correction/stage4_public_files.py --add     # git add -f the public ones
"""
import argparse, csv, json, re, subprocess, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from public_files import licence  # noqa: E402

FLAT = ["reconcile_summary.json", "normalization_summary.json", "binding_summary.json", "phenopacket_build.json", "validation_report.json",
        "individuals_reconciled.csv", "merges.csv", "variants_normalized.csv", "hpo_bindings.csv", "disease_bindings.csv",
        "stage4_reconcile.log", "stage4_normalize.log", "stage4_bind.log", "stage4_phenopackets.log", "stage4_validate.log"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--add", action="store_true")
    a = ap.parse_args()
    add, out = [], {}
    for run in sorted((ROOT / "data/extracted").glob("*/ec1-*")):
        d = run.parent.name
        man = {r["pmid"]: r for r in csv.DictReader((ROOT / "data/literature" / d / "manifest.csv").open(newline=""))}
        c = Counter()
        add += [str((run / f).relative_to(ROOT)) for f in FLAT if (run / f).exists()]
        add += [str(p.relative_to(ROOT)) for p in sorted((run / "hpo_model_bindings").glob("*.csv"))]
        lic = {}
        for p in sorted((run / "phenopackets").glob("*.json")):
            pmids = set(re.findall(r"PMID:([A-Za-z0-9]+)", p.read_text()))
            ok = bool(pmids) and all(lic.setdefault(x, bool(licence(d, x, man))) for x in pmids)
            c["phenopackets_public" if ok else "phenopackets_held_back"] += 1
            if ok:
                add.append(str(p.relative_to(ROOT)))
        out[run.name] = dict(c)
    print(json.dumps(out, indent=1))
    if a.add and add:
        for i in range(0, len(add), 200):
            subprocess.run(["git", "add", "-f", *add[i:i + 200]], cwd=ROOT, check=True)
        print("staged", len(add), "files")


if __name__ == "__main__":
    main()
