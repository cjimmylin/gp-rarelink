# The corrected runs as primary output (D-57): phenopackets, concordance and gap candidates beside the registered runs

*Generated on 2026-12-21 by `analysis/corrected_primary/compare.py` from the runs' own summary files and the harness outputs in `analysis/corrected_primary/2026-12-21/`. The corrected runs are the registered runs after the evidence-correction rounds (D-56, D-57): the same extracted values, with their quotes completed or the value withdrawn. Making them primary is a deviation from the frozen plan (Jimmy, 2026-12-15); the registered runs are unchanged and every table shows them beside the corrected runs. No person has rated a corrected claim yet.*

## 1. What was rebuilt

- **Stage 4 on the six corrected registered runs** (`ec1-pv1-<disease>`), with the frozen Stage 4 code: person matching, variant normalization through VariantValidator, HPO and Mondo binding, phenopackets and validation. The registered run's own model HPO bindings are reused (section 2 counts the phrases they do not cover). The independent check stands in the gatekeeper's place: a record leaves out every claim the check did not judge supported, as the registered records leave out what gatekeeper v4 did not.
- **Concordance (O2) and gap candidates (O3)** for the corrected runs against a new ClinVar snapshot dated 2026-12-21. The snapshot of 2026-10-19 that the registered results used was the release then current and cannot be fetched again (ClinVar archives only monthly files), so the registered runs were scored again on the new snapshot: registered and corrected are compared on one reference, and the registered results as reported are shown beside them.

## 2. Records

| Disease | Run | Phenopackets (schema-valid) | Features observed | Features excluded | Genomic interpretations | Claims left out by the verdict | Feature rows bound to HPO |
|---|---|---|---|---|---|---|---|
| Tangier disease | registered | 235 (235) | 745 | 219 | 65 | 217 | 90.7% |
| Tangier disease | corrected | 235 (235) | 755 | 225 | 75 | 5 | 90.8% |
| LAD-I | registered | 508 (508) | 1264 | 299 | 361 | 377 | 84.3% |
| LAD-I | corrected | 508 (508) | 1266 | 288 | 387 | 3 | 83.4% |
| SSADH deficiency | registered | 363 (363) | 1249 | 299 | 286 | 279 | 89.8% |
| SSADH deficiency | corrected | 337 (337) | 1041 | 245 | 376 | 5 | 89.5% |
| Alexander disease | registered | 456 (456) | 2441 | 529 | 261 | 512 | 91.3% |
| Alexander disease | corrected | 456 (456) | 2457 | 538 | 318 | 18 | 91.3% |
| A20 haploinsufficiency | registered | 769 (769) | 3678 | 1018 | 523 | 446 | 91.6% |
| A20 haploinsufficiency | corrected | 769 (769) | 3671 | 990 | 542 | 33 | 91.6% |
| Danon disease | registered | 505 (505) | 3302 | 1007 | 213 | 552 | 92.8% |
| Danon disease | corrected | 505 (505) | 3307 | 1047 | 253 | 42 | 92.9% |
| **All six** | **registered** | 2836 (2836) | 12679 | 3371 | 1709 | 2383 | |
| **All six** | **corrected** | 2810 (2810) | 12497 | 3333 | 1951 | 106 | |

**SSADH deficiency: the corrected run lacks PMID 9093300**, whose text could not be fetched again when the correction was run, so it was not corrected. In the registered run 26 records with 273 features come from that paper alone; they account for most of the difference between the two rows above, and are not a result of the correction.

Feature phrases in the corrected runs that the registered runs did not have: 1 row(s), of which 0 without an HPO term. So the registered runs' model bindings cover the corrected runs.

The registered records leave out the claims gatekeeper v4 did not judge supported; the corrected records leave out the claims the independent check did not judge supported, and withdrawn values are simply absent. Person matching uses the same rules on the same identity fields, so the number of records changes only where a correction touched those fields.

**Free-copy runs (D-47 addendum), corrected and source run:**

