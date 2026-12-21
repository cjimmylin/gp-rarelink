"""The evidence correction stage (D-56), on made-up data only."""
import csv
import json
from pathlib import Path

import pytest

from pipeline.extract.claude_code import evidence_correction as ec

PAPER = """PMID: 111

| Patient | Sex | Variant | Fever |
| P1 | F | c.1A>G | + |
| P2 | M | c.2C>T | - |

+ present; - absent. Patients with this variant often have rash. P1 was diagnosed at 4 years of age.
"""


def cell(v, s=None):
    return {"value": v, "span": s}


def make_run(root: Path):
    rd = root / "data/extracted/x/pv1-x"
    (rd / "per_paper").mkdir(parents=True)
    md = root / "data/literature/x/fulltext_md"
    md.mkdir(parents=True)
    (md / "111.md").write_text(PAPER)
    doc = {"pmid": "111", "tables": {
        "publications": [{"pmid": cell("111", "PMID: 111")}],
        "individuals": [{"pmid": cell("111", "PMID: 111"), "individual_label_in_paper": cell("P1", "| P1"), "sex": cell("female", "| F"),
                         "age_at_onset_original_text": cell("4 years", "at 4 years of age"), "age_at_onset_iso8601": cell("P4Y", "at 4 years of age")}],
        "variants": [],
        "phenotypic_features": [
            {"pmid": cell("111", "PMID: 111"), "individual_label_in_paper": cell("P1", "| P1"), "feature_text_as_stated": cell("Fever", "Fever"),
             "status": cell("observed", "+"), "evidence_basis": cell("stated for this individual", "+")},
            {"pmid": cell("111", "PMID: 111"), "individual_label_in_paper": cell("P1", "| P1"), "feature_text_as_stated": cell("rash", "rash"),
             "status": cell("observed", "often have rash"), "evidence_basis": cell("stated for this individual", "often have rash")}],
        "phenotype_checklist": [{"pmid": cell("111", "PMID: 111"), "individual_label_in_paper": cell("P1", "| P1"),
                                 "checklist_feature": cell("fever"), "status": cell("not reported"), "evidence_basis": cell("not reported")}]}}
    (rd / "per_paper/111.json").write_text(json.dumps(doc))
    rows = []
    for t, trs in doc["tables"].items():
        for i, r in enumerate(trs):
            for f, c in r.items():
                if c["span"] and f != "evidence_basis":
                    rows.append({"pmid": "111", "table": t, "row": i, "field": f, "value": json.dumps(c["value"]), "span": c["span"], "found": "exact"})
    with (rd / "claims.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    schema = {"tables": [{"name": t, "fields": [{"name": f, "data_type": "str"} for f in trs[0]] if trs else []} for t, trs in doc["tables"].items()]}
    (root / "schema.json").write_text(json.dumps(schema))
    return rd


def answers(rd: Path, rows):
    out = rd.parent / "ec1-pv1-x/evidence_correction"
    out.mkdir(parents=True, exist_ok=True)
    with (out / "111_1.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["claim_id", "action", "new_value", "quotes", "who", "reason"])
        w.writeheader()
        w.writerows(rows)


def ids(rd):
    return {(c["table"], int(c["row"]), c["field"]): c["claim_id"] for c in ec.load_claims(rd) if c["class"] == "model"}


def test_apply_completes_withdraws_and_leaves_the_source_alone(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    rd = make_run(tmp_path)
    before = (rd / "per_paper/111.json").read_text()
    assert ec.main(["prep", "--disease", "x", "--source-run", "pv1-x", "--out-dir", str(tmp_path / "c")]) == 0
    k = ids(rd)
    row_q = json.dumps(["| Patient | Sex | Variant | Fever |", "| P1 | F | c.1A>G | + |", "+ present; - absent."])
    rows = [
        {"claim_id": k[("individuals", 0, "individual_label_in_paper")], "action": "keep", "who": "label"},
        {"claim_id": k[("individuals", 0, "sex")], "action": "complete", "quotes": row_q, "who": "label"},
        {"claim_id": k[("individuals", 0, "age_at_onset_original_text")], "action": "complete", "who": "label",
         "quotes": json.dumps(["P1 was diagnosed at 4 years of age."])},
        {"claim_id": k[("individuals", 0, "age_at_onset_iso8601")], "action": "complete", "who": "label",
         "quotes": "=" + k[("individuals", 0, "age_at_onset_original_text")]},
        {"claim_id": k[("phenotypic_features", 0, "feature_text_as_stated")], "action": "complete", "quotes": "=" + k[("individuals", 0, "sex")], "who": "label"},
        {"claim_id": k[("phenotypic_features", 0, "status")], "action": "complete", "quotes": "=" + k[("individuals", 0, "sex")], "who": "label"},
        {"claim_id": k[("phenotypic_features", 1, "feature_text_as_stated")], "action": "withdraw", "reason": "general_statement: about patients in general"},
        {"claim_id": k[("phenotypic_features", 1, "status")], "action": "withdraw", "reason": "general_statement: about patients in general"},
    ]
    answers(rd, rows)
    assert ec.main(["apply", "--disease", "x", "--source-run", "pv1-x", "--schema", str(tmp_path / "schema.json")]) == 0
    assert (rd / "per_paper/111.json").read_text() == before          # the source run is untouched
    doc = json.loads((rd.parent / "ec1-pv1-x/per_paper/111.json").read_text())
    ind = doc["tables"]["individuals"][0]
    assert isinstance(ind["sex"]["span"], list) and len(ind["sex"]["span"]) == 3 and ind["sex"]["value"] == "female"
    assert ind["age_at_onset_iso8601"]["span"] == "P1 was diagnosed at 4 years of age."
    feats = doc["tables"]["phenotypic_features"]
    assert len(feats) == 1 and feats[0]["evidence_basis"]["span"] == feats[0]["status"]["span"]   # the withdrawn row is gone
    s = json.loads((rd.parent / "ec1-pv1-x/evidence_correction_summary.json").read_text())
    assert s["actions"]["withdraw"] == 2 and s["withdraw_reasons"] == {"general_statement": 2}


def test_a_quote_that_is_not_in_the_paper_is_rejected(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    rd = make_run(tmp_path)
    ec.main(["prep", "--disease", "x", "--source-run", "pv1-x", "--out-dir", str(tmp_path / "c")])
    rows = [{"claim_id": c, "action": "keep", "who": "label"} for c in ids(rd).values()]
    rows[1] = {"claim_id": rows[1]["claim_id"], "action": "complete", "who": "label", "quotes": json.dumps(["P1 is a girl"])}
    answers(rd, rows)
    assert ec.main(["apply", "--disease", "x", "--source-run", "pv1-x", "--schema", str(tmp_path / "schema.json"),
                    "--repair-dir", str(tmp_path / "r")]) == 1
    assert not (rd.parent / "ec1-pv1-x/per_paper").exists()
    rej = list(csv.DictReader((rd.parent / "ec1-pv1-x/evidence_correction_rejected.csv").open()))
    assert len(rej) == 1 and "not found" in rej[0]["why"]
    assert (tmp_path / "r/111_1.r1.csv").exists()
    # with --final the claim keeps its original evidence
    assert ec.main(["apply", "--disease", "x", "--source-run", "pv1-x", "--schema", str(tmp_path / "schema.json"), "--final"]) == 0
    log = {r["claim_id"]: r for r in csv.DictReader((rd.parent / "ec1-pv1-x/evidence_correction_log.csv").open())}
    assert log[rows[1]["claim_id"]]["action"] == "kept_original"


@pytest.mark.parametrize("who,value,place,verdict", [
    ("yes", "yes", "as_shown", "supported"), ("yes", "partly", "as_shown", "partially_supported"),
    ("no", "yes", "as_shown", "unsupported"), ("yes", "no", "as_shown", "unsupported"),
    ("yes", "yes", "misleading", "unsupported"), ("yes", "yes", "not_found", "span_not_found"), ("maybe", "yes", "as_shown", None)])
def test_the_verdict_follows_from_the_three_answers(who, value, place, verdict):
    assert ec.verdict_from(who, value, place) == verdict
