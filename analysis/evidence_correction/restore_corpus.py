"""Restore the paper files of a registered run in a new container (JATS XML and open PDFs).

The corpus is git-ignored and gone with the container. For every document of the run this
fetches the file by the route the manifest records (Europe PMC or PMC XML; an open PDF found
through Unpaywall), compares its sha256 with the manifest's, and writes it to the git-ignored
fulltext/ folder. It never writes the manifest (fetch_fulltext would). Conversion and the proof
that the restored text is the text the run read are separate steps:

  uv run python analysis/evidence_correction/restore_corpus.py --disease tangier --run-id pv1-tangier
  uv run python -m pipeline.extract.corpus.to_markdown --disease tangier --no-count --skip-existing
  (supplements: fetch_supplementary --pmid <one> --fallback-pmc-cloud, git checkout the manifest, supplementary_to_text)
  uv run python analysis/evidence_correction/quotes_found.py --disease tangier --run-id pv1-tangier
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path

import httpx

from pipeline.extract.corpus.eutils import Client, Unreachable

UNPAYWALL = "https://api.unpaywall.org/v2/"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fetch_xml(client: Client, row: dict):
    order = [client.europepmc_fulltext_xml, client.efetch_pmc_xml]
    if row["access_status"] != "europepmc_xml":
        order.reverse()
    seen = []
    for fn in order:
        try:
            xml = fn(row["pmcid"])
        except (Unreachable, httpx.HTTPError):
            xml = None
        if xml:
            if sha(xml) == row["sha256"]:
                return xml, True
            seen.append(xml)
    return (seen[0], False) if seen else (None, False)


def fetch_pdf(client: Client, row: dict, email: str):
    r = client.get(UNPAYWALL + row["doi"], {"email": email})
    if r.status_code != 200:
        return None, False, f"unpaywall {r.status_code}"
    data = r.json() or {}
    best = data.get("best_oa_location") or {}
    locs = [best] + [loc for loc in (data.get("oa_locations") or []) if loc and loc != best]
    first, errs = None, []
    for loc in locs:
        url = loc.get("url_for_pdf")
        if not url:
            continue
        try:
            blob = client.download(url)
        except (Unreachable, httpx.HTTPError) as exc:
            errs.append(type(exc).__name__)
            continue
        if blob[:4] != b"%PDF":
            errs.append("not a PDF")
            continue
        if sha(blob) == row["sha256"]:
            return blob, True, ""
        first = first or blob
    return first, False, "; ".join(errs)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--disease", required=True)
    ap.add_argument("--run-id", required=True)
    a = ap.parse_args()
    base = Path("data/literature") / a.disease
    run = Path("data/extracted") / a.disease / a.run_id
    man = {r["pmid"]: r for r in csv.DictReader((base / "manifest.csv").open(newline=""))}
    docs = sorted(p.stem for p in (run / "per_paper").glob("*.json"))
    out = base / "fulltext"
    out.mkdir(exist_ok=True)
    client = Client()
    email = os.getenv("UNPAYWALL_EMAIL")
    report = []
    for d in docs:
        r = man.get(d)
        fmt = (r or {}).get("fulltext_format")
        if (base / "fulltext_md" / f"{d}.md").exists() or (out / f"{d}.{fmt}").exists():
            report.append({"doc": d, "status": "already present"})
            continue
        if fmt == "nxml":
            blob, same = fetch_xml(client, r)
            note = ""
        elif fmt == "pdf" and email:
            blob, same, note = fetch_pdf(client, r, email)
        else:
            report.append({"doc": d, "status": f"not restorable here (format {fmt!r})"})
            continue
        if blob is None:
            report.append({"doc": d, "status": "not fetched", "format": fmt, "note": note})
            continue
        (out / f"{d}.{fmt}").write_bytes(blob)
        report.append({"doc": d, "status": "fetched", "format": fmt, "sha256_matches_manifest": same})
    for x in report:
        if x["status"] != "fetched" or not x["sha256_matches_manifest"]:
            print(x)
    summary = {"documents": len(docs), "already_present": sum(x["status"] == "already present" for x in report),
               "fetched": sum(x["status"] == "fetched" for x in report),
               "fetched_sha256_same": sum(bool(x.get("sha256_matches_manifest")) for x in report),
               "not_fetched": sum(x["status"] not in ("fetched", "already present") for x in report)}
    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