| Run | Phenopackets (schema-valid), corrected / source | Features observed | Features excluded | Genomic interpretations | Claims left out by the verdict |
|---|---|---|---|---|---|
| Tangier disease, batch 1 | 63 (63) / 63 (63) | 178 / 165 | 53 / 49 | 5 / 5 | 4 / 120 |
| LAD-I, batch 1 | 28 (28) / 28 (28) | 147 / 146 | 13 / 13 | 19 / 18 | 2 / 34 |
| SSADH deficiency, batch 1 | 14 (14) / 14 (14) | 87 / 84 | 1 / 1 | 0 / 0 | 1 / 25 |
| Alexander disease, batch 1 | 7 (7) / 7 (7) | 72 / 70 | 17 / 17 | 3 / 3 | 0 / 8 |
| A20 haploinsufficiency, batch 1 | 3 (3) / 3 (3) | 7 / 7 | 0 / 0 | 1 / 1 | 0 / 0 |
| Tangier disease, batch 2 | 91 (91) / 91 (91) | 310 / 302 | 137 / 131 | 31 / 25 | 1 / 140 |
| LAD-I, batch 2 | 41 (41) / 41 (41) | 135 / 134 | 22 / 22 | 15 / 7 | 3 / 34 |
| SSADH deficiency, batch 2 | 87 (87) / 87 (87) | 312 / 312 | 60 / 59 | 19 / 13 | 0 / 44 |
| Alexander disease, batch 2 | 196 (196) / 196 (196) | 1004 / 1002 | 242 / 225 | 109 / 112 | 16 / 207 |
| A20 haploinsufficiency, batch 2 | 9 (9) / 9 (9) | 26 / 24 | 15 / 15 | 5 / 5 | 0 / 19 |
| Danon disease, batch 2 | 22 (22) / 22 (22) | 200 / 196 | 39 / 39 | 10 / 8 | 2 / 31 |

These runs are an addendum to the registered corpus; their concordance and gap candidates were not computed here.

## 3. Concordance with ClinVar (O2)

Three columns per measure: the registered run as reported (snapshot 2026-10-19); the registered run on the new snapshot (2026-12-21); the corrected run on the new snapshot. Counts are k/n.

| Disease | Measure | Registered, as reported | Registered, new snapshot | Corrected, new snapshot |
|---|---|---|---|---|
| Tangier disease | Gene | 65/66 (98.5%) | 65/66 (98.5%) | 65/66 (98.5%) |
| Tangier disease | Normalized-HGVS recall, exact allele | 1/6 (16.7%) | 1/6 (16.7%) | 1/6 (16.7%) |
| Tangier disease | Recall, allele or protein | 3/6 (50.0%) | 3/6 (50.0%) | 3/6 (50.0%) |
| Tangier disease | Recall without ClinVar-cited papers | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| Tangier disease | Extracted alleles found in ClinVar | 9/16 (56.2%) | 9/16 (56.2%) | 9/16 (56.2%) |
| Tangier disease | Classification agreement where authors state one | 8/10 (80.0%) | 8/10 (80.0%) | 8/10 (80.0%) |
| Tangier disease | Condition names the disease | 6/16 (37.5%) | 6/16 (37.5%) | 6/16 (37.5%) |
| Tangier disease | Annotated HPO terms recalled | 17/24 (70.8%) | 17/24 (70.8%) | 17/24 (70.8%) |
| LAD-I | Gene | 328/328 (100.0%) | 328/328 (100.0%) | 328/328 (100.0%) |
| LAD-I | Normalized-HGVS recall, exact allele | 14/60 (23.3%) | 14/60 (23.3%) | 14/60 (23.3%) |
| LAD-I | Recall, allele or protein | 19/60 (31.7%) | 19/60 (31.7%) | 19/60 (31.7%) |
| LAD-I | Recall without ClinVar-cited papers | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| LAD-I | Extracted alleles found in ClinVar | 45/129 (34.9%) | 45/129 (34.9%) | 45/129 (34.9%) |
| LAD-I | Classification agreement where authors state one | 7/10 (70.0%) | 7/10 (70.0%) | 7/10 (70.0%) |
| LAD-I | Condition names the disease | 47/52 (90.4%) | 47/52 (90.4%) | 47/52 (90.4%) |
| LAD-I | Annotated HPO terms recalled | 12/17 (70.6%) | 12/17 (70.6%) | 12/17 (70.6%) |
| SSADH deficiency | Gene | 243/243 (100.0%) | 243/243 (100.0%) | 243/243 (100.0%) |
| SSADH deficiency | Normalized-HGVS recall, exact allele | 16/158 (10.1%) | 17/160 (10.6%) | 17/160 (10.6%) |
| SSADH deficiency | Recall, allele or protein | 23/158 (14.6%) | 24/160 (15.0%) | 24/160 (15.0%) |
| SSADH deficiency | Recall without ClinVar-cited papers | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| SSADH deficiency | Extracted alleles found in ClinVar | 68/78 (87.2%) | 68/78 (87.2%) | 68/78 (87.2%) |
| SSADH deficiency | Classification agreement where authors state one | 45/49 (91.8%) | 45/49 (91.8%) | 45/49 (91.8%) |
| SSADH deficiency | Condition names the disease | 83/84 (98.8%) | 83/84 (98.8%) | 83/84 (98.8%) |
| SSADH deficiency | Annotated HPO terms recalled | 32/34 (94.1%) | 32/34 (94.1%) | 30/34 (88.2%) |
| Alexander disease | Gene | 318/319 (99.7%) | 318/319 (99.7%) | 317/318 (99.7%) |
| Alexander disease | Normalized-HGVS recall, exact allele | 14/51 (27.5%) | 14/53 (26.4%) | 14/53 (26.4%) |
| Alexander disease | Recall, allele or protein | 34/51 (66.7%) | 35/53 (66.0%) | 36/53 (67.9%) |
| Alexander disease | Recall without ClinVar-cited papers | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| Alexander disease | Extracted alleles found in ClinVar | 49/67 (73.1%) | 50/67 (74.6%) | 48/63 (76.2%) |
| Alexander disease | Classification agreement where authors state one | 17/29 (58.6%) | 19/30 (63.3%) | 19/30 (63.3%) |
| Alexander disease | Condition names the disease | 95/111 (85.6%) | 96/112 (85.7%) | 94/110 (85.5%) |
| Alexander disease | Annotated HPO terms recalled | 16/19 (84.2%) | 16/19 (84.2%) | 16/19 (84.2%) |
| A20 haploinsufficiency | Gene | 558/559 (99.8%) | 558/559 (99.8%) | 555/556 (99.8%) |
| A20 haploinsufficiency | Normalized-HGVS recall, exact allele | 21/78 (26.9%) | 21/78 (26.9%) | 21/78 (26.9%) |
| A20 haploinsufficiency | Recall, allele or protein | 21/78 (26.9%) | 21/78 (26.9%) | 21/78 (26.9%) |
| A20 haploinsufficiency | Recall without ClinVar-cited papers | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| A20 haploinsufficiency | Extracted alleles found in ClinVar | 39/103 (37.9%) | 39/103 (37.9%) | 39/103 (37.9%) |
| A20 haploinsufficiency | Classification agreement where authors state one | 24/29 (82.8%) | 24/29 (82.8%) | 24/29 (82.8%) |
| A20 haploinsufficiency | Condition names the disease | 27/57 (47.4%) | 27/57 (47.4%) | 27/57 (47.4%) |
| A20 haploinsufficiency | Annotated HPO terms recalled | 13/14 (92.9%) | 13/14 (92.9%) | 13/14 (92.9%) |
| Danon disease | Gene | 281/287 (97.9%) | 281/287 (97.9%) | 277/283 (97.9%) |
| Danon disease | Normalized-HGVS recall, exact allele | 7/20 (35.0%) | 7/20 (35.0%) | 7/20 (35.0%) |
| Danon disease | Recall, allele or protein | 10/20 (50.0%) | 10/20 (50.0%) | 10/20 (50.0%) |
| Danon disease | Recall without ClinVar-cited papers | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| Danon disease | Extracted alleles found in ClinVar | 35/73 (47.9%) | 36/72 (50.0%) | 36/72 (50.0%) |
| Danon disease | Classification agreement where authors state one | 15/19 (78.9%) | 15/19 (78.9%) | 15/19 (78.9%) |
| Danon disease | Condition names the disease | 43/48 (89.6%) | 44/49 (89.8%) | 44/49 (89.8%) |
| Danon disease | Annotated HPO terms recalled | 27/31 (87.1%) | 27/31 (87.1%) | 27/31 (87.1%) |

