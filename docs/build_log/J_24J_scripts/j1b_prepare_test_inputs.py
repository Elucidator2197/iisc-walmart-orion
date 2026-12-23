"""24-J item 1, step B: the inputs of the triage stack for the test setting, built exactly as ew.improve.i1_data built them for validation, extended to the test tickets (read-only on stores; only counts and arrays are written).
 - combined table C = the saved I1 table (105,240 P tickets opened before 7 Sep, rows kept in place) + the new P rows of step A (opened 7 Sep - 3 Oct)
 - labels: team = assignment group among the 205 saved teams (-1 outside, -2 not resolved); fix type = nearest of the 50 saved centres to the close-note vector, generic types -> -2, stored type kept for old rows resolved before 7 Sep;
   labels exist for every resolved ticket here; the training cut (resolved before 12 Sep) is applied later as a mask
 - history inputs recomputed with i1_data.history_before on C; CHECK: the old rows' history inputs equal the saved ones
 - readings of the 7 days before opening for the test tickets with a copy of i1_data.readings_before reaching week 41; CHECK: the copy reproduces the saved values on 3,000 old rows
 - opening-text MiniLM vectors (child process) for the old rows that can train (a label of either kind) and the test tickets; the validation vectors were deleted in 22b clean-up
Writes reports/j_24j/_work/{C_table.parquet, labels_notes.npz} and models/j_24j/emb_test_setting.npy. Run: PYTHONPATH=src nice -n 10 .venv/bin/python docs/build_log/J_24J_scripts/j1b_prepare_test_inputs.py"""
import os, sys, time, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.core import paths
from ew.core.privacy import key as pc_key
from ew.improve import i1_data as DA
from ew.kg import tickets as T1
from ew.kg_v2 import targets as TG2
from ew.compare_v1.kgw import GENERIC
T0 = time.time(); lg = lambda m: print(f"[{time.time()-T0:6.0f} s] {m}", flush=True)
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
WK = ROOT / "reports/j_24j/_work"; MOD = ROOT / "models/j_24j"
CUT_LABEL = pd.Timestamp("2026-10-04")                        # labels of tickets resolved up to the last test Saturday's window (history inputs); the training cut is 12 Sep, applied later
old = pd.read_parquet(ROOT / "results/improve_v2/i1/tickets.parquet")
kg = pd.read_parquet(ROOT / "results/kg_v1/tickets/tickets.parquet", columns=["tk", "assignment_group"])
assert (kg["tk"].to_numpy() == old["tk"].to_numpy()).all()
new = pd.read_parquet(WK / "new_rows.parquet")
rs = np.load(MOD / "ranker_scores_test.npz", allow_pickle=True)
team_cls, fix_cls = list(rs["team_classes"]), list(rs["fixtype_classes"])
test_tk = rs["tk"].astype(str)
n_old = len(old)
C = pd.concat([old[["tk", "pc", "opened", "resolved", "res_hours", "any_target", "any_excluded"] + [f"t{i}" for i in range(8)]],
               new[["tk", "pc", "opened", "resolved", "res_hours", "any_target", "any_excluded"] + [f"t{i}" for i in range(8)]]], ignore_index=True)
for c in ("opened", "resolved"):
    C[c] = pd.to_datetime(C[c]).astype("datetime64[ns]")
C["row"] = np.arange(len(C)); n = len(C)
team_raw = np.concatenate([kg["assignment_group"].to_numpy(dtype=object), new["assignment_group_raw"].to_numpy(dtype=object)])
res_ok = (C["resolved"].notna() & (C["resolved"] < CUT_LABEL)).to_numpy()
tpos = {c: j for j, c in enumerate(team_cls)}; fpos = {c: j for j, c in enumerate(fix_cls)}
team_idx = np.array([(tpos.get(g, -1) if g is not None and g == g else -1) if ok else -2 for g, ok in zip(team_raw, res_ok)])
# check: old rows resolved before 7 Sep carry the saved team index
m7 = np.zeros(n, bool); m7[:n_old] = (old["resolved"].notna() & (pd.to_datetime(old["resolved"]) < "2026-09-07")).to_numpy()
assert (team_idx[m7] == old["team_idx"].to_numpy()[m7[:n_old]]).all(), "team index differs from the saved one"
lg(f"team labels: {int((team_idx >= 0).sum()):,} of {n:,} rows; old rows resolved before 7 Sep identical to the saved index ({int(m7.sum()):,})")
# ---- fix types: stored for old rows resolved before 7 Sep; others from the close note
fix_idx = np.full(n, -2, dtype=np.int64); fix_idx[:n_old] = old["fix_idx"].to_numpy()
need = res_ok & ~m7
need_rows = np.flatnonzero(need)
want = {tk: i for i, tk in enumerate(C["tk"].to_numpy()) if need[i]}
ts = paths.get_ticket_store(); notes = {}
for wk in range(5, 42):
    f = ts / f"2026-W{wk:02d}.parquet"
    if not f.exists():
        continue
    d = pd.read_parquet(f, columns=["number", "close_notes"]); d["tk"] = [pc_key(x, "tk") for x in d["number"]]; d = d[d["tk"].isin(want)]
    txt = T1.clean(d["close_notes"]).fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    for tkk, x in zip(d["tk"], txt):
        if len(x) >= 3 and want[tkk] not in notes:
            notes[want[tkk]] = x
