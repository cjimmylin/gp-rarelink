# Evidence-correction round (D-56): the six registered runs and their free-copy batches

*Generated on 2026-12-14 by `analysis/evidence_correction/report.py` from each corrected run's own summary files. Both the correction and the check were done by Claude Code helper agents. No person has rated a corrected claim yet: the shares below are the automated check's reading, not an error rate. The human audit measures that.*

## 1. What was done

After the calibration debrief Jimmy asked for one round of correction (D-56): keep each extracted value, add exact quotes until the evidence shows the value and the person it is about, and withdraw the value when the paper cannot show it for that person. No value was newly extracted, and the registered runs are unchanged; the corrected runs are new folders named `ec1-<source run>`.

Corrected: the six registered runs (Tangier disease, LAD-I, SSADH deficiency, Alexander disease, A20 haploinsufficiency and Danon disease; 79,974 claims that carry a model-read value) and the 11 runs on free copies added under D-47 (`pv1a-*` and `pv1a2-*`; 14,839 claims): 94,813 claims in 17 runs. One SSADH paper (PMID 9093300) is left out of its corrected run: its PDF could not be fetched again.

Steps for each run: (1) restore the paper texts and prove them by re-finding the source run's quotes word for word; (2) correction helpers decide each claim (keep, complete, revise or withdraw); (3) a script checks every new quote against the paper word for word; (4) independent check helpers judge the quotes alone first, then open the paper only to see that the quotes are what they appear to be; their verdict is derived by script from three recorded answers; (5) papers with five or more claims that failed the check go back once for repair, and the repaired claims are checked again; (6) two reviews of the withdrawn values (§4), each followed by a check of what changed.

## 2. Results

**Registered runs**

| Disease | Claims reviewed | Kept as they were | Quotes completed | Value revised | Withdrawn | Median quote length, before → after (characters) | Not supported at the first check | Not supported at the end |
|---|---|---|---|---|---|---|---|---|
| Tangier disease | 4,830 | 811 | 4,003 | 5 | 11 (0.23%) | 62 → 206 | 299 of 4,824 (6.2%) | 11 of 4,817 (0.23%) |
| LAD-I | 10,864 | 2,151 | 8,504 | 25 | 184 (1.69%) | 85 → 229 | 336 of 10,815 (3.1%) | 34 of 10,565 (0.32%) |
| SSADH deficiency | 8,785 | 1,137 | 7,597 | 4 | 47 (0.54%) | 69 → 250 | 199 of 8,764 (2.3%) | 67 of 8,735 (0.77%) |
| Alexander disease | 14,403 | 2,189 | 12,103 | 16 | 95 (0.66%) | 66 → 202 | 294 of 14,336 (2.1%) | 92 of 14,294 (0.64%) |
| A20 haploinsufficiency | 23,129 | 3,516 | 19,276 | 23 | 314 (1.36%) | 75 → 240 | 716 of 22,927 (3.1%) | 94 of 22,809 (0.41%) |
| Danon disease | 17,963 | 3,126 | 14,634 | 12 | 191 (1.06%) | 75 → 240 | 646 of 17,862 (3.6%) | 132 of 17,747 (0.74%) |
| **All six** | 79,974 | 12,930 | 66,117 | 85 | 842 (1.05%) | | 2,490 of 79,528 (3.1%) | 430 of 78,967 (0.54%) |

**Free-copy runs** (papers that are free to read but mostly not openly licensed; their per-paper files are not in the repository, D-51)

