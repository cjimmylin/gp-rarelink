"""Draw the audit sample for the corrected runs (D-56, D-57): 250 corrected claims and 60 claims as they
were before correction, in one unmarked list.

Corrected claims. Pool: every value in the corrected registered runs (ec1-pv1-<disease>) that would be in
the final records, as pre-registration section 7.1 defines the pool for the frozen pipeline: a claim with a
model-read value (class 'model'), judged supported by the independent check (the records leave out what the
check did not judge supported), and a value that is not empty, null, 'not reported' or 'unknown'. Left out
of the pool: claims whose source claim is one of the 60 'before' claims, and claims that would look to a
rater like one of the 40 calibration claims (same paper, same value, same original quote), because the
raters have seen those with their answers. 250 claims, stratified by disease in proportion to pool size
(largest remainder), as in the registered draw.

'Before' claims. A stratified random subset of 60 of the registered audit sample (adjudication/o1_audit,
250 claims drawn with seed 40250 on 2026-10-20, before any concordance result was looked at; no one has
rated it). Each is shown exactly as the registered run holds it: its value and its one original quote.
Allocation: 60 in proportion to the registered allocation (largest remainder).

The 310 are shuffled together and numbered AUD-001 to AUD-310. Nothing on a rater's page says which kind a
claim is. The seed, the sample and the key are written to the git-ignored private folder; their sha256 and
the counts go to adjudication/audit_d57/commitment_<date>.json. Drawn once: the script refuses to overwrite.

  python3 -I analysis/assessment_plan/audit_d57_sample.py --date 2026-12-21 [--pool-only]
"""
from __future__ import annotations

import argparse, csv, hashlib, json, random, secrets, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "adjudication" / "poc_audit"))
sys.path.insert(0, str(ROOT / "analysis" / "evidence_correction"))
from make_rating_page import value_text  # noqa: E402
from public_files import licence  # noqa: E402