## 4. Gap candidates (O3)

| Disease | Registered, as reported | Registered, new snapshot | Corrected, new snapshot |
|---|---|---|---|
| Tangier disease | 7 | 7 | 7 |
| LAD-I | 82 | 82 | 84 |
| SSADH deficiency | 10 | 10 | 10 |
| Alexander disease | 17 | 16 | 15 |
| A20 haploinsufficiency | 64 | 64 | 64 |
| Danon disease | 35 | 34 | 36 |
| **All six** | 215 | 213 | 216 |

A gap candidate is an allele placed on the genome that ClinVar does not hold and that at least one supported row reports. Each allele of the reported list and of the two new lists, by genomic position:

- 212: kept
- 4: new candidate from the corrected run only
- 2: reported candidate, not a candidate now: not one for either run on the new snapshot (in ClinVar now, or normalization changed)
- 1: reported candidate, not a candidate now: still one for the registered run on the new snapshot, so the corrected run no longer supports it

The allele-by-allele table is `analysis/corrected_primary/2026-12-21/candidate_changes.csv` (identifiers only). The reported list includes candidates later withdrawn (their status is in the table). **No review page was rebuilt and no dossier was rewritten;** candidate numbers in the new lists are positional and do not match the reported numbers, so dossiers are to be carried over by genomic position.

## 5. Limits

- The corrected output was produced after the registered results, the calibration labels and the first correction round were seen. It is not a pre-registered test of the frozen pipeline; the registered columns are.
- The new snapshot is a later ClinVar release than the registered one. A difference between "as reported" and "new snapshot" for the registered run is ClinVar changing (and, for Danon disease, the D-43 re-normalization, which the reported concordance file predates), not the pipeline.
- The free-copy runs (D-47) have corrected records (section 2), but no concordance or gap candidates were computed for them.
- The OMIM holdout (D-42), completeness against catalogue papers and the bias arm were not recomputed from the corrected runs.
