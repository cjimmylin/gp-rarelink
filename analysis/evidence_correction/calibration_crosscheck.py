"""What the correction round did to the claims the PI labelled in calibration (private output).

For each calibration candidate that comes from a corrected run, find its claim in the source
run and report the reference label beside the correction action and, when present, the
independent check's verdict on the corrected claim. Counts only go to the screen; the
per-claim table is written under adjudication/calibration/private/ (git-ignored), because
the calibration items and labels stay out of the repository.

  python3 -I analysis/evidence_correction/calibration_crosscheck.py
"""
import csv, json, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "adjudication/calibration/private"
csv.field_size_limit(sys.maxsize)


def main():
    labels = json.loads((P / "reference_labels.json").read_text())
    cands = list(csv.DictReader((P / "audit_candidates_all/sample.csv").open(newline="")))
    out, c = [], Counter()
    cache = {}
    for cd in cands:
        d = cd["disease"]
        lab = labels.get(cd["item_id"])
        lab = lab.get("rating") if isinstance(lab, dict) else lab
        hit = None
        for src in sorted((ROOT / "data/extracted" / d).glob("pv1*-" + d)):
            if src.name.endswith("-repeat"):
                continue
            new = src.parent / f"ec1-{src.name}"
            if not (new / "evidence_correction_log.csv").exists():
                continue
            if src not in cache:
                claims, docs = [], {}
                for n, cl in enumerate(csv.DictReader((src / "claims.csv").open(newline="")), 1):
                    cl["claim_id"] = f"C{n:06d}"
                    if cl["pmid"] not in docs:
                        docs[cl["pmid"]] = json.loads((src / "per_paper" / f"{cl['pmid']}.json").read_text())
                    rows = (docs[cl["pmid"]].get("tables") or {}).get(cl["table"]) or []
                    rec = rows[int(cl["row"])] if int(cl["row"]) < len(rows) else {}
                    lab_cell = rec.get("individual_label_in_paper")
                    cl["individual"] = (lab_cell.get("value") if isinstance(lab_cell, dict) else "") or ""
                    claims.append(cl)
                log = {r["claim_id"]: r for r in csv.DictReader((new / "evidence_correction_log.csv").open(newline=""))}
                chk = {}
                if (new / "evidence_check_v1.csv").exists():
                    for r in csv.DictReader((new / "evidence_check_v1.csv").open(newline="")):
                        if r.get("source_claim_id"):
                            chk[r["source_claim_id"]] = r
                cache[src] = (claims, log, chk)
            claims, log, chk = cache[src]
            m = [cl for cl in claims if cl["pmid"] == cd["pmid"] and cl["table"] == cd["table"] and cl["field"] == cd["field"]
                 and cl["value"] == cd["value"] and cl["span"] == cd["span"] and cl["individual"] == (cd["individual"] or "")]
            if m:
                hit = (src.name, m[0], log.get(m[0]["claim_id"]), chk, len(m))
                break
        if not hit:
            c["not in a corrected run"] += 1
            continue
        run, cl, lg, chk, n = hit
        action = lg["action"] if lg else "none"
        g = chk.get(cl["claim_id"])
        v = g["verdict"] if g else ("withdrawn" if action == "withdraw" or (lg and lg["row_removed"] == "yes") else "no check yet")
        c[(lab, action, v)] += 1
        out.append({"item_id": cd["item_id"], "run": run, "claim_id": cl["claim_id"], "matches": n, "reference_label": lab, "action": action,
                    "who": lg["who"] if lg else "", "reason": lg["reason"] if lg else "", "check": v})
    (P / "d56").mkdir(exist_ok=True)
    with (P / "d56/calibration_crosscheck.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()) if out else ["item_id"])
        w.writeheader(); w.writerows(out)
    for k, v in sorted(c.items(), key=str):
        print(v, k)


if __name__ == "__main__":
    main()
