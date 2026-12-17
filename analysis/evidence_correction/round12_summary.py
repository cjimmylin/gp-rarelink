"""Counts for the D-57 round (round 12, and round 13 for values the apply step refused) on the real runs.

Reads, per run, the claims files sent to the repair helpers (<scratch>/<disease>/<run>/repair12|repair13),
the helpers' decision files in the corrected run folder, and the re-check chunks made after the apply step
(<scratch>/<disease>/<run>/check). Writes counts only: no quotes, no values.

  python3 -I analysis/evidence_correction/round12_summary.py --scratch <dir> --date <YYYY-MM-DD> [--costs <csv>]
"""
import argparse, collections, csv, glob, json, os

RUNS = [(d, r) for d in ("tangier", "lad1", "ssadh", "axd", "ha20", "danon") for r in ("pv1", "pv1a", "pv1a2")]


def rows(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--date", required=True)
    ap.add_argument("--costs")
    a = ap.parse_args()
    out = {"date": a.date, "note": "D-57 round on the 17 corrected runs: every failed claim not yet repaired, and "
           "withdrawals looked at again under rules 1.6. Counts only.", "runs": {}}
    tot = collections.Counter()
    for d, r in RUNS:
        S = f"{a.scratch}/{d}/{r}"
        run = f"data/extracted/{d}/ec1-{r}-{d}"
        if not os.path.isdir(run):
            continue
        c = collections.Counter()
        for rnd in (12, 13):
            for f in sorted(glob.glob(f"{S}/repair{rnd}/*.csv")):
                o = f"{run}/evidence_correction/{os.path.basename(f)}"
                sent = {x["claim_id"]: x for x in rows(f)}
                dec = {x["claim_id"]: x for x in rows(o)} if os.path.exists(o) else {}
                c[f"papers_round{rnd}"] += 1
                for cid, x in sent.items():
                    kind = ("refused_value" if rnd == 13 else
                            "withdrawal_looked_at_again" if "an earlier correction withdrew" in x["rejected_because"] else "failed_claim")
                    c[f"sent.{kind}"] += 1
                    c[f"{kind}.{dec[cid]['action'] if cid in dec else 'no_decision'}"] += 1
        vd = f"{run}/evidence_check_v1"
        for f in glob.glob(f"{S}/check/*.csv"):
            n = len(rows(f))
            k = "recheck.chunks_with_verdict" if os.path.exists(f"{vd}/{os.path.basename(f)}") else "recheck.chunks_waiting"
            c[k] += 1
            c[k.replace("chunks", "claims")] += n
        sp = json.load(open(f"{run}/span_check.json")) if os.path.exists(f"{run}/span_check.json") else {}
        c_out = dict(sorted(c.items()))
        c_out["span_found_rate"] = sp.get("span_found_rate")
        out["runs"][f"ec1-{r}-{d}"] = c_out
        tot.update(c)
    out["total"] = dict(sorted(tot.items()))
    if a.costs:
        cr = rows(a.costs)
        by = collections.defaultdict(lambda: [0, 0.0])
        for x in cr:
            by[x["stage"]][0] += 1
            by[x["stage"]][1] += float(x["usd_estimate"])
        out["helper_transcript_estimate"] = {k: {"helpers": v[0], "usd": round(v[1], 2)} for k, v in sorted(by.items())}
        out["helper_transcript_estimate"]["all"] = {"helpers": len(cr), "usd": round(sum(float(x["usd_estimate"]) for x in cr), 2)}
        out["helpers_wrote_by"] = dict(collections.Counter(x["wrote_by"] for x in cr))
        out["helpers_other_reads"] = sum(int(x["other_reads"]) for x in cr)
    p = f"analysis/evidence_correction/round12_all_papers_{a.date}.json"
    json.dump(out, open(p, "w"), indent=1)
    print(json.dumps({k: out[k] for k in out if k != "runs"}, indent=1))


if __name__ == "__main__":
    main()
