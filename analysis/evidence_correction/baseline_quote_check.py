"""Baseline for the evidence-correction round: how often does a quote name its person?

Script-only measure over every primary run (no paper text needed). For each
person-level value that carries a quote, it checks whether the quote contains
the person's label as printed in the paper, and reports quote length. A quote
without the label is not necessarily wrong (single-patient reports, "our
patient"), so the counts are split by how many people the paper's output holds.

  python3 -I analysis/evidence_correction/baseline_quote_check.py --date 2026-12-14
"""
import argparse, glob, json, re, statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PERSON_TABLES = ("individuals", "variants", "phenotypic_features", "phenotype_checklist")
SKIP = {"pmid", "individual_label_in_paper", "family_label_in_paper", "hpo_label_candidate",
        "hpo_id_candidate", "checklist_feature"}


def fold(s):
    return re.sub(r"\s+", " ", str(s)).strip().lower()


def cell(c):
    """Tolerate the small shape breaks some outputs have."""
    if isinstance(c, dict):
        return c.get("value"), c.get("span")
    return c, None


def spans(sp):
    if sp is None:
        return []
    return [str(x) for x in sp] if isinstance(sp, list) else [str(sp)]


def primary_runs():
    for d in sorted(glob.glob(str(ROOT / "data/extracted/*/*/per_paper"))):
        run = Path(d).parent.name
        if run.startswith("pv1") and not run.endswith("-repeat"):
            yield run, Path(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    a = ap.parse_args()
    out = {"date": a.date, "runs": {}}
    tot = Counter(); lens = []; by_table = defaultdict(Counter)
    for run, d in primary_runs():
        c = Counter()
        for f in sorted(d.glob("*.json")):
            try:
                doc = json.loads(f.read_text())
            except Exception:
                c["unreadable_files"] += 1; continue
            t = doc.get("tables") or {}
            people = {fold(cell(r.get("individual_label_in_paper"))[0]) for r in t.get("individuals") or [] if isinstance(r, dict)}
            many = len(people) > 1
            c["papers"] += 1
            for tab in PERSON_TABLES:
                for r in t.get(tab) or []:
                    if not isinstance(r, dict): continue
                    label = fold(cell(r.get("individual_label_in_paper"))[0])
                    for field, v in r.items():
                        if field in SKIP: continue
                        val, sp = cell(v)
                        ss = spans(sp)
                        if not ss: continue
                        c["values_with_quote"] += 1; by_table[tab]["values_with_quote"] += 1
                        joined = fold(" || ".join(ss))
                        lens.append(len(joined))
                        if len(ss) > 1: c["more_than_one_quote"] += 1
                        named = bool(label) and label in joined
                        if named:
                            c["quote_names_person"] += 1; by_table[tab]["quote_names_person"] += 1
                        elif many:
                            c["no_label_paper_has_several_people"] += 1; by_table[tab]["no_label_paper_has_several_people"] += 1
                        else:
                            c["no_label_single_person_paper"] += 1; by_table[tab]["no_label_single_person_paper"] += 1
        out["runs"][run] = dict(c); tot.update(c)
    out["total"] = dict(tot)
    out["by_table"] = {k: dict(v) for k, v in by_table.items()}
    lens.sort()
    out["quote_length_chars"] = {"median": statistics.median(lens), "p10": lens[len(lens)//10], "p90": lens[9*len(lens)//10],
                                 "under_40": sum(1 for x in lens if x < 40), "n": len(lens)}
    p = ROOT / f"analysis/evidence_correction/baseline_quote_check_{a.date}.json"
    p.write_text(json.dumps(out, indent=1) + "\n")
    n = tot["values_with_quote"]
    print("papers", tot["papers"], "| person-level values with a quote", n)
    for k in ("quote_names_person", "no_label_paper_has_several_people", "no_label_single_person_paper", "more_than_one_quote"):
        print(f"  {k}: {tot[k]} ({100*tot[k]/n:.1f}%)")
    print("  quote length:", out["quote_length_chars"])
    for tab, v in out["by_table"].items():
        m = v["values_with_quote"]
        print(f"  {tab}: {m} values; names person {100*v.get('quote_names_person',0)/m:.1f}%; no label, several people {100*v.get('no_label_paper_has_several_people',0)/m:.1f}%")


if __name__ == "__main__":
    main()
