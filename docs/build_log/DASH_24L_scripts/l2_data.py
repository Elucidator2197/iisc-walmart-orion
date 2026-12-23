"""24-L: everything the four pages show that comes from the week-15 list (saved results only; no refit, no new data; validation weeks 11-15 and the training weeks).
Writes the pickle of page data to the scratch folder, and aggregate CSV/JSON (no PC key, no name) to reports/dash_24l/.
    PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/DASH_24L_scripts/l2_data.py"""
import json, math, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "<project>/docs/build_log/DASH_24L_scripts")
import l_common as LC
C, B, V4, V5, ROOT, OUT = LC.C, LC.B, LC.V4, LC.V5, LC.ROOT, LC.OUT
from ew.core import paths
from ew.direct_daily import features as F
from ew.kg import settings as KS
SCR = C.SCRATCH
NOTE = C.NOTE_ONLY
LETTERS = [c for c in "BCDEFGHIJKLMNOPQRSTUVWYZ"]

# ---------------------------------------------------------------- number words (two significant figures, whole days)
def sig2(v):
    v = float(v)
    if v == 0:
        return "0"
    d = 1 - int(math.floor(math.log10(abs(v))))
    r = round(v, d)
    if abs(r) >= 100:
        return f"{int(round(r)):,}"
    s = f"{r:.{max(d, 0)}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s
def pct2(x):                                                    # x in percent
    return ("<0.01%" if x < 0.01 else sig2(x) + "%")
def chance2(p):                                                 # p a probability
    return pct2(100 * float(p))
B.num = sig2
B.days_text = lambda d: f"{int(round(d))} days"

pk = json.loads((ROOT / "reports/dash_24d/_pick.json").read_text())
cap, A, S, cls, _ = C.load_week15()
D = cap["D"]; status = cap["status"]
L = D.L.reset_index(drop=True)
assert len(L) == 2890 and (L["rank"].to_numpy() == np.arange(1, 2891)).all()
real = {c for c in cls} - set(NOTE)
rule = pd.read_csv(OUT / "item1_fix_rule_per_issue.csv")
shown = {i: set(g.loc[g["passes"], "code"]) for i, g in rule.groupby("issue_index")}
kidx = pd.Series(np.arange(len(A)), index=pd.MultiIndex.from_frame(A[["pc_key", "issue"]]))
t_ix = {t: i for i, t in enumerate(D.labels["teams"])}
label = lambda c: B.FIX_NAMES.get(c, c)

# ---------------------------------------------------------------- hardware-model masks
pcs = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model", "chassis_type"]).drop_duplicates("pc_key").set_index("pc_key")
TOP = pd.read_csv(ROOT / "reports/examiner_21q/q8_top_models_driver.csv")["model"].iloc[0]
cnt = L["model"].value_counts()
needed = set(L["model"].iloc[1970:1980]) | {L["model"].iloc[pk["row"]]}       # the models that appear on the four pages (rows 1,971-1,980 and the example PC)
order_models = [m for m in cnt.index if m != TOP and m in needed]               # letters by the number of alerts on the week-15 list, A and X skipped
mask = {TOP: "Hardware model X"}
for m, ch in zip(order_models, LETTERS):
    mask[m] = f"Model {ch}"
if TOP not in needed:
    mask.pop(TOP) if False else None
assert len({v for v in mask.values()}) == len(mask) and "Model A" not in mask.values() and "Model X" not in mask.values()
chassis_of = {m: pcs.loc[pcs["model"] == m, "chassis_type"].value_counts().index[0] for m in mask}
ch_counts_X = pcs.loc[pcs["model"] == TOP, "chassis_type"].value_counts().to_dict()
isX_alert = (L["model"] == TOP).to_numpy()

# ---------------------------------------------------------------- fix shown for every alert (the display rule; nothing else changes)
ai_all = kidx.reindex(pd.MultiIndex.from_frame(L[["pc_key", "issue"]])).to_numpy().astype(int)
order_all = np.argsort(-S[ai_all], axis=1, kind="stable")
def shown_fix(o_row, issue, n=10, limit=1):
    out = []
    for j, o in enumerate(o_row[:n]):
        if cls[o] in real and cls[o] in shown[int(issue)]:
            out.append((cls[o], j + 1))
            if len(out) == limit:
                break
    return out
first_fix = [(shown_fix(o, i) or [(None, None)])[0] for o, i in zip(order_all, L["issue"])]
places = np.array([p if p else 0 for _, p in first_fix])
buckets = {"rank 1": int((places == 1).sum()), "rank 2-3": int(((places >= 2) & (places <= 3)).sum()), "rank 4-10": int(((places >= 4) & (places <= 10)).sum()), "none": int((places == 0).sum())}
by_issue_b = {}
for i in range(8):
    m = (L["issue"].to_numpy() == i)
    if m.any():
        pl = places[m]; by_issue_b[B.FULL_SHOWN[i]] = {"alerts": int(m.sum()), "rank 1": int((pl == 1).sum()), "rank 2-3": int(((pl >= 2) & (pl <= 3)).sum()), "rank 4-10": int(((pl >= 4) & (pl <= 10)).sum()), "none": int((pl == 0).sum())}
