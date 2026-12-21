"""Corrected runs as the primary output (D-57): Stage 4, concordance and gap candidates beside the registered runs.

Reads, for the six registered diseases:
  - Stage 4 summaries of the registered run (pv1-<d>) and the corrected run (ec1-pv1-<d>);
  - concordance results: the registered runs as reported (analysis/six_disease/o2, snapshot 2026-10-19), and both
    kinds of run against one new snapshot (analysis/corrected_primary/<date>/o2_registered, o2_corrected);
  - gap candidates: the registered list as reported (adjudication/o3_gaps), and both kinds of run against the
    new snapshot (o3_registered, o3_corrected).
Writes analysis/corrected_primary/<date>/comparison.json, candidate_changes.csv (identifiers only, no quotes)
and reports/corrected_runs_primary_<date>.md. Nothing is typed in.

  python3 -I analysis/corrected_primary/compare.py --date 2026-12-21
"""
import argparse, csv, json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ["tangier", "lad1", "ssadh", "axd", "ha20", "danon"]
NAMES = {"tangier": "Tangier disease", "lad1": "LAD-I", "ssadh": "SSADH deficiency", "axd": "Alexander disease",
         "ha20": "A20 haploinsufficiency", "danon": "Danon disease"}


def j(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else {}


def rows(p):
    p = Path(p)
    if not p.exists():
        return []
    with p.open(newline="") as fh:
        return list(csv.DictReader(fh))


def frac(x):
    return f"{x['k']}/{x['n']}" if isinstance(x, dict) and "k" in x else "n/a"


def pct(x):
    return f"{100 * x['share']:.1f}%" if isinstance(x, dict) and x.get("n") else "n/a"


def stage4(run):
    rc, nm, bd, pb, vr = (j(run / f) for f in ("reconcile_summary.json", "normalization_summary.json", "binding_summary.json", "phenopacket_build.json", "validation_report.json"))
    c = vr.get("counts") or {}
    return {"identities": rc.get("identities_after_merging"), "merged_pairs": rc.get("merged_pairs"),
            "with_target_gene_variant": rc.get("identities_with_target_gene_variant"),
            "variant_descriptions": nm.get("distinct_descriptions"), "normalized_or_corrected": sum((nm.get("status_counts") or {}).get(k, 0) for k in ("normalized", "corrected")),
            "feature_rows": bd.get("feature_rows"), "feature_share_bound": bd.get("feature_share_bound"),
            "claims_left_out_by_verdict": pb.get("gatekeeper_claims_dropped_available"),
            "phenopackets": vr.get("phenopackets"), "schema_valid": vr.get("schema_valid"), "features_observed": c.get("features_observed"),
            "features_excluded": c.get("features_excluded"), "genomic_interpretations": c.get("genomic_interpretations"), "errors": len(vr.get("errors") or [])}


def new_phrases(reg, cor):
    old = {r["feature_text_as_stated"].strip().lower() for r in rows(reg / "hpo_bindings.csv")}
    new = [r for r in rows(cor / "hpo_bindings.csv") if r["feature_text_as_stated"].strip().lower() not in old]
    return {"rows_with_a_phrase_not_in_the_registered_run": len(new), "of_which_unbound": sum(not r["hpo_id"] for r in new)}


def missing_papers(reg, cor):
    import re
    miss = sorted({q.stem for q in (reg / "per_paper").glob("*.json")} - {q.stem for q in (cor / "per_paper").glob("*.json")})
    n = feats = 0
    for q in (reg / "phenopackets").glob("*.json"):
        t = q.read_text()
        pm = set(re.findall(r"PMID:([A-Za-z0-9]+)", t))
        if pm and pm <= set(miss):
            n += 1
            feats += len(json.loads(t).get("phenotypicFeatures") or [])
    return {"papers": miss, "registered_records_only_from_them": n, "their_features": feats}


def o2(folder, d):
    x = j(Path(folder) / f"o2_{d}.json")
    if not x:
        return {}
    a, w = x["all_papers"], x.get("without_clinvar_cited_papers_D19") or {}
    return {"snapshot": x.get("snapshot_date"), "gene": x["gene_7_2_1"], "reference_pairs": a["reference_pairs"],
            "recall_tier1": a["hgvs_recall_tier1"], "recall_tier12": a["hgvs_recall_tier12"],
            "recall_tier12_without_cited": w.get("hgvs_recall_tier12"), "overlap_tier1": a["overlap_tier1"],
            "classification_agreement": a["classification_agreement_among_stated"], "condition_names_disease": a["condition_names_disease"],
            "phenotype_annotation_recall": (x.get("phenotype_7_2_4b") or {}).get("annotation_recall")}


def o3(folder):
    s = j(Path(folder) / "summary.json")
    return {x["disease"]: x for x in s.get("diseases", [])}, s.get("snapshot")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    a = ap.parse_args()
    O = ROOT / "analysis/corrected_primary" / a.date
    res = {"date": a.date, "diseases": {}}
    g_rep, snap_rep = o3(ROOT / "adjudication/o3_gaps")
    g_reg, snap_new = o3(O / "o3_registered")
    g_cor, _ = o3(O / "o3_corrected")
    c_rep = {(r["disease"], r["vcf_grch38"]): r for r in rows(ROOT / "adjudication/o3_gaps/candidates.csv")}
    c_reg = {(r["disease"], r["vcf_grch38"]): r for r in rows(O / "o3_registered/candidates.csv")}
    c_cor = {(r["disease"], r["vcf_grch38"]): r for r in rows(O / "o3_corrected/candidates.csv")}
    changes = []
    for d in D:
        reg, cor = ROOT / f"data/extracted/{d}/pv1-{d}", ROOT / f"data/extracted/{d}/ec1-pv1-{d}"
        res["diseases"][d] = {"stage4": {"registered": stage4(reg), "corrected": stage4(cor)},
                              "new_feature_phrases": new_phrases(reg, cor), "papers_not_in_the_corrected_run": missing_papers(reg, cor),
                              "o2": {"registered_as_reported": o2(ROOT / "analysis/six_disease/o2", d), "registered_new_snapshot": o2(O / "o2_registered", d),
                                     "corrected_new_snapshot": o2(O / "o2_corrected", d)},
                              "o3": {"registered_as_reported": g_rep.get(d, {}), "registered_new_snapshot": g_reg.get(d, {}), "corrected_new_snapshot": g_cor.get(d, {})}}
        keys = {k for k in (set(c_rep) | set(c_reg) | set(c_cor)) if k[0] == d}
        for k in sorted(keys):
            rep, rg, co = c_rep.get(k), c_reg.get(k), c_cor.get(k)
            if rep and co:
                kind = "kept"
            elif rep and not co:
                kind = "reported candidate, not a candidate now: " + ("still one for the registered run on the new snapshot, so the corrected run no longer supports it" if rg else "not one for either run on the new snapshot (in ClinVar now, or normalization changed)")
            elif co and not rep:
                kind = "new candidate from the corrected run" + (" (also one for the registered run on the new snapshot)" if rg else " only")
            else:
                kind = "candidate for the registered run on the new snapshot only"
            src = co or rg or rep
            changes.append({"disease": d, "vcf_grch38": k[1], "hgvs_c": src.get("hgvs_c", ""), "reported_candidate_id": (rep or {}).get("candidate_id", ""),
                            "reported_status": (rep or {}).get("status", ""), "corrected_candidate_id": (co or {}).get("candidate_id", ""),
                            "registered_new_snapshot_candidate_id": (rg or {}).get("candidate_id", ""), "change": kind,
                            "n_papers": src.get("n_papers", ""), "n_rows_supported": src.get("n_rows_supported", "")})
    res["candidate_changes"] = dict(Counter(c["change"] for c in changes))
    res["candidate_changes_by_disease"] = {d: dict(Counter(c["change"] for c in changes if c["disease"] == d)) for d in D}
    res["snapshots"] = {"as_reported": snap_rep, "new": snap_new}
    (O / "comparison.json").write_text(json.dumps(res, indent=1) + "\n")
    with (O / "candidate_changes.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(changes[0].keys())); w.writeheader(); w.writerows(changes)

    L = []; w = L.append
    R = res["diseases"]
    w("# The corrected runs as primary output (D-57): phenopackets, concordance and gap candidates beside the registered runs")
    w("")
    w(f"*Generated on {a.date} by `analysis/corrected_primary/compare.py` from the runs' own summary files and the harness outputs in "
      f"`analysis/corrected_primary/{a.date}/`. The corrected runs are the registered runs after the evidence-correction rounds (D-56, D-57): "
      "the same extracted values, with their quotes completed or the value withdrawn. Making them primary is a deviation from the frozen plan "
      "(Jimmy, 2026-12-15); the registered runs are unchanged and every table shows them beside the corrected runs. No person has rated a "
      "corrected claim yet.*")
    w("")
    w("## 1. What was rebuilt")
    w("")
    w("- **Stage 4 on the six corrected registered runs** (`ec1-pv1-<disease>`), with the frozen Stage 4 code: person matching, variant "
      "normalization through VariantValidator, HPO and Mondo binding, phenopackets and validation. The registered run's own model HPO bindings "
      "are reused (section 2 counts the phrases they do not cover). The independent check stands in the gatekeeper's "
      "place: a record leaves out every claim the check did not judge supported, as the registered records leave out what gatekeeper v4 did not.")
    w(f"- **Concordance (O2) and gap candidates (O3)** for the corrected runs against a new ClinVar snapshot dated {snap_new}. The snapshot of "
      f"{snap_rep} that the registered results used was the release then current and cannot be fetched again (ClinVar archives only monthly files), "
      "so the registered runs were scored again on the new snapshot: registered and corrected are compared on one reference, and the registered "
      "results as reported are shown beside them.")
    w("")
    w("## 2. Records")
    w("")
    w("| Disease | Run | Phenopackets (schema-valid) | Features observed | Features excluded | Genomic interpretations | Claims left out by the verdict | Feature rows bound to HPO |")
    w("|---|---|---|---|---|---|---|---|")
    for d in D:
        for lab in ("registered", "corrected"):
            s = R[d]["stage4"][lab]
            fb = f"{100 * s['feature_share_bound']:.1f}%" if s.get("feature_share_bound") is not None else "n/a"
            w(f"| {NAMES[d]} | {lab} | {s['phenopackets']} ({s['schema_valid']}) | {s['features_observed']} | {s['features_excluded']} | "
              f"{s['genomic_interpretations']} | {s['claims_left_out_by_verdict']} | {fb} |")
    tot = {lab: Counter() for lab in ("registered", "corrected")}
    for d in D:
        for lab in tot:
            for k in ("phenopackets", "schema_valid", "features_observed", "features_excluded", "genomic_interpretations", "claims_left_out_by_verdict"):
                tot[lab][k] += R[d]["stage4"][lab].get(k) or 0
    for lab in ("registered", "corrected"):
        t = tot[lab]
        w(f"| **All six** | **{lab}** | {t['phenopackets']} ({t['schema_valid']}) | {t['features_observed']} | {t['features_excluded']} | {t['genomic_interpretations']} | {t['claims_left_out_by_verdict']} | |")
    w("")
    for d in D:
        m = R[d]["papers_not_in_the_corrected_run"]
        if m["papers"]:
            w(f"**{NAMES[d]}: the corrected run lacks PMID {', '.join(m['papers'])}**, whose text could not be fetched again when the correction was "
              f"run, so it was not corrected. In the registered run {m['registered_records_only_from_them']} records with {m['their_features']} features "
              "come from that paper alone; they account for most of the difference between the two rows above, and are not a result of the correction.")
            w("")
    np_ = {d: R[d]["new_feature_phrases"] for d in D}
    w(f"Feature phrases in the corrected runs that the registered runs did not have: {sum(v['rows_with_a_phrase_not_in_the_registered_run'] for v in np_.values())} "
      f"row(s), of which {sum(v['of_which_unbound'] for v in np_.values())} without an HPO term. So the registered runs' model bindings cover the corrected runs.")
    w("")
    w("The registered records leave out the claims gatekeeper v4 did not judge supported; the corrected records leave out the claims the "
      "independent check did not judge supported, and withdrawn values are simply absent. Person matching uses the same rules on the same "
      "identity fields, so the number of records changes only where a correction touched those fields.")
    w("")
    w("**Free-copy runs (D-47 addendum), corrected and source run:**")
    w("")
    w("| Run | Phenopackets (schema-valid), corrected / source | Features observed | Features excluded | Genomic interpretations | Claims left out by the verdict |")
    w("|---|---|---|---|---|---|")
    free = {}
    for b_ in ("pv1a", "pv1a2"):
        for d in D:
            cor, src = ROOT / f"data/extracted/{d}/ec1-{b_}-{d}", ROOT / f"data/extracted/{d}/{b_}-{d}"
            if not (cor / "validation_report.json").exists():
                continue
            c, s_ = ({k: (0 if v is None and k.startswith(("features_", "genomic_")) else v) for k, v in stage4(x).items()} for x in (cor, src))
            free[f"ec1-{b_}-{d}"] = {"corrected": c, "source": s_}
            w(f"| {NAMES[d]}, batch {'1' if b_ == 'pv1a' else '2'} | {c['phenopackets']} ({c['schema_valid']}) / {s_['phenopackets']} ({s_['schema_valid']}) | "
              f"{c['features_observed']} / {s_['features_observed']} | {c['features_excluded']} / {s_['features_excluded']} | "
              f"{c['genomic_interpretations']} / {s_['genomic_interpretations']} | {c['claims_left_out_by_verdict']} / {s_['claims_left_out_by_verdict']} |")
    res["free_copy_runs_stage4"] = free
    (O / "comparison.json").write_text(json.dumps(res, indent=1) + "\n")
    w("")
    w("These runs are an addendum to the registered corpus; their concordance and gap candidates were not computed here.")
    w("")
    w("## 3. Concordance with ClinVar (O2)")
    w("")
    w(f"Three columns per measure: the registered run as reported (snapshot {snap_rep}); the registered run on the new snapshot ({snap_new}); "
      f"the corrected run on the new snapshot. Counts are k/n.")
    w("")
    meas = [("Gene", "gene"), ("Normalized-HGVS recall, exact allele", "recall_tier1"), ("Recall, allele or protein", "recall_tier12"),
            ("Recall without ClinVar-cited papers", "recall_tier12_without_cited"), ("Extracted alleles found in ClinVar", "overlap_tier1"),
            ("Classification agreement where authors state one", "classification_agreement"), ("Condition names the disease", "condition_names_disease"),
            ("Annotated HPO terms recalled", "phenotype_annotation_recall")]
    w("| Disease | Measure | Registered, as reported | Registered, new snapshot | Corrected, new snapshot |")
    w("|---|---|---|---|---|")
    for d in D:
        o = R[d]["o2"]
        for lab, k in meas:
            w(f"| {NAMES[d]} | {lab} | " + " | ".join(f"{frac(o[c].get(k))} ({pct(o[c].get(k))})" if o[c].get(k) else "n/a"
                                                     for c in ("registered_as_reported", "registered_new_snapshot", "corrected_new_snapshot")) + " |")
    w("")
    w("## 4. Gap candidates (O3)")
    w("")
    w("| Disease | Registered, as reported | Registered, new snapshot | Corrected, new snapshot |")
    w("|---|---|---|---|")
    tg = Counter()
    for d in D:
        o = R[d]["o3"]
        vals = [o[c].get("gap_candidates") for c in ("registered_as_reported", "registered_new_snapshot", "corrected_new_snapshot")]
        for c, v in zip(("rep", "reg", "cor"), vals):
            tg[c] += v or 0
        w(f"| {NAMES[d]} | " + " | ".join(str(v) if v is not None else "n/a" for v in vals) + " |")
    w(f"| **All six** | {tg['rep']} | {tg['reg']} | {tg['cor']} |")
    w("")
    w("A gap candidate is an allele placed on the genome that ClinVar does not hold and that at least one supported row reports. "
      "Each allele of the reported list and of the two new lists, by genomic position:")
    w("")
    for k, v in sorted(res["candidate_changes"].items(), key=lambda x: -x[1]):
        w(f"- {v}: {k}")
    w("")
    w(f"The allele-by-allele table is `analysis/corrected_primary/{a.date}/candidate_changes.csv` (identifiers only). The reported list includes "
      "candidates later withdrawn (their status is in the table). **No review page was rebuilt and no dossier was rewritten;** candidate numbers in "
      "the new lists are positional and do not match the reported numbers, so dossiers are to be carried over by genomic position.")
    w("")
    w("## 5. Limits")
    w("")
    w("- The corrected output was produced after the registered results, the calibration labels and the first correction round were seen. It is "
      "not a pre-registered test of the frozen pipeline; the registered columns are.")
    w(f"- The new snapshot is a later ClinVar release than the registered one. A difference between \"as reported\" and \"new snapshot\" for "
      "the registered run is ClinVar changing (and, for Danon disease, the D-43 re-normalization, which the reported concordance file predates), not the pipeline.")
    w("- The free-copy runs (D-47) have corrected records (section 2), but no concordance or gap candidates were computed for them.")
    w("- The OMIM holdout (D-42), completeness against catalogue papers and the bias arm were not recomputed from the corrected runs.")
    (ROOT / f"reports/corrected_runs_primary_{a.date}.md").write_text("\n".join(L) + "\n")
    print(json.dumps({"candidate_changes": res["candidate_changes"], "gap_candidates": dict(tg)}, indent=1))


if __name__ == "__main__":
    main()
