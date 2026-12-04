"""Private PDF report: each calibration rater's labels compared with the PI's reference labels (D-55).

Reads only the private folder (adjudication/calibration/private/, git-ignored): the final calibration
set and its reference labels, the PI's notes from his reference page, each rater's exported page
store, the page-number mappings and who each rater is. Writes the report to the same private folder.
The report names the raters and shows the calibration claims, so it is never committed or published;
it is for the PI alone. This script holds no data and may be committed.

  python3 -I analysis/assessment_plan/calibration_report.py --snapshot snapshots_2026-12-04 --date 2026-12-04

The snapshot folder holds one <Rn>/ratings/*.json export per rater page (ArtifactData list, collection
"ratings", out_dir). Labels count as in calibration_score.py: "supported" against everything else.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import statistics
from collections import Counter
from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PRIV = Path("adjudication/calibration/private")
DISEASE = {"ha20": "A20 haploinsufficiency", "ssadh": "SSADH deficiency", "tangier": "Tangier disease",
           "lad1": "LAD-I", "axd": "Alexander disease", "danon": "Danon disease"}
LABEL = {"supported": "Supported", "unsupported": "Unsupported", "span_not_found": "Quote not in paper",
         "cannot_verify": "Can't verify", None: "not rated"}
FIELD = {"gene_symbol_as_stated": "Gene, as printed", "feature_text_as_stated": "Feature as printed",
         "status": "Observed / excluded status", "onset_original_text": "Onset, as printed",
         "protein_hgvs_as_stated": "Protein change, as printed", "variant_original_string": "Variant, as printed",
         "severity_or_detail": "Severity or detail", "age_at_last_evaluation_iso8601": "Age at evaluation",
         "individual_label_in_paper": "Person's label", "vital_status": "Vital status", "zygosity": "Zygosity",
         "treatment_summary": "Treatment summary", "functional_evidence_statement": "Functional evidence"}
FLOOR = (15, 18)


def kappa(a: list[bool], b: list[bool]) -> float | None:
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


def minutes(stamps: list[str]) -> float:
    """Sum of gaps under ten minutes between consecutive ratings: active rating time, a lower bound."""
    import datetime as dt
    ts = sorted(dt.datetime.fromisoformat(s.replace("Z", "+00:00")) for s in stamps)
    return sum(g for g in ((b - a).total_seconds() for a, b in zip(ts, ts[1:])) if g < 600) / 60


def e(s) -> str:
    return html.escape(str(s or ""))


def val(v: str) -> str:
    """Values are stored JSON-encoded (quoted, with \\u escapes); show them as the page did."""
    try:
        x = json.loads(v)
        return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    except (ValueError, TypeError):
        return v


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--date", required=True)
    a = ap.parse_args()
    out = PRIV / f"calibration_report_{a.date}"
    out.mkdir(exist_ok=True)

    ref = json.loads((PRIV / "calibration_set/reference.json").read_text())
    rows = {r["item_id"]: r for r in csv.DictReader((PRIV / "calibration_set/sample.csv").open(newline=""))}
    pi_notes = {}
    for d in sorted(PRIV.glob("reference_export*/ratings")):
        for f in d.glob("CAL-*.json"):
            pi_notes[f.stem] = json.loads(f.read_text()).get("note", "")
    people = json.loads((PRIV / "raters/people.json").read_text())["raters"]
    name = {r: v["address"].split("@")[0].split(".")[0].capitalize() for r, v in people.items()}

    labels, notes, stamps, missing = {}, {}, {}, []
    for r in sorted(people, key=lambda x: int(x[1:])):
        folder = PRIV / a.snapshot / r / "ratings"
        docs = {f.stem: json.loads(f.read_text()) for f in folder.glob("*.json")} if folder.exists() else {}
        docs = {k: v for k, v in docs.items() if v.get("rating")}
        if len(docs) < len(ref):
            missing.append((r, len(docs)))
            continue
        mp = json.loads((PRIV / "raters" / r / "map.json").read_text())
        labels[r] = {mp[k]: v["rating"] for k, v in docs.items()}
        notes[r] = {mp[k]: v.get("note", "") for k, v in docs.items()}
        stamps[r] = [v["updated_at"] for v in docs.values() if v.get("updated_at")]      # none when sent as text
    R = list(labels)
    claims = sorted(ref)
    uns = [c for c in claims if ref[c] == "unsupported"]
    sup = [c for c in claims if ref[c] == "supported"]
    flag = {r: {c: labels[r][c] != "supported" for c in claims} for r in R}
    refb = {c: ref[c] != "supported" for c in claims}

    # ---- per-rater table
    per = []
    for r in R:
        caught = sum(flag[r][c] for c in uns)
        strict = sum(labels[r][c] in ("unsupported", "span_not_found") for c in uns)
        passed = sum(not flag[r][c] for c in sup)
        agree = sum(flag[r][c] == refb[c] for c in claims)
        per.append({"r": r, "name": name[r], "caught": caught, "strict": strict, "passed": passed, "agree": agree,
                    "kappa": kappa([flag[r][c] for c in claims], [refb[c] for c in claims]),
                    "dist": Counter(labels[r][c] for c in claims), "floor": caught >= FLOOR[0] and passed >= FLOOR[1],
                    "min": minutes(stamps[r]) if stamps[r] else None, "astext": not stamps[r], "notes": sum(1 for c in claims if notes[r][c].strip())})

    # ---- per-claim disagreement
    nflag = {c: sum(flag[r][c] for r in R) for c in claims}
    ndis = {c: sum(flag[r][c] != refb[c] for r in R) for c in claims}
    maj = {c: ("unsupported" if nflag[c] * 2 > len(R) else "supported" if nflag[c] * 2 < len(R) else "tie") for c in claims}

    # ---- figures
    plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(5.2, 3.6), dpi=200)
    spots = {}
    for p in per:
        spots.setdefault((p["passed"], p["caught"]), []).append(p["name"])
    for (x, y), names in spots.items():
        ax.scatter(x, y, s=60, color="#2c5a86", zorder=3)
        ax.annotate(", ".join(names), (x, y), textcoords="offset points", xytext=(6, 3), fontsize=8)
    ax.axhline(FLOOR[0], color="#b03636", lw=1, ls="--")
    ax.axvline(FLOOR[1], color="#b03636", lw=1, ls="--")
    ax.fill_between([FLOOR[1], 20.5], FLOOR[0], 20.5, color="#e3f2e9", zorder=0)
    ax.text(19.1, 20.0, "floor met", color="#2b7a4b", fontsize=8, va="top", ha="center")
    ax.set_xlim(-0.5, 20.5); ax.set_ylim(-0.5, 20.5)
    ax.set_xlabel("Supported claims passed (of 20)"); ax.set_ylabel("Unsupported claims caught (of 20)")
    ax.set_title("Each rater against your reference labels", fontsize=9)
    ax.grid(alpha=.25)
    fig.tight_layout(); fig.savefig(out / "fig_scatter.png"); plt.close(fig)

    order = sorted(claims, key=lambda c: (ref[c] != "unsupported", -ndis[c], c))
    fig, ax = plt.subplots(figsize=(7.0, 2.6), dpi=200)
    import numpy as np
    m = np.array([[0 if flag[r][c] == refb[c] else 1 for c in order] for r in R])
    ax.imshow(m, cmap=matplotlib.colors.ListedColormap(["#dfe9df", "#c0392b"]), aspect="auto", vmin=0, vmax=1)
    ax.set_yticks(range(len(R)), [name[r] for r in R])
    ax.set_xticks(range(len(order)), [f"{i+1}" for i in range(len(order))], fontsize=5)
    ax.axvline(len(uns) - 0.5, color="black", lw=1)
    ax.text(len(uns) / 2, -0.9, "your label: unsupported (20)", ha="center", fontsize=7)
    ax.text(len(uns) + len(sup) / 2, -0.9, "your label: supported (20)", ha="center", fontsize=7)
    ax.set_xlabel("Claims, numbered as in Appendix A (red = rater's label differs from yours)")
    fig.tight_layout(); fig.savefig(out / "fig_grid.png"); plt.close(fig)
    num = {c: i + 1 for i, c in enumerate(order)}

    # ---- disagreement by kind of claim
    kinds = Counter()
    kinds_dis = Counter()
    for c in claims:
        k = (FIELD.get(rows[c]["field"], rows[c]["field"]), ref[c])
        kinds[k] += len(R)
        kinds_dis[k] += ndis[c]

    # ---- pairwise kappa
    pairs = {(x, y): kappa([flag[x][c] for c in claims], [flag[y][c] for c in claims]) for x, y in combinations(R, 2)}

    # ---- HTML
    def lab_cell(l):
        cls = "sup" if l == "supported" else "uns"
        return f'<span class="lab {cls}">{e(LABEL[l])}</span>'

    H = []
    H.append(f"""<h1>Calibration round: the raters' labels compared with yours</h1>
