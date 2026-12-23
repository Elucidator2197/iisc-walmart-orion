#!/usr/bin/env python3
"""Shared helpers of Prompt 11g (redo of Prompt 11c on the corrected frame R1, with the Prompt D3 data).

Run folder runs/2026-10-25_11g/; results rows go to outputs/results/all_results.csv (append only) with prompt '11g';
timings to runs/2026-10-25_11g/timings.json. The rebuilt data live in new dated folders (data/fleet_2026-10-25/,
data/tickets_2026-10-25/); data/fleet and data/tickets stay as they were (the frozen v6 and the earlier prompts read them).
"""

import csv
import json
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPT = "11g"
RUN = ROOT / "runs" / "2026-10-25_11g"
RUN.mkdir(parents=True, exist_ok=True)
RESULTS = ROOT / "outputs" / "results" / "all_results.csv"
HEADER = ["date", "prompt", "study", "what_was_tried", "setting_and_value", "population", "fold_or_week", "metric",
          "score", "decision", "source_file", "seed"]
FLEET2 = ROOT / "data" / "fleet_2026-10-25"
TICKETS2 = ROOT / "data" / "tickets_2026-10-25"


def log(*a):
    s = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(RUN / "run.log", "a") as fh:
        fh.write(s + "\n")


def add_rows(rows):
    new = not RESULTS.exists()
    with open(RESULTS, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=HEADER)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in HEADER})


def row(study, what, setting, fold, metric, score, decision, src, pop="uniform fleet (Prompt 11g)", seed=""):
    return {"date": str(date.today()), "prompt": PROMPT, "study": study, "what_was_tried": what, "setting_and_value": setting,
            "population": pop, "fold_or_week": fold, "metric": metric, "score": score, "decision": decision, "source_file": src, "seed": seed}


class Timer:
    def __init__(self, name):
        self.name, self.t0 = name, time.time()

    def done(self, extra=None):
        import fcntl
        sec = round(time.time() - self.t0, 1)
        p = RUN / "timings.json"
        with open(RUN / ".timings.lock", "w") as lk:            # several 11g processes may finish at once
            fcntl.flock(lk, fcntl.LOCK_EX)
            t = json.loads(p.read_text()) if p.exists() else {}
            t[self.name] = {"seconds": sec, "finished": time.strftime("%Y-%m-%d %H:%M:%S"), **(extra or {})}
            p.write_text(json.dumps(t, indent=1))
        add_rows([row(self.name, "time taken", "", "", "seconds", sec, "", "runs/2026-10-25_11g/timings.json")])
        log(f"[{self.name}] took {sec / 60:.1f} min")
        return sec


def save(name, obj):
    (RUN / f"{name}.json").write_text(json.dumps(obj, indent=1, default=str))


DEC_FILE = RUN / "decisions.json"
DEC_HEAD = "## Prompt 11g (25 Oct): Prompt 11c redone on the corrected frame R1 with the Prompt D3 data"


def dec(i, decision, reason, evidence):
    """Add (or replace) one Prompt 11g decision row and rewrite the Prompt 11g section of docs/DECISIONS.md."""
    d = json.loads(DEC_FILE.read_text()) if DEC_FILE.exists() else []
    d = [x for x in d if x["id"] != i] + [{"id": i, "decision": decision, "reason": reason, "evidence": evidence}]
    DEC_FILE.write_text(json.dumps(d, indent=1))
    lines = [DEC_HEAD, "", "| date | id | decision | reason | evidence |", "|---|---|---|---|---|"]
    lines += [f"| 2026-10-25 | {x['id']} | {x['decision']} | {x['reason']} | {x['evidence']} |" for x in d]
    block = "\n".join(lines) + "\n\n"
    p = ROOT / "docs" / "DECISIONS.md"
    s = p.read_text()
    if DEC_HEAD in s:
        a = s.index(DEC_HEAD)
        b = s.index("\n## ", a + 5)
        s = s[:a] + block + s[b + 1:]
    else:
        s = s.replace("## Open\n", block + "## Open\n")
    p.write_text(s)
