"""Deal the audit claims of the corrected runs to raters and build each rater's page as a local file
(D-55 design; D-56 and D-57 sample, adjudication/audit_d57/private/sample.csv).

Every claim is read by three raters. The raters rotate through all groups of three, dealt by a seeded
script (design.assign), so loads are equal and every pair of raters shares claims. For each claim two of
its three raters are named the registered pair and the third the tie-breaker (D-55); when --pair-eligible
is given, the pair is taken from those raters where the group allows it and the claim is flagged where it
does not. Each rater's page holds only that rater's claims, in an order of its own, with the common item
numbers (AUD-nnn), no verdict of any kind and nothing that says which claims are 'before' claims.

Who rates is Jimmy's decision; nothing is dealt until the raters are named. Pages are written to the
git-ignored private folder; publishing them is a separate step that needs his word, naming the pages.

  uv run python analysis/assessment_plan/audit_d57_pages.py --raters R1 R2 R3 R4 R5 R6 R8 --dry-run
  uv run python analysis/assessment_plan/audit_d57_pages.py --raters R1 R2 ... [--pair-eligible R1 R2 ...] --date 2026-12-21

The assignment is dealt once: the script refuses to overwrite private/assignment.json.
"""
from __future__ import annotations

import argparse, csv, hashlib, json, random, re, subprocess, sys
from collections import Counter
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from design import assign, describe  # noqa: E402

OUT = ROOT / "adjudication/audit_d57"
PRIV = OUT / "private"
K = 3


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raters", nargs="+", required=True, metavar="R1")
    ap.add_argument("--pair-eligible", nargs="*", metavar="R1", help="raters who may be one of a claim's two registered raters (default: all)")
    ap.add_argument("--date")
    ap.add_argument("--dry-run", action="store_true", help="print loads and shared claims; write nothing")
    a = ap.parse_args()
    if any(not re.fullmatch(r"R[1-9][0-9]?", r) for r in a.raters) or len(set(a.raters)) != len(a.raters) or len(a.raters) < K:
        raise SystemExit("raters are labels like R3, each once, at least three")
    elig = set(a.pair_eligible) if a.pair_eligible is not None else set(a.raters)
    if not elig <= set(a.raters):
        raise SystemExit("--pair-eligible must be among --raters")
    with (PRIV / "sample.csv").open(newline="") as fh:
        rows = list(csv.DictReader(fh))
    seed = (PRIV / "seed.txt").read_text().strip()
    deal = assign(len(rows), len(a.raters), K, f"{seed}:assign:{','.join(a.raters)}")  # type: ignore[arg-type]
    rng = random.Random(f"{seed}:pair:{','.join(a.raters)}")
    items, flagged = {}, 0
    for r, grp in zip(rows, deal):
        g = [a.raters[i] for i in grp]
        ok = [x for x in g if x in elig]
        if len(ok) >= 2:
            pair = sorted(rng.sample(sorted(ok), 2), key=lambda x: int(x[1:]))
        else:
            pair = sorted(rng.sample(g, 2), key=lambda x: int(x[1:]))
            flagged += 1
        items[r["item_id"]] = {"raters": g, "registered_pair": pair, "tie_breaker": next(x for x in g if x not in pair),
                               "pair_within_eligible": len(ok) >= 2}
    load = Counter(x for v in items.values() for x in v["raters"])
    d = describe(deal, len(a.raters))
    summary = {"raters": a.raters, "pair_eligible": sorted(elig, key=lambda x: int(x[1:])), "claims": len(rows), "readings": d["ratings"],
               "claims_per_rater": {r: load[r] for r in a.raters}, "claims_shared_by_a_pair": [d["pair_min"], d["pair_max"]],
               "registered_readings_per_rater": dict(Counter(x for v in items.values() for x in v["registered_pair"])),
               "claims_whose_pair_is_not_within_the_eligible_raters": flagged}
    if a.dry_run:
        print(json.dumps(summary, indent=1))
        return 0
    if not a.date:
        raise SystemExit("--date is needed to write")
    if (PRIV / "assignment.json").exists():
        raise SystemExit("private/assignment.json exists; the assignment is dealt once")
    pages = {}
    for r in a.raters:
        mine = [x for x in rows if r in items[x["item_id"]]["raters"]]
        random.Random(f"{seed}:order:{r}").shuffle(mine)
        dr = PRIV / "raters" / r
        dr.mkdir(parents=True, exist_ok=True)
        with (dr / "sample.csv").open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            for n, x in enumerate(mine, 1):
                w.writerow({**x, "n": n})
        page = PRIV / "pages" / f"o1c_{r}.html"
        page.parent.mkdir(parents=True, exist_ok=True)
        res = subprocess.run([sys.executable, str(ROOT / "adjudication/o1_audit/make_rating_page.py"), "--rater", r, "--sample-dir", str(dr),
                              "--store-prefix", "o1c", "--template", str(OUT / "rating_page_template.html"),
                              "--title", f"Claim audit, rater {r}", "--tab-title", f"Claim Audit {r}", "--out", str(page)],
                             capture_output=True, text=True, check=True, cwd=ROOT)
        info = json.loads(res.stdout[res.stdout.index("{"):])
        pages[r] = {"file": str(page.relative_to(ROOT)), "claims": info["claims"], "quote_parts_not_located": info["quote_parts_not_located"],
                    "store_key": f"o1c-rater-{r}-v1", "sha256": hashlib.sha256(page.read_bytes()).hexdigest()}
    (PRIV / "assignment.json").write_text(json.dumps({"date": a.date, **summary, "items": items, "pages": pages}, indent=1) + "\n")
    pub = {"date": a.date, **summary, "pages": {r: {k: v for k, v in p.items() if k != "file"} for r, p in pages.items()},
           "sha256": {"private/assignment.json": hashlib.sha256((PRIV / "assignment.json").read_bytes()).hexdigest()}}
    (OUT / f"assignment_{a.date}.json").write_text(json.dumps(pub, indent=1) + "\n")
    print(json.dumps(pub, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
