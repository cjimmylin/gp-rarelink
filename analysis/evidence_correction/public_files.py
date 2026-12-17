"""Stage the quote-bearing files of corrected runs (ec1-*) for openly licensed papers only.

The corrected quotes are longer than the registered runs' quotes, so the D-51 caution is
applied to every paper here, registered corpus included, until D-16 is settled: a paper's
per-paper file and its helpers' correction files are committed only when the corpus
manifest, or the licence line of the restored JATS file, gives a Creative Commons licence.
Everything else stays local (git-ignored) and goes to Jimmy in a private package.
claims.csv holds every paper's quotes in one file and is never committed.

  python3 -I analysis/evidence_correction/public_files.py            # report
  python3 -I analysis/evidence_correction/public_files.py --add      # git add -f the open ones
"""
import argparse, csv, json, re, subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OPEN = re.compile(r"cc[ -]?by|cc0|creativecommons|creative commons", re.I)
# Papers whose manifest row has no licence and whose restored JATS copy carries no licence line (it depends
# on which source the file came from), with the licence read from the Europe PMC record instead.
LOOKED_UP = {("ha20", "34447369"): "cc by (Europe PMC record, read 2026-12-17)"}


def licence(disease, pmid, man):
    lic = (man.get(pmid) or {}).get("license", "")
    if OPEN.search(lic or ""):
        return lic
    if (disease, pmid) in LOOKED_UP:
        return LOOKED_UP[(disease, pmid)]
    x = ROOT / "data/literature" / disease / "fulltext" / f"{pmid}.nxml"
    if x.exists():
        m = re.search(rb"creativecommons\.org/(licenses|publicdomain)/([a-z-]+)", x.read_bytes())
        if m:
            return "jats:" + m.group(2).decode()
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--add", action="store_true")
    a = ap.parse_args()
    out, add = {}, []
    for run in sorted((ROOT / "data/extracted").glob("*/ec1-*")):
        disease = run.parent.name
        man = {r["pmid"]: r for r in csv.DictReader((ROOT / "data/literature" / disease / "manifest.csv").open(newline=""))}
        c = Counter()
        papers = {p.stem.split("_")[0] for p in (run / "evidence_correction").glob("*.csv")} | {p.stem for p in (run / "per_paper").glob("*.json")}
        for pmid in sorted(papers):
            ok = bool(licence(disease, pmid, man))
            c["open" if ok else "held_back"] += 1
            if ok:
                add += [str(p.relative_to(ROOT)) for p in (run / "evidence_correction").glob(f"{pmid}_*.csv")]
                p = run / "per_paper" / f"{pmid}.json"
                if p.exists():
                    add.append(str(p.relative_to(ROOT)))
        out[run.name] = dict(c)
    print(json.dumps(out, indent=1))
    if a.add and add:
        for i in range(0, len(add), 200):
            subprocess.run(["git", "add", "-f", *add[i:i + 200]], cwd=ROOT, check=True)
        print("staged", len(add), "files")


if __name__ == "__main__":
    main()