shown_codes = pd.Series([c for c, _ in first_fix if c]).value_counts().to_dict()
# the old rule (first real fix in the ranker's order, note-only skipped) for comparison
old_first = [next(((cls[o], j + 1) for j, o in enumerate(r) if cls[o] in real), (None, None)) for r in order_all]
changed = int(sum(1 for a, b in zip(first_fix, old_first) if a[0] != b[0]))

# ---------------------------------------------------------------- reason text
plan = F.Plan(gap=1)
daily = lambda name: name in plan.src
sat = D.day
t_hist = pd.read_parquet(KS.root() / "tickets" / "tickets.parquet", columns=["opened", "any_target"])
N_HIST = int(round((sat - t_hist.loc[t_hist["any_target"], "opened"].min()) / pd.Timedelta(days=1)))
def reason(r, k):
    meaning, v, fl, yn = r[f"r{k}_meaning"], r[f"r{k}_value"], r[f"r{k}_fleet"], bool(r[f"r{k}_is_yes_no"])
    t = str(meaning)
    m = __import__("re").match(r"driver no\. (\d+)", t)
    if m:
        return f"Installed driver", f"Driver {m.group(1)} {'present' if v >= 0.5 else 'missing'}", f"on {pct2(100 * fl)[:-1] if 100*fl>=1 else pct2(100*fl)[:-1]}% of PCs"
    m = __import__("re").match(r"application no\. (\d+)", t)
    if m:
        return f"Installed software", f"App {m.group(1)} {'present' if v >= 0.5 else 'missing'}", f"on {pct2(100 * fl)[:-1]}% of PCs"
    m = __import__("re").match(r"days since last ticket: (.+)$", t)
    if m:
        what = "any issue" if m.group(1) == "any issue" else B.ISSUE_WORDS.get(m.group(1), m.group(1))
        head = "Last ticket" if what == "any issue" else f"Last {what} ticket"
        val = f"none in the last {N_HIST} days" if v >= 365 else f"{int(round(v))} days ago"
        tail = f"most PCs: no ticket in the last {N_HIST} days" if fl >= 330 else f"most PCs: {int(round(fl))} days"
        return head, val, tail
    h, v_, tl, sep = B.plain(meaning, v, fl, yn)
    return B.clean(h), B.clean(v_), B.clean(tl)
def reason_line(r, k):
    h, v_, tl = reason(r, k)
    if h == "Installed driver" or h == "Installed software":
        return f"{h}: {v_}" + (f" ({tl})" if tl else "")
    sep = " " if (h.startswith("Last ") and h.endswith("ticket") and "ago" in v_) else ": "
    return f"{h}{sep}{v_}" + (f" ({tl})" if tl else "")

def row_dict(i):
    r = L.iloc[i]
    ai = int(ai_all[i]); code, place = first_fix[i]
    ks = [k for k in (1, 2, 3) if pd.notna(r[f"r{k}_meaning"])]
    top_k = 1
    sec = None
    if not daily(r["r1_input"]):
        for k in (2, 3):
            if pd.notna(r[f"r{k}_meaning"]) and daily(r[f"r{k}_input"]):
                sec = reason_line(r, k); break
    mdl = r["model"]
    return {"rank": int(r["rank"]), "issue": B.ISSUES[int(r["issue"])], "issue_full": B.FULL_SHOWN[int(r["issue"])], "issue_index": int(r["issue"]), "chassis": chassis_of[mdl], "model_mask": mask[mdl],
            "chance": float(r["score"]), "chance_txt": chance2(r["score"]), "reason": reason_line(r, 1), "reading": sec, "fix_code": code, "fix_place": place,
            "fix_txt": (f"{label(code)} (ranker's #{place})" if code else "No matching past fix; see the standard steps"), "team": D.teams[t_ix[A.iloc[ai]["team1"]]],
            "status": status[int(r["rank"])][1], "status_kind": status[int(r["rank"])][0], "r_inputs": [r[f"r{k}_input"] for k in (1, 2, 3)]}
rows = [row_dict(i) for i in range(1970, 1980)]
old = json.loads((ROOT / "reports/dash_24d/_facts.json").read_text())["main"]["rows"]
same_rows = [(o["rank"], o["issue"], o["outcome"]) for o in old] == [(x["rank"], x["issue_full"], x["status"]) for x in rows]

