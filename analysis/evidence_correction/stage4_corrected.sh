#!/usr/bin/env bash
# D-57: Stage 4 on a corrected run (ec1-<source run>), with the frozen Stage 4 code and the source run's own
# HPO bindings. The independent check stands in the gatekeeper's place: the records leave out every claim it
# did not judge supported (to_phenopackets --gatekeeper not_supported --gatekeeper-file evidence_check_v1.csv).
# Feature phrases that are new in the corrected run (revised values) have no model binding and stay unbound;
# they are counted by stage4_corrected_summary.py.
# Usage: stage4_corrected.sh <disease> <source-run> <created-date>
set -euo pipefail
d=$1; src=$2; created=$3
R=data/extracted/$d/ec1-$src; S=data/extracted/$d/$src
run() { uv run python -m "$@" 2>&1; }
run pipeline.extract.reconcile --disease "$d" --run-id "ec1-$src" > "$R/stage4_reconcile.log"
if grep -q . <(python3 -I -c "
import json,glob,sys
n=sum(len((json.load(open(p)).get('tables') or {}).get('variants') or []) for p in glob.glob('$R/per_paper/*.json'))
print(n if n else '')"); then
  run pipeline.extract.normalize_variants --disease "$d" --run-id "ec1-$src" > "$R/stage4_normalize.log"
else
  echo "no variant rows: normalization skipped" > "$R/stage4_normalize.log"
fi
mb=()
if [ -d "$S/hpo_model_bindings" ]; then
  mkdir -p "$R/hpo_model_bindings"
  cp "$S"/hpo_model_bindings/*.csv "$R/hpo_model_bindings/"
  for f in "$R"/hpo_model_bindings/batch_*.csv; do [ -f "$f" ] && mb+=("$f"); done
fi
if [ ${#mb[@]} -gt 0 ]; then
  run pipeline.extract.bind_ontologies --disease "$d" --run-id "ec1-$src" --model-bindings "${mb[@]}" --model-keymap "$R/hpo_model_bindings/keymap.csv" > "$R/stage4_bind.log"
else
  run pipeline.extract.bind_ontologies --disease "$d" --run-id "ec1-$src" > "$R/stage4_bind.log"
fi
run pipeline.extract.to_phenopackets --disease "$d" --run-id "ec1-$src" --gatekeeper not_supported --gatekeeper-file evidence_check_v1.csv --created "$created" > "$R/stage4_phenopackets.log"
run pipeline.extract.validate --disease "$d" --run-id "ec1-$src" > "$R/stage4_validate.log"
python3 -I - "$R" "$S" <<'PY'
import json, sys
R, S = sys.argv[1:3]
def j(p):
    try: return json.load(open(p))
    except Exception: return {}
out = {}
for lab, D in (("corrected", R), ("source", S)):
    rc, nm, bd, pb, vr = (j(f"{D}/{f}") for f in ("reconcile_summary.json", "normalization_summary.json", "binding_summary.json", "phenopacket_build.json", "validation_report.json"))
    out[lab] = {"identities": rc.get("identities_after_merging"), "with_target_gene_variant": rc.get("identities_with_target_gene_variant"), "merged_pairs": rc.get("merged_pairs"),
                "variant_descriptions": nm.get("distinct_descriptions"), "normalized": (nm.get("status_counts") or {}).get("normalized"),
                "feature_rows": bd.get("feature_rows"), "feature_share_bound": bd.get("feature_share_bound"),
                "claims_dropped_by_verdict": pb.get("gatekeeper_claims_dropped_available"), "phenopackets": vr.get("phenopackets"), "schema_valid": vr.get("schema_valid"),
                "features_observed": (vr.get("counts") or {}).get("features_observed"), "features_excluded": (vr.get("counts") or {}).get("features_excluded"),
                "genomic_interpretations": (vr.get("counts") or {}).get("genomic_interpretations"), "errors": len(vr.get("errors") or [])}
print(R.split("/")[-1], json.dumps(out))
PY