| Run | Claims reviewed | Kept as they were | Quotes completed | Value revised | Withdrawn | Median quote length, before → after (characters) | Not supported at the first check | Not supported at the end |
|---|---|---|---|---|---|---|---|---|
| Tangier disease, batch 1 | 1,262 | 285 | 935 | 2 | 40 (3.17%) | 108 → 293 | 70 of 1,224 (5.7%) | 10 of 1,221 (0.82%) |
| Tangier disease, batch 2 | 2,108 | 517 | 1,561 | 1 | 29 (1.38%) | 89 → 257 | 166 of 2,094 (7.9%) | 14 of 2,074 (0.68%) |
| LAD-I, batch 1 | 880 | 111 | 754 | 10 | 5 (0.57%) | 85 → 261 | 23 of 880 (2.6%) | 5 of 874 (0.57%) |
| LAD-I, batch 2 | 997 | 178 | 751 | 8 | 60 (6.02%) | 70 → 214 | 20 of 938 (2.1%) | 10 of 937 (1.07%) |
| SSADH deficiency, batch 1 | 349 | 146 | 201 | 1 | 1 (0.29%) | 83 → 151 | 7 of 348 (2.0%) | 7 of 348 (2.01%) |
| SSADH deficiency, batch 2 | 1,700 | 254 | 1,443 | 0 | 3 (0.18%) | 87 → 262 | 25 of 1,697 (1.5%) | 15 of 1,697 (0.88%) |
| Alexander disease, batch 1 | 309 | 70 | 239 | 0 | 0 (0.00%) | 67 → 209 | 3 of 309 (1.0%) | 3 of 309 (0.97%) |
| Alexander disease, batch 2 | 5,947 | 1,122 | 4,686 | 8 | 131 (2.20%) | 105 → 305 | 145 of 5,822 (2.5%) | 49 of 5,770 (0.85%) |
| A20 haploinsufficiency, batch 1 | 49 | 6 | 43 | 0 | 0 (0.00%) | 54 → 333 | 0 of 49 (0.0%) | 0 of 49 (0.00%) |
| A20 haploinsufficiency, batch 2 | 220 | 87 | 130 | 3 | 0 (0.00%) | 82 → 215 | 6 of 220 (2.7%) | 6 of 220 (2.73%) |
| Danon disease, batch 2 | 1,018 | 142 | 865 | 1 | 10 (0.98%) | 73 → 205 | 20 of 1,011 (2.0%) | 5 of 1,008 (0.50%) |
| **All 11** | 14,839 | 2,918 | 11,608 | 34 | 279 (1.88%) | | 485 of 14,592 (3.3%) | 124 of 14,507 (0.85%) |

**All 17 runs:** 94,813 claims reviewed; 15,848 kept (17%), 77,725 completed (82%), 119 revised, 1,121 withdrawn (1.18%). The check found 2,975 of 94,120 (3.2%) not supported at its first reading and 554 of 93,474 (0.59%) at the end.

- **Most quotes needed completing.** 82% of the claims got longer evidence, typically a table's header line with the person's own row, or the sentence that says who "she" is.
- **Few values were withdrawn or changed:** 1,121 withdrawn (1.18%) and 119 revised. So the calibration finding holds at scale: the values were mostly right, and the quotes were mostly too thin.
- **"Not supported at the end"** counts 471 claims judged partially supported and 83 judged unsupported. They sit in papers with fewer than five failures, or failed again after the one repair round; they are left as judged and are not removed from the runs.
- **Withdrawn values are not checked.** The check sees only values that stand. §4 says what was done about that.

## 3. What was withdrawn

| | not stated | general statement | contradicted | undefined symbol | hedged absence | stacked cell | other person |
|---|---|---|---|---|---|---|---|
| Tangier disease | 7 | 0 | 2 | 2 | 0 | 0 | 0 |
| LAD-I | 144 | 0 | 30 | 5 | 0 | 5 | 0 |
| SSADH deficiency | 34 | 0 | 9 | 4 | 0 | 0 | 0 |
| Alexander disease | 58 | 14 | 13 | 5 | 5 | 0 | 0 |
| A20 haploinsufficiency | 190 | 54 | 37 | 27 | 6 | 0 | 0 |
| Danon disease | 139 | 19 | 15 | 10 | 6 | 0 | 2 |
| **All six registered runs** | 572 | 87 | 106 | 53 | 17 | 5 | 2 |
| **All 11 free-copy runs** | 153 | 46 | 17 | 61 | 2 | 0 | 0 |

"Not stated" means the paper does not say it for that person; "contradicted" that the paper says otherwise elsewhere (a table against the text); "general statement" that the only evidence is a sentence about a group the person is not shown to belong to; "undefined symbol" that a table mark or abbreviation is defined nowhere; "hedged absence" that an "excluded" status rests on wording such as "without clear"; "other person" that the quote is about someone else.

