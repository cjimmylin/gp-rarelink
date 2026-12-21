"""Private PDF report: the calibration raters' labels compared with the reference labels and with one another (D-55).

Reads only the private folder (adjudication/calibration/private/, git-ignored): the calibration set
(calibration_set/sample.csv, reference.json), the reference page's store export (<snapshot>/REF/ratings/,
for the notes beside the reference labels), each rater's exported page store (<snapshot>/R<n>/ratings/)
and the page-number mappings (raters/R<n>/map.json). Writes the report to the same private folder. The
report shows the calibration claims and their answers, so it is never committed or published. This
script holds no data and may be committed.

  python3 -I analysis/assessment_plan/calibration_report.py --snapshot snapshots_2026-12-15 --date 2026-12-15 --codes-only
  (under `uv run python` when matplotlib is not on the system Python)

Raters are shown by code (R1, R2, ...). Without --codes-only, and only if private/raters/people.json
exists, the first name from it is added beside the code. A rater whose export has no `updated_at` stamps
is marked as having sent the ratings as text (the page's "Copy all ratings as text" export).

How a rating counts is fixed in DECISIONS.md (D-55) and in calibration_score.py: against a reference
label of unsupported, a rating is CAUGHT when it is Unsupported, Quote not in paper or Can't verify;
against a reference label of supported, it is PASSED only when it is Supported. Agreement and kappa
use the same two sides (supported vs not supported). The floor applies only to raters who rated all 40.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import json
import statistics
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PRIV = Path("adjudication/calibration/private")
DISEASE = {"ha20": "A20 haploinsufficiency", "ssadh": "SSADH deficiency", "tangier": "Tangier disease",
           "lad1": "LAD-I", "axd": "Alexander disease", "danon": "Danon disease"}
LABEL = {"supported": "Supported", "unsupported": "Unsupported", "span_not_found": "Quote not in paper",
         "cannot_verify": "Can't verify", None: "not rated", "": "not rated"}
SHORT = {"supported": "S", "unsupported": "U", "span_not_found": "N", "cannot_verify": "?", None: "·", "": "·"}
OPTIONS = ["supported", "unsupported", "span_not_found", "cannot_verify"]
FLOOR = (15, 18)


def kind_name(field: str) -> str:
    """The field label as the page showed it, tidied for a heading."""
    f = field.strip()
    return f[:1].upper() + f[1:]


def kappa(a: list[bool], b: list[bool]) -> float | None:
    n = len(a)
    if not n:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


def fk(x: float | None) -> str:
    return "n/a" if x is None else f"{x:.2f}"


def active_minutes(stamps: list[str]) -> float:
    """Sum of gaps under ten minutes between consecutive ratings: active rating time, a lower bound."""
    ts = sorted(dt.datetime.fromisoformat(s.replace("Z", "+00:00")) for s in stamps)
    return sum(g for g in ((b - a).total_seconds() for a, b in zip(ts, ts[1:])) if g < 600) / 60


def e(s) -> str:
    return html.escape(str(s if s is not None else ""))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True, help="folder under the private folder with REF/ and R<n>/ store exports")
    ap.add_argument("--date", required=True)
    ap.add_argument("--codes-only", action="store_true", help="show raters by code only (never read people.json)")
    a = ap.parse_args()
    out = PRIV / f"calibration_report_{a.date}"
    out.mkdir(exist_ok=True)
    snap = PRIV / a.snapshot

    ref = json.loads((PRIV / "calibration_set/reference.json").read_text())
    rows = {r["item_id"]: r for r in csv.DictReader((PRIV / "calibration_set/sample.csv").open(newline=""))}
    ref_notes = {f.stem: json.loads(f.read_text()).get("note", "") for f in (snap / "REF" / "ratings").glob("CAL-*.json")}
    ref_stamp = sorted(json.loads(f.read_text()).get("updated_at", "") for f in (snap / "REF" / "ratings").glob("CAL-*.json") if f.stem in ref)

    all_r = sorted((p.parent.name for p in (PRIV / "raters").glob("R*/map.json")), key=lambda r: int(r[1:]))
    name = {r: r for r in all_r}
    people = PRIV / "raters/people.json"
    if not a.codes_only and people.exists():
        ppl = json.loads(people.read_text())["raters"]
        name = {r: f"{r} ({ppl[r]['address'].split('@')[0].split('.')[0].capitalize()})" if r in ppl else r for r in all_r}

    claims = sorted(ref)
    uns = [c for c in claims if ref[c] == "unsupported"]
    sup = [c for c in claims if ref[c] == "supported"]
    refb = {c: ref[c] != "supported" for c in claims}

    labels, notes, stamps, rated, source = {}, {}, {}, {}, {}
    for r in all_r:
        folder = snap / r / "ratings"
        docs = {f.stem: json.loads(f.read_text()) for f in folder.glob("*.json")} if folder.exists() else {}
        docs = {k: v for k, v in docs.items() if v.get("rating")}
        mp = json.loads((PRIV / "raters" / r / "map.json").read_text())
        labels[r] = {mp[k]: v["rating"] for k, v in docs.items()}
        notes[r] = {mp[k]: (v.get("note") or "").strip() for k, v in docs.items()}
        stamps[r] = [v["updated_at"] for v in docs.values() if v.get("updated_at")]
        rated[r] = len(docs)
        source[r] = "none" if not docs else ("page store" if stamps[r] else "text export (e-mail)")
    R = [r for r in all_r if rated[r] == len(claims)]          # finished: every claim rated
    part = [r for r in all_r if 0 < rated[r] < len(claims)]
    none = [r for r in all_r if rated[r] == 0]
    shown = R + part                                            # raters with any rating
    flag = {r: {c: labels[r][c] != "supported" for c in claims if c in labels[r]} for r in shown}

    # ---- per-rater rows
    per = []
    for r in all_r:
        lab = labels[r]
        caught = sum(lab.get(c) in ("unsupported", "span_not_found", "cannot_verify") for c in uns)
        strict = sum(lab.get(c) in ("unsupported", "span_not_found") for c in uns)
        passed = sum(lab.get(c) == "supported" for c in sup)
        both = [c for c in claims if c in lab]
        dist = Counter(lab[c] for c in both)
        top_share = max(dist.values()) / len(both) if both else None
        mins = active_minutes(stamps[r]) if len(stamps[r]) > 1 else None
        per.append({"r": r, "rated": rated[r], "caught": caught, "strict": strict, "passed": passed,
                    "agree": sum((lab[c] != "supported") == refb[c] for c in both),
                    "kappa": kappa([lab[c] != "supported" for c in both], [refb[c] for c in both]) if both else None,
                    "dist": dist, "top_share": top_share, "finished": r in R,
                    "floor": (caught >= FLOOR[0] and passed >= FLOOR[1]) if r in R else None,
                    "min": mins, "min_per_claim": (mins / rated[r]) if mins is not None and rated[r] else None,
                    "first": min(stamps[r]) if stamps[r] else None, "last": max(stamps[r]) if stamps[r] else None,
                    "source": source[r], "notes": sum(1 for c in both if notes[r].get(c))})
    P = {p["r"]: p for p in per}

    # ---- per-claim
    ndis = {c: sum(flag[r][c] != refb[c] for r in R) for c in claims}
    nflag = {c: sum(flag[r][c] for r in R) for c in claims}
    maj = {c: ("unsupported" if nflag[c] * 2 > len(R) else "supported" if nflag[c] * 2 < len(R) else "tie") for c in claims}
    refside = {c: "unsupported" if refb[c] else "supported" for c in claims}
    agree_maj = sum(1 for c in claims if maj[c] == refside[c])
    ties = sum(1 for c in claims if maj[c] == "tie")
    pairs = {(x, y): (sum(flag[x][c] == flag[y][c] for c in claims), kappa([flag[x][c] for c in claims], [flag[y][c] for c in claims]))
             for x, y in combinations(R, 2)}
    exact = {(x, y): sum(labels[x][c] == labels[y][c] for c in claims) for x, y in combinations(R, 2)}
    met = [p["r"] for p in per if p["floor"]]

    # ---- figures
    plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(5.2, 3.6), dpi=200)
    spots = defaultdict(list)
    for p in per:
        if p["finished"]:
            spots[(p["passed"], p["caught"])].append(p["r"])
    for (x, y), rs in spots.items():
        ax.scatter(x, y, s=60, color="#2c5a86", zorder=3)
        ax.annotate(", ".join(rs), (x, y), textcoords="offset points", xytext=(6, 3), fontsize=8)
    ax.axhline(FLOOR[0], color="#b03636", lw=1, ls="--")
    ax.axvline(FLOOR[1], color="#b03636", lw=1, ls="--")
    ax.fill_between([FLOOR[1], 20.5], FLOOR[0], 20.5, color="#e3f2e9", zorder=0)
    ax.text(19.2, 20.0, "floor met", color="#2b7a4b", fontsize=8, va="top", ha="center")
    ax.set_xlim(-0.5, 20.5); ax.set_ylim(-0.5, 20.5)
    ax.set_xlabel("Supported claims passed (of 20)"); ax.set_ylabel("Unsupported claims caught (of 20)")
    ax.set_title("Each finished rater against the reference labels", fontsize=9)
    ax.grid(alpha=.25)
    fig.tight_layout(); fig.savefig(out / "fig_scatter.png"); plt.close(fig)

    order = sorted(claims, key=lambda c: (ref[c] != "unsupported", -ndis[c], c))
    num = {c: i + 1 for i, c in enumerate(order)}
    import numpy as np
    cmap = matplotlib.colors.ListedColormap(["#dfe9df", "#c0392b", "#ffffff"])
    m = np.array([[2 if c not in labels[r] else (0 if (labels[r][c] != "supported") == refb[c] else 1) for c in order] for r in all_r])
    fig, ax = plt.subplots(figsize=(7.2, 0.35 * len(all_r) + 1.2), dpi=200)
    ax.imshow(m, cmap=cmap, aspect="auto", vmin=0, vmax=2)
    for i, r in enumerate(all_r):
        for j, c in enumerate(order):
            if c in labels[r]:
                ax.text(j, i, SHORT[labels[r][c]], ha="center", va="center", fontsize=4.5, color="#17212b" if m[i, j] == 0 else "white")
    ax.set_yticks(range(len(all_r)), all_r)
    ax.set_xticks(range(len(order)), [str(i + 1) for i in range(len(order))], fontsize=5)
    ax.axvline(len(uns) - 0.5, color="black", lw=1)
    ax.set_title(f"Left: reference label unsupported ({len(uns)})   |   Right: reference label supported ({len(sup)})", fontsize=7)
    ax.set_xlabel("Claims, numbered as in Appendix A. Red: differs from the reference label. Blank row: not rated.", fontsize=7)
    fig.tight_layout(); fig.savefig(out / "fig_grid.png"); plt.close(fig)

    # ---- HTML
    def lab_cell(l):
        cls = "sup" if l == "supported" else ("none" if not l else "uns")
        return f'<span class="lab {cls}">{e(LABEL.get(l, l))}</span>'

    H = []
    H.append(f"""<h1>Calibration round: raters compared with the reference labels and with one another</h1>
