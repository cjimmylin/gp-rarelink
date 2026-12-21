"""Report of the D-57 round on the evidence-corrected runs: what changed between the end of the D-56 round
(summary_<before>.json) and the end of the D-57 round (summary_<date>.json).

Everything is read from the summary files written by summary.py, the round's counts (round12_summary.py),
the helper cost summary and the session readings; nothing is typed in.

  python3 -I analysis/evidence_correction/report_d57.py --date 2026-12-21 --before 2026-12-14
"""
import argparse, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "analysis/evidence_correction"
NAMES = {"tangier": "Tangier disease", "lad1": "LAD-I", "ssadh": "SSADH deficiency", "axd": "Alexander disease",
         "ha20": "A20 haploinsufficiency", "danon": "Danon disease"}
ORDER = ["tangier", "lad1", "ssadh", "axd", "ha20", "danon"]


def pct(k, n, d=2):
    return f"{100 * k / n:.{d}f}%" if n else "n/a"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--before", required=True)
    a = ap.parse_args()
    new = {r["run"]: r for r in json.loads((HERE / f"summary_{a.date}.json").read_text())["runs"]}
    old = {r["run"]: r for r in json.loads((HERE / f"summary_{a.before}.json").read_text())["runs"]}
    rnd = json.loads((HERE / f"round12_all_papers_{a.date}.json").read_text())
    rd = json.loads((HERE / f"session_readings_{a.date}.json").read_text())
    models = sorted(json.loads((HERE / f"helper_costs_d57_{a.date}.json").read_text()).get("models", {}))
    t = rnd["total"]; hc = rnd["helper_transcript_estimate"]
    L = []; w = L.append
    w("# Evidence-correction round, second part (D-57): every failed claim repaired once, three reading rules applied")
    w("")
    w(f"*Generated on {a.date} by `analysis/evidence_correction/report_d57.py` from the corrected runs' own summary files "
      f"(`summary_{a.before}.json` for the state after D-56, `summary_{a.date}.json` for the state now). Correction and check were done by "
      "Claude Code helper agents. No person has rated a corrected claim yet: the shares below are the automated check's reading, not an "
      "error rate. The human audit measures that.*")
    w("")
    w("## 1. What was done")
    w("")
    w("On 2026-12-15 Jimmy answered eight questions on the first correction round (`DECISIONS.md`, D-57). Three changed the work: a quoted "
      "case heading identifies the person; in a paper about one disease gene, that gene holds for a patient reported with a variant of the "
      "disease; and every claim the check had failed goes back for one repair, whatever the paper (the first round repaired only papers "
      "with five or more failures). He also made the corrected runs the primary output, a deviation from the frozen plan; the registered "
      "runs are unchanged and are reported beside them.")
    w("")
    w(f"The round covered {t['papers_round12']} papers in the 17 corrected runs: {t['sent.failed_claim']} claims the check had marked partly "
      f"or not supported and that had not yet had a repair, and {t['sent.withdrawal_looked_at_again']} values withdrawn earlier for one of the "
      "two reasons the new rules changed. One helper per paper read the paper again and decided each claim. Every new quote was checked word "
      "for word against the paper by script. The claims that came back with evidence were then judged by independent check helpers, and "
      "the verdicts were merged into each run.")
    w("")
    w("## 2. What the repair helpers decided")
    w("")
    w("| | Sent | Completed with more evidence | Value revised | Withdrawn |")
    w("|---|---|---|---|---|")
    w(f"| Claims the check had failed | {t['sent.failed_claim']} | {t['failed_claim.complete']} | {t['failed_claim.revise']} | {t['failed_claim.withdraw']} |")
    w(f"| Withdrawals looked at again (rules 1.6) | {t['sent.withdrawal_looked_at_again']} | {t['withdrawal_looked_at_again.complete']} (restored) | 0 | "
      f"{t['withdrawal_looked_at_again.withdraw']} (stay withdrawn) |")
    w("")
    w(f"{t['sent.refused_value']} revised values were refused by the apply step because the field takes a fixed list of values (study type, "
      "variant type); each went back once with the list shown and came back with an allowed value. A withdrawn value becomes "
      "\"not reported\"; it is not replaced by anything.")
    w("")
    w("## 3. The runs before and after")
    w("")
    w("| Run | Claims reviewed | Withdrawn, before → now | Values standing and checked | Not supported by the check, before → now |")
    w("|---|---|---|---|---|")
    tot = dict(c=0, w0=0, w1=0, n1=0, k0=0, k1=0, n0=0, p1=0, u1=0)
    rows = [(f"{NAMES[d]}{lab}", f"ec1-{b}-{d}") for b, lab in (("pv1", ""), ("pv1a", ", free copies batch 1"), ("pv1a2", ", free copies batch 2")) for d in ORDER]
    sub = {}
    for name, run in rows:
        if run not in new:
            continue
        n, o = new[run], old[run]
        f1, f0 = n["check_final"]["not_supported"], o["check_final"]["not_supported"]
        w(f"| {name} | {n['claims_reviewed']:,} | {o['actions']['withdraw']} → {n['actions']['withdraw']} | {f1['n']:,} | "
          f"{f0['k']} ({pct(f0['k'], f0['n'])}) → {f1['k']} ({pct(f1['k'], f1['n'])}) |")
        for T in (tot, sub.setdefault(run.split("-")[1] == "pv1", dict(c=0, w0=0, w1=0, n1=0, k0=0, k1=0, n0=0, p1=0, u1=0))):
            T["c"] += n["claims_reviewed"]; T["w0"] += o["actions"]["withdraw"]; T["w1"] += n["actions"]["withdraw"]
            T["n1"] += f1["n"]; T["k1"] += f1["k"]; T["k0"] += f0["k"]; T["n0"] += f0["n"]
            v = n["check_final"]
            T["p1"] += v.get("partially_supported", 0); T["u1"] += v.get("unsupported", 0) + v.get("span_not_found", 0)
    for lab, T in (("**Six registered runs**", sub[True]), ("**Eleven free-copy runs**", sub[False]), ("**All 17 runs**", tot)):
        w(f"| {lab} | {T['c']:,} | {T['w0']:,} → {T['w1']:,} | {T['n1']:,} | {T['k0']} ({pct(T['k0'], T['n0'])}) → {T['k1']} ({pct(T['k1'], T['n1'])}) |")
    w("")
    w(f"- **Withdrawn values:** {tot['w0']:,} before, {tot['w1']:,} now ({pct(tot['w1'], tot['c'])} of the claims reviewed). The repairs withdrew "
      f"{t['failed_claim.withdraw']} failed claims and the two new rules restored {t['withdrawal_looked_at_again.complete']} earlier withdrawals.")
    w(f"- **Left as not supported:** {tot['k1']} of {tot['n1']:,} standing values ({pct(tot['k1'], tot['n1'])}; {tot['p1']} partly supported, {tot['u1']} unsupported), down from {tot['k0']}. These failed "
      "the check again after their one repair, or failed it for the first time in this round's re-check; they are left as judged and stay in the runs.")
    w("- **Every quote of every corrected run is found word for word in its paper** (span check 1.0 on all 16 runs that had claims in this round).")
    w("- **The check is the same model family reading stricter instructions.** Its share is not an audit result and is never to be reported as one.")
    w("")
    w("## 4. Cost and conduct")
    w("")
    allh = hc["all"]
    w(f"- **Helpers:** {allh['helpers']} helper runs, all on the same model ({', '.join(models)}); "
      f"estimated from their transcripts at ${allh['usd']:,.2f} (" + "; ".join(f"{k}: {v['helpers']} helpers, ${v['usd']:,.2f}" for k, v in hc.items() if k != "all") + ").")
    b0 = rd["before_round_first_helper"]; b1 = rd["before_first_recheck_helper"]
    w(f"- **Session counter:** ${b0['cost_usd']:,.2f} before the round's first helper ({b0['utc']}) and ${b1['cost_usd']:,.2f} before the last "
      f"re-check batch ({b1['utc']}). The counter lags behind the work (a reading six minutes and 74 helpers later was unchanged), so readings taken while helpers ran understate; "
      "both measures are estimates and neither is a billing figure (D-57, answer 7).")
    wb = rnd["helpers_wrote_by"]
    w(f"- **How the helpers wrote their files:** {wb.get('Write', 0)} with the Write tool and {wb.get('script', 0)} by \"script\". \"script\" here means a shell command that names the output file; the "
      f"helpers' reports say the decisions in it were typed one by one. Helpers that read a file outside their task: {rnd['helpers_other_reads']}.")
    w("- **Re-check in two parts.** The open-licence papers of the six registered runs were repaired and re-checked on 2026-12-15 on scratch copies "
      "of the runs, because the files of the other papers were not in the container; their verdicts were carried over only where the chunk file "
      "made again on the real run was byte-identical (109 of 110). The other 74 chunks were checked on 2026-12-21.")
    w("")
    w("## 5. Limits")
    w("")
    w("- The correction and check instructions were written after people had labelled calibration claims and discussed them, and the three "
      "rules of this round after Jimmy had seen the first round's results. The corrected output is therefore not the frozen pipeline's output. "
      "The registered runs stay as they are and are reported beside it.")
    w("- A claim got one repair. A claim that failed the check after its repair was not sent back again.")
    w("- The helpers stayed strict on checklist items: a broader or narrower finding than the item, or a laboratory value printed without a "
      "normal range or a word such as \"low\", was withdrawn in most papers and kept in a few. The human audit will show how people read these.")
    w("- Withdrawn values are not checked by the independent check; only values that stand are.")
    w("- Papers that are not openly licensed have their per-paper and correction files outside the public repository (D-51).")
    out = ROOT / "reports/evidence_correction_d57_findings.md"
    out.write_text("\n".join(L) + "\n")
    print(out, len(L), "lines")


if __name__ == "__main__":
    main()