DISEASES = ["ha20", "ssadh", "tangier", "lad1", "axd", "danon"]   # the registered order
EMPTY = {"", "null", '""', '"not reported"', '"unknown"', "[]", '"Not reported"'}
N_CORRECTED, N_BEFORE = 250, 60
OUT = ROOT / "adjudication/audit_d57"
PRIV = OUT / "private"
COLS = ["n", "item_id", "disease", "pmid", "pubmed", "paper_text", "individual", "context", "table", "field", "value", "span"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rows(p: Path) -> list[dict]:
    with p.open(newline="") as fh:
        return list(csv.DictReader(fh))


def allocate(n: int, sizes: dict[str, int]) -> dict[str, int]:
    total = sum(sizes.values())
    quota = {d: n * s / total for d, s in sizes.items()}
    alloc = {d: int(q) for d, q in quota.items()}
    for d in sorted(quota, key=lambda d: (quota[d] - alloc[d], d), reverse=True)[: n - sum(alloc.values())]:
        alloc[d] += 1
    return alloc


def context_of(table: str, rec: dict) -> str:
    key = {"phenotypic_features": "feature_text_as_stated", "phenotype_checklist": "checklist_feature", "variants": "variant_original_string"}.get(table)
    v = (rec.get(key) or {}).get("value", "") if key else ""
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--pool-only", action="store_true")
    a = ap.parse_args()
    if (PRIV / "sample_key.json").exists() and not a.pool_only:
        raise SystemExit("the audit sample exists; it is drawn once")
    o1 = rows(ROOT / "adjudication/o1_audit/sample.csv")
    o1key = json.loads((ROOT / "adjudication/o1_audit/sample_key.json").read_text())
    o1claim = {x["item_id"]: (x["disease"], x["claim_id"]) for x in o1key["items"]}
    cal = rows(ROOT / "adjudication/calibration/private/calibration_set/sample.csv")
    cal_like = {(r["disease"], r["pmid"], r["span"].strip(), r["value"]) for r in cal}
    cal_papers = {(r["disease"], r["pmid"]) for r in cal}
    man = {d: {r["pmid"]: r for r in rows(ROOT / "data/literature" / d / "manifest.csv")} for d in DISEASES}

    if a.pool_only:
        seed = "pool-only"
    else:
        PRIV.mkdir(parents=True, exist_ok=True)
        sf = PRIV / "seed.txt"
        if not sf.exists():
            sf.write_text(str(secrets.randbelow(10**12)) + "\n")
        seed = sf.read_text().strip()

    # the 'before' claims: a stratified subset of the registered audit sample
    b_alloc = allocate(N_BEFORE, o1key["allocation"])
    rb = random.Random(f"{seed}:before")
    before = []
    for d in DISEASES:
        before += rb.sample(sorted((r for r in o1 if r["disease"] == d), key=lambda r: r["item_id"]), b_alloc[d])
    before_src = {o1claim[r["item_id"]] for r in before}

    # the corrected pools
    pools, inputs, left_out = {}, {}, {"source_claim_is_a_before_claim": 0, "looks_like_a_calibration_claim": 0}
    info = {}
    for d in DISEASES:
        run = ROOT / f"data/extracted/{d}/ec1-pv1-{d}"
        src = ROOT / f"data/extracted/{d}/pv1-{d}"
        ck, cl = rows(run / "evidence_check_v1.csv"), rows(run / "claims.csv")
        assert len(ck) == len(cl) and all((x["pmid"], x["table"], x["row"], x["field"]) == (y["pmid"], y["table"], y["row"], y["field"]) for x, y in zip(ck, cl)), d
        g, c0 = rows(src / "gatekeeper_v4.csv"), rows(src / "claims.csv")
        reg = {x["claim_id"]: (x, y) for x, y in zip(g, c0)}
        inputs[f"data/extracted/{d}/ec1-pv1-{d}/evidence_check_v1.csv"] = sha(run / "evidence_check_v1.csv")
        inputs[f"data/extracted/{d}/ec1-pv1-{d}/claims.csv"] = sha(run / "claims.csv")
        pool = []
        for x, y in zip(ck, cl):
            if x["class"] != "model" or x["verdict"] != "supported" or x["value"].strip() in EMPTY:
                continue
            if (d, x["source_claim_id"]) in before_src:
                left_out["source_claim_is_a_before_claim"] += 1
                continue
            r0 = reg.get(x["source_claim_id"])
            if r0 and any((d, r0[0]["pmid"], r0[1]["span"].strip(), v) in cal_like for v in (r0[0]["value"], value_text(r0[0]["value"]))):
                left_out["looks_like_a_calibration_claim"] += 1
                continue
            pool.append(x["claim_id"])
            info[(d, x["claim_id"])] = (x, y)
        pools[d] = sorted(pool)
    sizes = {d: len(p) for d, p in pools.items()}
    c_alloc = allocate(N_CORRECTED, sizes)
    if a.pool_only:
        print(json.dumps({"corrected_pool_sizes": sizes, "corrected_pool_total": sum(sizes.values()), "corrected_allocation": c_alloc,
                          "before_allocation": b_alloc, "left_out_of_the_corrected_pool": left_out}, indent=1))
        return 0
    rc = random.Random(f"{seed}:corrected")
    picked = [(d, cid) for d in DISEASES for cid in sorted(rc.sample(pools[d], c_alloc[d]))]

    items = []
    for d, cid in picked:
        x, y = info[(d, cid)]
        rec = ((json.loads((ROOT / f"data/extracted/{d}/ec1-pv1-{d}/per_paper/{x['pmid']}.json").read_text()).get("tables") or {}).get(x["table"]) or [])[int(x["row"])]
        ind = (rec.get("individual_label_in_paper") or {}).get("value", "")
        items.append(({"disease": d, "pmid": x["pmid"], "pubmed": f"https://pubmed.ncbi.nlm.nih.gov/{x['pmid']}/",
                       "paper_text": f"data/literature/{d}/fulltext_md/{x['pmid']}.md", "individual": ind if isinstance(ind, str) else json.dumps(ind),
                       "context": context_of(x["table"], rec), "table": x["table"], "field": x["field"], "value": x["value"], "span": y["span"]},
                      {"kind": "corrected", "disease": d, "run": f"ec1-pv1-{d}", "claim_id": cid, "source_claim_id": x["source_claim_id"]}))
    for r in before:
        d, cid = o1claim[r["item_id"]]
        items.append(({k: r[k] for k in COLS[2:]}, {"kind": "before", "disease": d, "run": f"pv1-{d}", "claim_id": cid, "o1_item_id": r["item_id"]}))
    random.Random(f"{seed}:order").shuffle(items)
    out_rows, key_items = [], []
    for n, (row, k) in enumerate(items, 1):
        iid = f"AUD-{n:03d}"
        out_rows.append({"n": n, "item_id": iid, **row})
        d, pmid = row["disease"], row["pmid"]
        key_items.append({"item_id": iid, **k, "pmid": pmid, "table": row["table"], "field": row["field"],
                          "paper_has_a_calibration_claim": (d, pmid) in cal_papers,
                          "paper_openly_licensed": bool(licence(d, pmid, man[d])),
                          "quote_parts": len([q for q in row["span"].split(" || ") if q.strip()]),
                          "paper_text_in_container": (ROOT / row["paper_text"]).exists()})
    with (PRIV / "sample.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(out_rows)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    key = {"drawn": a.date, "commit": commit, "seed": seed, "corrected_pool_sizes": sizes, "corrected_allocation": c_alloc,
           "before_allocation": b_alloc, "left_out_of_the_corrected_pool": left_out, "inputs_sha256": inputs, "items": key_items}
    (PRIV / "sample_key.json").write_text(json.dumps(key, indent=1) + "\n")
    from collections import Counter
    pub = {"date": a.date, "decision": "D-56 and D-57 (DECISIONS.md): the audit of the corrected runs, with 60 claims as they were before correction",
           "repository_commit_at_the_draw": commit, "script": "analysis/assessment_plan/audit_d57_sample.py",
           "items": len(out_rows), "corrected": N_CORRECTED, "before": N_BEFORE,
           "corrected_pool_rule": "ec1-pv1-<disease>: class=model, check verdict=supported, value not empty/null/not reported/unknown",
           "corrected_pool_sizes": sizes, "corrected_pool_total": sum(sizes.values()), "corrected_allocation": c_alloc,
           "left_out_of_the_corrected_pool": left_out,
           "before_source": "a stratified random subset of adjudication/o1_audit/sample.csv (registered sample, seed 40250)",
           "before_allocation": b_alloc,
           "items_from_papers_that_are_not_openly_licensed": sum(not k["paper_openly_licensed"] for k in key_items),
           "items_from_papers_with_a_calibration_claim": sum(k["paper_has_a_calibration_claim"] for k in key_items),
           "items_whose_paper_text_is_not_in_the_container": sum(not k["paper_text_in_container"] for k in key_items),
           "quote_parts_per_item": {"corrected_median": sorted(k["quote_parts"] for k in key_items if k["kind"] == "corrected")[N_CORRECTED // 2],
                                    "before_median": sorted(k["quote_parts"] for k in key_items if k["kind"] == "before")[N_BEFORE // 2]},
           "items_by_table": dict(Counter(k["table"] for k in key_items).most_common()),
           "sha256": {"private/seed.txt": sha(PRIV / "seed.txt"), "private/sample.csv": sha(PRIV / "sample.csv"),
                      "private/sample_key.json": sha(PRIV / "sample_key.json")},
           "inputs_sha256": inputs,
           "private_until": "the ratings are in: the seed, the sample and the key (which items are 'before' claims) are not in the repository"}
    (OUT / f"commitment_{a.date}.json").write_text(json.dumps(pub, indent=1) + "\n")
    print(json.dumps({k: v for k, v in pub.items() if k not in ("inputs_sha256",)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