Fields with the most withdrawals: `phenotypic_features.status` 320; `phenotype_checklist.status` 208; `phenotypic_features.feature_text_as_stated` 151; `individuals.clinical_diagnosis_basis` 78; `variants.gene_symbol_as_stated` 71; `phenotypic_features.severity_or_detail` 50; `phenotypic_features.onset_original_text` 32; `phenotypic_features.onset_iso8601` 22.

## 4. What was added to the rules while the runs were under way

The instruction files gained five rules, each written down when a run showed the need, each only relaxing or sharpening what came before, and each recorded in D-56:

- **1.1 and 1.2 (Tangier pilot).** The paper's one index patient may be called "the patient"; a relation identifies a relative; "+" under a named column is observed. A relative's variant needs a quote about the relative, not about the patient's own test.
- **1.3 (LAD-I): merged table cells.** A value printed once for a block of rows (a gene beside the first of its variants) holds for the rows under it when the header, the printing row and the claim's own row are quoted.
- **1.4 (HA20): tables coded 1 and 0.** Where a column that names a feature holds nothing but 1s and 0s, 1 shows it present and 0 absent, with the header line and the person's whole row quoted.
- **1.5 (Danon): arrows beside a measurement.** In a table that prints "↑" or "↓" beside a number, the arrow shows the value raised above or reduced below its reference range, with the header line, the row label and the person's cell quoted. One cohort paper accounted for about 150 claims that the check had failed for want of this rule.

Three review steps were added for the same reason, because nothing else catches these cases:

- **Check readers who disagree** (`check_consistency.py`). Where one reader passed and another failed the same kind of claim in one paper with quotes of the same shape, the stricter reading was taken and the passed claims went to repair too.
- **Withdrawals caused by table layout or by unnamed sentences** (`review_layout_withdrawals.py`). Withdrawals whose reason was an empty or merged cell, a wrapped table line, or a sentence that names no one inside one patient's own paragraph were sent back for a second look with the technique other helpers had used.
- **Correction helpers who disagree** (`withdrawal_consistency.py`). Where one helper withdrew a kind of claim that another helper on the same paper had kept, both sides went to one helper to be decided by one standard.

