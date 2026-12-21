"""Do check helpers judge the same kind of claim the same way? (D-56)

One paper's claims are split over several check helpers. Where many people in a paper have the
same field and value (a cohort's country, a gene symbol), the helpers should agree when the
evidence has the same shape. This groups the judged claims of a corrected run by paper, table,
field and value, and lists the groups in which one helper found most of its claims supported
and another found most of its claims not supported. For each such group it also says whether
the quotes the two sides share are the same (the same general sentences beside each person's
own row), which separates a difference between checkers from a difference between correctors.

  python3 -I analysis/evidence_correction/check_consistency.py --disease lad1 --run-id ec1-pv1-lad1 [--out <json>] [--ids <file>]

--ids writes the source claim ids on the supported side of the groups whose shared quotes are
the same on both sides; repair-prep --extra sends them back with the other side's reason.
"""
import argparse, json, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.extract.claude_code import evidence_correction as ec  # noqa: E402


def quotes_of(cl):
    return [q.strip() for q in (cl.get("span") or "").split(" || ") if q.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--disease", required=True); ap.add_argument("--run-id", required=True)
    ap.add_argument("--min", type=int, default=3); ap.add_argument("--share", type=float, default=0.8)
    ap.add_argument("--out"); ap.add_argument("--ids")
    a = ap.parse_args()
    rd = ec.run_dir(a.disease, a.run_id)
    claims = ec.current_claims(a.disease, a.run_id)
    manifest, rows = ec.load_check(rd)
    groups = defaultdict(lambda: defaultdict(list))
    for cl in claims:
        if cl["class"] != "model":
            continue
        g = ec.accepted(cl, manifest, rows)
        if g is None:
            continue
        groups[(cl["pmid"], cl["table"], cl["field"], cl["value"])][g["chunk"]].append((cl, g))
    split, ids = [], []
    for key, by_chunk in groups.items():
        ok = {c: [x for x in v if x[1]["verdict"] == "supported"] for c, v in by_chunk.items()}
        bad = {c: [x for x in v if x[1]["verdict"] != "supported"] for c, v in by_chunk.items()}
        strict = [c for c, v in by_chunk.items() if len(bad[c]) >= a.min and len(bad[c]) / len(v) >= a.share]
        lenient = [c for c, v in by_chunk.items() if len(ok[c]) >= a.min and len(ok[c]) / len(v) >= a.share]
        if not strict or not lenient:
            continue
        # quotes shared by most claims of a side are the general sentences; a person's own row is not shared
        def shared(cs):
            n = Counter(q for c in cs for cl, _ in by_chunk[c] for q in set(quotes_of(cl)))
            tot = sum(len(by_chunk[c]) for c in cs)
            return {q for q, k in n.items() if k >= 0.5 * tot}
        s_strict, s_len = shared(strict), shared(lenient)
        same = s_strict == s_len
        reasons = Counter(g["reason"][:160] for c in strict for _, g in bad[c])
        row = {"pmid": key[0], "table": key[1], "field": key[2], "value": key[3][:60],
               "strict_chunks": {c: [len(bad[c]), len(by_chunk[c])] for c in strict},
               "lenient_chunks": {c: [len(ok[c]), len(by_chunk[c])] for c in lenient},
               "shared_quotes_same": same, "n_shared_quotes": [len(s_strict), len(s_len)],
               "commonest_reason": reasons.most_common(1)[0][0]}
        split.append(row)
        if same:
            why = reasons.most_common(1)[0][0]
            ids += [(cl["source_claim_id"], why) for c in lenient for cl, _ in ok[c]]
    out = {"run_id": a.run_id, "groups_judged": len(groups), "split_groups": len(split),
           "split_with_same_shared_quotes": sum(r["shared_quotes_same"] for r in split),
           "claims_on_the_supported_side_of_those": len(ids), "groups": split}
    if a.out:
        Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    if a.ids:
        Path(a.ids).write_text(json.dumps(dict(ids), indent=0) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "groups"}))
    for r in split:
        print(json.dumps({k: r[k] for k in ("pmid", "field", "value", "strict_chunks", "lenient_chunks", "shared_quotes_same", "n_shared_quotes")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
