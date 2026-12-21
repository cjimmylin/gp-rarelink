# Evidence-correction round, second part (D-57): every failed claim repaired once, three reading rules applied

*Generated on 2026-12-21 by `analysis/evidence_correction/report_d57.py` from the corrected runs' own summary files (`summary_2026-12-14.json` for the state after D-56, `summary_2026-12-21.json` for the state now). Correction and check were done by Claude Code helper agents. No person has rated a corrected claim yet: the shares below are the automated check's reading, not an error rate. The human audit measures that.*

## 1. What was done

On 2026-12-15 Jimmy answered eight questions on the first correction round (`DECISIONS.md`, D-57). Three changed the work: a quoted case heading identifies the person; in a paper about one disease gene, that gene holds for a patient reported with a variant of the disease; and every claim the check had failed goes back for one repair, whatever the paper (the first round repaired only papers with five or more failures). He also made the corrected runs the primary output, a deviation from the frozen plan; the registered runs are unchanged and are reported beside them.

The round covered 236 papers in the 17 corrected runs: 456 claims the check had marked partly or not supported and that had not yet had a repair, and 161 values withdrawn earlier for one of the two reasons the new rules changed. One helper per paper read the paper again and decided each claim. Every new quote was checked word for word against the paper by script. The claims that came back with evidence were then judged by independent check helpers, and the verdicts were merged into each run.

## 2. What the repair helpers decided

| | Sent | Completed with more evidence | Value revised | Withdrawn |
|---|---|---|---|---|
| Claims the check had failed | 456 | 242 | 66 | 148 |
| Withdrawals looked at again (rules 1.6) | 161 | 116 (restored) | 0 | 45 (stay withdrawn) |

3 revised values were refused by the apply step because the field takes a fixed list of values (study type, variant type); each went back once with the list shown and came back with an allowed value. A withdrawn value becomes "not reported"; it is not replaced by anything.

## 3. The runs before and after

| Run | Claims reviewed | Withdrawn, before → now | Values standing and checked | Not supported by the check, before → now |
|---|---|---|---|---|
| Tangier disease | 4,830 | 11 → 11 | 4,817 | 11 (0.23%) → 5 (0.10%) |
| LAD-I | 10,864 | 184 → 189 | 10,568 | 34 (0.32%) → 3 (0.03%) |
| SSADH deficiency | 8,785 | 47 → 58 | 8,720 | 67 (0.77%) → 5 (0.06%) |
| Alexander disease | 14,403 | 95 → 103 | 14,279 | 92 (0.64%) → 18 (0.13%) |
| A20 haploinsufficiency | 23,129 | 314 → 332 | 22,787 | 94 (0.41%) → 33 (0.14%) |
| Danon disease | 17,963 | 191 → 204 | 17,733 | 132 (0.74%) → 42 (0.24%) |
| Tangier disease, free copies batch 1 | 1,262 | 40 → 40 | 1,221 | 10 (0.82%) → 4 (0.33%) |
| LAD-I, free copies batch 1 | 880 | 5 → 6 | 873 | 5 (0.57%) → 2 (0.23%) |
| SSADH deficiency, free copies batch 1 | 349 | 1 → 2 | 345 | 7 (2.01%) → 1 (0.29%) |
| Alexander disease, free copies batch 1 | 309 | 0 → 3 | 306 | 3 (0.97%) → 0 (0.00%) |
| A20 haploinsufficiency, free copies batch 1 | 49 | 0 → 0 | 49 | 0 (0.00%) → 0 (0.00%) |
| Tangier disease, free copies batch 2 | 2,108 | 29 → 32 | 2,072 | 14 (0.68%) → 1 (0.05%) |
| LAD-I, free copies batch 2 | 997 | 60 → 58 | 939 | 10 (1.07%) → 3 (0.32%) |
| SSADH deficiency, free copies batch 2 | 1,700 | 3 → 5 | 1,695 | 15 (0.88%) → 0 (0.00%) |
| Alexander disease, free copies batch 2 | 5,947 | 131 → 96 | 5,804 | 49 (0.85%) → 16 (0.28%) |
| A20 haploinsufficiency, free copies batch 2 | 220 | 0 → 4 | 216 | 6 (2.73%) → 0 (0.00%) |
| Danon disease, free copies batch 2 | 1,018 | 10 → 10 | 1,008 | 5 (0.50%) → 2 (0.20%) |
| **Six registered runs** | 79,974 | 842 → 897 | 78,904 | 430 (0.54%) → 106 (0.13%) |
| **Eleven free-copy runs** | 14,839 | 279 → 256 | 14,528 | 124 (0.85%) → 29 (0.20%) |
| **All 17 runs** | 94,813 | 1,121 → 1,153 | 93,432 | 554 (0.59%) → 135 (0.14%) |

- **Withdrawn values:** 1,121 before, 1,153 now (1.22% of the claims reviewed). The repairs withdrew 148 failed claims and the two new rules restored 116 earlier withdrawals.
- **Left as not supported:** 135 of 93,432 standing values (0.14%; 112 partly supported, 23 unsupported), down from 554. These failed the check again after their one repair, or failed it for the first time in this round's re-check; they are left as judged and stay in the runs.
- **Every quote of every corrected run is found word for word in its paper** (span check 1.0 on all 16 runs that had claims in this round).
- **The check is the same model family reading stricter instructions.** Its share is not an audit result and is never to be reported as one.

## 4. Cost and conduct

- **Helpers:** 423 helper runs, all on the same model (claude-opus-5-5); estimated from their transcripts at $506.97 (check: 74 helpers, $73.47; check_r12: 110 helpers, $144.25; correct_r12: 236 helpers, $286.68; correct_r13: 3 helpers, $2.58).
- **Session counter:** $1,693.96 before the round's first helper (2026-12-15T16:58Z) and $2,020.55 before the last re-check batch (2026-12-21T04:39Z). The counter lags behind the work (a reading six minutes and 74 helpers later was unchanged), so readings taken while helpers ran understate; both measures are estimates and neither is a billing figure (D-57, answer 7).
- **How the helpers wrote their files:** 100 with the Write tool and 323 by "script". "script" here means a shell command that names the output file; the helpers' reports say the decisions in it were typed one by one. Helpers that read a file outside their task: 0.
- **Re-check in two parts.** The open-licence papers of the six registered runs were repaired and re-checked on 2026-12-15 on scratch copies of the runs, because the files of the other papers were not in the container; their verdicts were carried over only where the chunk file made again on the real run was byte-identical (109 of 110). The other 74 chunks were checked on 2026-12-21.

## 5. Limits

- The correction and check instructions were written after people had labelled calibration claims and discussed them, and the three rules of this round after Jimmy had seen the first round's results. The corrected output is therefore not the frozen pipeline's output. The registered runs stay as they are and are reported beside it.
- A claim got one repair. A claim that failed the check after its repair was not sent back again.
- The helpers stayed strict on checklist items: a broader or narrower finding than the item, or a laboratory value printed without a normal range or a word such as "low", was withdrawn in most papers and kept in a few. The human audit will show how people read these.
- Withdrawn values are not checked by the independent check; only values that stand are.
- Papers that are not openly licensed have their per-paper and correction files outside the public repository (D-51).
