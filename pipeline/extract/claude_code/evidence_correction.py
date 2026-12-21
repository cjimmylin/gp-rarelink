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
  check-prep   chunk N's claims that have no standing verdict for the check helpers
           (prompts/evidence_check_v1.md). A verdict stands for a claim only while its value and quotes
           are unchanged (a hash) and the rules it was given under still hold. Claims are keyed by the
           id of the source claim, which never shifts.
  repair-prep  send the claims the check did not find supported back to correction once, with the
           check's reason; then apply, span_check, check-prep and check-merge again.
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
import hashlib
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
# Revision of the check instructions.
#   1.1 (2026-12-14, Tangier pilot) only relaxed 1.0: the paper's one index patient may be called "the patient"; a
#       relation identifies a relative; "+" under a named column is observed; a normal finding supports the excluded
#       abnormality's feature text. So a 1.0 "supported" stands under 1.1, and every other 1.0 verdict is judged again.
#   1.2 (2026-12-14, same pilot) is stricter than 1.1 for one group: variant-row claims about a person who is not
#       a proband (relatives above all). The pilot's readers had passed relatives' variant fields on quotes about the patient's
#       own testing. A 1.0 or 1.1 "supported" for such a claim is judged again; for everyone else 1.1 verdicts stand.
#   1.3 (2026-12-14, LAD-I) adds merged table cells: a value printed once for a block of rows holds for the rows
#       under it when the header, the printing row and the claim's own row are quoted. It only relaxes 1.2, and the
#       claims it concerns get new quotes in a repair round (so a new check), so every 1.2 verdict stands.
#   1.4 (2026-12-14, HA20) adds tables coded 1 and 0: where a column that names a feature holds nothing but 1s and
#       0s, "1" shows it present and "0" absent, with the header line and the person's whole row quoted. It only
#       relaxes 1.3, and the claims it concerns go through a repair round (so a new check), so every 1.3 verdict stands.
#   1.5 (2026-12-14, Danon) adds arrows beside a measurement: in a table of measurements "↑" shows the value raised above
#       its reference range and "↓" reduced below it, with the header line, the row label and the person's cell quoted. It only
#       relaxes 1.4, and the claims it concerns go through a repair round (so a new check), so every 1.4 verdict stands.
#   1.6 (2026-12-15, Jimmy, D-57) adds two things he decided after the round: a heading printed above one person's case
#       description identifies that person for the sentences under it, and in a paper about one disease gene the gene
#       symbol holds for a reported or cited patient with a variant of that disease. Both only relax what came before.
RULES = "1.6"


