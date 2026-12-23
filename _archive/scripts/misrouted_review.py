#!/usr/bin/env python3
"""THESIS_GAPS T32 - hand review of the "possibly misrouted" flag on open tickets.

The triage flag = software/access category AND text model P(hardware fix) >= 0.6 AND device telemetry risk >= 0.5.
It needs telemetry, so it fires on very few tickets; the review sample therefore covers three strata:
  flagged     every ticket the rule flags
  near_miss   software-category tickets with text >= 0.6 and telemetry, not flagged (all of them)
  text_only   software-category tickets with text >= 0.6 and no telemetry, sampled across 3 score bands
Reviewers see the ticket only (no scores, no stratum) and answer whether it belongs in a hardware / device queue.

  python3 scripts/misrouted_review.py export   -> outputs/labelling/misrouted_review_50.csv (+ _key.csv)
  python3 scripts/misrouted_review.py score    -> outputs/thesis/results/misrouted.md (after review)
"""

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from orion_ew.common import anonymise as A  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.evaluation import evaluation as EV  # noqa: E402
from orion_ew.ticketside.triage import HW_CATEGORIES  # noqa: E402
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg  # noqa: E402

OUT = _paths("scripts.misrouted_review")["OUT"]
SHEET, KEY = OUT / "misrouted_review_50.csv", OUT / "misrouted_review_key.csv"
RESULT = _paths("scripts.misrouted_review")["RESULT"]
N_TOTAL, TEXT_MIN = _cfg("scripts", "misrouted_review")["N_TOTAL"], _cfg("scripts", "misrouted_review")["TEXT_MIN"]
BANDS = _cfg("scripts", "misrouted_review")["BANDS"]
ANSWERS = {"yes", "no", "unsure"}


def strata(q):
    soft = ~q["category"].fillna("").isin(HW_CATEGORIES)
    cand = soft & (q["text_hw"] >= TEXT_MIN)
    return {"flagged": q["misrouted"],
            "near_miss": cand & q["has_telemetry"] & ~q["misrouted"],
            "text_only": cand & ~q["has_telemetry"]}


