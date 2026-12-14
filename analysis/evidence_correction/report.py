"""Report of the evidence-correction round (D-56) for the runs corrected so far.

Every number is read from files written by scripts: summary_<date>.json (summary.py), the
helper cost summary (helper_costs.py), the list of second readings, and claims.csv of the
runs not yet corrected (for the estimate of what is left). The sentences around the numbers
are fixed text in this script.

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
ORDER = ["tangier", "lad1", "ssadh", "axd", "ha20"]
NOT_RUN = ["pv1-danon", "pv1a-tangier", "pv1a2-tangier", "pv1a-lad1", "pv1a2-lad1", "pv1a-ssadh", "pv1a2-ssadh", "pv1a-axd",
           "pv1a2-axd", "pv1a-ha20", "pv1a2-ha20", "pv1a2-danon"]
CAP = 1500


def pct(k, n, d=2):
    return f"{100 * k / n:.{d}f}%" if n else "n/a"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--date", required=True); a = ap.parse_args()
    here = ROOT / "analysis/evidence_correction"
    runs = {r["disease"]: r for r in json.loads((here / f"summary_{a.date}.json").read_text())["runs"]}
    costs = json.loads((here / f"helper_costs_{a.date}.json").read_text())
    second = list(csv.DictReader((here / f"second_readings_{a.date}.csv").open()))
    L = []
    w = L.append
    tot = Counter(); first = Counter(); final = Counter(); reasons = Counter(); fields = Counter()
    for d in ORDER:
        r = runs[d]
        tot.update({k: v for k, v in r["actions"].items()}); tot["claims"] += r["claims_reviewed"]
        first["k"] += r["check_first_reading"]["not_supported"]["k"]; first["n"] += r["check_first_reading"]["not_supported"]["n"]
        final["k"] += r["check_final"]["not_supported"]["k"]; final["n"] += r["check_final"]["not_supported"]["n"]
        final["uns"] += r["check_final"]["unsupported"]; final["part"] += r["check_final"]["partially_supported"]
        reasons.update(r["withdraw_reasons"]); fields.update(r["withdrawn_by_field"])
    spend = costs["total_usd_estimate"]
    by_d = Counter(); helpers = Counter(); never = 0; script = Counter(); nstage = Counter()
    for s in costs["stages"]:
        by_d[s["disease"]] += s["usd_estimate"]; helpers[s["disease"]] += s["helpers"]
        never += s["helpers_that_never_read_the_paper"]
        kind = "check" if s["stage"] == "check" else "correct"
        script[kind] += s["helpers_that_wrote_by_script"]; nstage[kind] += s["helpers"]
    # what is left: claims with a quote in the runs not corrected, scaled by the share of such claims that were reviewed so far
    src_quote = 0
    for d in ORDER:
        f = ROOT / "data/extracted" / d / f"pv1-{d}" / "claims.csv"
        src_quote += sum(1 for r in csv.DictReader(f.open(newline="")) if (r.get("span") or "").strip())
    share_reviewed = tot["claims"] / src_quote
    per_claim = spend / tot["claims"]
    left = {}
    for run in NOT_RUN:
        d = run.split("-", 1)[1]
        f = ROOT / "data/extracted" / d / run / "claims.csv"
        if f.exists():
            left[run] = sum(1 for r in csv.DictReader(f.open(newline="")) if (r.get("span") or "").strip())
    est = {run: n * share_reviewed * per_claim for run, n in left.items()}
    prepped = {}
    for run in left:  # a run that has been prepared gives its real number of claims to review
        f = ROOT / "data/extracted" / run.split("-", 1)[1] / f"ec1-{run}" / "evidence_correction_prep.json"
        if f.exists():
            prepped[run] = json.loads(f.read_text())["claims_to_review"]
            est[run] = prepped[run] * per_claim
    danon = est.get("pv1-danon", 0); free = sum(v for k, v in est.items() if k != "pv1-danon")

    w(f"# Evidence-correction round (D-56): five of the six registered runs")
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
    w(f"Corrected so far: the registered runs of {', '.join(NAMES[d] for d in ORDER[:-1])} and {NAMES[ORDER[-1]]} "
      f"({tot['claims']:,} claims that carry a model-read value). "
      "Not corrected: the Danon disease run (its texts are restored and proven, nothing more) and the free-copy batches "
      "(`pv1a-*`, `pv1a2-*`), because the approved spend would be passed (§6). One SSADH paper (PMID 9093300) is left out of its "
      "corrected run: its PDF could not be fetched again.")
    w("")
    w("Steps for each run: (1) restore the paper texts and prove them by re-finding the registered run's quotes word for word; "
      "(2) correction helpers decide each claim (keep, complete, revise or withdraw); (3) a script checks every new quote against the "
      "paper word for word; (4) independent check helpers judge the quotes alone first, then open the paper only to see that the "
      "quotes are what they appear to be; their verdict is derived by script from three recorded answers; (5) papers with five or "
      "more claims that failed the check go back once for repair, and the repaired claims are checked again.")
    w("")
    w("## 2. Results")
    w("")
    w("| Disease | Claims reviewed | Kept as they were | Quotes completed | Value revised | Withdrawn | Median quote length, before → after (characters) | Not supported at the first check | Not supported at the end |")
    w("|---|---|---|---|---|---|---|---|---|")
    for d in ORDER:
        r = runs[d]; x = r["actions"]; q = r["quote_chars_median"]; f1 = r["check_first_reading"]["not_supported"]; f2 = r["check_final"]["not_supported"]
        w(f"| {NAMES[d]} | {r['claims_reviewed']:,} | {x['keep']:,} | {x['complete']:,} | {x['revise']} | {x['withdraw']} ({pct(x['withdraw'], r['claims_reviewed'])}) | "
          f"{q['before']} → {q['after']} | {f1['k']} of {f1['n']:,} ({pct(f1['k'], f1['n'], 1)}) | {f2['k']} of {f2['n']:,} ({pct(f2['k'], f2['n'])}) |")
    w(f"| **All five** | {tot['claims']:,} | {tot['keep']:,} | {tot['complete']:,} | {tot['revise']} | {tot['withdraw']} ({pct(tot['withdraw'], tot['claims'])}) | | "
      f"{first['k']:,} of {first['n']:,} ({pct(first['k'], first['n'], 1)}) | {final['k']} of {final['n']:,} ({pct(final['k'], final['n'])}) |")
    w("")
    w(f"- **Most quotes needed completing.** {pct(tot['complete'], tot['claims'], 0)} of the claims got longer evidence, typically a table's "
      "header line with the person's own row, or the sentence that says who \"she\" is. Only "
      f"{pct(tot['keep'], tot['claims'], 0)} were kept as they were.")
    w(f"- **Few values were withdrawn or changed:** {tot['withdraw']} withdrawn ({pct(tot['withdraw'], tot['claims'])}) and {tot['revise']} revised. "
      "So the calibration finding holds at scale: the values were mostly right, and the quotes were mostly too thin.")
    w(f"- **\"Not supported at the end\"** counts {final['part']} claims judged partially supported and {final['uns']} judged unsupported. They sit in papers with "
      "fewer than five failures, or failed again after the one repair round; they are left as judged and are not removed from the runs.")
    w("- **Withdrawn values are not checked.** The check sees only values that stand. §4 says what was done about that.")
    w("")
    w("## 3. What was withdrawn")
    w("")
    w("| Disease | " + " | ".join(k.replace("_", " ") for k, _ in reasons.most_common()) + " |")
    w("|---|" + "---|" * len(reasons))
    for d in ORDER:
        w(f"| {NAMES[d]} | " + " | ".join(str(runs[d]["withdraw_reasons"].get(k, 0)) for k, _ in reasons.most_common()) + " |")
    w(f"| **All five** | " + " | ".join(str(v) for _, v in reasons.most_common()) + " |")
    w("")
    w("\"Not stated\" means the paper does not say it for that person; \"contradicted\" that the paper says otherwise elsewhere "
      "(a table against the text); \"general statement\" that the only evidence is a sentence about a group the person is not shown "
      "to belong to; \"undefined symbol\" that a table mark or abbreviation is defined nowhere; \"hedged absence\" that an "
      "\"excluded\" status rests on wording such as \"without clear\".")
    w("")
    w("Fields with the most withdrawals: " + "; ".join(f"`{k}` {v}" for k, v in fields.most_common(8)) + ".")
    w("")
    w("## 4. What was added to the rules while the runs were under way")
    w("")
    w("The instruction files gained four rules, each written down when a run showed the need, each only relaxing or sharpening what "
      "came before, and each recorded in D-56:")
    w("")
    w("- **1.1 and 1.2 (Tangier pilot).** The paper's one index patient may be called \"the patient\"; a relation identifies a "
      "relative; \"+\" under a named column is observed. A relative's variant needs a quote about the relative, not about the "
      "patient's own test.")
    w("- **1.3 (LAD-I): merged table cells.** A value printed once for a block of rows (a gene beside the first of its variants) "
      "holds for the rows under it when the header, the printing row and the claim's own row are quoted.")
    w("- **1.4 (HA20): tables coded 1 and 0.** Where a column that names a feature holds nothing but 1s and 0s, 1 shows it present "
      "and 0 absent, with the header line and the person's whole row quoted.")
    w("")
    w("Three review steps were added for the same reason, because nothing else catches these cases:")
    w("")
    w("- **Check readers who disagree** (`check_consistency.py`). Where one reader passed and another failed the same kind of claim "
      "in one paper with quotes of the same shape, the stricter reading was taken and the passed claims went to repair too.")
    w("- **Withdrawals caused by table layout or by unnamed sentences** (`review_layout_withdrawals.py`). Withdrawals whose reason "
      "was an empty or merged cell, a wrapped table line, or a sentence that names no one inside one patient's own paragraph were "
      "sent back for a second look with the technique other helpers had used. Most came back kept and were then judged supported.")
    w("- **Correction helpers who disagree** (`withdrawal_consistency.py`). Where one helper withdrew a kind of claim that another "
      "helper on the same paper had kept, both sides went to one helper to be decided by one standard. In the largest case "
      "(one LAD-I cohort paper) that helper withdrew all of them: an \"excluded\" status that rested on a hedged sentence.")
    w("")
    w(f"**Second readings.** {len(second)} check chunks were judged a second time by a fresh helper, because the first helper had tried to "
      "write one verdict for every claim by script or loop (the session's permission check refused those writes). The second reading "
      "is the one kept (`second_readings_" + a.date + ".csv`).")
    w("")
    w("## 5. How the helpers worked")
    w("")
    w(f"{sum(helpers.values())} helper runs in all (the served model is recorded in each run's manifest under `runs/`). "
      f"{never} never opened the paper. {script['correct']} of {nstage['correct']} correction helpers and {script['check']} of {nstage['check']} "
      "check helpers wrote their output file with a script; in their reports they say the script held decisions typed one per claim, "
      "and the cases where a script gave one verdict to all claims are the second readings above. This is read from the helpers' "
      "transcripts by `helper_costs.py`, not from their own reports.")
    w("")
    w("## 6. Cost")
    w("")
    w("| Disease | Helper runs | Estimated cost |")
    w("|---|---|---|")
    for d in ORDER:
        w(f"| {NAMES[d]} | {helpers[d]} | ${by_d[d]:,.0f} |")
    w(f"| **All five** | {sum(helpers.values())} | **${spend:,.0f}** |")
    w("")
    w(f"Estimated from helper transcripts (weights in `helper_costs.py`); not a billing figure. That is ${per_claim:.3f} per claim reviewed, "
      f"correction and check together, against the ${CAP:,} approved.")
    w("")
    rd = json.loads((here / f"session_readings_{a.date}.json").read_text())
    r0, r1 = rd["before_first_helper"], rd["after_last_helper"]
    delta = r1["usd"] - r0["usd"]
    w(f"**A second measure, which is lower.** The session's own cost counter, the measure `BUDGET.md` uses, read ${r0['usd']:,.2f} just before "
      f"the first helper ({r0['utc']} UTC) and ${r1['usd']:,.2f} after the last ({r1['utc']} UTC): ${delta:,.2f} for the helpers and the main "
      f"session together, ${delta / tot['claims']:.4f} per claim reviewed. The transcript estimate is {spend / delta - 1:.0%} above it. Earlier runs "
      "showed the same direction (the ablation pilot: $317 by transcript estimate, $253 on its settled counter), and the counter can lag. "
      f"The approved ${CAP:,} is held against the higher figure until Jimmy says which measure counts.")
    w("")
    w("**What is left and what it would cost at that rate:**")
    w("")
    w("| Run not yet corrected | Claims with a quote | Claims to review | Estimate |")
    w("|---|---|---|---|")
    for run, n in left.items():
        rv = f"{prepped[run]:,} (prepared)" if run in prepped else f"about {n * share_reviewed:,.0f}"
        w(f"| `{run}` | {n:,} | {rv} | ${est[run]:,.0f} |")
    w("")
    w(f"By the counter's rate, Danon would be about ${danon * delta / spend:,.0f} (total about ${delta + danon * delta / spend:,.0f}) and the "
      f"free-copy batches about ${free * delta / spend:,.0f} more (about ${delta + (danon + free) * delta / spend:,.0f} in all). By the transcript estimate: "
      f"Danon alone: about ${danon:,.0f}, which would bring the total to about ${spend + danon:,.0f}. Danon and all the free-copy batches: about "
      f"${danon + free:,.0f} more, about ${spend + danon + free:,.0f} in all. Small batches cost more per claim than this rate suggests, "
      "because each helper reads the instructions and the paper whatever the number of claims.")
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
      "table says only \"fever\"; a table abbreviation the legend spells slightly differently; a status that needs a small medical "
      "step (an effusion read as serositis). Whether these should stand is a question for Jimmy (§8).")
    w("- **Downstream outputs are not rebuilt.** Variant normalization, HPO binding, phenopackets, concordance and gap candidates "
      "still come from the registered runs.")
    w("")
    w("## 8. Questions for Jimmy")
    w("")
    w(f"1. **Spend.** Which measure counts against the ${CAP:,}: the session counter (${delta:,.0f} so far) or the transcript estimate "
      f"(${spend:,.0f})? By the counter Danon fits (about ${danon * delta / spend:,.0f} more); by the estimate it does not (about ${danon:,.0f} more). "
      f"And are the free-copy batches (about ${free * delta / spend:,.0f} to ${free:,.0f} more) to be corrected in this round?")
    w("2. **Checklist items.** Does a checklist item count as shown when the paper states only a broader or narrower finding "
      "(\"fever\" for \"recurrent fever\"; \"gastrointestinal lesions\" for \"GI ulcers or inflammation\")? The helpers mostly "
      "withdrew these.")
    w("3. **Hedged absence.** Claude's reading of \"both lenient\" was that a hedged finding counts as observed but a hedged absence "
      "does not count as excluded. Confirm or correct.")
    w("4. **Rules 1.3 and 1.4** (merged cells; tables coded 1 and 0) and the choice to take the stricter reading when two check "
      "readers disagree: confirm or correct.")
    w("5. **Undefined abbreviations.** Should a value be withdrawn when the paper never expands a standard abbreviation "
      "(for example SUDEP, or a legend that spells an abbreviation differently from the table)? The helpers withdrew these.")
    w("6. **The repair threshold.** Papers with fewer than five failed claims were left as judged. Lower it, or leave it?")
    w("")
    (ROOT / "reports" / "evidence_correction_d56_findings.md").write_text("\n".join(L) + "\n")
    print(json.dumps({"claims": tot["claims"], "withdrawn": tot["withdraw"], "revised": tot["revise"], "first": dict(first), "final": dict(final),
                      "spend": spend, "per_claim": round(per_claim, 4), "share_reviewed": round(share_reviewed, 3),
                      "danon": round(danon), "free": round(free), "second_readings": len(second), "helpers": sum(helpers.values()),
                      "never_read": never, "script": dict(script), "nstage": dict(nstage)}))


if __name__ == "__main__":
    main()