**Second readings.** 23 check chunks were judged a second time by a fresh helper, because the first helper had tried to write one verdict for every claim by script or loop (the session's permission check refused those writes) or had written the file from a single value. The second reading is the one kept (`second_readings_2026-12-14.csv`).

## 5. How the helpers worked

1,433 helper runs in all (the served model is recorded in each run's manifest under `runs/`). 0 never opened the paper. 658 of 720 correction helpers and 657 of 713 check helpers wrote their output file with a script; in their reports they say the script held decisions typed one per claim, and the cases where a script gave one verdict to all claims are the second readings above. This is read from the helpers' transcripts by `helper_costs.py`, not from their own reports.

## 6. Cost

| Disease | Helper runs, registered run | Estimated cost | Helper runs, free-copy runs | Estimated cost |
|---|---|---|---|---|
| Tangier disease | 142 | $164 | 69 | $94 |
| LAD-I | 144 | $229 | 39 | $50 |
| SSADH deficiency | 106 | $168 | 31 | $41 |
| Alexander disease | 191 | $272 | 99 | $132 |
| A20 haploinsufficiency | 303 | $490 | 7 | $9 |
| Danon disease | 281 | $410 | 21 | $25 |
| **All** | 1167 | **$1,733** | 266 | **$350** |

**Transcript estimate: $2,083** for the whole round (weights in `helper_costs.py`; not a billing figure), $0.022 per claim reviewed, correction and check together.

**Session counter: $1,441.** The session's own cost counter, the measure `BUDGET.md` uses, read $231.61 just before the first helper (2026-12-14 17:45 UTC) and $1,672.84 after the last (2026-12-14 21:37 UTC). That is helpers and the main session together, $0.0152 per claim reviewed; the transcript estimate is 45% above it. The counter can lag.

**Against what was approved.** Jimmy approved $1,500 for the six registered diseases with their free-copy batches. With five registered runs done the transcript estimate stood at $1,322 and the counter at $910, and Claude stopped and asked. His answer ("yes") let the round continue with Danon and the free-copy batches; Claude then held itself to asking again before the transcript estimate passed $2,100. It ended at $2,083. Which of the two measures counts is still his to say.

**The account's seven-day limit.** Seven_day; not on overage at the 19:47 reading; on overage at the 21:37 reading (isUsingOverage true, status rejected). So part of the Danon and free-copy work ran on overage, which matters for how the grant credits are drawn (D-17).

## 7. Limits

- **No human has rated the corrected output.** The check is the same model family reading with stricter instructions. In the pilot the earlier automated check found 0.036% unsupported where the human audit found 4% (`reports/poc_stage4_5_findings.md`); nothing here shows the new check is better calibrated until the audit says so.
- **The rules were written after people had labelled the calibration claims** and were extended during the runs. The corrected output is not the registered pipeline's output. Both are kept, and the audit includes a sample of claims as they were before correction.
- **Readers differ.** Two check readers given the same kind of claim sometimes disagree, and so do two correction helpers. The three review steps catch the cases a script can see (same paper, same field, same value); they cannot catch a lone claim judged too strictly or too leniently.
- **Strictness removes some true values.** Examples from the helpers' reasons: a checklist item "recurrent fever" where the table says only "fever"; "proximal muscle weakness" where the paper says only "myopathy"; "left ventricular hypertrophy" where it says "hypertrophic cardiomyopathy"; a gene symbol for a cited patient where the paper names the gene only in general; a table abbreviation the legend spells slightly differently. Whether these should stand is a question for Jimmy (§8).
- **Case headings.** In one three-case paper (second Alexander batch) two helpers withdrew about 60 values, mostly laboratory results, because the sentences name no one and only the section heading ("Case 3") ties them to a patient. In other papers helpers quoted such a heading with the finding and the check accepted it. The instructions do not say which is right; the withdrawals were left as decided and the question is put to Jimmy (§8).
- **One group judged two ways at the end.** In one Alexander cohort paper a second check reader judged seven repaired claims partially supported where the first reader had passed 46 of the same kind with different quotes; both readings stand as given.
- **Free-copy runs came from PDFs.** Their texts are Docling conversions, and a few tables are scrambled in conversion; helpers withdrew values they could not place in a column.
- **Downstream outputs are not rebuilt.** Variant normalization, HPO binding, phenopackets, concordance and gap candidates still come from the source runs.

## 8. Questions for Jimmy

1. **Spend.** Which measure counts against the $1,500: the session counter ($1,441) or the transcript estimate ($2,083)? Either way the round is over the $1,500 on the estimate, on the strength of his "yes".
2. **Checklist items.** Does a checklist item count as shown when the paper states only a broader or narrower finding ("fever" for "recurrent fever"; "myopathy" for "proximal muscle weakness"; "hypertrophic cardiomyopathy" for "left ventricular hypertrophy")? The helpers mostly withdrew these.
3. **Hedged absence.** Claude's reading of "both lenient" was that a hedged finding counts as observed but a hedged absence does not count as excluded. Confirm or correct.
4. **Rules 1.3, 1.4 and 1.5** (merged cells; tables coded 1 and 0; arrows beside a measurement) and the choice to take the stricter reading when two check readers disagree: confirm or correct.
5. **Undefined abbreviations and gene symbols.** Should a value be withdrawn when the paper never expands a standard abbreviation, or a gene symbol when the paper names the gene only for the disease in general and not for a cited patient? The helpers withdrew these.
6. **The repair threshold.** Papers with fewer than five failed claims were left as judged. Lower it, or leave it?
7. **Case headings.** Does a section heading that names one case ("Case 3", "Patient 1") show who the sentences under it are about, when the heading is quoted with the finding? If yes, the values withdrawn for this reason can be restored in one small round.
8. **Which run is primary** for concordance and gap candidates, and whether to rebuild the downstream outputs from the corrected runs.

