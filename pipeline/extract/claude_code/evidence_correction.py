"""Evidence correction pass and its independent check (D-56, 2026-12-14; a deviation).

After the human calibration round (D-55), quotes were found too short to stand alone and
often did not show who they were about. This stage repairs the evidence of a finished run
and writes a NEW run beside it; the source run is never changed.

  source run S (e.g. pv1-tangier)  ->  corrected run N (ec1-pv1-tangier)

Steps, each a subcommand:

  prep     list every value of S that carries a claim (all but bookkeeping) with its
           present quotes, in chunks for the correction helpers
           (prompts/evidence_correction_v1.md). Writes N/evidence_correction_prep.json.
  apply    read the helpers' files in N/evidence_correction/, check every new quote
           verbatim against the paper Markdown, and write N/per_paper/ with the corrected
           evidence: keep, complete (new quotes), revise (new value and quotes) or
           withdraw (value becomes "not reported"). Writes N/evidence_correction_log.csv
           and N/evidence_correction_summary.json. Claims whose quotes are not found are
           rejected and listed for one repair round; with --final they keep their
           original value and quotes.
  (then)   span_check on N, which writes N/claims.csv.
  check-prep   chunk N's claims for the check helpers (prompts/evidence_check_v1.md).
  check-merge  read N/evidence_check_v1/, derive each verdict from the helper's three
           answers (who shown, value shown, in paper) so a verdict cannot be softened,
           and write N/evidence_check_v1.csv in the layout Stage 4 reads
           (to_phenopackets --gatekeeper-file evidence_check_v1.csv).

No reference data is read here (ground-truth isolation).

  uv run python -m pipeline.extract.claude_code.evidence_correction prep --disease tangier \
      --source-run pv1-tangier --out-dir <scratch>/correct
"""
from __future__ import annotations

import argparse
import copy
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from pipeline.extract.claude_code.gatekeeper_merge import share
from pipeline.extract.claude_code.gatekeeper_prep import classify
from pipeline.extract.claude_code.span_check import load_schema, norm_exact, norm_lenient

csv.field_size_limit(sys.maxsize)

ACTIONS = ("keep", "complete", "revise", "withdraw")
WHO = ("label", "only_person", "group", "paper")
WITHDRAW_CODES = ("other_person", "general_statement", "not_stated", "contradicted", "undefined_symbol",
                  "stacked_cell", "hedged_absence")
CONTEXT_FIELD = {"phenotypic_features": "feature_text_as_stated", "phenotype_checklist": "checklist_feature",
                 "variants": "variant_original_string"}
CHECK = "evidence_check_v1"


def run_dir(disease: str, run_id: str) -> Path:
    return Path("data/extracted") / disease / run_id


def corrected_id(source_run: str) -> str:
    return f"ec1-{source_run}"


def cell_value(row, name):
    c = row.get(name) if isinstance(row, dict) else None
    return c.get("value") if isinstance(c, dict) else None


def load_claims(rd: Path) -> list[dict]:
    """claims.csv rows with the claim id the gatekeeper stage uses (position in the file)."""
    out = []
    for n, cl in enumerate(csv.DictReader((rd / "claims.csv").open(newline="")), 1):
        cl["claim_id"] = f"C{n:06d}"
        cl["class"] = classify(cl["table"], cl["field"], cl["value"], cl["span"], verbatim=False)
        out.append(cl)
    return out


def chunk_rows(rd: Path, claims: list[dict]) -> dict[str, list[dict]]:
    papers = {p.stem: json.loads(p.read_text()) for p in sorted((rd / "per_paper").glob("*.json"))}
    per_paper = defaultdict(list)
    for cl in claims:
        if cl["class"] != "model":
            continue
        tables = papers[cl["pmid"]].get("tables") or {}
        t = tables.get(cl["table"]) or []
        rec = t[int(cl["row"])] if int(cl["row"]) < len(t) else {}
        label = cell_value(rec, "individual_label_in_paper") or ""
        ctx = cell_value(rec, CONTEXT_FIELD[cl["table"]]) if cl["table"] in CONTEXT_FIELD else ""
        per_paper[cl["pmid"]].append({
            "claim_id": cl["claim_id"], "table": cl["table"], "individual": label, "context": "" if ctx is None else str(ctx),
            "field": cl["field"], "value": cl["value"], "quotes": cl["span"],
            "people_in_output": len(tables.get("individuals") or [])})
    return per_paper