rows_n = np.array(sorted(notes), dtype=np.int64)
lg(f"fix labels needed for {len(need_rows):,} rows resolved 7 Sep - 3 Oct; close note of 3+ characters for {len(rows_n):,}")
V = DA.encode_child([notes[r] for r in rows_n], lg); del notes
cent = np.load(paths.get_results_dir("kg_v2") / "fixtypes" / "centroids.npy").astype(np.float32)
names = TG2.fixtype_names(); name_of = {int(i): nm for i, nm in zip(names["fixtype"], names["name"])}
ty = np.argmax(V @ cent.T, axis=1)
for r, k in zip(rows_n, ty):
    nm = name_of.get(int(k)); fix_idx[r] = -2 if nm in GENERIC else fpos.get(nm, -1)
# check against the labels of the extended world on the test tickets
tl = pd.read_parquet(WK / "test_labels.parquet"); pos_of = pd.Series(np.arange(n), index=C["tk"].to_numpy())
ti = pos_of.reindex(test_tk).to_numpy().astype(int)
chk_fix = fix_idx[ti]; wf = tl["fix_true"].to_numpy()
lg(f"fix labels of the {len(ti)} test tickets: this build vs the extended world (known fix 41 types): equal for {int((np.where(wf >= 0, wf, -9) == np.where(chk_fix >= 0, chk_fix, -9)).sum())} of {len(ti)}; team: {int((np.where(tl['team_true'].to_numpy() >= 0, tl['team_true'].to_numpy(), -9) == np.where(team_idx[ti] >= 0, team_idx[ti], -9)).sum())}")
# ---- history inputs
hist = DA.history_before(C, team_idx, fix_idx)
for c in ("hist_n30", "hist_n90", "own_last_team"):
    a, b = hist[c].to_numpy()[:n_old], old[c].to_numpy()
    assert (a == b).all(), f"history input {c} of old rows differs from the saved one ({int((a != b).sum())} rows)"
bad_fix = int((hist["own_last_fix"].to_numpy()[:n_old] != old["own_last_fix"].to_numpy()).sum())
lg(f"history inputs of the old rows equal the saved ones (n30, n90, own last team); own last fix differs in {bad_fix} rows of {n_old:,}")
C["team_idx"], C["fix_idx"] = team_idx, fix_idx
for c in ("hist_n30", "hist_n90", "own_last_team", "own_last_fix"):
    C[c] = hist[c].to_numpy()
C["open_wk"] = C["opened"].dt.isocalendar().week.to_numpy().astype(int)
C["is_test"] = False; C.loc[ti, "is_test"] = True
# ---- registry
reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model", "chassis_type"]).drop_duplicates("pc_key").set_index("pc_key")
C["hw_model"] = reg["model"].reindex(C["pc"]).fillna("unknown").to_numpy(); C["chassis"] = reg["chassis_type"].reindex(C["pc"]).fillna("unknown").to_numpy()
assert (C["hw_model"].to_numpy()[:n_old] == old["hw_model"].to_numpy()).all()