def export(force=False):
    existing = [p for p in (SHEET, KEY) if p.exists()]
    if existing and not force:
        raise SystemExit("refusing to overwrite the review sheet (answers may already be entered): "
                         + ", ".join(p.name for p in existing) + ". Use `export --force` (old files are backed up).")
    if existing:
        stamp = pd.Timestamp.now().strftime("%Y%m%d-%H%M%S")
        for p in existing:
            p.rename(p.with_name(f"{p.stem}.bak-{stamp}{p.suffix}"))
    q = pd.read_parquet(C.TRIAGE)
    inc = pd.read_parquet(C.INCIDENTS, columns=["number", "description"]).drop_duplicates("number")
    q = q.merge(inc, on="number", how="left")
    s = strata(q)
    parts = [q[s["flagged"]].assign(stratum="flagged"), q[s["near_miss"]].assign(stratum="near_miss")]
    left = N_TOTAL - sum(len(p) for p in parts)
    per = [left // len(BANDS) + (i < left % len(BANDS)) for i in range(len(BANDS))]
    for (lo, hi), n in zip(BANDS, per):
        pool = q[s["text_only"] & q["text_hw"].between(lo, hi, inclusive="left")]
        parts.append(pool.sample(min(n, len(pool)), random_state=C.RANDOM_STATE).assign(
            stratum="text_only", band=f"{lo:.1f}-{min(hi, 1):.1f}", pool_size=len(pool)))
    pick = pd.concat(parts).sample(frac=1, random_state=C.RANDOM_STATE).reset_index(drop=True)
    pick["ticket_key"] = [A.key(n, "tkt") for n in pick["number"]]
    clean = lambda t: re.sub(r"\+?\d[\d\s\-()]{8,}\d", "<number>", re.sub(r"\S+@\S+", "<email>", str(t or "")))[:2000]
    sheet = pd.DataFrame({"ticket_key": pick["ticket_key"], "category": pick["category"],
                          "subcategory": pick["subcategory"], "assignment_group": pick["assignment_group"],
                          "title": pick["short_description"].map(clean), "description": pick["description"].map(clean),
                          "belongs_in_hardware_queue": "", "reviewer": "", "notes": ""})
    sizes = {k: int(v.sum()) for k, v in s.items()}
    key = pick[["ticket_key", "stratum", "text_hw", "telemetry_risk", "misrouted"]].assign(
        band=pick.get("band"), pool_size=pick.get("pool_size").fillna(pick["stratum"].map(sizes)))
    OUT.mkdir(parents=True, exist_ok=True)
    sheet.to_csv(SHEET, index=False, encoding="utf-8-sig")
    key.to_csv(KEY, index=False)
    print(f"[T32] {len(sheet)} tickets -> {SHEET.relative_to(C.ROOT)} | open-ticket pool sizes: {sizes}")
    print(key.groupby(["stratum", "band"], dropna=False).size().to_string())
    print("Reviewer: fill belongs_in_hardware_queue with yes / no / unsure, then run: "
          "python3 scripts/misrouted_review.py score")


def score():
    rev = pd.read_csv(SHEET).merge(pd.read_csv(KEY), on="ticket_key")
    rev["answer"] = rev["belongs_in_hardware_queue"].astype(str).str.strip().str.lower()
    bad = rev[~rev["answer"].isin(ANSWERS)]
    if len(bad):
        sys.exit(f"{len(bad)} tickets not reviewed yet (belongs_in_hardware_queue must be yes / no / unsure)")
    rows = []
    groups = [("Flag as deployed (text + telemetry)", rev["misrouted"].astype(bool)),
              ("Text + telemetry, not flagged (near miss)", rev["stratum"] == "near_miss")]
    groups += [(f"Text only, P(hardware fix) {b}", (rev["stratum"] == "text_only") & (rev["band"] == b))
               for b in sorted(rev["band"].dropna().unique())]
    for name, m in groups:
        d = rev[m & (rev["answer"] != "unsure")]
        k, n = int((d["answer"] == "yes").sum()), len(d)
        lo, hi = EV.wilson_ci(k, n) if n else (np.nan, np.nan)
        rows.append({"group": name, "reviewed": int(m.sum()), "unsure": int((rev.loc[m, "answer"] == "unsure").sum()),
                     "misrouted (yes)": k, "precision": k / n if n else np.nan, "ci_low": lo, "ci_high": hi,
                     "open tickets in this group": int(rev.loc[m, "pool_size"].max()) if m.any() else 0})
    tab = pd.DataFrame(rows)
    t = rev[(rev["stratum"] == "text_only") & (rev["answer"] != "unsure")]
    w = t.groupby("band").agg(p=("answer", lambda a: (a == "yes").mean()), size=("pool_size", "max"))
    est = float((w["p"] * w["size"]).sum() / w["size"].sum()) if len(w) else np.nan
    lines = ["# T32 - Misrouted-flag check", "",
             f"*{len(rev)} open tickets reviewed by hand (reviewers saw the ticket only, not the scores). Precision = "
             "share the reviewer says belong in a hardware / device queue, excluding 'unsure'; Wilson 95% CIs.*", "",
             EV._md(tab, index=False), "",
             f"- Estimated precision of a text-only flag over all {int(w['size'].sum()):,} open software-category "
             f"tickets with P(hardware fix) >= {TEXT_MIN} (band-weighted): {est:.0%}.",
             "- The deployed flag needs telemetry, so it fires on very few tickets; its precision rests on a handful "
             "of reviews and is reported for completeness.", ""]
    RESULT.parent.mkdir(parents=True, exist_ok=True)
    RESULT.write_text("\n".join(lines), encoding="utf-8")
    print(tab.to_string(index=False))
    print(f"wrote {RESULT.relative_to(C.ROOT)}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "export":
        export(force="--force" in sys.argv[2:])
    elif cmd == "score":
        score()
    else:
        raise SystemExit("usage: python3 scripts/misrouted_review.py export [--force] | score")
