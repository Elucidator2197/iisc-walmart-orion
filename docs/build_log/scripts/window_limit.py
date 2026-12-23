"""ROUNDS step 0: the longest window the data can hold, and the check of every window and gap in the grids. Read only (telemetry dates, frame ref_day, the two grids)."""
import glob, sys, json
from datetime import date
import pandas as pd, pyarrow.parquet as pq
sys.path.insert(0, "src")
from ew.contest.grid import expand_grid
from ew.core import config

FR = config.load_section("frame")["r1"]
GAP, MIN_DAYS, WIN = int(FR["gap_days"]), int(FR["min_days"]), int(FR["window_days"])
files = sorted(glob.glob("data/store/fleet/telemetry/*.parquet"))
first = min(pd.Timestamp(pq.read_table(f, columns=["date"])["date"].to_pandas().min()) for f in files[:2])
per_day = pq.read_table(files[0], columns=["date", "pc_key"]).to_pandas().groupby("date").pc_key.nunique()
late = pq.read_table(files[len(files) // 2], columns=["date", "pc_key"]).to_pandas().groupby("date").pc_key.nunique()
ref0 = pd.read_parquet("data/cases/frame_R1.parquet", columns=["ref_day"]).ref_day.min()
last_ok_end = ref0 - pd.Timedelta(days=GAP)
limit = (last_ok_end - first).days            # coverage window [end - L, end] needs end - L >= first reading day
out = {"first_reading_day": str(first.date()), "earliest_reference_day": str(ref0.date()), "gap_days": GAP, "window_end_day": str(last_ok_end.date()),
       "longest_window_days": limit, "min_days": MIN_DAYS, "default_window_days": WIN}
rows_w, rows_g = [], []
for c in ("window", "gap"):
    cfg = config.load_contest_config(c)
    for s in expand_grid(cfg):
        p = s.params
        if c == "window":
            L, g = int(p["window_days"]), GAP
        else:
            L, g = WIN, int(p["gap_days"])
        end = ref0 - pd.Timedelta(days=g)
        start = end - pd.Timedelta(days=L)
        feature_days = (L - g) + 1                      # days [end - (L - g), end]
        fits = start >= first and feature_days >= MIN_DAYS
        (rows_w if c == "window" else rows_g).append((p, L, g, str(start.date()), fits, feature_days))
json.dump(out, open("docs/build_log/scripts/window_limit.json", "w"), indent=1)
bad_w = sorted({r[1] for r in rows_w if not r[4]}); bad_g = sorted({r[2] for r in rows_g if not r[4]})
md = [f"# WINDOW_LIMIT: how long a window the readings can hold (ROUNDS step 0)", "",
      f"Computed by `docs/build_log/scripts/window_limit.py` from the stores (read only).", "",
      "| item | value | source |", "|---|---|---|",
      f"| First day with readings | **{first.date()}** | `data/store/fleet/telemetry/` (earliest `date` of the first weekly file, {files[0].split('/')[-1]}); {int(per_day.min()):,} to {int(per_day.max()):,} PCs a day in that first week against {int(late.min()):,} to {int(late.max()):,} in {files[len(files)//2].split('/')[-1]} |",
      f"| Earliest reference day in frame R1 | **{ref0.date()}** (2026-W05, a Saturday) | `data/cases/frame_R1.parquet`, column `ref_day` |",
      f"| Warning gap in use | {GAP} days | `configs/frame.yaml` r1.gap_days |",
      f"| Last day a window may end (earliest reference day minus the gap) | {last_ok_end.date()} | |",
      f"| Longest testable window | **{limit} days** | days from the first reading day to that end: {first.date()} to {last_ok_end.date()} |", "",
      "How a window is read (`src/ew/cases/frame.py:154-155`, `docs/OPEN_QUESTIONS.md` OQ-19): for `window_days` L the eligibility counts days with readings in [end - L, end] and the features read [end - (L - gap), end], with end = reference day - gap. So L must not reach back before the first reading day for the earliest reference day.", "",
      f"## Window contest ({len(rows_w)} settings in the grid before this step)", "", "| window_days | min_days | model | window starts (earliest reference day) | fits |", "|---|---|---|---|---|"]
for p, L, g, st, fits, fd in rows_w:
    md.append(f"| {L} | {p['min_days']} | {p['model']} | {st} | {'yes' if fits else '**NO: before the first reading day**'} |")
md += ["", f"Not testable: window_days {bad_w}.", "", f"## Gap contest ({len(rows_g)} settings)", "",
       f"A gap fits when the feature window keeps at least {MIN_DAYS} reading days: 45 - gap + 1 >= {MIN_DAYS}, and the eligibility window still starts on or after {first.date()}.", "",
       "| gap_days | design | feature-window days | eligibility window starts | fits |", "|---|---|---|---|---|"]
for p, L, g, st, fits, fd in rows_g:
    md.append(f"| {g} | {p['design']} | {fd} | {st} | {'yes' if fits else '**NO**'} |")
md += ["", f"Gaps that do not fit: {bad_g or 'none'}. The gap contest is unchanged.", ""]
open("docs/build_log/WINDOW_LIMIT.md", "w").write("\n".join(md))
print(out); print("not testable windows:", bad_w, "| gaps that do not fit:", bad_g, "| window rows", len(rows_w), "gap rows", len(rows_g))