# ---- readings of the 7 days before opening (copy of DA.readings_before, weeks to 41)
def readings_before(tk: pd.DataFrame, last_week: int) -> pd.DataFrame:
    import duckdb
    fs = paths.get_fleet_store()
    tele = [str(fs / "telemetry" / f"2026-W{w:02d}.parquet") for w in range(5, last_week + 1)]
    evf = [f for f in [str(fs / "extra" / "d3_system_events__system_events_daily" / f"2026-W{w:02d}.parquet") for w in range(5, last_week + 1)] if os.path.exists(f)]
    con = duckdb.connect(); con.execute("SET threads=8")
    q = pd.DataFrame({"i": np.arange(len(tk)), "pc_key": tk["pc"].to_numpy(), "d": pd.to_datetime(tk["opened"]).dt.normalize().to_numpy()}); con.register("q", q)
    sel = ", ".join(f"avg(t.{m}) AS r_{m}" for m in DA.METRICS)
    a = con.execute(f"SELECT q.i, {sel}, count(DISTINCT t.date) AS r_days FROM q JOIN read_parquet({tele}) t ON t.pc_key = q.pc_key AND CAST(t.date AS DATE) >= CAST(q.d AS DATE) - 7 AND CAST(t.date AS DATE) < CAST(q.d AS DATE) GROUP BY q.i").df()
    e = con.execute(f"SELECT q.i, sum(coalesce(s.evid_41,0)) AS r_evid41, sum(coalesce(s.evid_219,0)+coalesce(s.evid_7026,0)) AS r_driver_err FROM q JOIN read_parquet({evf}) s ON s.pc_key = q.pc_key AND CAST(s.date AS DATE) >= CAST(q.d AS DATE) - 7 AND CAST(s.date AS DATE) < CAST(q.d AS DATE) GROUP BY q.i").df()
    return pd.DataFrame({"i": np.arange(len(tk))}).merge(a, on="i", how="left").merge(e, on="i", how="left").drop(columns=["i"])


rng = np.random.RandomState(0); samp = np.sort(rng.choice(n_old, 3000, replace=False))
rb = readings_before(C.iloc[samp].reset_index(drop=True), 41)
rcols = [c for c in old.columns if c.startswith("r_")]
same = all(np.allclose(rb[c].to_numpy(float), old[c].to_numpy(float)[samp], equal_nan=True) for c in rcols)
assert same, "the copy of readings_before does not reproduce the saved readings"
lg(f"readings copy reproduces the saved readings on 3,000 old rows ({len(rcols)} columns)")
rt = readings_before(C.iloc[ti].reset_index(drop=True), 41)
for c in rcols:
    C[c] = np.nan
    C.loc[:n_old - 1, c] = old[c].to_numpy(float)
    C.loc[ti, c] = rt[c].to_numpy(float)
lg("test readings: share of test tickets with at least one reading day in the 7 days before: %.3f" % float((rt["r_days"].fillna(0) > 0).mean()))
# ---- opening texts: text length (all rows that need it) and MiniLM vectors
def read_open_texts_w(tks, last=41):
    want = set(tks); found = {}
    for w in range(5, last + 1):
        f = ts / f"2026-W{w:02d}.parquet"
        if not f.exists():
            continue
        d = pd.read_parquet(f, columns=["number", "short_description", "description"]); d["tk"] = [pc_key(x, "tk") for x in d["number"]]; d = d[d["tk"].isin(want)]
        sd = T1.clean(d["short_description"]).fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
        ds = T1.clean(d["description"]).fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip().str.slice(0, DA.TEXT_CHARS)
        for tkk, a, b in zip(d["tk"], sd, ds):
            found[tkk] = (a + " . " + b).strip(" .")
    return [found.get(t, "") for t in tks]
tl_test = read_open_texts_w(list(C["tk"].to_numpy()[ti]))
tlen_old = old["text_len"].to_numpy(float)
C["text_len"] = np.nan; C.loc[:n_old - 1, "text_len"] = tlen_old; C.loc[ti, "text_len"] = [len(x) for x in tl_test]
emb_rows = np.flatnonzero(((team_idx >= 0) | (fix_idx >= 0)) & (np.arange(n) < n_old))
lg(f"embedding {len(emb_rows):,} old tickets with a label + {len(ti)} test tickets (about 10 min)")
txt_old = read_open_texts_w(list(C["tk"].to_numpy()[emb_rows]), 36)
E = np.zeros((n, 384), dtype=np.float32)
E[emb_rows] = DA.encode_child(txt_old, lg); del txt_old
E[ti] = DA.encode_child(tl_test, lg)
np.save(MOD / "emb_test_setting.npy", E)
C.to_parquet(WK / "C_table.parquet", index=False)
np.save(WK / "test_rows.npy", ti)
lg(f"done: table {len(C):,} rows, test rows {len(ti)}")
