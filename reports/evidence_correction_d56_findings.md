# Evidence-correction round (D-56): five of the six registered runs

*Generated on 2026-12-14 by `analysis/evidence_correction/report.py` from each corrected run's own summary files. Both the correction and the check were done by Claude Code helper agents. No person has rated a corrected claim yet: the shares below are the automated check's reading, not an error rate. The human audit measures that.*

## 1. What was done

After the calibration debrief Jimmy asked for one round of correction (D-56): keep each extracted value, add exact quotes until the evidence shows the value and the person it is about, and withdraw the value when the paper cannot show it for that person. No value was newly extracted, and the registered runs are unchanged; the corrected runs are new folders named `ec1-<source run>`.

Corrected so far: the registered runs of Tangier disease, LAD-I, SSADH deficiency, Alexander disease and A20 haploinsufficiency (62,011 claims that carry a model-read value). Not corrected: the Danon disease run (its texts are restored and proven, nothing more) and the free-copy batches (`pv1a-*`, `pv1a2-*`), because the approved spend would be passed (§6). One SSADH paper (PMID 9093300) is left out of its corrected run: its PDF could not be fetched again.

Steps for each run: (1) restore the paper texts and prove them by re-finding the registered run's quotes word for word; (2) correction helpers decide each claim (keep, complete, revise or withdraw); (3) a script checks every new quote against the paper word for word; (4) independent check helpers judge the quotes alone first, then open the paper only to see that the quotes are what they appear to be; their verdict is derived by script from three recorded answers; (5) papers with five or more claims that failed the check go back once for repair, and the repaired claims are checked again.

## 2. Results

| Disease | Claims reviewed | Kept as they were | Quotes completed | Value revised | Withdrawn | Median quote length, before → after (characters) | Not supported at the first check | Not supported at the end |
|---|---|---|---|---|---|---|---|---|
| Tangier disease | 4,830 | 811 | 4,003 | 5 | 11 (0.23%) | 62 → 206 | 299 of 4,824 (6.2%) | 11 of 4,817 (0.23%) |
| LAD-I | 10,864 | 2,151 | 8,504 | 25 | 184 (1.69%) | 85 → 229 | 336 of 10,815 (3.1%) | 34 of 10,565 (0.32%) |
| SSADH deficiency | 8,785 | 1,137 | 7,597 | 4 | 47 (0.54%) | 69 → 250 | 199 of 8,764 (2.3%) | 67 of 8,735 (0.77%) |
| Alexander disease | 14,403 | 2,189 | 12,103 | 16 | 95 (0.66%) | 66 → 202 | 294 of 14,336 (2.1%) | 92 of 14,294 (0.64%) |
| A20 haploinsufficiency | 23,129 | 3,516 | 19,276 | 23 | 314 (1.36%) | 75 → 240 | 716 of 22,927 (3.1%) | 94 of 22,809 (0.41%) |
| **All five** | 62,011 | 9,804 | 51,483 | 73 | 651 (1.05%) | | 1,844 of 61,666 (3.0%) | 298 of 61,220 (0.49%) |

- **Most quotes needed completing.** 83% of the claims got longer evidence, typically a table's header line with the person's own row, or the sentence that says who "she" is. Only 16% were kept as they were.
- **Few values were withdrawn or changed:** 651 withdrawn (1.05%) and 73 revised. So the calibration finding holds at scale: the values were mostly right, and the quotes were mostly too thin.
- **"Not supported at the end"** counts 239 claims judged partially supported and 59 judged unsupported. They sit in papers with fewer than five failures, or failed again after the one repair round; they are left as judged and are not removed from the runs.
- **Withdrawn values are not checked.** The check sees only values that stand. §4 says what was done about that.

## 3. What was withdrawn

