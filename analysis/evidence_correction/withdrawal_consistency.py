"""Send back withdrawals that another correction helper, on the same paper, did not make (D-56).

The independent check never sees a withdrawn value, so nothing downstream catches a helper that
withdraws what a colleague, reading the same paper, showed with quotes. Large papers are split
into several chunks, each read by a different helper, and the helpers do disagree: in one paper
a table abbreviation that the legend spells slightly differently was accepted by one helper and
withdrawn as an undefined symbol by two others.

This script groups the model claims of a paper by (table, field, value, row context: the feature,
variant or other thing the row is about). Where the helper of one chunk
withdrew claims of a group for a reason that is about the kind of claim (not stated, general
statement, undefined symbol, stacked cell) and the helper of a different chunk completed, kept or revised
claims of the same group (a claim's reader is the helper of the last file that listed it, so a repair helper
who was shown both sides and decided them differently is not counted as a disagreement), it writes both sides of the group to one repair claims file per paper (round 8): the withdrawn
claims with the other helper's quotes for one claim they showed, and the shown claims with the reason
the other helper gave for withdrawing. One correction helper then reads the whole group and decides it
by one standard. The script decides nothing itself: the helper may withdraw again, or withdraw more. Withdrawals for a contradiction are left alone,
because a contradiction is about one person. Withdrawals that review_layout_withdrawals.py sends
back (round 9) are left to that script.

  python3 -I analysis/evidence_correction/withdrawal_consistency.py --disease ha20 --source-run pv1-ha20 --out-dir <scratch>/ec/ha20/pv1/repair8
"""
import argparse, csv, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.extract.claude_code import evidence_correction as ec  # noqa: E402

csv.field_size_limit(sys.maxsize)
ROUND = 8
KIND_REASONS = ("not_stated", "general_statement", "undefined_symbol", "stacked_cell")
LAYOUT = re.compile(r"empty|no (patient |person )?label|unlabel|not labelled|merged|blank", re.I)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--disease", required=True); ap.add_argument("--source-run", required=True)
    ap.add_argument("--out-dir", help="write repair claim files here; without it the script only counts")
    a = ap.parse_args()
    src = ec.run_dir(a.disease, a.source_run)
    new = ec.run_dir(a.disease, ec.corrected_id(a.source_run))
    files = sorted((new / "evidence_correction").glob("*.csv"),
                   key=lambda p: (int(p.stem.split(".r")[1]) if ".r" in p.stem else 0, p.stem))
    last, reader = {}, {}
    for f in files:
        if f.stem.endswith(f".r{ROUND}") or f.stem.endswith(".r9"):
            continue
        for r in csv.DictReader(f.open(newline="")):
            act = (r.get("action") or "").strip()
            reader[(r.get("claim_id") or "").strip()] = f.stem
            if act == "keep" and ".r" in f.stem:
                continue
            last[(r.get("claim_id") or "").strip()] = {"action": act, "reason": (r.get("reason") or "").strip(),
                                                      "quotes": (r.get("quotes") or "").strip(), "file": f.name}
    claims = [c for c in ec.load_claims(src) if c["class"] == "model" and c["claim_id"] in last]
    by_id = {c["claim_id"]: c for c in claims}
    ctx = {it["claim_id"]: it["context"] for items in ec.chunk_rows(src, claims).values() for it in items}
    groups = defaultdict(list)
    for c in claims:
        groups[(c["pmid"], c["table"], c["field"], str(c["value"]).strip().lower(),
                str(ctx.get(c["claim_id"], "")).strip().lower())].append(c["claim_id"])
    send, example, also = {}, {}, {}
    for key, ids in groups.items():
        shown = [i for i in ids if last[i]["action"] in ("complete", "keep", "revise")]
        gone = [i for i in ids if last[i]["action"] == "withdraw" and last[i]["reason"].split(":")[0].strip() in KIND_REASONS
                and not LAYOUT.search(last[i]["reason"])]
        for i in gone:
            others = [j for j in shown if reader[j] != reader[i]]
            if others:
                send[i] = last[i]["reason"]
                with_q = [j for j in others if last[j]["quotes"]] or others
                example[i] = with_q[0]
                for j in others:
                    also.setdefault(j, last[i]["reason"])
    out = {"run": new.name, "groups": len(groups), "withdrawals_sent_back": len(send),
           "shown_claims_of_the_same_groups_sent_too": len(also),
           "papers": dict(Counter(by_id[i]["pmid"] for i in send)),
           "by_reason": dict(Counter(send[i].split(":")[0].strip() for i in send)),
           "by_field": dict(Counter(by_id[i]["field"] for i in send).most_common(12))}
    if a.out_dir and send:
        per_paper = ec.chunk_rows(src, [by_id[i] for i in sorted(set(send) | set(also))])
        od = Path(a.out_dir); od.mkdir(parents=True, exist_ok=True)
        for pmid, items in sorted(per_paper.items()):
            for it in items:
                if it["claim_id"] in also:
                    it["quotes"] = last[it["claim_id"]]["quotes"] or it["quotes"]
                    it["rejected_because"] = (
                        "these quotes were accepted, but another helper, reading the same paper, withdrew the same value in the "
                        "same field for another person with the reason: \"" + also[it["claim_id"]] + "\". Decide whether that "
                        "reason applies to this person too. If it does, withdraw; if the quotes do show the value for this person "
                        "under your instructions, keep them (or complete them). Decide the claims in this file that share a field "
                        "and value by one standard.")
                    continue
                j = example[it["claim_id"]]
                q = last[j]["quotes"] or by_id[j]["span"]
                it["rejected_because"] = (
                    "an earlier correction withdrew this value with the reason: \"" + send[it["claim_id"]] + "\". Another helper, "
                    "reading the same paper, showed the same value in the same field for another person with these quotes: " + q[:1500] +
                    " . Look again. If the paper shows the value for this person in the same way and that evidence meets your "
                    "instructions, complete the claim; if it does not, or the other helper's evidence would not meet them either, "
                    "withdraw it again and say why.")
            with (od / f"{pmid}_1.r{ROUND}.csv").open("w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(items[0].keys()))
                w.writeheader(); w.writerows(items)
    print(json.dumps(out))


if __name__ == "__main__":
    raise SystemExit(main())
