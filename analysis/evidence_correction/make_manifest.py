"""Write runs/<corrected run>/manifest.json for the evidence-correction runs (D-56).

Everything is read from the run folder's own summary files and from the helper cost summary
(helper_costs.py); nothing is typed in. The manifest holds no paper text.

  python3 -I analysis/evidence_correction/make_manifest.py --date 2026-12-14 --costs analysis/evidence_correction/helper_costs_2026-12-14.json
"""
import argparse, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROMPTS = ROOT / "pipeline/extract/claude_code/prompts"
FILES = ["pipeline/extract/claude_code/evidence_correction.py", "pipeline/extract/claude_code/prompts/evidence_correction_v1.md",
         "pipeline/extract/claude_code/prompts/evidence_check_v1.md", "analysis/evidence_correction/launch/correct_v1.txt",
         "analysis/evidence_correction/launch/check_v1.txt"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--costs", required=True)
    ap.add_argument("--costs-d57", help="helper cost summary of the D-57 round (rounds 12 and 13 and their re-check), added as its own block")
    a = ap.parse_args()
    costs = json.loads((ROOT / a.costs).read_text())
    costs57 = json.loads((ROOT / a.costs_d57).read_text()) if a.costs_d57 else None
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    done = []
    for run in sorted((ROOT / "data/extracted").glob("*/ec1-*")):
        cs, ks = load(run / "evidence_correction_summary.json"), load(run / "evidence_check_v1_summary.json")
        if not cs or not ks:
            continue
        disease = run.parent.name
        stages = [s for s in costs["stages"] if s["disease"] == disease and "ec1-" + s["run"] + "-" + disease == run.name]
        man = {
            "run_id": run.name, "disease": disease, "source_run": cs["source_run"], "decision": "D-56 (DECISIONS.md), a pre-registration deviation",
            "manifest_date": a.date, "repository_commit_when_written": commit,
            "what_this_is": ("The source run's values with their evidence corrected: quotes completed so that they show the value and "
                             "who it is about, or the value withdrawn. No value was newly extracted. The source run is unchanged."),
            "served_model": sorted(costs.get("models", {})),
            "served_model_note": "Every helper of the correction round (all runs) reported this model in its transcript.",
            "files": {f: sha(ROOT / f) for f in FILES if (ROOT / f).exists()},
            "note_on_files": ("The two instruction files gained rules while the runs were under way (check rules 1.0 to 1.5; DECISIONS.md, "
                              "D-56). The hashes are of the files as they stood when this manifest was written."),
            "check_rules": ks["instructions"],
            "papers_not_corrected": cs.get("papers_not_corrected"),
            "correction": {k: cs[k] for k in ("claims_reviewed", "actions", "withdraw_reasons", "script_rules", "quote_chars_median",
                                              "rejected_in_last_round", "missing_in_last_round")},
            "check": {k: ks[k] for k in ("judged", "verdicts", "not_supported", "unsupported_or_not_found", "who_not_shown", "value_not_shown",
                                         "misleading_in_paper", "missing", "note")},
            "consistency": {"first_reading": load(run / "evidence_check_consistency_round1.json") and
                            {k: v for k, v in load(run / "evidence_check_consistency_round1.json").items() if not isinstance(v, (list, dict))},
                            "final": load(run / "evidence_check_consistency_final.json") and
                            {k: v for k, v in load(run / "evidence_check_consistency_final.json").items() if not isinstance(v, (list, dict))}},
            "helpers": {"stages": stages, "usd_estimate": round(sum(s["usd_estimate"] for s in stages), 2),
                        "note": "Estimated from helper transcripts with the weights in helper_costs.py; not a billing figure."},
        }
        if costs57:
            st57 = [x for x in costs57["stages"] if x["disease"] == disease and "ec1-" + x["run"] + "-" + disease == run.name]
            man["decision"] = "D-56 and D-57 (DECISIONS.md), pre-registration deviations"
            man["d57_round"] = {"what": ("One more round after Jimmy's answers of 2026-12-15: every claim the check had failed and that had "
                                         "not had a repair went back once, and withdrawals for two reasons that rules 1.6 changed were looked at "
                                         "again; the claims that came back with evidence were checked again."),
                                "helpers": {"stages": st57, "usd_estimate": round(sum(x["usd_estimate"] for x in st57), 2),
                                            "served_model": sorted(costs57.get("models", {}))}}
        out = ROOT / "runs" / run.name
        out.mkdir(parents=True, exist_ok=True)
        (out / "manifest.json").write_text(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
        done.append(run.name)
    print(json.dumps({"manifests": done}))


if __name__ == "__main__":
    main()