| Disease | not stated | contradicted | general statement | undefined symbol | hedged absence | stacked cell |
|---|---|---|---|---|---|---|
| Tangier disease | 7 | 2 | 0 | 2 | 0 | 0 |
| LAD-I | 144 | 30 | 0 | 5 | 0 | 5 |
| SSADH deficiency | 34 | 9 | 0 | 4 | 0 | 0 |
| Alexander disease | 58 | 13 | 14 | 5 | 5 | 0 |
| A20 haploinsufficiency | 190 | 37 | 54 | 27 | 6 | 0 |
| **All five** | 433 | 91 | 68 | 43 | 11 | 5 |

"Not stated" means the paper does not say it for that person; "contradicted" that the paper says otherwise elsewhere (a table against the text); "general statement" that the only evidence is a sentence about a group the person is not shown to belong to; "undefined symbol" that a table mark or abbreviation is defined nowhere; "hedged absence" that an "excluded" status rests on wording such as "without clear".

Fields with the most withdrawals: `phenotypic_features.status` 196; `phenotype_checklist.status` 110; `phenotypic_features.feature_text_as_stated` 72; `individuals.clinical_diagnosis_basis` 57; `variants.gene_symbol_as_stated` 36; `phenotypic_features.onset_original_text` 27; `phenotypic_features.onset_iso8601` 20; `variants.transcript_as_stated` 20.

## 4. What was added to the rules while the runs were under way

The instruction files gained four rules, each written down when a run showed the need, each only relaxing or sharpening what came before, and each recorded in D-56:

- **1.1 and 1.2 (Tangier pilot).** The paper's one index patient may be called "the patient"; a relation identifies a relative; "+" under a named column is observed. A relative's variant needs a quote about the relative, not about the patient's own test.
- **1.3 (LAD-I): merged table cells.** A value printed once for a block of rows (a gene beside the first of its variants) holds for the rows under it when the header, the printing row and the claim's own row are quoted.
- **1.4 (HA20): tables coded 1 and 0.** Where a column that names a feature holds nothing but 1s and 0s, 1 shows it present and 0 absent, with the header line and the person's whole row quoted.

Three review steps were added for the same reason, because nothing else catches these cases:

- **Check readers who disagree** (`check_consistency.py`). Where one reader passed and another failed the same kind of claim in one paper with quotes of the same shape, the stricter reading was taken and the passed claims went to repair too.
- **Withdrawals caused by table layout or by unnamed sentences** (`review_layout_withdrawals.py`). Withdrawals whose reason was an empty or merged cell, a wrapped table line, or a sentence that names no one inside one patient's own paragraph were sent back for a second look with the technique other helpers had used. Most came back kept and were then judged supported.
- **Correction helpers who disagree** (`withdrawal_consistency.py`). Where one helper withdrew a kind of claim that another helper on the same paper had kept, both sides went to one helper to be decided by one standard. In the largest case (one LAD-I cohort paper) that helper withdrew all of them: an "excluded" status that rested on a hedged sentence.