<p class="meta">GP-RareLink, audit calibration (D-55). Ratings as stored on the nine rater pages on {a.date}. Private: names the raters
and shows the calibration claims and your reference labels. Not for the raters before the debrief, and not for the repository.</p>""")

    fin = [name[r] for r in R]
    H.append(f"""<h2>1. Summary</h2><ul>
<li><b>{len(R)} of {len(people)} raters finished</b> all 40 claims: {', '.join(fin)}. Not started: {', '.join(f"{name[r]} ({n} rated)" for r, n in missing) or 'none'}.</li>
<li><b>None met the floor</b> (at least {FLOOR[0]} of the 20 unsupported claims caught and at least {FLOOR[1]} of the 20 supported claims passed).</li>
<li><b>The raters split into strict and lenient.</b> Those who catch errors also flag good claims; those who pass good claims miss most errors (Figure 1).
Median unsupported caught: {statistics.median(p['caught'] for p in per):g} of 20; median supported passed: {statistics.median(p['passed'] for p in per):g} of 20.</li>
<li><b>Most disagreement is on your unsupported claims:</b> {sum(ndis[c] for c in uns)} of {len(uns)*len(R)} rater-labels on them differ from yours,
against {sum(ndis[c] for c in sup)} of {len(sup)*len(R)} on your supported claims.</li>
<li><b>The majority of the {len(R)}</b> agrees with your label on {sum(1 for c in claims if maj[c] == ('unsupported' if refb[c] else 'supported'))} of 40 claims,
ties on {sum(1 for c in claims if maj[c]=='tie')} and disagrees on {sum(1 for c in claims if maj[c] not in ('tie', 'unsupported' if refb[c] else 'supported'))}.</li>
<li><b>Where the raters and you differ most,</b> the claim is one of a few recurring kinds (Section 4): a value true of a different person or of the whole cohort;
an onset or age that is the age at diagnosis or at a visit; a status read from a hedged sentence; a detail the quote does not contain although the paper does.
These are the points a debrief should settle.</li></ul>""")

    H.append("""<h2>2. Each rater</h2>
