"""Write one task file per chunk for the correction or check helpers (D-56).

The main session then launches each helper with one line: "Read <task file> and carry out
the task it describes." The task text is launch/correct_v1.txt or launch/check_v1.txt with
the chunk's paths filled in. Also prints the chunks still without an output file.

  python3 -I analysis/evidence_correction/make_launch.py --stage correct --disease tangier \
      --source-run pv1-tangier --scratch <scratch>/ec/tangier/pv1
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
csv.field_size_limit(sys.maxsize)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=("correct", "check"), required=True)
    ap.add_argument("--disease", required=True)
    ap.add_argument("--source-run", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--md-dir")
    ap.add_argument("--round", type=int, default=0, help="repair round of the correct stage (claim files <pmid>_1.r<round>.csv)")
    a = ap.parse_args()
    run = ROOT / "data/extracted" / a.disease / f"ec1-{a.source_run}"
    md = Path(a.md_dir) if a.md_dir else ROOT / "data/literature" / a.disease / "fulltext_md"
    sc = Path(a.scratch)
    text = (ROOT / f"analysis/evidence_correction/launch/{a.stage}_v1.txt").read_text()
    if a.stage == "correct":
        out_dir, claim_dir = run / "evidence_correction", sc / ("correct" if not a.round else f"repair{a.round}")
        files = sorted(claim_dir.glob("*.csv"))
    else:
        out_dir, claim_dir = run / "evidence_check_v1", sc / "check"
        files = sorted(claim_dir.glob("*.csv"))
    out_dir.mkdir(parents=True, exist_ok=True)
    launch = sc / f"launch_{a.stage}{a.round or ''}"
    launch.mkdir(parents=True, exist_ok=True)
    todo = []
    for f in files:
        name = f.stem
        pmid = name.split("_")[0]
        n = sum(1 for _ in csv.DictReader(f.open(newline="")))
        out = out_dir / f"{name}.csv"
        t = text.format(PAPER=md / f"{pmid}.md", N=n, CLAIMS=f, OUT=out, SCRATCH=sc / "h" / f"{a.stage}_{name}")
        if a.round:
            t += ("\nThis is a repair round. The claims file shows each claim's present value and quotes, and has an extra column, "
                  "`rejected_because`, saying why that evidence was turned down: by the script that checks quotes word for word, or by an "
                  "independent reader who judged the quotes on their own. Decide each claim afresh under your instructions. Use `complete` "
                  "with better quotes when the paper can show the value for this person, `revise` when the paper states a different value, "
                  "and `withdraw` when it cannot be shown. Use `keep` only when you are sure the present quotes already meet the standard.\n")
        (sc / "h" / f"{a.stage}_{name}").mkdir(parents=True, exist_ok=True)
        (launch / f"{name}.txt").write_text(t)
        if not out.exists():
            todo.append({"chunk": name, "claims": n, "task": str(launch / f"{name}.txt")})
    print(json.dumps({"chunks": len(files), "without_output": len(todo)}))
    for x in todo:
        print(x["chunk"], x["claims"], x["task"])


if __name__ == "__main__":
    main()