**Second readings.** 9 check chunks were judged a second time by a fresh helper, because the first helper had tried to write one verdict for every claim by script or loop (the session's permission check refused those writes). The second reading is the one kept (`second_readings_2026-12-14.csv`).

## 5. How the helpers worked

886 helper runs in all (the served model is recorded in each run's manifest under `runs/`). 0 never opened the paper. 392 of 431 correction helpers and 423 of 455 check helpers wrote their output file with a script; in their reports they say the script held decisions typed one per claim, and the cases where a script gave one verdict to all claims are the second readings above. This is read from the helpers' transcripts by `helper_costs.py`, not from their own reports.

## 6. Cost

| Disease | Helper runs | Estimated cost |
|---|---|---|
| Tangier disease | 142 | $164 |
| LAD-I | 144 | $229 |
| SSADH deficiency | 106 | $168 |
| Alexander disease | 191 | $272 |
| A20 haploinsufficiency | 303 | $490 |
| **All five** | 886 | **$1,322** |

Estimated from helper transcripts (weights in `helper_costs.py`); not a billing figure. That is $0.021 per claim reviewed, correction and check together, against the $1,500 approved.

**A second measure, which is lower.** The session's own cost counter, the measure `BUDGET.md` uses, read $231.61 just before the first helper (2026-12-14 17:45 UTC) and $1,141.84 after the last (2026-12-14 19:47 UTC): $910.23 for the helpers and the main session together, $0.0147 per claim reviewed. The transcript estimate is 45% above it. Earlier runs showed the same direction (the ablation pilot: $317 by transcript estimate, $253 on its settled counter), and the counter can lag. The approved $1,500 is held against the higher figure until Jimmy says which measure counts.

**What is left and what it would cost at that rate:**

| Run not yet corrected | Claims with a quote | Claims to review | Estimate |
|---|---|---|---|
| `pv1-danon` | 48,682 | 17,963 (prepared) | $383 |
| `pv1a-tangier` | 4,483 | about 1,440 | $31 |
| `pv1a2-tangier` | 6,946 | about 2,231 | $48 |
| `pv1a-lad1` | 2,454 | about 788 | $17 |
| `pv1a2-lad1` | 3,188 | about 1,024 | $22 |
| `pv1a-ssadh` | 1,092 | about 351 | $7 |
| `pv1a2-ssadh` | 6,020 | about 1,934 | $41 |
| `pv1a-axd` | 781 | about 251 | $5 |
| `pv1a2-axd` | 17,253 | about 5,542 | $118 |
| `pv1a-ha20` | 189 | about 61 | $1 |
| `pv1a2-ha20` | 697 | about 224 | $5 |
| `pv1a2-danon` | 2,509 | about 806 | $17 |

By the counter's rate, Danon would be about $264 (total about $1,174) and the free-copy batches about $215 more (about $1,389 in all). By the transcript estimate: Danon alone: about $383, which would bring the total to about $1,706. Danon and all the free-copy batches: about $696 more, about $2,018 in all. Small batches cost more per claim than this rate suggests, because each helper reads the instructions and the paper whatever the number of claims.

## 7. Limits

- **No human has rated the corrected output.** The check is the same model family reading with stricter instructions. In the pilot the earlier automated check found 0.036% unsupported where the human audit found 4% (`reports/poc_stage4_5_findings.md`); nothing here shows the new check is better calibrated until the audit says so.
- **The rules were written after people had labelled the calibration claims** and were extended during the runs. The corrected output is not the registered pipeline's output. Both are kept, and the audit includes a sample of claims as they were before correction.
- **Readers differ.** Two check readers given the same kind of claim sometimes disagree, and so do two correction helpers. The three review steps catch the cases a script can see (same paper, same field, same value); they cannot catch a lone claim judged too strictly or too leniently.
- **Strictness removes some true values.** Examples from the helpers' reasons: a checklist item "recurrent fever" where the table says only "fever"; a table abbreviation the legend spells slightly differently; a status that needs a small medical step (an effusion read as serositis). Whether these should stand is a question for Jimmy (§8).
- **Downstream outputs are not rebuilt.** Variant normalization, HPO binding, phenopackets, concordance and gap candidates still come from the registered runs.

## 8. Questions for Jimmy

1. **Spend.** Which measure counts against the $1,500: the session counter ($910 so far) or the transcript estimate ($1,322)? By the counter Danon fits (about $264 more); by the estimate it does not (about $383 more). And are the free-copy batches (about $215 to $312 more) to be corrected in this round?
2. **Checklist items.** Does a checklist item count as shown when the paper states only a broader or narrower finding ("fever" for "recurrent fever"; "gastrointestinal lesions" for "GI ulcers or inflammation")? The helpers mostly withdrew these.
3. **Hedged absence.** Claude's reading of "both lenient" was that a hedged finding counts as observed but a hedged absence does not count as excluded. Confirm or correct.
4. **Rules 1.3 and 1.4** (merged cells; tables coded 1 and 0) and the choice to take the stricter reading when two check readers disagree: confirm or correct.
5. **Undefined abbreviations.** Should a value be withdrawn when the paper never expands a standard abbreviation (for example SUDEP, or a legend that spells an abbreviation differently from the table)? The helpers withdrew these.
6. **The repair threshold.** Papers with fewer than five failed claims were left as judged. Lower it, or leave it?