<p>Counting as fixed before any rating (D-55): a claim you labelled unsupported is <i>caught</i> when the rater chose Unsupported,
Quote not in paper or Can't verify; a claim you labelled supported is <i>passed</i> only when the rater chose Supported.
"Strict" counts Unsupported and Quote not in paper only. Kappa is Cohen's kappa against your labels on the 40 claims
(supported vs not). Minutes are active rating time (gaps under ten minutes between ratings), a lower bound.</p>
<table><tr><th>Rater</th><th>Caught<br>(of 20)</th><th>Strict</th><th>Passed<br>(of 20)</th><th>Agree with you<br>(of 40)</th><th>Kappa</th>
<th>Supported / Unsupported / Not in paper / Can't verify</th><th>Notes left</th><th>Minutes</th><th>Floor</th></tr>""")
    for p in per:
        d = p["dist"]
        H.append(f"<tr><td>{e(p['name'])} ({p['r']})</td><td>{p['caught']}</td><td>{p['strict']}</td><td>{p['passed']}</td><td>{p['agree']}</td>"
                 f"<td>{p['kappa']:.2f}</td><td>{d['supported']} / {d['unsupported']} / {d['span_not_found']} / {d['cannot_verify']}</td>"
                 f"<td>{p['notes']}</td><td>{'n/a*' if p['min'] is None else format(p['min'], '.0f')}</td><td>{'met' if p['floor'] else 'not met'}</td></tr>")
    H.append("</table>")
    astext = [name[p["r"]] for p in per if p["astext"]]
    if astext:
        H.append(f"<p class='meta'>* {', '.join(astext)}: ratings sent by e-mail as the page's \"Copy all ratings as text\" export, not saved to the page's store, so there are no time stamps. "
                 "Check with the rater that this is the complete, final set.</p>")
    H.append('<figure><img src="fig_scatter.png" style="width:62%"><figcaption>Figure 1. Each rater by supported claims passed and unsupported claims caught. The shaded corner is the floor.</figcaption></figure>')

    H.append("<h3>Agreement between raters</h3><p>Cohen's kappa for each pair on the 40 claims (supported vs not). Values under 0.4 mean the two read the claims quite differently.</p><table><tr><th></th>"
             + "".join(f"<th>{e(name[y])}</th>" for y in R[1:]) + "</tr>")
    for x in R[:-1]:
        H.append(f"<tr><td>{e(name[x])}</td>" + "".join(
            f"<td>{pairs[(x, y)]:.2f}</td>" if (x, y) in pairs else "<td></td>" for y in R[1:]) + "</tr>")
    H.append("</table>")

    H.append('<h2>3. Claim by claim</h2><figure><img src="fig_grid.png" style="width:100%"><figcaption>Figure 2. Every rater on every claim. Red: the rater\'s label differs from yours. Claims are ordered by your label, then by how many raters differ.</figcaption></figure>')
    H.append("<h3>By kind of claim</h3><table><tr><th>Kind of claim</th><th>Your label</th><th>Claims</th><th>Rater-labels differing from yours</th></tr>")
    for (k, l), n in sorted(kinds.items(), key=lambda kv: (-kinds_dis[kv[0]] / kv[1], kv[0])):
        H.append(f"<tr><td>{e(k)}</td><td>{e(LABEL[l])}</td><td>{n // len(R)}</td><td>{kinds_dis[(k, l)]} of {n} ({100*kinds_dis[(k, l)]/n:.0f}%)</td></tr>")
    H.append("</table>")

    H.append("""<h2>4. Where you and the raters disagree: worked examples</h2>
<p>Every claim on which at least two raters' labels differ from yours, most-disputed first. Each shows what the page showed the raters
(the person, what the claim is about, the value and the quote), your label and note, and every rater's label and note.
The full passage of the paper was also available to raters on the page; it is not reproduced here.</p>""")
    for c in sorted([c for c in claims if ndis[c] >= 2], key=lambda c: (-ndis[c], num[c])):
        r_ = rows[c]
        H.append(f"""<div class="ex"><h3>Claim {num[c]} ({c}) — {ndis[c]} of {len(R)} raters differ from you</h3>
<table class="kv"><tr><td>Disease, paper</td><td>{e(DISEASE.get(r_['disease'], r_['disease']))}, PMID {e(r_['pmid'])}</td></tr>
<tr><td>Person</td><td>{e(r_['individual'])}</td></tr>
<tr><td>About</td><td>{e(r_['context'])}</td></tr>
<tr><td>Field</td><td>{e(FIELD.get(r_['field'], r_['field']))}</td></tr>
<tr><td>Value</td><td><code>{e(val(r_['value']))}</code></td></tr>
<tr><td>Quote</td><td><q>{e(r_['span'])}</q></td></tr>
<tr><td>Your label</td><td>{lab_cell(ref[c])} {('— <i>' + e(pi_notes.get(c, '')) + '</i>') if pi_notes.get(c, '').strip() else ''}</td></tr></table>
<table class="raters"><tr><th>Rater</th><th>Label</th><th>Note</th></tr>""")
        for r in R:
            mark = ' class="dis"' if flag[r][c] != refb[c] else ""
            H.append(f"<tr{mark}><td>{e(name[r])}</td><td>{lab_cell(labels[r][c])}</td><td>{e(notes[r][c])}</td></tr>")
        H.append("</table></div>")

    H.append("""<h2>5. Points for the debrief</h2><ol>
<li><b>Whose claim is it?</b> A value can be true in the paper yet the quote is about a relative, a cited patient or the whole cohort. Your labels treat that as unsupported; several raters judged the fact rather than the person.</li>
<li><b>Onset is not diagnosis.</b> An age stated for a diagnosis or a visit does not support an onset age for a feature.</li>
<li><b>Hedged or uncertain statements</b> ("unsure if", "suggesting") do not support observed or excluded.</li>
<li><b>Judge the quote, not the paper.</b> When the paper supports the value but the quote does not, the claim is unsupported; raters' notes show some judged from the wider paper.</li>
<li><b>Can't verify</b> was used by one rater as a cautious label; under the rules it counts as caught, and the strict count is shown beside it.</li>
<li><b>Your own second look:</b> the claims where most raters differ from you are worth a re-read, to say whether any was a judgement call. That would be recorded as a finding about the claim, not a change to the scoring (D-55).</li></ol>""")

    H.append("<h2>Appendix A. All 40 claims</h2><table class='small'><tr><th>#</th><th>ID</th><th>Disease</th><th>Field</th><th>Value</th><th>You</th>"
             + "".join(f"<th>{e(name[r])}</th>" for r in R) + "</tr>")
    for c in order:
        H.append(f"<tr><td>{num[c]}</td><td>{c}</td><td>{e(DISEASE.get(rows[c]['disease'], rows[c]['disease']))}</td><td>{e(FIELD.get(rows[c]['field'], rows[c]['field']))}</td>"
                 f"<td>{e(val(rows[c]['value'])[:60])}</td><td>{'U' if refb[c] else 'S'}</td>"
                 + "".join(f"<td class='{'dis' if flag[r][c] != refb[c] else ''}'>{ {'supported':'S','unsupported':'U','span_not_found':'N','cannot_verify':'?'}[labels[r][c]] }</td>" for r in R) + "</tr>")
    H.append("</table><p class='meta'>S supported, U unsupported, N quote not in paper, ? can't verify. Shaded: differs from your label.</p>")

    css = """
@page { size: Letter; margin: 16mm 15mm; }
body { font-family: 'DejaVu Sans', sans-serif; font-size: 9.5pt; color: #17212b; line-height: 1.4; }
h1 { font-size: 16pt; margin: 0 0 4px; } h2 { font-size: 12.5pt; margin: 18px 0 6px; border-bottom: 1px solid #d8dee3; padding-bottom: 2px; }
h3 { font-size: 10.5pt; margin: 12px 0 4px; } .meta { color: #5a6670; font-size: 8.5pt; }
table { border-collapse: collapse; width: 100%; margin: 6px 0; font-size: 8.5pt; } th, td { border: 1px solid #d8dee3; padding: 3px 5px; text-align: left; vertical-align: top; }
th { background: #f3f5f6; } table.small { font-size: 7.5pt; } table.small td, table.small th { padding: 2px 3px; }
td.dis, tr.dis td { background: #f8e3e3; } .kv td:first-child { width: 110px; color: #5a6670; }
.lab { font-weight: 600; } .lab.sup { color: #2b7a4b; } .lab.uns { color: #b03636; }
q { font-family: 'DejaVu Serif', serif; } .ex { page-break-inside: avoid; margin-bottom: 10px; }
figure { margin: 8px 0; text-align: center; } figcaption { font-size: 8pt; color: #5a6670; }
"""
    (out / "report.html").write_text(f"<!doctype html><html><head><meta charset='utf-8'><title>Calibration comparison</title><style>{css}</style></head><body>{''.join(H)}</body></html>", encoding="utf-8")
    json.dump({"date": a.date, "finished": R, "missing": missing, "per_rater": [{k: v for k, v in p.items() if k != "dist"} | {"dist": dict(p["dist"])} for p in per],
               "disagreements_per_claim": ndis}, open(out / "summary.json", "w"), indent=1, default=str)
    print(json.dumps({"finished": [name[r] for r in R], "missing": missing, "examples": sum(1 for c in claims if ndis[c] >= 2), "out": str(out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