def verdict_stands(chunk_rules: str, verdict: str, relative: bool) -> bool:
    if chunk_rules in (RULES, "1.2", "1.3", "1.4", "1.5"):
        return True
    if chunk_rules == "1.1":
        return not (relative and verdict == "supported")
    if chunk_rules == "1.0":
        return verdict == "supported" and not relative
    return False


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
        people = [r for r in tables.get("individuals") or [] if isinstance(r, dict)]
        probands = [cell_value(r, "individual_label_in_paper") for r in people if cell_value(r, "is_proband") is True]
        per_paper[cl["pmid"]].append({
            "claim_id": cl["claim_id"], "table": cl["table"], "individual": label, "context": "" if ctx is None else str(ctx),
            "field": cl["field"], "value": cl["value"], "quotes": cl["span"],
            "people_in_output": len(people),
            # "yes" when this person is the only proband the extraction recorded for the paper: then "the patient",
            # "our patient" or "the proband" in a quote can only mean them
            "only_proband": "yes" if label and probands == [label] else "no"})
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
    skip = set(a.skip_pmids or [])
    per_paper = chunk_rows(src, [c for c in claims if c["pmid"] not in skip])
    chunks = write_chunks(per_paper, Path(a.out_dir), a.chunk)
    summary = {"run_id": new.name, "source_run": a.source_run, "instructions": "evidence_correction_v1.md",
               # papers whose text could not be restored: left out of the corrected run, to be done when the text is back
               "papers_not_corrected": sorted(skip),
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
    skip = set(prep.get("papers_not_corrected") or [])
    claims = [c for c in load_claims(src) if c["pmid"] not in skip]
    by_id = {c["claim_id"]: c for c in claims}
    todo = {c["claim_id"] for c in claims if c["class"] == "model"}
    papers = {p.stem: json.loads(p.read_text()) for p in sorted((src / "per_paper").glob("*.json")) if p.stem not in skip}
    empties = empty_cells(papers)

    # the helpers' rows, file by file; repair rounds (<pmid>_1.r<n>.csv) are read after the first files
    files, file_problems = [], []
    for f in sorted((new / "evidence_correction").glob("*.csv"), key=lambda p: (int(p.stem.split(".r")[1]) if ".r" in p.stem else 0, p.stem)):
        own = {}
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
                own[cid] = r
        except csv.Error as e:
            file_problems.append(f"{f.name}: does not parse ({e})")
        files.append((f.name, own))
    missing = sorted(todo - {cid for _, own in files for cid in own})

    texts = {}
    def found(pmid: str, q: str) -> bool:
        if pmid not in texts:
            t = (md_dir / f"{pmid}.md").read_text()
            texts[pmid] = (norm_exact(t), norm_lenient(t))
        return norm_exact(q) in texts[pmid][0] or norm_lenient(q) in texts[pmid][1]

    def judge(cid, r, own):
        """(decision, None) for a valid row, (None, why) for a rejected one."""
        cl = by_id[cid]
        act = (r.get("action") or "").strip()
        who = (r.get("who") or "").strip()
        reason = (r.get("reason") or "").strip()
        quotes, new_value = [], None
        if act not in ACTIONS:
            return None, f"action {act!r} not allowed"
        if act in ("complete", "revise"):
            try:
                quotes = parse_quotes(r.get("quotes"), own)
            except (ValueError, json.JSONDecodeError) as e:
                return None, f"quotes: {e}"
            if not quotes:
                return None, "no quotes given"
            lost = [q for q in quotes if not found(cl["pmid"], q)]
            if lost:
                return None, f"{len(lost)} of {len(quotes)} quotes not found in the paper"
            if act == "revise":
                try:
                    new_value = json.loads(r.get("new_value") or "")
                except json.JSONDecodeError:
                    return None, "new_value is not JSON"
                allowed = (schema.get(cl["table"]) or {}).get("fields", {}).get(cl["field"], {}).get("enum_values")
                if allowed and new_value not in allowed:
                    return None, f"new_value {new_value!r} not allowed for this field"
                if new_value in (None, "", "not reported"):
                    return None, "revise to an empty value: use withdraw"
            if who not in WHO:
                return None, f"who {who!r} not allowed"
        if act in ("revise", "withdraw") and not reason:
            return None, "no reason given"
        if act == "withdraw" and cl["field"] == "individual_label_in_paper":
            # a label the extractor made up is allowed; blanking it would cut the person's rows loose
            label_guard.append(cid)
            return {"action": "keep", "who": "", "reason": "label withdraw not applied: " + reason, "quotes": [], "new_value": None}, None
        return {"action": act, "who": who, "reason": reason, "quotes": quotes, "new_value": new_value}, None

    decided, rejected, label_guard, last_bad = {}, [], [], {}
    for fname, own in files:
        for cid in sorted(own):
            d, why = judge(cid, own[cid], own)
            if why:
                last_bad[cid] = {"claim_id": cid, "pmid": by_id[cid]["pmid"], "file": fname, "why": why}
                continue
            last_bad.pop(cid, None)
            if d["action"] == "keep" and cid in decided:
                continue          # "keep" in a repair round keeps the earlier correction, not the source quotes
            decided[cid] = d
    rejected = list(last_bad.values())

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
        "papers_not_corrected": sorted(skip),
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


def evidence_hash(value: str, span: str) -> str:
    return hashlib.sha256((value + "\x1f" + span).encode()).hexdigest()[:16]


def current_claims(disease: str, run_id: str) -> list[dict]:
    """The corrected run's claims, each with the id of the source claim it came from.

    Source ids are stable; the corrected run's own ids shift whenever a repair round removes a row. So helpers'
    check files, and everything that carries a verdict from one round to the next, are keyed by the source id.
    """
    rd = run_dir(disease, run_id)
    src = run_dir(disease, run_id[len("ec1-"):])
    src_id = {(c["pmid"], c["table"], int(c["row"]), c["field"]): c["claim_id"] for c in load_claims(src)}
    removed = defaultdict(set)
    for r in csv.DictReader((rd / "evidence_correction_log.csv").open(newline="")):
        if r["row_removed"] == "yes":
            removed[(r["pmid"], r["table"])].add(int(r["row"]))
    n_rows = {}
    for f in sorted((src / "per_paper").glob("*.json")):
        for t, rows in (json.loads(f.read_text()).get("tables") or {}).items():
            n_rows[(f.stem, t)] = len(rows or [])
    old_row = {}
    for (pmid, t), n in n_rows.items():
        kept = [i for i in range(n) if i not in removed[(pmid, t)]]
        for new_i, old_i in enumerate(kept):
            old_row[(pmid, t, new_i)] = old_i
    out = load_claims(rd)
    proband = {}
    for f in sorted((rd / "per_paper").glob("*.json")):
        for r in (json.loads(f.read_text()).get("tables") or {}).get("individuals") or []:
            if isinstance(r, dict):
                proband[(f.stem, cell_value(r, "individual_label_in_paper"))] = cell_value(r, "is_proband") is True
    docs = {f.stem: json.loads(f.read_text()) for f in sorted((rd / "per_paper").glob("*.json"))}
    for cl in out:
        cl["run_claim_id"] = cl["claim_id"]
        rows_ = (docs[cl["pmid"]].get("tables") or {}).get(cl["table"]) or []
        rec = rows_[int(cl["row"])] if int(cl["row"]) < len(rows_) else {}
        label = cell_value(rec, "individual_label_in_paper")
        # a variant-row claim about someone the extraction did not record as a proband (relatives above all)
        cl["relative"] = cl["table"] == "variants" and not proband.get((cl["pmid"], label), False)
        key = (cl["pmid"], cl["table"], old_row.get((cl["pmid"], cl["table"], int(cl["row"]))), cl["field"])
        cl["source_claim_id"] = src_id.get(key, "")
        cl["hash"] = evidence_hash(cl["value"], cl["span"])
    lost = [c["run_claim_id"] for c in out if c["class"] == "model" and not c["source_claim_id"]]
    if lost:
        raise SystemExit(f"{len(lost)} corrected claims have no source claim, e.g. {lost[:3]}")
    return out


def load_check(rd: Path) -> tuple[dict, dict]:
    """The chunk manifest and, per chunk, the helper's rows that parse and carry allowed answers."""
    mf = rd / f"{CHECK}_chunks.json"
    manifest = json.loads(mf.read_text()) if mf.exists() else {"chunks": []}
    rows = {}
    for ch in manifest["chunks"]:
        f = rd / CHECK / f"{ch['chunk']}.csv"
        got = {}
        if f.exists():
            for r in csv.DictReader(f.open(newline="")):
                cid = (r.get("claim_id") or "").strip()
                v = verdict_from((r.get("who_shown") or "").strip(), (r.get("value_shown") or "").strip(), (r.get("in_paper") or "").strip())
                if cid in ch["claims"] and v is not None:
                    got[cid] = {"verdict": v, "said": (r.get("verdict") or "").strip(), "reason": (r.get("reason") or "").strip(),
                                "who_shown": r["who_shown"].strip(), "value_shown": r["value_shown"].strip(), "in_paper": r["in_paper"].strip(),
                                "chunk": ch["chunk"], "rules": ch["rules"]}
        rows[ch["chunk"]] = got
    return manifest, rows


def accepted(cl: dict, manifest: dict, rows: dict):
    """The newest verdict given on exactly this value and these quotes, under rules that still hold."""
    sid = cl["source_claim_id"]
    for ch in reversed(manifest["chunks"]):
        if ch["claims"].get(sid) != cl["hash"]:
            continue
        g = rows[ch["chunk"]].get(sid)
        if g and verdict_stands(ch["rules"], g["verdict"], cl["relative"]):
            return g
    return None


def cmd_check_prep(a) -> int:
    rd = run_dir(a.disease, a.run_id)
    claims = current_claims(a.disease, a.run_id)
    manifest, rows = load_check(rd)
    open_claims = [c for c in claims if c["class"] == "model" and accepted(c, manifest, rows) is None]
    for c in open_claims:
        c["claim_id"] = c["source_claim_id"]          # what the helper sees and writes back
    per_paper = chunk_rows(rd, open_claims)
    hashes = {c["source_claim_id"]: c["hash"] for c in open_claims}
    used = Counter(ch["pmid"] for ch in manifest["chunks"])
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    new_chunks = []
    for pmid, items in sorted(per_paper.items()):
        n = max(1, -(-len(items) // a.chunk))
        per = -(-len(items) // n)
        for k in range(n):
            part = items[k * per:(k + 1) * per]
            if not part:
                continue
            used[pmid] += 1
            name = f"{pmid}_{used[pmid]}"
            with (out_dir / f"{name}.csv").open("w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(part[0].keys()))
                w.writeheader()
                w.writerows(part)
            new_chunks.append({"chunk": name, "pmid": pmid, "rules": RULES, "claims": {x["claim_id"]: hashes[x["claim_id"]] for x in part}})
    manifest["chunks"] += new_chunks
    (rd / f"{CHECK}_chunks.json").write_text(json.dumps(manifest, indent=1) + "\n")
    with (rd / f"{CHECK}_claims.csv").open("w", newline="") as fh:
        cols = ["claim_id", "pmid", "table", "row", "field", "value", "class", "source_claim_id"]
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows({**{k: cl[k] for k in cols if k != "claim_id"}, "claim_id": cl["run_claim_id"]} for cl in claims)
    summary = {"run_id": a.run_id, "instructions": f"evidence_check_v1.md (rules {RULES})", "claims": len(claims),
               "by_class": dict(Counter(cl["class"] for cl in claims)), "open_claims": len(open_claims),
               "new_chunks": [{"chunk": c["chunk"], "claims": len(c["claims"])} for c in new_chunks], "chunks_in_all": len(manifest["chunks"])}
    (rd / f"{CHECK}_prep.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"run_id": a.run_id, "claims": len(claims), "open_claims": len(open_claims), "new_chunks": len(new_chunks)}))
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
    claims = current_claims(a.disease, a.run_id)
    manifest, rows = load_check(rd)
    out, c, missing, softened = [], Counter(), [], 0
    for cl in claims:
        base = {"claim_id": cl["run_claim_id"], **{k: cl[k] for k in ("pmid", "table", "row", "field", "value", "class", "source_claim_id")}}
        if cl["class"] != "model":
            row = {"verdict": "not_judged", "source": "bookkeeping", "reason": "", "about": "", "who_shown": "", "value_shown": "", "in_paper": "", "check_chunk": ""}
        else:
            g = accepted(cl, manifest, rows)
            if g is None:
                missing.append(cl["source_claim_id"])
                row = {"verdict": "not_judged_yet", "source": "", "reason": "", "about": "", "who_shown": "", "value_shown": "", "in_paper": "", "check_chunk": ""}
            else:
                softened += g["said"] != g["verdict"]
                row = {"verdict": g["verdict"], "source": "evidence_check_v1", "reason": g["reason"],
                       "about": "shown" if g["who_shown"] == "yes" else "not_shown", **{k: g[k] for k in ("who_shown", "value_shown", "in_paper")},
                       "check_chunk": f"{g['chunk']} (rules {g['rules']})"}
        c[row["verdict"]] += 1
        out.append({**base, **row})
    if missing and not a.allow_missing:
        print(json.dumps({"missing": len(missing), "first_missing": missing[:5]}, indent=1))
        return 1
    with (rd / f"{CHECK}.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    judged = [r for r in out if r["source"] == "evidence_check_v1"]
    n = len(judged)
    k_uns = sum(r["verdict"] in ("unsupported", "span_not_found") for r in judged)
    k_not = sum(r["verdict"] != "supported" for r in judged)
    summary = {"run_id": a.run_id, "instructions": f"evidence_check_v1.md (rules {RULES})", "claims": len(out), "verdicts": dict(c),
               "judged": n, "unsupported_or_not_found": share(k_uns, n), "not_supported": share(k_not, n),
               "who_not_shown": share(sum(r["who_shown"] == "no" for r in judged), n),
               "value_not_shown": share(sum(r["value_shown"] == "no" for r in judged), n),
               "misleading_in_paper": share(sum(r["in_paper"] == "misleading" for r in judged), n),
               "helper_verdict_differed_from_its_answers": softened,
               "by_field": {k: dict(v) for k, v in sorted(_byv(judged, lambda r: f"{r['table']}.{r['field']}").items())},
               "by_paper": {k: dict(v) for k, v in sorted(_byv(judged, lambda r: r["pmid"]).items())},
               "missing": len(missing),
               "note": "These shares are the check's own reading, not an error rate; the human audit measures that."}
    (rd / f"{CHECK}_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in ("run_id", "judged", "verdicts", "unsupported_or_not_found", "not_supported",
                                               "helper_verdict_differed_from_its_answers", "missing")}, indent=1))
    return 0


def cmd_repair_prep(a) -> int:
    """Send the claims the check did not find supported back for one more correction, with the check's reason."""
    new_id = corrected_id(a.source_run)
    rd = run_dir(a.disease, new_id)
    claims = current_claims(a.disease, new_id)
    manifest, rows = load_check(rd)
    done_f = rd / "evidence_correction_check_repairs.json"
    done = json.loads(done_f.read_text()) if done_f.exists() else {}
    extra = json.loads(Path(a.extra).read_text()) if a.extra else {}
    todo = []
    for cl in claims:
        if cl["class"] != "model" or cl["source_claim_id"] in done:
            continue
        g = accepted(cl, manifest, rows)
        if g is not None and g["verdict"] != "supported":
            cl["claim_id"] = cl["source_claim_id"]
            cl["_g"] = g
            todo.append(cl)
        elif g is not None and cl["source_claim_id"] in extra:
            # judged supported, but another check helper judged the same kind of claim in this paper (same field and
            # value, the same general quotes) not supported: the stricter reading is taken for all of them
            cl["claim_id"] = cl["source_claim_id"]
            cl["_g"] = dict(g, verdict="partially_supported", who_shown="see reason", value_shown="see reason", in_paper="see reason",
                            reason="another independent reader judged the same kind of claim in this paper, with quotes of the "
                                   "same shape, not supported: " + extra[cl["source_claim_id"]])
            todo.append(cl)
    # a repair helper has to read the whole paper again, so papers with only a few failing claims are left as judged:
    # those claims stay "not supported" and are kept out of the records, as the registered pipeline does
    n_by_paper = Counter(cl["pmid"] for cl in todo)
    skipped = [cl for cl in todo if n_by_paper[cl["pmid"]] < a.min_claims]
    todo = [cl for cl in todo if n_by_paper[cl["pmid"]] >= a.min_claims]
    per_paper = chunk_rows(rd, todo)
    why = {cl["claim_id"]: cl["_g"] for cl in todo}
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for pmid, items in sorted(per_paper.items()):
        for it in items:
            g = why[it["claim_id"]]
            it["rejected_because"] = (f"an independent reader judged these quotes {g['verdict']}: who shown {g['who_shown']}, "
                                      f"value shown {g['value_shown']}, in the paper {g['in_paper']}. {g['reason']}")
        with (out_dir / f"{pmid}_1.r{a.round}.csv").open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(items[0].keys()))
            w.writeheader()
            w.writerows(items)
    done.update({cl["claim_id"]: a.round for cl in todo})
    done_f.write_text(json.dumps(done, indent=0, sort_keys=True) + "\n")
    print(json.dumps({"run_id": new_id, "claims_sent_back": len(todo), "papers": len(per_paper), "round": a.round,
                      "of_which_judged_supported_but_sent_for_consistency": sum(1 for cl in todo if cl["claim_id"] in extra),
                      "left_as_judged": len(skipped), "papers_below_threshold": len({c["pmid"] for c in skipped})}))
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
    p.add_argument("--skip-pmids", nargs="*", help="papers whose text could not be restored; they are left out of the corrected run")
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
    p.add_argument("--out-dir", required=True); p.add_argument("--chunk", type=int, default=400)
    p.set_defaults(fn=cmd_check_prep)
    p = sub.add_parser("repair-prep")
    p.add_argument("--disease", required=True); p.add_argument("--source-run", required=True)
    p.add_argument("--out-dir", required=True); p.add_argument("--round", type=int, required=True)
    p.add_argument("--min-claims", type=int, default=5, help="send a paper back only when at least this many of its claims failed the check")
    p.add_argument("--extra", help="JSON of source claim id -> reason (check_consistency.py --ids): claims judged supported that go back too")
    p.set_defaults(fn=cmd_repair_prep)
    p = sub.add_parser("check-merge")
    p.add_argument("--disease", required=True); p.add_argument("--run-id", required=True)
    p.add_argument("--allow-missing", action="store_true")
    p.set_defaults(fn=cmd_check_merge)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
