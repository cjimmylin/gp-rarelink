"""Keep count of helper launches for the evidence-correction round (D-56).

The main session may run at most 20 helpers at once and learns of each finish only by a
notification, so it is easy to lose count. This keeps the count on disk.

  queue.py add <launch_dir> [<launch_dir> ...]   register the task files of one or more launch folders
  queue.py next <n>                              print up to n task files to launch now (and mark them launched),
                                                 never more than 20 minus the helpers still without an output file
  queue.py status                                launched and unfinished, waiting, finished
State: <scratch>/ec/queue.json. A task counts as finished when the output file named in its task text exists.
"""
import json, os, re, sys
from pathlib import Path

# the state file lives in the session's scratch folder, which changes with the container: set EC_QUEUE_STATE
STATE = Path(os.environ.get("EC_QUEUE_STATE") or "/tmp/claude-0/s/411644127185/scratchpad/ec/queue.json")
LIMIT = 20


def load():
    return json.loads(STATE.read_text()) if STATE.exists() else {"tasks": []}


def out_of(task: str) -> str:
    return re.search(r"Write your output CSV exactly here: (\S+)", Path(task).read_text()).group(1)


def main():
    s = load()
    known = {t["task"] for t in s["tasks"]}
    cmd = sys.argv[1]
    if cmd == "add":
        for d in sys.argv[2:]:
            for f in sorted(Path(d).glob("*.txt")):
                if str(f) not in known:
                    s["tasks"].append({"task": str(f), "out": out_of(str(f)), "launched": False})
    for t in s["tasks"]:
        t["done"] = Path(t["out"]).exists()
    running = [t for t in s["tasks"] if t["launched"] and not t["done"]]
    waiting = [t for t in s["tasks"] if not t["launched"] and not t["done"]]
    if cmd == "mark":   # mark tasks already launched by hand
        for t in s["tasks"]:
            if any(t["task"].endswith(x) for x in sys.argv[2:]):
                t["launched"] = True
    if cmd == "next":
        n = min(int(sys.argv[2]), LIMIT - len(running), len(waiting))
        for t in waiting[:max(n, 0)]:
            t["launched"] = True
            print(t["task"])
        running = [t for t in s["tasks"] if t["launched"] and not t["done"]]
        waiting = [t for t in s["tasks"] if not t["launched"] and not t["done"]]
    STATE.write_text(json.dumps(s))
    print(json.dumps({"running": len(running), "waiting": len(waiting), "finished": sum(t["done"] for t in s["tasks"]), "tasks": len(s["tasks"])}), file=sys.stderr if cmd == "next" else sys.stdout)


if __name__ == "__main__":
    main()
