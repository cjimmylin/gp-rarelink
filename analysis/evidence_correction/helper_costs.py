"""Helper-agent token use and conduct for the evidence-correction round (D-56).

Reads this session's helper transcripts and, for each correction or check helper, gives the
chunk it worked on, the served model, an estimated cost and what tools it used. Weights and
rate as in analysis/majeed/helper_costs.py (input 1, cache write 5m 1.25, 1h 2, cache read
0.1, output 5; $5.996 per weighted million tokens for Opus helpers). Estimates, not billing.

Conduct columns, read from the transcript and not from the helper's own report:
  reads_paper   Read calls on the paper's Markdown
  bash_calls    Bash calls in all
  wrote_by      how the output file was written: "Write", "script" (a Bash call that names
                the output path), or "none"
  other_reads   Read calls on files that are not the instructions, the task, the paper, the
                claims file or the helper's own scratch

  python3 -I analysis/evidence_correction/helper_costs.py <tasks_dir> --out <csv> [--scratch-root <dir>]
"""
import argparse, collections, csv, glob, json, os, re

W = dict(input_tokens=1, c5=1.25, c1h=2.0, cache_read_input_tokens=0.1, output_tokens=5)
RATE = 5.996
LAUNCH = re.compile(r"/ec/(?:real/)?([a-z0-9]+)/([a-z0-9]+)/launch_(correct|check)(\d*)/([^\"\\\s]+)\.txt")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks_dir")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = []
    for f in sorted(glob.glob(os.path.join(a.tasks_dir, "a*.output"))):
        first, model, seen, c = None, None, set(), collections.Counter()
        reads, bash, wrote, other, done = 0, 0, "none", 0, False
        task = {}
        for line in open(f, errors="replace"):
            try:
                d = json.loads(line)
            except Exception:
                continue
            m = d.get("message") if isinstance(d, dict) else None
            if not isinstance(m, dict):
                continue
            if first is None and m.get("role") == "user":
                first = json.dumps(m.get("content"))
                mm = LAUNCH.search(first)
                if not mm:
                    break
                task = {"disease": mm.group(1), "run": mm.group(2), "stage": mm.group(3) + (f"_r{mm.group(4)}" if mm.group(4) else ""), "chunk": mm.group(5)}
                pmid = task["chunk"].split("_")[0]
            if "usage" in m and d.get("requestId") not in seen:
                seen.add(d.get("requestId"))
                model = model or m.get("model", "")
                u = m["usage"]; cc = u.get("cache_creation") or {}
                c["input_tokens"] += u.get("input_tokens", 0)
                c["c5"] += cc.get("ephemeral_5m_input_tokens", u.get("cache_creation_input_tokens", 0) if not cc else 0)
                c["c1h"] += cc.get("ephemeral_1h_input_tokens", 0)
                c["cache_read_input_tokens"] += u.get("cache_read_input_tokens", 0)
                c["output_tokens"] += u.get("output_tokens", 0)
            if m.get("role") == "assistant" and isinstance(m.get("content"), list):
                for b in m["content"]:
                    if not isinstance(b, dict) or b.get("type") != "tool_use":
                        continue
                    inp = b.get("input") or {}
                    out_name = f"/{task['chunk']}.csv"
                    if b.get("name") == "Read":
                        p = str(inp.get("file_path", ""))
                        if p.endswith(f"/fulltext_md/{pmid}.md"):
                            reads += 1
                        elif not (p.endswith(".txt") and "/launch_" in p) and "/prompts/evidence_" not in p \
                                and f"/{task['chunk']}.csv" not in p and "/h/" not in p:
                            other += 1
                    elif b.get("name") == "Bash":
                        bash += 1
                        cmd = str(inp.get("command", ""))
                        if ("evidence_correction/" in cmd or "evidence_check_v1/" in cmd) and out_name in cmd:
                            wrote = "script"
                    elif b.get("name") in ("Write", "Edit"):
                        p = str(inp.get("file_path", ""))
                        if p.endswith(out_name) and ("/evidence_correction/" in p or "/evidence_check_v1/" in p) and wrote == "none":
                            wrote = "Write"
        if not task:
            continue
        w = sum(c[x] * W[x] for x in W) / 1e6
        rows.append({**task, "model": model, "weighted_mtok": round(w, 3), "usd_estimate": round(w * RATE, 3),
                     "output_tokens": c["output_tokens"], "reads_paper": reads, "bash_calls": bash, "wrote_by": wrote, "other_reads": other,
                     "transcript": os.path.basename(f)})
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ["stage"])
        w.writeheader()
        w.writerows(rows)
    agg = collections.defaultdict(lambda: collections.Counter())
    for r in rows:
        k = (r["disease"], r["run"], r["stage"])
        agg[k]["helpers"] += 1; agg[k]["usd"] += r["usd_estimate"]
        agg[k]["no_paper_read"] += r["reads_paper"] == 0; agg[k]["wrote_by_script"] += r["wrote_by"] == "script"; agg[k]["other_reads"] += r["other_reads"] > 0
    out = [{"disease": k[0], "run": k[1], "stage": k[2], "helpers": v["helpers"], "usd_estimate": round(v["usd"], 2),
            "usd_per_helper": round(v["usd"] / v["helpers"], 3), "helpers_that_never_read_the_paper": v["no_paper_read"],
            "helpers_that_wrote_by_script": v["wrote_by_script"], "helpers_that_read_other_files": v["other_reads"]} for k, v in sorted(agg.items())]
    print(json.dumps({"models": dict(collections.Counter(r["model"] for r in rows)), "stages": out,
                      "total_usd_estimate": round(sum(r["usd_estimate"] for r in rows), 2)}, indent=1))


if __name__ == "__main__":
    main()
