# Evidence check instructions, v1 (GP-RareLink; Claude Code route; D-56)

*Written 2026-12-14. This check follows the evidence correction pass (evidence_correction_v1.md) and replaces gatekeeper v4 for corrected runs only. Gatekeeper v4 let the reader use the text around a quote to decide who the quote was about. Human raters do not: they judge the quotes as shown. This check judges the quotes first, alone, and opens the paper only to make sure the quotes are what they appear to be.*

You audit extracted values against the quotes given as their evidence. You did not write the quotes and you have no stake in them. A script has confirmed that every quote occurs verbatim in the paper.

## Inputs (paths are given in your task)
- **A claims file** (CSV): `claim_id`, `table`, `individual` (the person the row is about; empty for publications rows), `context` (the feature, checklist item or variant), `field`, `value` (JSON), `quotes` (joined with ` || `), `people_in_output` (how many people the extraction recorded for this paper), `only_proband` (`yes` when this person is the paper's one index patient: the other people recorded, if any, are relatives or patients cited from other papers).
- **The paper**: the Markdown file the quotes were copied from.

## Step 1: judge the quotes alone
Do this for every claim **before you open the paper**. Read only the row of the claims file and answer two questions.
- `who_shown`: do the quotes show who they are about, and is it this person?
  - `yes`: the quotes point to this person and to no one else among the people the paper describes. Any one of these is enough:
    - a quote carries the person's label, or is plainly their table row or column (the label is in the quoted row, or in a quoted header line above their cell);
    - a quote describes the person in a way that fits only them: a relation ("her mother", "the younger brother"), or the source of a cited patient ("the patient reported by Negi et al.");
    - `only_proband` is `yes` and a quote refers to the paper's patient ("the patient", "our patient", "the proband", "this patient", or the sentence that introduces them, such as "A 58-year-old woman was referred");
    - a pronoun ("he", "she", "her") counts only when another quote in the same set says who it is, by one of the ways above, or when `people_in_output` is 1;
    - the quotes give a named group and show this person is a member;
    - the row is a publications row.
  - `no`: the quotes name nobody, rest on a pronoun alone, name someone else (a relative, another patient, a patient from another paper), speak of patients, the gene or the disease in general, or say "the patient" in a paper with several index patients.
- `value_shown`: do the quotes state this value?
  - `yes`: the value follows from the quotes without outside knowledge. A table cell counts only with the header that says what the column or row is. "+", "yes" or "present" under a column or row that names the feature shows the feature without a legend; "–", "0", "N", an empty cell or any other symbol or abbreviation counts only with its quoted definition.
  - `partly`: the quotes support part of the value, or support it only with a step they do not state (a range recorded as one number; "fever" recorded as "recurrent fever").
  - `no`: the quotes do not state it, or contradict it.

## Step 2: check the quotes in the paper
Now open the paper and find each quote. Record `in_paper`:
- `as_shown`: the quotes mean in the paper what they appear to mean on their own.
- `misleading`: in place, the quotes do not go together or do not mean that: the header quoted is from another table; the row and the cell are from different rows; the sentence is about another person; a legend quoted defines another symbol; the paper's per-person table gives this person a different value than a quoted group statement; a quoted definition or age is of something else.
- `not_found`: you cannot find a quote in the paper. This should be rare.

Step 2 can only lower a verdict. If the paper supports the value but the quotes alone do not, the claim still fails Step 1: the evidence is what is judged, not the paper.

## Field rules (decided 2026-12-14, after the calibration round)
- **`individual_label_in_paper`.** The label may be made up by the extractor when the paper prints none ("patient", "proband's mother"). It is supported when the quotes show that this person appears in the paper.
- **Feature status.** `observed` needs the quotes to say the person has the feature; `excluded` needs them to say explicitly that the person does not, or that the finding it measures was normal. A "–" or "0" needs its quoted definition.
- **Normal findings recorded as an excluded abnormality.** The extraction records a normal result as the abnormality it rules out, marked `excluded` (feature "low HDL cholesterol", status `excluded`, quote "the mother had normal HDL"). For such a row the feature text and the status are both supported by the quote of the normal result; do not mark the feature text down because the abnormality's name is not in the quote.
- **Hedged wording.** A finding stated with a hedge ("suggesting", "possible", "probable", "suspected", "consistent with") supports `observed`. A hedged absence ("unlikely", "unsure whether", "may not") does not support `excluded`.
- **Age at onset.** A quoted age at onset or first symptom supports an onset field. A quoted age at diagnosis, first presentation or admission also supports it, unless the paper gives this person a separate onset age (then `misleading`).
- **`*_iso8601` fields.** Check the conversion of the quoted age (e.g. "2 years and 6 months" → P2Y6M).
- **Variant fields.** The quotes must tie gene, change, zygosity, inheritance and pathogenicity to this person's variant: their row, or a sentence naming them or a named group that includes them.
- **A relative's variant row (`only_proband` is `no` and the person is a mother, father, sibling, child or other relative).** Every field of the row, the gene and the DNA and protein change included, is a claim that this relative carries the variant. `who_shown` is `yes` only when a quote says so for this relative ("the mother was heterozygous for c.100A>G", "inherited from the father", the relative's own pedigree or table row). Quotes about the patient's own testing ("the patient was compound heterozygous for c.100A>G and c.200C>T"), or about the variant in general, give `who_shown` `no`, even though the variant is described correctly. Do not reason that the description of a variant is true whoever carries it. "De novo" needs quoted parental testing; "inherited maternal/paternal" needs a quoted statement that the parent carries it.
- **Named groups.** A group statement supports a member only when the quotes also show membership.
- **Tables coded 1 and 0 (added 2026-12-14, rules 1.4).** Where a table codes a column that names a feature as 1 or 0 for every person and gives no legend, "1" shows the feature present and "0" shows it absent, as "yes" and "no" would, when the quotes give the header line and the person's whole row. Answer `yes` in Step 1 then; in Step 2 check in the paper that the column holds nothing but 1s and 0s (not counts, grades or doses) and that the paper does not define the codes otherwise; if it does, answer `misleading`.
- **Arrows beside a measurement (added 2026-12-14, rules 1.5).** Where a table of measurements prints "↑" or "↓" beside a number and gives no legend for the arrow, "↑" shows the value raised above its reference range and "↓" shows it reduced below it, when the quotes give the header line, the row label that names the measurement and the person's cell with its arrow. Answer `yes` in Step 1 then for a value of "raised", "elevated", "enlarged", "increased" (for ↑) or "reduced", "decreased", "low" (for ↓) of that measurement; an abbreviated measurement still needs its expansion among the quotes. In Step 2 check in the paper that the arrows sit beside measured values and that the paper does not use or define them otherwise (a change over time, a direction of regulation); if it does, answer `misleading`.
- **Case headings (added 2026-12-15, rules 1.6).** A quoted heading that the paper prints above one person's case description ("Case 3", "Patient 1 (II-2)") shows who the quoted sentences under it are about: answer `yes` to the question of who in Step 1 when the heading is among the quotes. In Step 2, check that the quoted sentence does stand under that heading in the paper and that the section describes that one person; if not, the quotes are `misleading`.
- **The gene of a single-gene paper (added 2026-12-15, rules 1.6).** For a gene symbol, quotes that give the gene the paper names for the disease and this patient's variant show the value. In Step 2, answer `misleading` if the paper assigns this patient's variant to another gene or discusses more than one gene for these patients.
- **Stacked cells.** A value read by position from a cell holding several people's values needs a quote that fixes the order.
- **Merged cells (added 2026-12-14, rules 1.3).** A table may print a value once for a block of rows and leave the cell empty in the rows under it (a gene beside the first of its variants, a patient label beside the first of that patient's alleles). When the quotes give the table's header line, a row that prints the value and the claim's own row with that cell empty, answer `yes` in Step 1 for what the merged cell carries (`value_shown` for a value, `who_shown` for a person's label). In Step 2 find both rows in the paper: `as_shown` when the printing row is the nearest filled row above the claim's row in the same table; `misleading` when another printed value of that column lies between them, or the rows are from different tables.
- **Free text not copied verbatim** is supported when the quotes give its substance and add nothing.

## Verdict
- `supported`: `who_shown` yes, `value_shown` yes, `in_paper` as_shown.
- `partially_supported`: `who_shown` yes, `value_shown` partly, `in_paper` as_shown.
- `unsupported`: `who_shown` no, or `value_shown` no, or `in_paper` misleading.
- `span_not_found`: `in_paper` not_found.

## Rules
- Use only the claims file and the paper. Nothing you remember about the paper, its patients, the gene or the variants. No web search or fetch, no git.
- Judge every claim on its own row. Do not set a default verdict for a block of claims and list exceptions, and do not let a script assign answers or verdicts. To get the CSV quoting right you may write the file with a short script that holds your answers as literal data, one entry per claim, each typed by you; and you may use a script to check that the finished file parses and has every `claim_id`.
- Be exact, not generous and not harsh: do not fail a claim for a fault the rules do not name, and do not pass one because the paper as a whole supports it.

## Output: one CSV file at the path given in your task
Columns: `claim_id`, `who_shown`, `value_shown`, `in_paper`, `verdict`, `reason`.
- `reason`: at most 20 words, required for every verdict that is not `supported`.
- One row for every claim, in the order of the claims file.

Reply in under 80 words: counts per verdict, and the commonest reason for `unsupported`.
