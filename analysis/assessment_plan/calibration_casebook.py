"""Calibration casebook: one page per calibration claim on which any rater differs from the PI (D-55).

Two private PDFs for the debrief:
  - facilitator copy: raters by name, the PI's notes, and points marked "check" where a reference label
    may sit uneasily with the same rule applied elsewhere (for the PI alone);
  - group copy: raters as letters (the PI keeps the key), the reference label and note, and the
    discussion points without the "check" items.

Everything it reads and writes is in the git-ignored private folder, because it shows the calibration
claims, their answers, paper passages and raters' names. The discussion points are a private JSON file
(casebook/discussion_points.json), drafted for discussion, not rulings. This script holds no data.

  python3 -I analysis/assessment_plan/calibration_casebook.py --snapshot snapshots_2026-12-04 --date 2026-12-07
then render each HTML to PDF (headless Chromium).
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import random
import re
from pathlib import Path

PRIV = Path("adjudication/calibration/private")
LABEL = {"supported": "Supported", "unsupported": "Unsupported", "span_not_found": "Quote not in paper", "cannot_verify": "Can't verify"}


def e(s) -> str:
    return html.escape(str(s or ""))


def passage(ctx: dict, limit: int = 1400) -> str:
    """The paper passage the page showed, with the quote highlighted, trimmed around the quote."""
    text, q = ctx.get("text", ""), ctx.get("quote", "")
    i = text.find(q) if q else -1
    if len(text) > limit:
        if i >= 0:
            a = max(0, i - (limit - len(q)) // 2)
            text = ("…" if a else "") + text[a:a + limit] + ("…" if a + limit < len(text) else "")
        else:
            text = text[:limit] + "…"
    out = e(text)
    if q:
        out = out.replace(e(q), f"<mark>{e(q)}</mark>", 1)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--date", required=True)
    ap.add_argument("--group-exclude", nargs="*", default=[], metavar="R8",
                    help="raters left out of the group copy (their column, the tallies and claims only they disputed); the facilitator copy keeps them")
    a = ap.parse_args()
    out = PRIV / "casebook"
    pts = json.loads((out / "discussion_points.json").read_text())
    ref = json.loads((PRIV / "calibration_set/reference.json").read_text())
    rows = {r["item_id"]: r for r in csv.DictReader((PRIV / "calibration_set/sample.csv").open(newline=""))}
    people = json.loads((PRIV / "raters/people.json").read_text())["raters"]
    name = {r: v["address"].split("@")[0].split(".")[0].capitalize() for r, v in people.items()}
    pi_note = {}
    for d in sorted(PRIV.glob("reference_export*/ratings")):
        for f in d.glob("CAL-*.json"):
            pi_note[f.stem] = json.loads(f.read_text()).get("note", "")
    page = None
    lab, note, R = {}, {}, []
    for r in sorted(people, key=lambda x: int(x[1:])):
        folder = PRIV / a.snapshot / r / "ratings"
        docs = {f.stem: json.loads(f.read_text()) for f in folder.glob("*.json")} if folder.exists() else {}
        docs = {k: v for k, v in docs.items() if v.get("rating")}
        if len(docs) < len(ref):
            continue
        R.append(r)
        mp = json.loads((PRIV / "raters" / r / "map.json").read_text())
        for k, v in docs.items():
            lab.setdefault(mp[k], {})[r] = v["rating"]
            note.setdefault(mp[k], {})[r] = v.get("note", "")
        if page is None:                                   # passages as the page showed them (same for every rater)
            html_ = (PRIV / "pages" / f"o1cal_{r}.html").read_text()
            data = json.loads(re.search(r"const DATA = (\{.*?\});\s*\n", html_, re.S).group(1))
            page = {mp[c["id"]]: c for c in data["claims"]}
    flag = lambda l: l != "supported"
    differs = lambda c, rs: any(flag(lab[c][r]) != (ref[c] != "supported") for r in rs)
    RG = [r for r in R if r not in a.group_exclude]
    cases = [c for c in ref if differs(c, R)]
    missing = sorted((r for r in people if r not in R), key=lambda x: int(x[1:]))
    themes = pts["themes"]
    def ordered(cs, rs):
        return sorted(cs, key=lambda c: (pts["cases"][c][0], -sum(flag(lab[c][r]) != (ref[c] != "supported") for r in rs), c))
    letters = RG[:]
    random.Random(f"{a.date}:letters").shuffle(letters)
    letter = {r: f"Rater {chr(65 + i)}" for i, r in enumerate(letters)}

    css = """
