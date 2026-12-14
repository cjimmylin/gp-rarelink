"""One table for the evidence-correction round (D-56), from the corrected runs' own quote-free files.

For every corrected run on disk: what the correction did (kept, completed, revised, withdrawn, and why),
how long the quotes were before and after, and what the independent check said the first time it read a
claim and at the end. "First reading" is the verdict in the earliest check chunk that held the claim;
"final" is the verdict that stands on the claim's present value and quotes. Withdrawn values are listed
by field, because the check never sees them: they are the part of the round nobody has verified.

  python3 -I analysis/evidence_correction/summary.py --date 2026-12-14
writes analysis/evidence_correction/summary_<date>.json and prints a Markdown table.
"""
import argparse, csv, json, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.extract.claude_code import evidence_correction as ec  # noqa: E402

csv.field_size_limit(sys.maxsize)


def one(rd: Path) -> dict:
    disease, run_id = rd.parent.name, rd.name
    cs = json.loads((rd / "evidence_correction_summary.json").read_text())
    out = {"disease": disease, "run": run_id, "source_run": cs["source_run"], "claims_reviewed": cs["claims_reviewed"],
           "actions": cs["actions"], "withdraw_reasons": cs["withdraw_reasons"], "papers_not_corrected": cs.get("papers_not_corrected") or [],
           "quote_chars_median": cs["quote_chars_median"], "rows_removed": {k.split(":")[1]: v for k, v in cs["script_rules"].items() if k.startswith("rows_removed") and v}}
    log = list(csv.DictReader((rd / "evidence_correction_log.csv").open(newline="")))
    wd = [r for r in log if r["action"] == "withdraw"]
    out["withdrawn_by_field"] = dict(Counter(f'{r["table"]}.{r["field"]}' for r in wd).most_common())
    out["withdrawn_papers"] = len({r["pmid"] for r in wd})
    out["revised_by_field"] = dict(Counter(f'{r["table"]}.{r["field"]}' for r in log if r["action"] == "revise").most_common())
    f = rd / "evidence_check_v1_summary.json"
    if f.exists():
        ks = json.loads(f.read_text())
        out["check_final"] = {"judged": ks["judged"], **{k: v for k, v in ks["verdicts"].items() if k != "not_judged"},
                              "not_supported": ks["not_supported"], "missing": ks.get("missing", 0)}
        manifest, rows = ec.load_check(rd)
        first = {}
        for ch in manifest["chunks"]:
            for sid in ch["claims"]:
                if sid not in first and sid in rows[ch["chunk"]]:
                    first[sid] = rows[ch["chunk"]][sid]["verdict"]
        c = Counter(first.values())
        out["check_first_reading"] = {"judged": len(first), **dict(c), "not_supported": {"k": len(first) - c["supported"], "n": len(first),
                                      "share": round((len(first) - c["supported"]) / len(first), 6) if first else None}}
        rep = rd / "evidence_correction_check_repairs.json"
        out["claims_sent_back_after_check"] = len(json.loads(rep.read_text())) if rep.exists() else 0
        out["check_helpers"] = len(manifest["chunks"])
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--date", required=True); a = ap.parse_args()
    runs = [one(p.parent) for p in sorted(Path("data/extracted").glob("*/ec1-*/evidence_correction_summary.json"))]
    Path(f"analysis/evidence_correction/summary_{a.date}.json").write_text(json.dumps({"date": a.date, "runs": runs}, indent=1) + "\n")
    print("| Run | Claims reviewed | Kept | Completed | Revised | Withdrawn | Median quote, before → after | Not supported at first reading | Not supported at the end |")
    print("|---|---|---|---|---|---|---|---|---|")
    for r in runs:
        a_ = r["actions"]; q = r["quote_chars_median"]
        f1 = r.get("check_first_reading", {}).get("not_supported"); fe = r.get("check_final", {}).get("not_supported")
        s1 = f'{f1["k"]} of {f1["n"]} ({100 * f1["share"]:.1f}%)' if f1 else "not checked yet"
        se = f'{fe["k"]} of {fe["n"]} ({100 * fe["share"]:.2f}%)' if fe else "not checked yet"
        print(f'| {r["run"]} | {r["claims_reviewed"]:,} | {a_["keep"]:,} | {a_["complete"]:,} | {a_["revise"]} | {a_["withdraw"]} | {q["before"]} → {q["after"]} | {s1} | {se} |')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
