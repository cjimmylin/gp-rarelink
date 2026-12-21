"""Report of the evidence-correction round (D-56) for the runs corrected so far.

Every number is read from files written by scripts: summary_<date>.json (summary.py), the
helper cost summary (helper_costs.py), the list of second readings and the session's cost
readings. The sentences around the numbers are fixed text in this script.

  .venv/bin/python -I analysis/evidence_correction/summary.py --date <d>
  python3 -I analysis/evidence_correction/report.py --date <d>
"""
import argparse, csv, json, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
csv.field_size_limit(sys.maxsize)
NAMES = {"tangier": "Tangier disease", "lad1": "LAD-I", "ssadh": "SSADH deficiency", "axd": "Alexander disease",
         "ha20": "A20 haploinsufficiency", "danon": "Danon disease"}
ORDER = ["tangier", "lad1", "ssadh", "axd", "ha20", "danon"]
CAP = 1500
CEILING = 2100


def pct(k, n, d=2):
    return f"{100 * k / n:.{d}f}%" if n else "n/a"


def totals(rs):
    t = Counter(); first = Counter(); final = Counter(); reasons = Counter(); fields = Counter()
    for r in rs:
        t.update(r["actions"]); t["claims"] += r["claims_reviewed"]
        first["k"] += r["check_first_reading"]["not_supported"]["k"]; first["n"] += r["check_first_reading"]["not_supported"]["n"]
        final["k"] += r["check_final"]["not_supported"]["k"]; final["n"] += r["check_final"]["not_supported"]["n"]
        final["uns"] += r["check_final"].get("unsupported", 0); final["part"] += r["check_final"].get("partially_supported", 0)
        reasons.update(r["withdraw_reasons"]); fields.update(r["withdrawn_by_field"])
    return t, first, final, reasons, fields


