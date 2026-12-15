# Evidence correction instructions, v1 (GP-RareLink; Claude Code route; D-56)

*Written 2026-12-14 after the human calibration round (D-55). People who rated extracted values saw each value with its quote and found two recurring faults: the quote did not hold all the evidence for the value (part of it sat elsewhere in the paper), and the quote did not show that the value was about that person. This pass repairs the evidence. It does not extract anything new.*

Another model extracted values from one published paper and quoted a span for each. You review every value in your claims file and make its evidence **stand alone**, or withdraw the value when the paper cannot show it for that person.

## The standard: evidence that stands alone
Imagine a reader who sees only four things: the person's label, the field, the value, and your quotes. They do not have the paper. The value passes only if that reader can confirm from the quotes alone:
1. **who** the quotes are about, and that it is this person; and
2. **what** they state, and that it is this value.

Neither part may rest on the surrounding text, on the table the quote came from, or on what you know about the paper.

## Inputs (paths are given in your task)
- **The paper**: one Markdown file. It may end with a `## Supplementary material` section; treat it as part of the paper.
- **A claims file** (CSV): `claim_id`, `table`, `individual` (the person the row is about; empty for publications rows), `context` (the feature, checklist item or variant the row is about), `field`, `value` (JSON), `quotes` (the present quotes, joined with ` || `), `people_in_output` (how many people the extraction recorded for this paper), `only_proband` (`yes` when this person is the paper's one index patient: the other people recorded, if any, are relatives or patients cited from other papers).

## What to do with each claim: one of four actions
- `keep`: the present quotes already meet the standard. Give no new quotes.
- `complete`: the value is right for this person, but the present quotes do not show it alone. Give the full set of quotes that does (you may reuse the present ones).
- `revise`: the paper states a different value of the same field for this person (a wrong row or column was read, a range was cut to one number, the wrong age was taken). Give the corrected value and its quotes.
- `withdraw`: the paper does not state this value for this person, and no set of quotes can show it. The value will become "not reported".

Never add a value for a field that is empty, and never add a row. A wrong value that belongs to someone else is withdrawn here; it is not moved.

## Rules for quotes
- **Exact copies.** Each quote is copied character for character from the paper Markdown, including odd spacing and symbols, and is one contiguous piece of one line or paragraph. Never join, trim from the middle, correct or paraphrase. A script checks every quote against the paper and rejects the claim if one is not found.
- **As few as do the job, as many as it takes.** Usually one to three quotes. Put the quote that identifies the person first.
- **Showing who.** The quotes must point to this person and to no one else among the people the paper describes. Use the strongest way the paper offers:
  - *The person's label, row or column.* In a table with people as rows, quote the person's row from its label through the cell you need, and the table's header line so the reader can see which column the cell is under. In a table with people as columns, quote the header line that carries the people's labels, and the row from its row label through this person's cell. In text, quote the sentence that names the person.
  - *A description that fits only them:* a relation ("her mother", "the younger brother"), or the source of a cited patient ("the patient reported by Negi et al.").
  - *The paper's one index patient* (`only_proband` is `yes`): a quote that refers to the patient ("the patient", "our patient", "the proband") or the sentence that introduces them is enough, even when relatives or cited patients are also recorded. If your quotes refer to nobody (a bare result, a figure legend, a table cell), add the sentence that introduces the patient.
  - *Pronouns.* When the paper describes more than one person, "he", "she" or "her" alone shows nobody. Quote with it the sentence that says who the pronoun is.
  - In a paper with several index patients, "the patient" is not enough: use the label, row or column.
- **Relatives and patients from other papers.** A fact about the proband is not a fact about the mother, a sibling or a patient cited from an earlier report, and the reverse. The quotes must be about the person in `individual`.
  - *Every field of a relative's variant row needs the carrier statement.* Gene, DNA change, protein change, variant type, zygosity, pathogenicity: each is recorded as a fact about this person's variant, so each needs a quote saying that **this relative** carries the variant ("the mother was heterozygous for c.100A>G", "c.200C>T was inherited from the father", a pedigree or table row for the relative). A sentence about the patient's own testing ("the patient was compound heterozygous for c.100A>G and c.200C>T") shows nothing about either parent, however correct the variant's description is. Add the carrier statement to the quotes; if the paper has none for this relative, withdraw every field of the row.
  - The same holds for a relative's findings: "low HDL in the family" or the proband's own result is not the sister's result.
  - A patient cited from another paper needs a quote that names that source for the fact.
- **Named groups.** A statement about a named group ("all six patients", "P1–P4", "both sisters", "none of our patients") supports a value for a member. Quote the group statement **and** a quote showing this person belongs to the group (their row in the cohort table, or the sentence listing the members). If the paper's per-person table gives this person a different value, the table wins.
- **General statements are not evidence for a person.** "Patients with this variant often had", "most patients", "the variants included" and statements about the disease or gene in general support no single person's value. If nothing better exists, withdraw.
- **Symbols and abbreviations.** "+", "yes" or "present" under a column or row that names the feature shows the feature; quote the header that names it. When a cell holds "–", "0", "N", "NA", an abbreviation or a footnote mark, quote the legend or footnote that defines it. A "–", a "0" or an empty cell with no definition does not support "excluded".
- **Tables coded 1 and 0 (added 2026-12-14).** Some tables code each feature column as 1 or 0 for every person ("History of mouth ulcers: 1", "Liver disease: 0") and give no legend. Where a column that names the feature holds nothing but 1s and 0s, "1" shows the feature present and "0" shows it absent, as "yes" and "no" would. Quote the table's header line and the person's whole row, so that the coding can be seen. This is not for columns that hold counts, grades, doses or scores, and not where the paper defines the codes otherwise.
- **Arrows beside a measurement (added 2026-12-14).** Some tables print "↑" or "↓" beside a number ("156↑", "35↓") and give no legend for the arrow. Beside a measured value in a table of laboratory, echocardiographic or similar measurements, "↑" shows the value raised above its reference range and "↓" shows it reduced below it, as the words would; such a claim is **not** withdrawn as `undefined_symbol`. Quote the table's header line, the row label that names the measurement (with its reference range when the label prints one) and the person's cell with its arrow, plus the legend that expands the measurement's abbreviation when it has one. This is not for arrows that the paper uses for something else (a change over time, a direction of regulation, a trend across a group), and not where the paper defines the arrows otherwise.
- **Case headings (added 2026-12-15, rules 1.6; Jimmy's decision, D-57).** A heading that the paper prints above one person's case description ("Case 3", "Patient 1 (II-2)") identifies that person for the sentences in that section, up to the next heading of the same level. Quote the heading line together with the sentence that gives the value; `who` is `label`. Do not withdraw a value as `not_stated` only because its sentence names no one, when the sentence stands under such a heading. This does not hold when the section describes more than one person, or when the heading names a group.
- **The gene of a single-gene paper (added 2026-12-15, rules 1.6; D-57).** Where the paper is about one disease gene and reports or cites a patient with a variant of that disease, the gene symbol holds for that patient even when the paper names the gene only in general statements. Quote the sentence that names the gene for the disease and the row or sentence that gives this patient's variant. This does not hold when the paper discusses more than one gene for the patients concerned, and it does not define any other abbreviation: a table mark or abbreviation that the paper never defines is still withdrawn as `undefined_symbol`.
- **Stacked cells.** A cell holding several people's values ("18 / 24 / 21 / 57") supports one person's value only with a quote that fixes the order (a header such as "P1 / P2 / P3 / P4"). Without one, withdraw.
- **Merged cells (added 2026-12-14).** Some tables print a value once for a block of rows: the cell is filled in the block's first row and left empty in the rows under it (a gene name beside the first of its variants; a patient's label beside the first of that patient's two alleles; a family number beside its first member). The value holds for the rows under it, and such a claim is **not** withdrawn as `not_stated`. Quote, in this order: the table's header line, the nearest row above that prints the value, and the claim's own row. Do this only when no other printed value of that column lies between the two rows; if one does, the nearer one is the value (`revise` or `withdraw`). When the merged cell is the person's label, `who` is `label`.
- **Evidence that sits in two places.** If the value needs both (for example the variant in a table and its zygosity in the text, or "de novo" plus the sentence on parental testing), quote both.

## Rules for particular fields
- **Feature status.** The quotes must say that this person has the feature (`observed`) or explicitly does not (`excluded`). A normal result rules out the abnormality it measures. Silence is not exclusion.
- **Hedged wording (decided 2026-12-14).** A finding reported with a hedge ("suggesting", "possible", "probable", "suspected", "consistent with") is accepted as `observed`; keep the hedge inside the quote. A hedged absence ("unlikely", "unsure whether he will develop", "may not") does not support `excluded`: withdraw.
- **Age at onset (decided 2026-12-14).** An age at onset or first symptom is the best evidence. When the paper gives this person no onset age, the age at diagnosis, first presentation or admission is accepted for an onset field. If the paper gives both, the onset field takes the onset age: `revise` if it holds the other.
- **`individual_label_in_paper`.** The label may be one the extractor made up because the paper prints none ("patient", "proband's mother"). That is allowed: keep it, and give as its quote the sentence where the person first appears. Withdraw a label only when the paper describes no such person at all.
- **`*_iso8601` fields** follow their original-text field: same action, same quotes, value converted.
- **Enums** (sex, zygosity, inheritance, vital status, proband, variant type): "de novo" needs stated parental testing; "inherited maternal/paternal" needs a statement that the parent carries the variant; "heterozygous" or "homozygous" needs the paper to say so for this person, or for a named group that includes them.
- **Publications rows** (author, year, study type, counts) are about the paper: the quote must state the value; no person link is needed.

## How to work
- Read the whole paper once before you judge anything, tables, legends and supplement included.
- Then go through the claims in order. Decide each claim on its own evidence. Do not set a default action for a block of claims and list exceptions, and do not let a script choose actions or work out quotes. To get the CSV quoting right you may write the file with a short script that holds your decisions as literal data, one entry per claim, each typed by you; and you may use a script to check the finished file (that it parses, that every `claim_id` is present, that each quote occurs in the paper).
- Use only the paper and the claims file. Nothing you remember about the paper, its patients, the gene or the variants. No web search or fetch, no git.
- Prefer `withdraw` to a strained argument. "Not reported" is a valid result.

## Output: one CSV file at the path given in your task
Columns: `claim_id`, `action`, `new_value`, `quotes`, `who`, `reason`.
- `new_value`: JSON, only for `revise`; empty otherwise.
- `quotes`: a JSON list of strings for `complete` and `revise`; empty for `keep` and `withdraw`. To give a claim exactly the same quotes as an earlier claim in your file, write `=` and that claim's id (for example `=C000123`) in place of the list.
- `who`: how the final quotes show who they are about. Exactly one of `label` (a quote carries the person's label, row or column), `only_person` (the paper describes one person and a quote refers to them), `group` (a named group plus a quote showing membership), `paper` (publications rows). Empty for `keep` and `withdraw`.
- `reason`: at most 20 words, required for `revise` and `withdraw`. Begin a `withdraw` reason with one of: `other_person`, `general_statement`, `not_stated`, `contradicted`, `undefined_symbol`, `stacked_cell`, `hedged_absence`.
- One row for every claim, in the order of the claims file.

Reply in under 80 words: counts per action, and the commonest reason for `withdraw`.