@page { size: Letter; margin: 14mm 14mm; }
body { font-family: 'DejaVu Sans', sans-serif; font-size: 9.2pt; color: #17212b; line-height: 1.38; }
h1 { font-size: 17pt; margin: 0 0 4px; } h2 { font-size: 12.5pt; margin: 14px 0 6px; border-bottom: 1px solid #d8dee3; }
.meta { color: #5a6670; font-size: 8.3pt; } .case { page-break-before: always; }
.case h2 { border: 0; margin: 0 0 2px; font-size: 12pt; } .theme { color: #2c5a86; font-weight: 600; font-size: 8.8pt; }
table { border-collapse: collapse; width: 100%; margin: 5px 0; font-size: 8.6pt; } th, td { border: 1px solid #d8dee3; padding: 3px 5px; text-align: left; vertical-align: top; }
th { background: #f3f5f6; } .kv td:first-child { width: 118px; color: #5a6670; } code { font-size: 9pt; }
blockquote { margin: 3px 0; padding: 4px 8px; border-left: 3px solid #2c5a86; background: #f3f5f6; font-family: 'DejaVu Serif', serif; }
.passage { font-family: 'DejaVu Serif', serif; font-size: 8.2pt; color: #333; border: 1px solid #d8dee3; padding: 5px 7px; white-space: pre-wrap; }
mark { background: #fff1b8; } .uns { color: #b03636; font-weight: 600; } .sup { color: #2b7a4b; font-weight: 600; }
tr.dis td { background: #f8e3e3; } .point { border: 1px solid #2c5a86; background: #e4edf6; padding: 6px 8px; margin-top: 6px; }
.check { border-color: #9a6a07; background: #fbf0d6; } .tally { font-weight: 600; }
"""

    def build(group: bool) -> str:
        who = (lambda r: letter[r]) if group else (lambda r: name[r])
        R_ = RG if group else R
        cases_ = [c for c in cases if differs(c, R_)]
        order = ordered(cases_, R_)

        def say(t: str) -> str:
            if group:
                t = t.replace("Your note:", "The reference note:").replace("your note", "the reference note").replace("You labelled", "The reference label is")
                t = t.replace("agreed with you", "agreed with the reference label").replace("from you", "from the reference label")
                for r in R:
                    if r not in letter:
                        continue
                    t = t.replace(f"{name[r]}'s", f"{letter[r]}'s").replace(name[r], letter[r])
            return t

        H = []
        title = "Calibration casebook" + (" (group copy)" if group else " (facilitator copy)")
        H.append(f"<h1>{title}</h1><p class='meta'>GP-RareLink audit calibration (D-55). {len(cases_)} of the 40 calibration claims on which at least one rater's label differs from the reference label. "
                 f"Built {a.date} from the ratings read on {a.snapshot.removeprefix('snapshots_')} (unchanged since); {len(R_)} of {len(people)} raters finished. Private: shows the calibration claims, their reference labels and paper passages. "
                 + ("Raters appear as letters; each rater can be told their own letter." if group else "Names the raters; not for circulation.") + "</p>")
        if not group and missing:
            H.append(f"<p class='meta'><b>Not yet rated:</b> {', '.join(name[r] for r in missing)}. The group copy shows the reference labels, so it should not reach them before they rate, unless they are not taking part.</p>")
        H.append("""<h2>How to use this casebook</h2><ol>
<li>Each page is one claim, laid out as the rating page showed it: who the claim is about, what it is about, the value, the quote, and the passage of the paper around the quote.</li>
<li>Under it: the reference label with its note, every rater's label and note, and a point for discussion.</li>
<li>Read the quote first and decide for yourself before looking at the labels. Then discuss the point at the bottom.</li>
<li>The discussion points are drafts to start the conversation. They are not rulings; the reference label stands as recorded.</li></ol>
<h2>The four labels (as defined on the rating page)</h2><table>
<tr><td class='sup'>Supported</td><td>The quote entails the value for this person.</td></tr>
<tr><td class='uns'>Unsupported</td><td>It does not, contradicts it, or is about someone else. An HPO-style finding more specific than the quote allows is unsupported; a less specific one is supported.</td></tr>
<tr><td>Quote not in paper</td><td>The quote cannot be found in the paper.</td></tr>
<tr><td>Can't verify</td><td>You cannot tell from the quote and the paper (counted with unsupported).</td></tr></table>
<h2>The questions these claims turn on</h2><table><tr><th>Theme</th><th>Question</th><th>Claims</th></tr>""")
        for k, (t, desc) in themes.items():
            n = sum(1 for c in cases_ if pts["cases"][c][0] == k)
            if n:
                H.append(f"<tr><td><b>{k}. {e(t)}</b></td><td>{e(desc)}</td><td>{n}</td></tr>")
        H.append("</table><h2>Index</h2><table><tr><th>Page</th><th>Claim</th><th>Theme</th><th>Disease</th><th>Field</th><th>Reference</th><th>Raters agreeing</th></tr>")
        for i, c in enumerate(order, 1):
            p = page[c]
            agree = sum(flag(lab[c][r]) == (ref[c] != "supported") for r in R_)
            H.append(f"<tr><td>{i}</td><td>{c}</td><td>{pts['cases'][c][0]}</td><td>{e(p['stratum'])}</td><td>{e(p['field'])}</td>"
                     f"<td class='{'uns' if ref[c] != 'supported' else 'sup'}'>{LABEL[ref[c]]}</td><td>{agree} of {len(R_)}</td></tr>")
        H.append("</table>")

        for i, c in enumerate(order, 1):
            p, row = page[c], rows[c]
            th, point = pts["cases"][c][:2]
            if group and c in pts.get("group_text", {}):
                point = pts["group_text"][c]
            is_check = point.startswith("check:")
            agree = sum(flag(lab[c][r]) == (ref[c] != "supported") for r in R_)
            H.append(f"<div class='case'><div class='theme'>{i}. Theme {th}: {e(themes[th][0])}</div><h2>{c} · {e(p['stratum'])}, PMID {e(p['pmid'])}</h2>")
            H.append(f"<table class='kv'><tr><td>Person</td><td>{e(p['person'])}</td></tr>"
                     f"<tr><td>About</td><td>{e(p['about_kind'])}{': ' + e(p['about']) if p['about'] else ''}</td></tr>"
                     f"<tr><td>Field</td><td>{e(p['field'])}</td></tr>"
                     f"<tr><td>Value</td><td><code>{e(p['value'])}</code></td></tr></table>")
            H.append("<div><b>Quote" + ("s" if len(p["quotes"]) > 1 else "") + "</b> (what the claim rests on)</div>")
            for q in p["quotes"]:
                H.append(f"<blockquote>{e(q['text'])}</blockquote>")
            ctxs = [x for x in p.get("contexts", []) if x.get("text")]
            if ctxs:
                H.append("<div style='margin-top:5px'><b>Where this is in the paper</b> (as the page showed it; quote highlighted)</div>")
                for x in ctxs[:2]:
                    H.append(f"<div class='passage'>{passage(x, 1100 if len(ctxs) > 1 else 1500)}</div>")
            refcls = "uns" if ref[c] != "supported" else "sup"
            H.append(f"<table style='margin-top:6px'><tr><th style='width:118px'>{'Reference label' if group else 'Your label'}</th><td><span class='{refcls}'>{LABEL[ref[c]]}</span>"
                     f"{(' — ' + e(pi_note.get(c, ''))) if pi_note.get(c, '').strip() else ''}</td></tr></table>")
            H.append(f"<div class='tally'>{agree} of {len(R_)} raters agree with {'the reference' if group else 'your'} label</div><table><tr><th style='width:118px'>Rater</th><th style='width:120px'>Label</th><th>Note</th></tr>")
            for r in (sorted(R_, key=lambda x: letter[x]) if group else R_):
                l = lab[c][r]
                dis = flag(l) != (ref[c] != "supported")
                H.append(f"<tr class='{'dis' if dis else ''}'><td>{e(who(r))}</td><td class='{'sup' if l == 'supported' else 'uns'}'>{LABEL[l]}</td><td>{e(say(note[c][r]) if group else note[c][r])}</td></tr>")
            H.append("</table>")
            if group and is_check:
                H.append("<div class='point'><b>For discussion:</b> the group differs here; talk through what the quote says about this person.</div>")
            else:
                cls = "point check" if is_check else "point"
                H.append(f"<div class='{cls}'><b>{'For you to check' if is_check else 'For discussion'}</b> (draft): {e(say(point.removeprefix('check: ')))}</div>")
            H.append("</div>")
        if not group:
            H.append("<div class='case'><h2>Key to the group copy's letters</h2><table><tr><th>Letter</th><th>Rater</th></tr>"
                     + "".join(f"<tr><td>{letter[r]}</td><td>{e(name[r])} ({r})</td></tr>" for r in sorted(RG, key=lambda x: letter[x]))
                     + "".join(f"<tr><td>not in the group copy</td><td>{e(name[r])} ({r})</td></tr>" for r in a.group_exclude)
                     + "</table><p class='meta'>Tell each rater their own letter privately if you want them to find their answers in the group copy.</p></div>")
        return f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title><style>{css}</style></head><body>{''.join(H)}</body></html>"

    (out / "casebook_facilitator.html").write_text(build(False), encoding="utf-8")
    (out / "casebook_group.html").write_text(build(True), encoding="utf-8")
    print(json.dumps({"cases": len(cases), "group_cases": sum(1 for c in cases if differs(c, RG)), "group_raters": [name[r] for r in RG], "raters": [name[r] for r in R], "checks": sum(1 for c in cases if pts["cases"][c][1].startswith("check:"))}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