def write_chunks(per_paper: dict[str, list[dict]], out_dir: Path, size: int) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    chunks = []
    for pmid, items in sorted(per_paper.items()):
        n = max(1, -(-len(items) // size))
        per = -(-len(items) // n)  # even chunks, so no helper gets a short tail
        for k in range(n):
            part = items[k * per:(k + 1) * per]
            if not part:
                continue
            name = f"{pmid}_{k + 1}"
            with (out_dir / f"{name}.csv").open("w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(part[0].keys()))
                w.writeheader()
                w.writerows(part)
            chunks.append({"chunk": name, "pmid": pmid, "claims": len(part), "first": part[0]["claim_id"], "last": part[-1]["claim_id"]})
    return chunks


def cmd_prep(a) -> int:
    src = run_dir(a.disease, a.source_run)
    new = run_dir(a.disease, corrected_id(a.source_run))
    new.mkdir(parents=True, exist_ok=True)
    claims = load_claims(src)
    per_paper = chunk_rows(src, claims)
    chunks = write_chunks(per_paper, Path(a.out_dir), a.chunk)
    summary = {"run_id": new.name, "source_run": a.source_run, "instructions": "evidence_correction_v1.md",
               "claims_in_source": len(claims), "by_class": dict(Counter(c["class"] for c in claims)),
               "claims_to_review": sum(len(v) for v in per_paper.values()), "papers": len(per_paper),
               "chunks": len(chunks), "chunk_size": a.chunk, "chunk_list": chunks}
    (new / "evidence_correction_prep.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in ("run_id", "claims_in_source", "claims_to_review", "papers", "chunks")}))
    return 0


def parse_quotes(raw: str, own: dict[str, dict], depth: int = 0):
    """A JSON list of strings, or '=C000123' to reuse another claim's quotes in the same paper."""
    raw = (raw or "").strip()
    if not raw:
        return []
    if raw.startswith("="):
        ref = own.get(raw[1:].strip())
        if ref is None or depth > 5:
            raise ValueError(f"reference {raw} not found")
        return parse_quotes(ref["quotes"], own, depth + 1)
    v = json.loads(raw)
    if isinstance(v, str):
        v = [v]
    if not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v):
        raise ValueError("quotes are not a list of non-empty strings")
    return v


def empty_cells(papers: dict[str, dict]) -> dict[tuple[str, str], dict]:
    """How this run writes an empty cell of each field: the commonest one among cells with no quote."""
    seen = defaultdict(Counter)
    for doc in papers.values():
        for t, rows in (doc.get("tables") or {}).items():
            for r in rows or []:
                if not isinstance(r, dict):
                    continue
                for f, c in r.items():
                    if isinstance(c, dict) and c.get("span") is None and c.get("value") in (None, "not reported"):
                        seen[(t, f)][json.dumps(c.get("value"))] += 1
    return {k: {"value": json.loads(v.most_common(1)[0][0]), "span": None} for k, v in seen.items()}


def empty_for(empties, schema, table, field):
    if (table, field) in empties:
        return copy.deepcopy(empties[(table, field)])
    fdef = (schema.get(table) or {}).get("fields", {}).get(field, {})
    return {"value": "not reported" if fdef.get("data_type", "str") == "str" else None, "span": None}


def cmd_apply(a) -> int:
    src = run_dir(a.disease, a.source_run)
    new = run_dir(a.disease, corrected_id(a.source_run))
    md_dir = Path(a.md_dir) if a.md_dir else Path("data/literature") / a.disease / "fulltext_md"
    schema = load_schema(Path(a.schema))
    prep = json.loads((new / "evidence_correction_prep.json").read_text())
    claims = load_claims(src)
    by_id = {c["claim_id"]: c for c in claims}
    todo = {c["claim_id"] for c in claims if c["class"] == "model"}
    papers = {p.stem: json.loads(p.read_text()) for p in sorted((src / "per_paper").glob("*.json"))}
    empties = empty_cells(papers)

    # the helpers' rows; a later file (repair rounds sort after the first files) replaces an earlier row
    rows: dict[str, dict] = {}
    file_problems = []
    for f in sorted((new / "evidence_correction").glob("*.csv"), key=lambda p: (p.stem.count(".r"), p.stem)):
        try:
            for r in csv.DictReader(f.open(newline="")):
                cid = (r.get("claim_id") or "").strip()
                if cid not in todo:
                    file_problems.append(f"{f.name}: unknown claim {cid!r}")
                    continue
                if by_id[cid]["pmid"] != f.stem.split("_")[0]:
                    file_problems.append(f"{f.name}: claim {cid} belongs to another paper")
                    continue
                r["_file"] = f.name
                rows[cid] = r
        except csv.Error as e:
            file_problems.append(f"{f.name}: does not parse ({e})")
    missing = sorted(todo - set(rows))
    by_paper_rows = defaultdict(dict)
    for cid, r in rows.items():
        by_paper_rows[by_id[cid]["pmid"]][cid] = r

    texts = {}
    def found(pmid: str, q: str) -> bool:
        if pmid not in texts:
            t = (md_dir / f"{pmid}.md").read_text()
            texts[pmid] = (norm_exact(t), norm_lenient(t))
        return norm_exact(q) in texts[pmid][0] or norm_lenient(q) in texts[pmid][1]

    decided, rejected, label_guard = {}, [], []
    for cid in sorted(rows):
        r, cl = rows[cid], by_id[cid]
        act = (r.get("action") or "").strip()
        who = (r.get("who") or "").strip()
        reason = (r.get("reason") or "").strip()
        why = None
        quotes, new_value = [], None
        if act not in ACTIONS:
            why = f"action {act!r} not allowed"
        elif act in ("complete", "revise"):
            try:
                quotes = parse_quotes(r.get("quotes"), by_paper_rows[cl["pmid"]])
            except (ValueError, json.JSONDecodeError) as e:
                why = f"quotes: {e}"
            if why is None and not quotes:
                why = "no quotes given"
            if why is None:
                lost = [q for q in quotes if not found(cl["pmid"], q)]
                if lost:
                    why = f"{len(lost)} of {len(quotes)} quotes not found in the paper"
            if why is None and act == "revise":
                try:
                    new_value = json.loads(r.get("new_value") or "")
                except json.JSONDecodeError:
                    why = "new_value is not JSON"
                allowed = (schema.get(cl["table"]) or {}).get("fields", {}).get(cl["field"], {}).get("enum_values")
                if why is None and allowed and new_value not in allowed:
                    why = f"new_value {new_value!r} not allowed for this field"
                if why is None and new_value in (None, "", "not reported"):
                    why = "revise to an empty value: use withdraw"
        if why is None and act in ("complete", "revise") and who not in WHO:
            why = f"who {who!r} not allowed"
        if why is None and act in ("revise", "withdraw") and not reason:
            why = "no reason given"
        if why is None and act == "withdraw" and cl["field"] == "individual_label_in_paper":
            # a label the extractor made up is allowed; blanking it would cut the person's rows loose
            decided[cid] = {"action": "keep", "who": "", "reason": "label withdraw not applied: " + reason, "quotes": [], "new_value": None}
            label_guard.append(cid)
            continue
        if why:
            rejected.append({"claim_id": cid, "pmid": cl["pmid"], "file": r["_file"], "why": why})
            continue
        decided[cid] = {"action": act, "who": who, "reason": reason, "quotes": quotes, "new_value": new_value}

    with (new / "evidence_correction_rejected.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["claim_id", "pmid", "file", "why"])
        w.writeheader()
        w.writerows(rejected)
    open_ids = sorted(set(missing) | {x["claim_id"] for x in rejected})
    if a.repair_dir and open_ids:
        per_paper = chunk_rows(src, [by_id[c] for c in open_ids])
        rd = Path(a.repair_dir)
        rd.mkdir(parents=True, exist_ok=True)
        why_by = {x["claim_id"]: x["why"] for x in rejected}
        for pmid, items in sorted(per_paper.items()):
            for it in items:
                it["rejected_because"] = why_by.get(it["claim_id"], "no row was given for this claim")
            with (rd / f"{pmid}_1.r{a.round}.csv").open("w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(items[0].keys()))
                w.writeheader()
                w.writerows(items)
    if open_ids and not a.final:
        print(json.dumps({"decided": len(decided), "missing": len(missing), "rejected": len(rejected),
                          "file_problems": file_problems[:10], "papers_to_repair": len({by_id[c]["pmid"] for c in open_ids})}, indent=1))
        print("Not written: repair the open claims, or pass --final to keep their original evidence.")
        return 1

    # build the corrected documents
    out_docs = copy.deepcopy(papers)
    log, c = [], Counter()
    status_who = {}   # (pmid, table, row) -> who of the status claim, for evidence_basis
    withdrawn = defaultdict(set)   # (pmid, table, row) -> fields withdrawn
    for cl in claims:
        cid = cl["claim_id"]
        if cl["class"] != "model":
            continue
        d = decided.get(cid) or {"action": "kept_original", "who": "", "reason": "no valid correction after the repair round", "quotes": [], "new_value": None}
        key = (cl["pmid"], cl["table"], int(cl["row"]))
        cell = out_docs[cl["pmid"]]["tables"][cl["table"]][int(cl["row"])][cl["field"]]
        old_value, old_quotes = cell.get("value"), cl["span"].split(" || ") if cl["span"] else []
        if d["action"] == "complete":
            cell["span"] = d["quotes"][0] if len(d["quotes"]) == 1 else d["quotes"]
        elif d["action"] == "revise":
            cell["value"] = d["new_value"]
            cell["span"] = d["quotes"][0] if len(d["quotes"]) == 1 else d["quotes"]
        elif d["action"] == "withdraw":
            out_docs[cl["pmid"]]["tables"][cl["table"]][int(cl["row"])][cl["field"]] = empty_for(empties, schema, cl["table"], cl["field"])
            withdrawn[key].add(cl["field"])
        if cl["field"] == "status":
            status_who[key] = d["who"] if d["action"] in ("complete", "revise") else None   # a kept status keeps its evidence basis
        new_quotes = d["quotes"] if d["action"] in ("complete", "revise") else ([] if d["action"] == "withdraw" else old_quotes)
        c[d["action"]] += 1
        log.append({"claim_id": cid, "pmid": cl["pmid"], "table": cl["table"], "row": cl["row"], "field": cl["field"],
                    "action": d["action"], "who": d["who"], "reason": d["reason"],
                    "old_value": json.dumps(old_value), "new_value": json.dumps(d["new_value"]) if d["action"] == "revise" else "",
                    "quotes_before": len(old_quotes), "quotes_after": len(new_quotes),
                    "chars_before": sum(map(len, old_quotes)), "chars_after": sum(map(len, new_quotes)), "row_removed": ""})

    # rules that follow from the corrections, applied by script
    removed = set()
    for pmid, doc in out_docs.items():
        tables = doc.get("tables") or {}
        for t, rows_ in tables.items():
            for i, row in enumerate(rows_ or []):
                if not isinstance(row, dict):
                    continue
                key = (pmid, t, i)
                # an ISO field follows its original-text field
                for f in list(row):
                    if f.endswith("_iso8601"):
                        base = f[:-len("_iso8601")]
                        orig = base + "_original_text"
                        if orig in withdrawn[key] and f not in withdrawn[key] and f in row:
                            row[f] = empty_for(empties, schema, t, f)
                            withdrawn[key].add(f)
                            c["iso_withdrawn_with_its_text"] += 1
                if t == "phenotypic_features" and withdrawn[key] & {"status", "feature_text_as_stated"}:
                    removed.add(key)
                elif t == "phenotype_checklist" and "status" in withdrawn[key]:
                    row["status"] = {"value": "not reported", "span": None}
                    row["evidence_basis"] = {"value": "not reported", "span": None}
                elif t == "variants" and all(cell_value(row, f) in (None, "", "not reported")
                                             for f in ("variant_original_string", "cdna_hgvs_as_stated", "protein_hgvs_as_stated")) \
                        and withdrawn[key]:
                    removed.add(key)
                if t in ("phenotypic_features", "phenotype_checklist") and key not in removed and status_who.get(key) \
                        and isinstance(row.get("evidence_basis"), dict) and isinstance(row.get("status"), dict):
                    basis = "inferred from group statement" if status_who[key] == "group" else "stated for this individual"
                    if row["evidence_basis"].get("value") != basis:
                        c["evidence_basis_set_from_who"] += 1
                    row["evidence_basis"] = {"value": basis, "span": row["status"].get("span")}
        for t in list(tables):
            keep = [r for i, r in enumerate(tables[t] or []) if (pmid, t, i) not in removed]
            c[f"rows_removed:{t}"] += len(tables[t] or []) - len(keep)
            tables[t] = keep
    for row in log:
        if (row["pmid"], row["table"], int(row["row"])) in removed:
            row["row_removed"] = "yes"

    (new / "per_paper").mkdir(exist_ok=True)
    for pmid, doc in out_docs.items():
        (new / "per_paper" / f"{pmid}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    with (new / "evidence_correction_log.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(log[0].keys()))
        w.writeheader()
        w.writerows(log)
    n = len(log)
    codes = Counter((r["reason"].split()[0].strip(":,.;") if r["reason"] else "none") for r in log if r["action"] == "withdraw")
    summary = {
        "run_id": new.name, "source_run": a.source_run, "instructions": "evidence_correction_v1.md",
        "claims_reviewed": n, "actions": {k: c[k] for k in (*ACTIONS, "kept_original")},
        "share_changed": share(n - c["keep"] - c["kept_original"], n),
        "share_withdrawn": share(c["withdraw"], n),
        "withdraw_reasons": {k: v for k, v in codes.most_common()},
        "who_after": dict(Counter(r["who"] for r in log if r["action"] != "withdraw")),
        "by_field": {k: dict(v) for k, v in sorted(_by(log, lambda r: f"{r['table']}.{r['field']}").items())},
        "by_paper": {k: dict(v) for k, v in sorted(_by(log, lambda r: r["pmid"]).items())},
        "script_rules": {k: v for k, v in c.items() if k not in ACTIONS and k != "kept_original"},
        "quote_chars_median": {"before": _median([r["chars_before"] for r in log if r["action"] != "withdraw"]),
                               "after": _median([r["chars_after"] for r in log if r["action"] != "withdraw"])},
        "label_withdrawals_not_applied": label_guard,
        "rejected_in_last_round": len(rejected), "missing_in_last_round": len(missing), "file_problems": file_problems,
    }
    (new / "evidence_correction_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in ("run_id", "claims_reviewed", "actions", "withdraw_reasons", "script_rules", "quote_chars_median")}, indent=1))
    return 0


def _by(log, keyfn):
    out = defaultdict(Counter)
    for r in log:
        out[keyfn(r)][r["action"]] += 1
    return out


def _median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else None


def cmd_check_prep(a) -> int:
    rd = run_dir(a.disease, a.run_id)
    claims = load_claims(rd)
    per_paper = chunk_rows(rd, claims)
    chunks = write_chunks(per_paper, Path(a.out_dir), a.chunk)
    with (rd / f"{CHECK}_claims.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["claim_id", "pmid", "table", "row", "field", "value", "class"])
        w.writeheader()
        w.writerows({k: cl[k] for k in w.fieldnames} for cl in claims)
    summary = {"run_id": a.run_id, "instructions": "evidence_check_v1.md", "claims": len(claims),
               "by_class": dict(Counter(cl["class"] for cl in claims)), "chunks": len(chunks), "chunk_size": a.chunk, "chunk_list": chunks}
    (rd / f"{CHECK}_prep.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in ("run_id", "claims", "by_class", "chunks")}))
    return 0


def verdict_from(who: str, value: str, in_paper: str) -> str | None:
    """The verdict follows from the three answers; the helper's own verdict column is only compared."""
    if who not in ("yes", "no") or value not in ("yes", "partly", "no") or in_paper not in ("as_shown", "misleading", "not_found"):
        return None
    if in_paper == "not_found":
        return "span_not_found"
    if who == "no" or value == "no" or in_paper == "misleading":
        return "unsupported"
    return "supported" if value == "yes" else "partially_supported"


def cmd_check_merge(a) -> int:
    rd = run_dir(a.disease, a.run_id)
    claims = list(csv.DictReader((rd / f"{CHECK}_claims.csv").open(newline="")))
    prep = json.loads((rd / f"{CHECK}_prep.json").read_text())
    todo = {c["claim_id"] for c in claims if c["class"] == "model"}
    pmid_of = {c["claim_id"]: c["pmid"] for c in claims}
    got, problems, softened = {}, [], 0
    for ch in prep["chunk_list"]:
        f = rd / CHECK / f"{ch['chunk']}.csv"
        if not f.exists():
            problems.append(f"{ch['chunk']}: file missing")
            continue
        for r in csv.DictReader(f.open(newline="")):
            cid = (r.get("claim_id") or "").strip()
            if cid not in todo or pmid_of[cid] != ch["pmid"]:
                problems.append(f"{ch['chunk']}: claim {cid!r} is not in this chunk's paper")
                continue
            v = verdict_from((r.get("who_shown") or "").strip(), (r.get("value_shown") or "").strip(), (r.get("in_paper") or "").strip())
            if v is None:
                problems.append(f"{ch['chunk']}: {cid} has an answer outside the allowed values")
                continue
            if (r.get("verdict") or "").strip() != v:
                softened += 1
            if cid in got:
                problems.append(f"{ch['chunk']}: {cid} judged twice")
            got[cid] = {"verdict": v, "reason": (r.get("reason") or "").strip(), "who_shown": r["who_shown"].strip(),
                        "value_shown": r["value_shown"].strip(), "in_paper": r["in_paper"].strip()}
    missing = sorted(todo - set(got))
    if (problems or missing) and not a.allow_missing:
        print(json.dumps({"problems": problems[:20], "missing": len(missing), "first_missing": missing[:5]}, indent=1))
        return 1
    out, c = [], Counter()
    for cl in claims:
        g = got.get(cl["claim_id"])
        if cl["class"] != "model":
            row = {"verdict": "not_judged", "source": "bookkeeping", "reason": "", "about": "", "who_shown": "", "value_shown": "", "in_paper": ""}
        elif g is None:
            row = {"verdict": "not_judged_yet", "source": "", "reason": "", "about": "", "who_shown": "", "value_shown": "", "in_paper": ""}
        else:
            row = {"verdict": g["verdict"], "source": "evidence_check_v1", "reason": g["reason"],
                   "about": "shown" if g["who_shown"] == "yes" else "not_shown", **{k: g[k] for k in ("who_shown", "value_shown", "in_paper")}}
        c[row["verdict"]] += 1
        out.append({**{k: cl[k] for k in ("claim_id", "pmid", "table", "row", "field", "value", "class")}, **row})
    with (rd / f"{CHECK}.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    judged = [r for r in out if r["source"] == "evidence_check_v1"]
    n = len(judged)
    k_uns = sum(r["verdict"] in ("unsupported", "span_not_found") for r in judged)
    k_not = sum(r["verdict"] != "supported" for r in judged)
    summary = {"run_id": a.run_id, "instructions": "evidence_check_v1.md", "claims": len(out), "verdicts": dict(c),
               "judged": n, "unsupported_or_not_found": share(k_uns, n), "not_supported": share(k_not, n),
               "who_not_shown": share(sum(r["who_shown"] == "no" for r in judged), n),
               "value_not_shown": share(sum(r["value_shown"] == "no" for r in judged), n),
               "misleading_in_paper": share(sum(r["in_paper"] == "misleading" for r in judged), n),
               "helper_verdict_differed_from_its_answers": softened,
               "by_field": {k: dict(v) for k, v in sorted(_byv(judged, lambda r: f"{r['table']}.{r['field']}").items())},
               "by_paper": {k: dict(v) for k, v in sorted(_byv(judged, lambda r: r["pmid"]).items())},
               "problems": problems, "missing": len(missing),
               "note": "These shares are the check's own reading, not an error rate; the human audit measures that."}
    (rd / f"{CHECK}_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in ("run_id", "judged", "verdicts", "unsupported_or_not_found", "not_supported",
                                               "helper_verdict_differed_from_its_answers")}, indent=1))
    return 0


def _byv(rows, keyfn):
    out = defaultdict(Counter)
    for r in rows:
        out[keyfn(r)][r["verdict"]] += 1
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prep")
    p.add_argument("--disease", required=True); p.add_argument("--source-run", required=True)
    p.add_argument("--out-dir", required=True); p.add_argument("--chunk", type=int, default=250)
    p.set_defaults(fn=cmd_prep)
    p = sub.add_parser("apply")
    p.add_argument("--disease", required=True); p.add_argument("--source-run", required=True)
    p.add_argument("--schema", required=True); p.add_argument("--md-dir")
    p.add_argument("--repair-dir", help="write claim files for the open claims here")
    p.add_argument("--round", type=int, default=1, help="number of the repair round the files in --repair-dir are for")
    p.add_argument("--final", action="store_true", help="write the run; open claims keep their original value and quotes")
    p.set_defaults(fn=cmd_apply)
    p = sub.add_parser("check-prep")
    p.add_argument("--disease", required=True); p.add_argument("--run-id", required=True)
    p.add_argument("--out-dir", required=True); p.add_argument("--chunk", type=int, default=300)
    p.set_defaults(fn=cmd_check_prep)
    p = sub.add_parser("check-merge")
    p.add_argument("--disease", required=True); p.add_argument("--run-id", required=True)
    p.add_argument("--allow-missing", action="store_true")
    p.set_defaults(fn=cmd_check_merge)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