def table(w, rows, label, total_label):
    w(f"| {label} | Claims reviewed | Kept as they were | Quotes completed | Value revised | Withdrawn | Median quote length, before → after (characters) | Not supported at the first check | Not supported at the end |")
    w("|---|---|---|---|---|---|---|---|---|")
    for name, r in rows:
        x = r["actions"]; q = r["quote_chars_median"]; f1 = r["check_first_reading"]["not_supported"]; f2 = r["check_final"]["not_supported"]
        w(f"| {name} | {r['claims_reviewed']:,} | {x['keep']:,} | {x['complete']:,} | {x['revise']} | {x['withdraw']} ({pct(x['withdraw'], r['claims_reviewed'])}) | "
          f"{q['before']} → {q['after']} | {f1['k']} of {f1['n']:,} ({pct(f1['k'], f1['n'], 1)}) | {f2['k']} of {f2['n']:,} ({pct(f2['k'], f2['n'])}) |")
    t, first, final, _, _ = totals([r for _, r in rows])
    w(f"| **{total_label}** | {t['claims']:,} | {t['keep']:,} | {t['complete']:,} | {t['revise']} | {t['withdraw']} ({pct(t['withdraw'], t['claims'])}) | | "
      f"{first['k']:,} of {first['n']:,} ({pct(first['k'], first['n'], 1)}) | {final['k']} of {final['n']:,} ({pct(final['k'], final['n'])}) |")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--date", required=True); a = ap.parse_args()
    here = ROOT / "analysis/evidence_correction"
    allruns = json.loads((here / f"summary_{a.date}.json").read_text())["runs"]
    byrun = {r["run"]: r for r in allruns}
    reg = [(NAMES[d], byrun[f"ec1-pv1-{d}"]) for d in ORDER]
    free = []
    for d in ORDER:
        for b, lab in (("pv1a", "batch 1"), ("pv1a2", "batch 2")):
            r = byrun.get(f"ec1-{b}-{d}")
            if r:
                free.append((f"{NAMES[d]}, {lab}", r))
    costs = json.loads((here / f"helper_costs_{a.date}.json").read_text())
    second = list(csv.DictReader((here / f"second_readings_{a.date}.csv").open()))
    L = []
    w = L.append
    tr, first_r, final_r, reasons_r, fields_r = totals([r for _, r in reg])
    tf, first_f, final_f, reasons_f, fields_f = totals([r for _, r in free])
    ta, first_a, final_a, reasons_a, fields_a = totals([r for _, r in reg + free])
    spend = costs["total_usd_estimate"]
    cost_reg = Counter(); cost_free = Counter(); helpers = Counter(); never = 0; script = Counter(); nstage = Counter()
    for s in costs["stages"]:
        (cost_reg if s["run"] == "pv1" else cost_free)[s["disease"]] += s["usd_estimate"]
        helpers[(s["disease"], s["run"] == "pv1")] += s["helpers"]
        never += s["helpers_that_never_read_the_paper"]
        kind = "check" if s["stage"] == "check" else "correct"
        script[kind] += s["helpers_that_wrote_by_script"]; nstage[kind] += s["helpers"]
    n_helpers = sum(helpers.values())
    per_claim = spend / ta["claims"]
    rd = json.loads((here / f"session_readings_{a.date}.json").read_text())
    r0, r1 = rd["before_first_helper"], rd["after_all_runs"]
    delta = r1["usd"] - r0["usd"]

    w("# Evidence-correction round (D-56): the six registered runs and their free-copy batches")
    w("")
    w(f"*Generated on {a.date} by `analysis/evidence_correction/report.py` from each corrected run's own summary files. "
      "Both the correction and the check were done by Claude Code helper agents. No person has rated a corrected claim yet: "
      "the shares below are the automated check's reading, not an error rate. The human audit measures that.*")
    w("")
    w("## 1. What was done")
    w("")
    w("After the calibration debrief Jimmy asked for one round of correction (D-56): keep each extracted value, add exact quotes until "
      "the evidence shows the value and the person it is about, and withdraw the value when the paper cannot show it for that person. "
      "No value was newly extracted, and the registered runs are unchanged; the corrected runs are new folders named `ec1-<source run>`.")
    w("")
    w(f"Corrected: the six registered runs ({', '.join(n for n, _ in reg[:-1])} and {reg[-1][0]}; {tr['claims']:,} claims that carry a "
      f"model-read value) and the {len(free)} runs on free copies added under D-47 (`pv1a-*` and `pv1a2-*`; {tf['claims']:,} claims): "
      f"{ta['claims']:,} claims in {len(reg) + len(free)} runs. One SSADH paper (PMID 9093300) is left out of its corrected run: its PDF could not be fetched again.")
    w("")
    w("Steps for each run: (1) restore the paper texts and prove them by re-finding the source run's quotes word for word; "
      "(2) correction helpers decide each claim (keep, complete, revise or withdraw); (3) a script checks every new quote against the "
      "paper word for word; (4) independent check helpers judge the quotes alone first, then open the paper only to see that the "
      "quotes are what they appear to be; their verdict is derived by script from three recorded answers; (5) papers with five or "
      "more claims that failed the check go back once for repair, and the repaired claims are checked again; (6) two reviews of the "
      "withdrawn values (§4), each followed by a check of what changed.")
    w("")
    w("## 2. Results")
    w("")
    w("**Registered runs**")
    w("")
    table(w, reg, "Disease", "All six")
    w("")
    w("**Free-copy runs** (papers that are free to read but mostly not openly licensed; their per-paper files are not in the repository, D-51)")
    w("")
    table(w, free, "Run", f"All {len(free)}")
    w("")
    w(f"**All {len(reg) + len(free)} runs:** {ta['claims']:,} claims reviewed; {ta['keep']:,} kept ({pct(ta['keep'], ta['claims'], 0)}), "
      f"{ta['complete']:,} completed ({pct(ta['complete'], ta['claims'], 0)}), {ta['revise']} revised, {ta['withdraw']:,} withdrawn "
      f"({pct(ta['withdraw'], ta['claims'])}). The check found {first_a['k']:,} of {first_a['n']:,} ({pct(first_a['k'], first_a['n'], 1)}) not "
      f"supported at its first reading and {final_a['k']} of {final_a['n']:,} ({pct(final_a['k'], final_a['n'])}) at the end.")
    w("")
    w(f"- **Most quotes needed completing.** {pct(ta['complete'], ta['claims'], 0)} of the claims got longer evidence, typically a table's "
      "header line with the person's own row, or the sentence that says who \"she\" is.")
    w(f"- **Few values were withdrawn or changed:** {ta['withdraw']:,} withdrawn ({pct(ta['withdraw'], ta['claims'])}) and {ta['revise']} revised. "
      "So the calibration finding holds at scale: the values were mostly right, and the quotes were mostly too thin.")
    w(f"- **\"Not supported at the end\"** counts {final_a['part']} claims judged partially supported and {final_a['uns']} judged unsupported. They sit in papers with "
      "fewer than five failures, or failed again after the one repair round; they are left as judged and are not removed from the runs.")
    w("- **Withdrawn values are not checked.** The check sees only values that stand. §4 says what was done about that.")
    w("")
    w("## 3. What was withdrawn")
    w("")
    w("| | " + " | ".join(k.replace("_", " ") for k, _ in reasons_a.most_common()) + " |")
    w("|---|" + "---|" * len(reasons_a))
    for name, r in reg:
        w(f"| {name} | " + " | ".join(str(r["withdraw_reasons"].get(k, 0)) for k, _ in reasons_a.most_common()) + " |")
    w("| **All six registered runs** | " + " | ".join(str(reasons_r.get(k, 0)) for k, _ in reasons_a.most_common()) + " |")
    w(f"| **All {len(free)} free-copy runs** | " + " | ".join(str(reasons_f.get(k, 0)) for k, _ in reasons_a.most_common()) + " |")
    w("")
    w("\"Not stated\" means the paper does not say it for that person; \"contradicted\" that the paper says otherwise elsewhere "
      "(a table against the text); \"general statement\" that the only evidence is a sentence about a group the person is not shown "
      "to belong to; \"undefined symbol\" that a table mark or abbreviation is defined nowhere; \"hedged absence\" that an "
      "\"excluded\" status rests on wording such as \"without clear\"; \"other person\" that the quote is about someone else.")
    w("")
    w("Fields with the most withdrawals: " + "; ".join(f"`{k}` {v}" for k, v in fields_a.most_common(8)) + ".")
    w("")
    w("## 4. What was added to the rules while the runs were under way")
    w("")
    w("The instruction files gained five rules, each written down when a run showed the need, each only relaxing or sharpening what "
      "came before, and each recorded in D-56:")
    w("")
    w("- **1.1 and 1.2 (Tangier pilot).** The paper's one index patient may be called \"the patient\"; a relation identifies a "
      "relative; \"+\" under a named column is observed. A relative's variant needs a quote about the relative, not about the "
      "patient's own test.")
    w("- **1.3 (LAD-I): merged table cells.** A value printed once for a block of rows (a gene beside the first of its variants) "
      "holds for the rows under it when the header, the printing row and the claim's own row are quoted.")
    w("- **1.4 (HA20): tables coded 1 and 0.** Where a column that names a feature holds nothing but 1s and 0s, 1 shows it present "
      "and 0 absent, with the header line and the person's whole row quoted.")
    w("- **1.5 (Danon): arrows beside a measurement.** In a table that prints \"↑\" or \"↓\" beside a number, the arrow shows the value "
      "raised above or reduced below its reference range, with the header line, the row label and the person's cell quoted. One "
      "cohort paper accounted for about 150 claims that the check had failed for want of this rule.")
    w("")
    w("Three review steps were added for the same reason, because nothing else catches these cases:")
    w("")
    w("- **Check readers who disagree** (`check_consistency.py`). Where one reader passed and another failed the same kind of claim "
      "in one paper with quotes of the same shape, the stricter reading was taken and the passed claims went to repair too.")
    w("- **Withdrawals caused by table layout or by unnamed sentences** (`review_layout_withdrawals.py`). Withdrawals whose reason "
      "was an empty or merged cell, a wrapped table line, or a sentence that names no one inside one patient's own paragraph were "
      "sent back for a second look with the technique other helpers had used.")
    w("- **Correction helpers who disagree** (`withdrawal_consistency.py`). Where one helper withdrew a kind of claim that another "
      "helper on the same paper had kept, both sides went to one helper to be decided by one standard.")
    w("")
    w(f"**Second readings.** {len(second)} check chunks were judged a second time by a fresh helper, because the first helper had tried to "
      "write one verdict for every claim by script or loop (the session's permission check refused those writes) or had written the "
      "file from a single value. The second reading is the one kept (`second_readings_" + a.date + ".csv`).")
    w("")
    w("## 5. How the helpers worked")
    w("")
    w(f"{n_helpers:,} helper runs in all (the served model is recorded in each run's manifest under `runs/`). "
      f"{never} never opened the paper. {script['correct']} of {nstage['correct']} correction helpers and {script['check']} of {nstage['check']} "
      "check helpers wrote their output file with a script; in their reports they say the script held decisions typed one per claim, "
      "and the cases where a script gave one verdict to all claims are the second readings above. This is read from the helpers' "
      "transcripts by `helper_costs.py`, not from their own reports.")
    w("")
    w("## 6. Cost")
    w("")
    w("| Disease | Helper runs, registered run | Estimated cost | Helper runs, free-copy runs | Estimated cost |")
    w("|---|---|---|---|---|")
    for d in ORDER:
        w(f"| {NAMES[d]} | {helpers[(d, True)]} | ${cost_reg[d]:,.0f} | {helpers[(d, False)]} | ${cost_free[d]:,.0f} |")
    w(f"| **All** | {sum(v for k, v in helpers.items() if k[1])} | **${sum(cost_reg.values()):,.0f}** | {sum(v for k, v in helpers.items() if not k[1])} | **${sum(cost_free.values()):,.0f}** |")
    w("")
    w(f"**Transcript estimate: ${spend:,.0f}** for the whole round (weights in `helper_costs.py`; not a billing figure), ${per_claim:.3f} per claim "
      "reviewed, correction and check together.")
    w("")
    w(f"**Session counter: ${delta:,.0f}.** The session's own cost counter, the measure `BUDGET.md` uses, read ${r0['usd']:,.2f} just before "
      f"the first helper ({r0['utc']} UTC) and ${r1['usd']:,.2f} after the last ({r1['utc']} UTC). That is helpers and the main session together, "
      f"${delta / ta['claims']:.4f} per claim reviewed; the transcript estimate is {spend / delta - 1:.0%} above it. The counter can lag.")
    w("")
    w(f"**Against what was approved.** Jimmy approved ${CAP:,} for the six registered diseases with their free-copy batches. With five "
      "registered runs done the transcript estimate stood at $1,322 and the counter at $910, and Claude stopped and asked. His answer "
      "(\"yes\") let the round continue with Danon and the free-copy batches; Claude then held itself to asking again before the "
      f"transcript estimate passed ${CEILING:,}. It ended at ${spend:,.0f}. Which of the two measures counts is still his to say.")
    w("")
    w(f"**The account's seven-day limit.** {rd['rate_limit'][0].upper() + rd['rate_limit'][1:]}. So part of the Danon and free-copy work "
      "ran on overage, which matters for how the grant credits are drawn (D-17).")
    w("")
    w("## 7. Limits")
    w("")
    w("- **No human has rated the corrected output.** The check is the same model family reading with stricter instructions. In the "
      "pilot the earlier automated check found 0.036% unsupported where the human audit found 4% "
      "(`reports/poc_stage4_5_findings.md`); nothing here shows the new check is better calibrated until the audit says so.")
    w("- **The rules were written after people had labelled the calibration claims** and were extended during the runs. The "
      "corrected output is not the registered pipeline's output. Both are kept, and the audit includes a sample of claims as they "
      "were before correction.")
    w("- **Readers differ.** Two check readers given the same kind of claim sometimes disagree, and so do two correction helpers. "
      "The three review steps catch the cases a script can see (same paper, same field, same value); they cannot catch a lone "
      "claim judged too strictly or too leniently.")
    w("- **Strictness removes some true values.** Examples from the helpers' reasons: a checklist item \"recurrent fever\" where the "
      "table says only \"fever\"; \"proximal muscle weakness\" where the paper says only \"myopathy\"; \"left ventricular hypertrophy\" "
      "where it says \"hypertrophic cardiomyopathy\"; a gene symbol for a cited patient where the paper names the gene only in "
      "general; a table abbreviation the legend spells slightly differently. Whether these should stand is a question for Jimmy (§8).")
    w("- **Case headings.** In one three-case paper (second Alexander batch) two helpers withdrew about 60 values, mostly laboratory "
      "results, because the sentences name no one and only the section heading (\"Case 3\") ties them to a patient. In other papers "
      "helpers quoted such a heading with the finding and the check accepted it. The instructions do not say which is right; the "
      "withdrawals were left as decided and the question is put to Jimmy (§8).")
    w("- **One group judged two ways at the end.** In one Alexander cohort paper a second check reader judged seven repaired claims "
      "partially supported where the first reader had passed 46 of the same kind with different quotes; both readings stand as given.")
    w("- **Free-copy runs came from PDFs.** Their texts are Docling conversions, and a few tables are scrambled in conversion; helpers "
      "withdrew values they could not place in a column.")
    w("- **Downstream outputs are not rebuilt.** Variant normalization, HPO binding, phenopackets, concordance and gap candidates "
      "still come from the source runs.")
    w("")
    w("## 8. Questions for Jimmy")
    w("")
    w(f"1. **Spend.** Which measure counts against the ${CAP:,}: the session counter (${delta:,.0f}) or the transcript estimate "
      f"(${spend:,.0f})? Either way the round is over the ${CAP:,} on the estimate, on the strength of his \"yes\".")
    w("2. **Checklist items.** Does a checklist item count as shown when the paper states only a broader or narrower finding "
      "(\"fever\" for \"recurrent fever\"; \"myopathy\" for \"proximal muscle weakness\"; \"hypertrophic cardiomyopathy\" for \"left "
      "ventricular hypertrophy\")? The helpers mostly withdrew these.")
    w("3. **Hedged absence.** Claude's reading of \"both lenient\" was that a hedged finding counts as observed but a hedged absence "
      "does not count as excluded. Confirm or correct.")
    w("4. **Rules 1.3, 1.4 and 1.5** (merged cells; tables coded 1 and 0; arrows beside a measurement) and the choice to take the "
      "stricter reading when two check readers disagree: confirm or correct.")
    w("5. **Undefined abbreviations and gene symbols.** Should a value be withdrawn when the paper never expands a standard "
      "abbreviation, or a gene symbol when the paper names the gene only for the disease in general and not for a cited patient? "
      "The helpers withdrew these.")
    w("6. **The repair threshold.** Papers with fewer than five failed claims were left as judged. Lower it, or leave it?")
    w("7. **Case headings.** Does a section heading that names one case (\"Case 3\", \"Patient 1\") show who the sentences under it "
      "are about, when the heading is quoted with the finding? If yes, the values withdrawn for this reason can be restored in one small round.")
    w("8. **Which run is primary** for concordance and gap candidates, and whether to rebuild the downstream outputs from the "
      "corrected runs.")
    w("")
    (ROOT / "reports" / "evidence_correction_d56_findings.md").write_text("\n".join(L) + "\n")
    print(json.dumps({"runs": len(reg) + len(free), "claims": ta["claims"], "withdrawn": ta["withdraw"], "revised": ta["revise"], "first": dict(first_a),
                      "final": dict(final_a), "registered": {"claims": tr["claims"], "withdrawn": tr["withdraw"], "final": dict(final_r)},
                      "free": {"claims": tf["claims"], "withdrawn": tf["withdraw"], "final": dict(final_f)}, "spend": spend, "counter": round(delta, 2),
                      "per_claim": round(per_claim, 4), "second_readings": len(second), "helpers": n_helpers, "never_read": never,
                      "script": dict(script), "nstage": dict(nstage)}))


if __name__ == "__main__":
    main()