# ---------------------------------------------------------------- the example PC
ri = pk["row"]; r = L.iloc[ri]; assert int(r["rank"]) == pk["rank"]
ai = int(ai_all[ri]); o = order_all[ri]
fixes3 = shown_fix(o, r["issue"], 10, 3)
tm3 = [D.teams[t_ix[A.iloc[ai][f"team{j}"]]] for j in (1, 2, 3)]
series0 = np.array([np.nan if x is None else x for x in pk["series"]], float)
k = pk["reason_position"]
# the days the PC did not report (no telemetry row): read the 43 daily values again (validation window, ends the day before the Saturday) so that the line can be broken there
import duckdb
con = duckdb.connect(); con.execute("SET memory_limit='2GB'; SET threads=1")
Arr = F.load_arrays(con, plan, np.array([r["pc_key"]], dtype=object), sat - pd.Timedelta(days=43), sat - pd.Timedelta(days=1))
sn, col, _ = plan.src[r[f"r{k}_input"]]
v43 = Arr[sn][0, :, plan.cols[sn].index(col)].astype(float)
rep = np.isfinite(Arr["telemetry"][0, :, 0])
same_vals = bool(np.allclose(np.nan_to_num(v43, nan=-1), np.nan_to_num(series0, nan=-1)))
series = np.where(rep, v43, np.nan)
print("example chart: reporting days", int(rep.sum()), "of", len(rep), "; saved series identical to re-read:", same_vals, "; values on non-reporting days:", np.unique(v43[~rep]).tolist())
why = []
pushes = np.array([abs(float(r[f"r{kk}_push"])) if pd.notna(r[f"r{kk}_push"]) else 0.0 for kk in (1, 2, 3)]); mx = pushes.max() or 1.0
for j, kk in enumerate((1, 2, 3)):
    if pd.isna(r[f"r{kk}_meaning"]):
        continue
    h, v_, tl = reason(r, kk)
    why.append({"head": h, "detail": (v_ + (f" · {tl}" if tl else "")), "bar": float(pushes[j] / mx), "daily": daily(r[f"r{kk}_input"])})
peak = float(np.nanmax(series))
pc = {"rank": int(r["rank"]), "issue": B.ISSUES[int(r["issue"])], "issue_full": B.FULL_SHOWN[int(r["issue"])], "issue_index": int(r["issue"]), "chance_txt": chance2(r["score"]), "status": status[int(r["rank"])][1],
      "chassis": chassis_of[r["model"]], "model_mask": mask[r["model"]], "days_with_reading": int(rep.sum()), "n_days": int(len(rep)), "reporting_mask": [bool(x) for x in rep], "saved_series_equals_reread": same_vals, "tickets_90d": int(r["tickets_90d"]), "series": [None if not np.isfinite(x) else float(x) for x in series],
      "chart_title": B.reading_title(r[f"r{k}_meaning"]), "reading_meaning": str(r[f"r{k}_meaning"]), "peak": peak, "why": why, "issue_chances": {B.ISSUES[i]: chance2(r[f"p{i}"]) for i in range(8)},
      "issue_chance_raw": {B.ISSUES[i]: float(r[f"p{i}"]) for i in range(8)},
      "fixes": [{"code": c, "label": label(c), "place": p} for c, p in fixes3], "teams": tm3, "steps": C.STEPS[B.FULL_SHOWN[int(r["issue"])]],
      "recorded_fix_code": pk["ticket_fix_code"], "recorded_is_note_only": pk["ticket_fix_is_note_only"], "first_shown_is_recorded": bool(fixes3 and fixes3[0][0] == pk["ticket_fix_code"]),
      "team_first_is_recorded": pk["team_right_at_1"], "raw_order_top5": [(cls[x], j + 1) for j, x in enumerate(o[:6])]}

# ---------------------------------------------------------------- facts: ties at the top of the list, issue shares
top_score = L["score"].max(); tied = L["score"] == top_score
facts = {"n_tied_at_top": int(tied.sum()), "n_tied_on_X": int((tied & isX_alert).sum()), "top_score": float(top_score), "X_alerts_on_list": int(isX_alert.sum()), "X_chassis_counts_registry": {str(a): int(b) for a, b in ch_counts_X.items()},
         "N_history_days": N_HIST, "same_rows_as_24d": bool(same_rows), "rank_buckets_first_fix_week15_1pct": buckets, "buckets_by_issue": by_issue_b, "first_fix_shown_counts": shown_codes,
         "alerts_where_first_fix_differs_from_the_24d_rule": changed, "n_models_masked": len(mask), "letters_used": sorted(v for v in mask.values())}
(OUT / "_facts_l2.json").write_text(json.dumps(facts, indent=1))
pickle.dump({"rows": rows, "pc": pc, "facts": facts, "mask_letters": len(mask)}, open(SCR / "l24_pagedata.pkl", "wb"))
print(json.dumps(facts, indent=1))
for x in rows:
    print(x["rank"], x["issue"], x["model_mask"], x["chassis"], x["chance_txt"], "|", x["reason"], "|", x["reading"], "|", x["fix_txt"], "|", x["team"], x["status"])
print({k: v for k, v in pc.items() if k not in ("series",)})