<p class="meta">GP-RareLink, audit calibration (D-55). Ratings as stored on the rater pages, read on {e(a.date)}. Raters are shown by code only.
Private: shows the calibration claims, the reference labels and every rater's answers. Not for the raters before the group review, and not for the repository.</p>""")

    # lead
    med_c = statistics.median(P[r]["caught"] for r in R) if R else None
    med_p = statistics.median(P[r]["passed"] for r in R) if R else None
    best_c = max(R, key=lambda r: P[r]["caught"]) if R else None
    uniform = [r for r in R if P[r]["top_share"] is not None and P[r]["top_share"] >= 0.9]
    H.append(f"""<div class="lead"><p><b>Main finding.</b> {len(met)} of the {len(R)} raters who rated all 40 claims meet the floor
(at least {FLOOR[0]} of 20 unsupported claims caught and at least {FLOOR[1]} of 20 supported claims passed).
The shortfall is on the unsupported side: the median rater caught {med_c:g} of 20 errors while passing {med_p:g} of 20 good claims.
{'No rater reached both thresholds; t' if not met else 'T'}he rater who caught the most ({e(best_c)}, {P[best_c]['caught']} of 20) passed {P[best_c]['passed']} of 20.
{len(none)} of {len(all_r)} raters ({', '.join(none) or 'none'}) have no rating in their page's store.</p>
<p>The finished raters' majority agrees with the reference label on {agree_maj} of 40 claims, ties on {ties} and differs on {len(claims) - agree_maj - ties};
every one of those differences is a claim the reference labels call unsupported and most raters passed{'' if all(refb[c] for c in claims if maj[c] not in ('tie', refside[c])) else ' (or the reverse; see Section 5)'}.
These results are preliminary (Section 7).</p></div>""")

    # per-rater table
    H.append(f"""<h2>1. Each rater</h2>
<p>Counting as fixed before any rating (D-55). <i>Caught</i>: a claim the reference labels call unsupported, rated Unsupported, Quote not in paper or Can't verify.
<i>Strict</i>: the same with Unsupported or Quote not in paper only. <i>Passed</i>: a claim the reference labels call supported, rated Supported.
Kappa is Cohen's kappa against the reference labels on the claims rated (supported vs not). Minutes per claim are active rating time
(gaps under ten minutes between saves) divided by claims rated; a lower bound, since a save stamps only the last change.</p>
<table><tr><th>Rater</th><th>Rated<br>(of 40)</th><th>Source</th><th>Caught<br>(of 20)</th><th>Strict</th><th>Passed<br>(of 20)</th><th>Floor<br>(15 and 18)</th>
<th>Supported / Unsupported / Not in paper / Can't verify<br>(share of answers)</th><th>Agree with ref.<br>(of rated)</th><th>Kappa vs ref.</th><th>Min per claim</th><th>Notes</th></tr>""")
    for p in per:
        d, n = p["dist"], p["rated"]
        share = " / ".join(f"{100 * d[o] / n:.0f}%" for o in OPTIONS) if n else "–"
        floor = "met" if p["floor"] else ("not met" if p["floor"] is False else "not applied")
        H.append(f"<tr><td><b>{e(name[p['r']])}</b></td><td>{n}</td><td>{e(p['source'])}</td><td>{p['caught'] if n else '–'}</td><td>{p['strict'] if n else '–'}</td>"
                 f"<td>{p['passed'] if n else '–'}</td><td>{floor}</td><td>{share}</td><td>{p['agree'] if n else '–'}</td><td>{fk(p['kappa'])}</td>"
                 f"<td>{'n/a' if p['min_per_claim'] is None else format(p['min_per_claim'], '.2f')}</td><td>{p['notes'] if n else '–'}</td></tr>")
    H.append("</table>")
    H.append("<p class='meta'>Answer counts (S / U / N / ?): " + "; ".join(
        f"{p['r']} {p['dist']['supported']}/{p['dist']['unsupported']}/{p['dist']['span_not_found']}/{p['dist']['cannot_verify']}" for p in per if p["rated"]) + ".</p>")
    H.append("<p class='meta'>Time stamps (UTC, first and last save): " + "; ".join(
        f"{p['r']} {p['first'][:16].replace('T', ' ')} to {p['last'][:16].replace('T', ' ')}" for p in per if p["first"])
        + ". " + "; ".join(f"{p['r']}: no time stamps (ratings received as text)" for p in per if p["rated"] and not p["first"]) + ".</p>")
    if ref_stamp:
        H.append(f"<p class='meta'>Reference labels on these 40 claims: 20 supported, 20 unsupported, labelled by one person (the PI) between {ref_stamp[0][:10]} and {ref_stamp[-1][:10]}.</p>")
    H.append('<figure><img src="fig_scatter.png" style="width:60%"><figcaption>Figure 1. Each finished rater by supported claims passed and unsupported claims caught. The shaded corner is the floor.</figcaption></figure>')

    # pairwise
    H.append("<h2>2. Agreement between raters</h2><p>Finished raters only, on all 40 claims, supported vs not. Upper right: raw agreement (claims of 40, %); lower left: Cohen's kappa. "
             "Exact agreement on the four answer options is in the last table.</p><table class='pair'><tr><th></th>" + "".join(f"<th>{y}</th>" for y in R) + "</tr>")
    for x in R:
        cells = []
        for y in R:
            if x == y:
                cells.append("<td class='diag'>–</td>")
            elif (x, y) in pairs:
                n_, _ = pairs[(x, y)]
                cells.append(f"<td>{n_} ({100 * n_ / len(claims):.0f}%)</td>")
            else:
                _, k = pairs[(y, x)]
                cells.append(f"<td class='kap'>{fk(k)}</td>")
        H.append(f"<tr><th>{x}</th>{''.join(cells)}</tr>")
    H.append("</table>")
    kv = [k for _, k in pairs.values() if k is not None]
    if kv:
        H.append(f"<p class='meta'>Pairwise kappa: median {statistics.median(kv):.2f}, range {min(kv):.2f} to {max(kv):.2f}. Kappa can be low even with high raw agreement when one rater gives nearly one answer throughout.</p>")
    H.append("<table class='pair'><tr><th>Exact (4 options)</th>" + "".join(f"<th>{y}</th>" for y in R) + "</tr>")
    for x in R:
        H.append(f"<tr><th>{x}</th>" + "".join("<td class='diag'>–</td>" if x == y else f"<td>{exact[(x, y) if (x, y) in exact else (y, x)]}</td>" for y in R) + "</tr>")
    H.append("</table>")

    # grid
    H.append('<h2>3. Claim by claim</h2><figure><img src="fig_grid.png" style="width:100%"><figcaption>Figure 2. Every rater on every claim (S supported, U unsupported, N quote not in paper, ? can\'t verify). Claims are ordered by reference label, then by how many finished raters differ.</figcaption></figure>')
    kinds = defaultdict(list)
    for c in claims:
        kinds[kind_name(rows[c]["field"])].append(c)
    H.append("<h3>By kind of claim</h3><table><tr><th>Kind of claim (field on the page)</th><th>Claims (ref. unsupported / supported)</th><th>Finished-rater labels differing from the reference</th></tr>")
    for k, cs in sorted(kinds.items(), key=lambda kv: (-sum(ndis[c] for c in kv[1]) / (len(kv[1]) * max(len(R), 1)), kv[0])):
        tot = len(cs) * len(R)
        dis = sum(ndis[c] for c in cs)
        H.append(f"<tr><td>{e(k)}</td><td>{len(cs)} ({sum(refb[c] for c in cs)} / {sum(not refb[c] for c in cs)})</td><td>{dis} of {tot} ({100 * dis / tot:.0f}%)</td></tr>")
    H.append("</table>")

    # cases
    H.append(f"""<h2>4. Disagreements, case by case</h2>
<p>Every claim on which at least one finished rater's label differs from the reference label, grouped by kind of claim and, within a kind,
most-disputed first. Each shows what the page showed the raters (person, what the claim is about, the value and the quote), the reference
label and note, and every rater's label and note. Highlighted rows differ from the reference. The paper passage was also on the page; it is not reproduced here.</p>""")
    for k, cs in sorted(kinds.items(), key=lambda kv: -sum(ndis[c] for c in kv[1])):
        cs = sorted([c for c in cs if ndis[c] >= 1], key=lambda c: (-ndis[c], num[c]))
        if not cs:
            continue
        H.append(f"<h3 class='kind'>{e(k)}</h3>")
        for c in cs:
            r_ = rows[c]
            quotes = [q for q in r_["span"].split(" || ") if q.strip()]
            H.append(f"""<div class="ex"><h4>Claim {num[c]} ({c}): {ndis[c]} of {len(R)} finished raters differ from the reference</h4>
<table class="kv"><tr><td>Disease, paper</td><td>{e(DISEASE.get(r_['disease'], r_['disease']))}, PMID {e(r_['pmid'])}</td></tr>
<tr><td>Person</td><td>{e(r_['individual'])}</td></tr>
<tr><td>About</td><td>{e(r_['about_kind'])}{': ' + e(r_['context']) if r_['context'] else ''}</td></tr>
<tr><td>Field</td><td>{e(r_['field'])}</td></tr>
<tr><td>Value</td><td><code>{e(r_['value'])}</code></td></tr>
<tr><td>Quote</td><td>{'<br>'.join('<q>' + e(q) + '</q>' for q in quotes)}</td></tr>
<tr><td>Reference label</td><td>{lab_cell(ref[c])}{(' — <i>' + e(ref_notes.get(c, '')) + '</i>') if ref_notes.get(c, '').strip() else ' <span class="meta">(no note)</span>'}</td></tr></table>
<table class="raters"><tr><th>Rater</th><th>Label</th><th>Note</th></tr>""")
            for r in shown:
                l = labels[r].get(c)
                mark = ' class="dis"' if l and (l != "supported") != refb[c] else ""
                H.append(f"<tr{mark}><td>{e(name[r])}</td><td>{lab_cell(l)}</td><td>{e(notes[r].get(c, ''))}</td></tr>")
            H.append("</table></div>")

    # questions
    relabel = sorted([c for c in claims if maj[c] not in ("tie", refside[c])], key=lambda c: (-ndis[c], num[c]))
    split = sorted([c for c in claims if c not in relabel and len(R) and 0.3 <= ndis[c] / len(R) <= 0.7], key=lambda c: (-ndis[c], num[c]))
    H.append("<h2>5. Questions for the group review</h2><p>Drafted from the counts for discussion; none is a ruling. The floor and the scoring stay as fixed (D-55): "
             "a change of mind about a claim is recorded as a finding about that claim, not as a change to the scores.</p>")
    H.append("<h3>Claims to re-check or re-label</h3><p>The majority of finished raters differs from the reference label:</p><ul>")
    for c in relabel:
        H.append(f"<li>Claim {num[c]} ({c}, {e(kind_name(rows[c]['field']))}, value <code>{e(rows[c]['value'][:60])}</code>): reference {e(LABEL[ref[c]])}; "
                 f"{ndis[c]} of {len(R)} differ. Is the reference label right, and if so, which rule on the page settles it?</li>")
    H.append("</ul>" if relabel else "<li>None.</li></ul>")
    H.append("<h3>Claims to drop or rewrite</h3><p>Finished raters split between 30% and 70% against the reference label; the claim may be ambiguous as shown:</p><ul>")
    for c in split:
        H.append(f"<li>Claim {num[c]} ({c}, {e(kind_name(rows[c]['field']))}): {ndis[c]} of {len(R)} differ from the reference ({e(LABEL[ref[c]])}). Is it fair to rate from the quote and passage shown?</li>")
    H.append("</ul>" if split else "<li>None.</li></ul>")
    H.append("<h3>Kinds of claim to settle as a group</h3><ul>")
    for k, cs in sorted(kinds.items(), key=lambda kv: -sum(ndis[c] for c in kv[1]) / len(kv[1]))[:4]:
        tot = len(cs) * len(R)
        H.append(f"<li><b>{e(k)}</b>: {sum(ndis[c] for c in cs)} of {tot} finished-rater labels differ from the reference. What does the quote have to say for this kind of value to count as supported?</li>")
    H.append("</ul><h3>Rater habits to discuss</h3><ul>")
    for p in per:
        if not p["finished"]:
            continue
        habits = []
        if p["top_share"] is not None and p["top_share"] >= 0.9:
            habits.append(f"gave one answer to {100 * p['top_share']:.0f}% of claims")
        if p["passed"] >= FLOOR[1] and p["caught"] < FLOOR[0]:
            habits.append("passes good claims but misses most errors (lenient)")
        if p["caught"] >= FLOOR[0] and p["passed"] < FLOOR[1]:
            habits.append("catches errors but also flags good claims (strict)")
        if p["passed"] < FLOOR[1] and p["caught"] < FLOOR[0]:
            habits.append("below both thresholds")
        if p["dist"]["cannot_verify"]:
            habits.append(f"used Can't verify {p['dist']['cannot_verify']} time{'s' if p['dist']['cannot_verify'] != 1 else ''} (it counts as caught; strict count {p['strict']})")
        if p["dist"]["span_not_found"]:
            habits.append(f"used Quote not in paper {p['dist']['span_not_found']} time{'s' if p['dist']['span_not_found'] != 1 else ''}")
        if p["notes"] == 0:
            habits.append("left no notes")
        if habits:
            H.append(f"<li><b>{e(name[p['r']])}</b>: {'; '.join(habits)}.</li>")
    H.append("</ul>")

    # preliminary
    H.append("<h2>6. What is fixed</h2><p>The floor (at least 15 of 20 caught and 18 of 20 passed), how a rating counts, and that the floor applies only to raters who rated all 40 claims were fixed before any rating (D-55, 2026-11-16).</p>")
    H.append("<h2>7. What is preliminary, and why</h2><ul>")
    if none or part:
        H.append(f"<li><b>Raters who have not finished:</b> {', '.join(f'{r} ({rated[r]} of 40)' for r in none + part)}. Their page stores held no ratings (or not all 40) on {e(a.date)}; they are not scored against the floor and are not in the agreement tables.</li>")
    for r in R:
        if P[r]["source"].startswith("text"):
            d = P[r]["dist"]
            H.append(f"<li><b>{r}'s ratings were received by e-mail</b> as the page's text export (a Word file), not from the page's store, so they carry no time stamps and no minutes can be given. "
                     f"The pattern is near-uniform ({d['supported']} Supported of 40; {d['span_not_found']} Quote not in paper; {d['unsupported']} Unsupported; {d['cannot_verify']} Can't verify; no notes). "
                     "Check with the rater that this is the complete, final set and that the page was read as intended before reading the score as a measure of skill.</li>")
    H.append(f"<li><b>The reference labels are one person's</b> (the PI's). Where the majority differs from them (Section 5), the reference label may itself be a judgement call; the scores against it are then partly a measure of agreement with one reader.</li>")
    H.append("<li><b>The set was formed after the reference labels were seen</b> and amended twice (D-55); the scores describe these 40 claims, not a random sample.</li>")
    H.append(f"<li><b>Small denominators:</b> each side has 20 claims, so one claim moves a rater's count by 5 percentage points.</li>")
    H.append("<li><b>Minutes</b> come from save times, which record the last change to a claim; time spent reading before the first save, or re-visiting later, is not fully counted.</li></ul>")

    # appendix
    H.append("<h2>Appendix A. All 40 claims</h2><table class='small'><tr><th>#</th><th>ID</th><th>Disease</th><th>Kind</th><th>Value</th><th>Ref.</th>"
             + "".join(f"<th>{r}</th>" for r in all_r) + "</tr>")
    for c in order:
        H.append(f"<tr><td>{num[c]}</td><td>{c}</td><td>{e(DISEASE.get(rows[c]['disease'], rows[c]['disease']))}</td><td>{e(kind_name(rows[c]['field']))}</td>"
                 f"<td>{e(rows[c]['value'][:50])}</td><td>{'U' if refb[c] else 'S'}</td>"
                 + "".join(f"<td class='{'dis' if c in labels[r] and (labels[r][c] != 'supported') != refb[c] else ''}'>{SHORT[labels[r].get(c)]}</td>" for r in all_r) + "</tr>")
    H.append("</table><p class='meta'>S supported, U unsupported, N quote not in paper, ? can't verify, · not rated. Shaded: differs from the reference label (supported vs not).</p>")

    css = """
@page { size: Letter; margin: 15mm 13mm; }
body { font-family: 'DejaVu Sans', sans-serif; font-size: 9pt; color: #17212b; line-height: 1.38; }
h1 { font-size: 15pt; margin: 0 0 4px; } h2 { font-size: 12pt; margin: 16px 0 6px; border-bottom: 1px solid #d8dee3; padding-bottom: 2px; page-break-after: avoid; }
h3 { font-size: 10.5pt; margin: 12px 0 4px; page-break-after: avoid; } h3.kind { color: #2c5a86; } h4 { font-size: 9.5pt; margin: 6px 0 3px; }
.meta { color: #5a6670; font-size: 8pt; } .lead { border-left: 3px solid #2c5a86; background: #eef3f8; padding: 6px 10px; margin: 8px 0; }
.lead p { margin: 4px 0; }
table { border-collapse: collapse; width: 100%; margin: 6px 0; font-size: 8pt; } th, td { border: 1px solid #d8dee3; padding: 2px 4px; text-align: left; vertical-align: top; }
th { background: #f3f5f6; } table.small { font-size: 7pt; } table.small td, table.small th { padding: 1px 2px; }
table.pair td, table.pair th { text-align: center; } td.kap { color: #2c5a86; } td.diag { background: #f3f5f6; }
td.dis, tr.dis td { background: #f8e3e3; } .kv td:first-child { width: 100px; color: #5a6670; }
.lab { font-weight: 600; } .lab.sup { color: #2b7a4b; } .lab.uns { color: #b03636; } .lab.none { color: #5a6670; font-weight: 400; }
q { font-family: 'DejaVu Serif', serif; } code { font-size: 8pt; word-break: break-word; } .ex { page-break-inside: avoid; margin-bottom: 8px; }
figure { margin: 8px 0; text-align: center; page-break-inside: avoid; } figcaption { font-size: 7.5pt; color: #5a6670; }
"""
    (out / "report.html").write_text(f"<!doctype html><html><head><meta charset='utf-8'><title>Calibration comparison</title><style>{css}</style></head><body>{''.join(H)}</body></html>", encoding="utf-8")
    json.dump({"date": a.date, "finished": R, "partial": part, "not_started": none, "floor_met": met,
               "per_rater": [{k: v for k, v in p.items() if k != "dist"} | {"dist": dict(p["dist"])} for p in per],
               "majority_vs_reference": {"agrees": agree_maj, "ties": ties, "differs": len(claims) - agree_maj - ties},
               "pairs": {f"{x}-{y}": {"agree": n_, "kappa": k} for (x, y), (n_, k) in pairs.items()},
               "disagreements_per_claim": ndis}, open(out / "summary.json", "w"), indent=1, default=str)
    print(json.dumps({"finished": R, "not_started": none, "partial": part, "floor_met": len(met),
                      "claims_with_any_disagreement": sum(1 for c in claims if ndis[c]), "out": str(out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
