"""24-K item 8: triage (opening text) against the alert-time ranker on the validation (1,346) and test (747) scorable tickets.
REFITS (listed in K_24K.md): the I1 triage stack is refitted for BOTH settings with the code and settings of ew.improve.i1_triage (TF-IDF + SGD logistic regression; MiniLM + multinomial logistic regression; LightGBM LambdaRank over 25 candidates:
15 leaves, learning rate 0.05, 200 trees, min 50 per leaf, rows and columns 0.8, seed 0), out-of-fold inputs as before:
  validation setting: labelled tickets opened up to ISO week 31 and resolved before 8 Aug; stack rows W22-W31 in 5 two-week folds (as the saved run)
  test setting      : labelled tickets opened up to ISO week 36 and resolved before 12 Sep; stack rows W27-W36 in 5 two-week folds (the same ten weeks before the first Saturday)
Ranker input of the stack: the saved ranker scores of results/improve_v2/i1 (out-of-fold W22-W31, W32-W36) for training rows; the alert-time ranker (LTRH, saved) for the frame tickets of both frames.
The stack code is checked against the saved validation run in j0_validation_repro.py (identical top 3 on all 16,076 / 11,672 validation tickets).
Needs k3 outputs. Writes reports/k_24k/item8_*.csv and models/k_24k/triage_*. Run: PYTHONPATH=src nice -n 10 .venv/bin/python docs/build_log/K_24K_scripts/k4_triage_both_frames.py"""
import os, sys, time, shutil, json, pickle
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "docs/build_log/J_24J_scripts"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
from jcommon import *
from ew.core import paths
from ew.core.privacy import key as pc_key
from ew.improve import i1_data as DA
from ew.kg import tickets as T1
from ew.kg_v2 import targets as TG2
from ew.compare_v1.kgw import GENERIC
import scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
T0 = time.time(); lg = lambda m: print(f"[{time.time()-T0:6.0f} s] {m}", flush=True)
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
WK = ROOT / "reports/k_24k/_work"; MOD = ROOT / "models/k_24k"; OUT = ROOT / "reports/k_24k"
old = pd.read_parquet(ROOT / "results/improve_v2/i1/tickets.parquet")
kg = pd.read_parquet(ROOT / "results/kg_v1/tickets/tickets.parquet", columns=["tk", "assignment_group"]); assert (kg["tk"].to_numpy() == old["tk"].to_numpy()).all()
new = pd.read_parquet(WK / "new_rows.parquet"); FL = pd.read_parquet(WK / "frame_labels.parquet")
cls = np.load(MOD / "classes.npz"); team_cls, fix_cls = list(cls["team"]), list(cls["fixtype"])
n_old = len(old)
base_cols = ["tk", "pc", "opened", "resolved", "res_hours", "any_target", "any_excluded"] + [f"t{i}" for i in range(8)]
C = pd.concat([old[base_cols], new[base_cols]], ignore_index=True)
for c in ("opened", "resolved"):
    C[c] = pd.to_datetime(C[c]).astype("datetime64[ns]")
n = len(C)
team_raw = np.concatenate([kg["assignment_group"].to_numpy(dtype=object), new["assignment_group_raw"].to_numpy(dtype=object)])
res_ok = (C["resolved"].notna() & (C["resolved"] < pd.Timestamp("2026-10-04"))).to_numpy()
tpos = {c: j for j, c in enumerate(team_cls)}; fpos = {c: j for j, c in enumerate(fix_cls)}
team_idx = np.array([(tpos.get(g, -1) if g is not None and g == g else -1) if ok else -2 for g, ok in zip(team_raw, res_ok)])
m7 = np.zeros(n, bool); m7[:n_old] = (old["resolved"].notna() & (pd.to_datetime(old["resolved"]) < "2026-09-07")).to_numpy()
assert (team_idx[m7] == old["team_idx"].to_numpy()[m7[:n_old]]).all()
fix_idx = np.full(n, -2, dtype=np.int64); fix_idx[:n_old] = old["fix_idx"].to_numpy()
need = res_ok & ~m7; want = {tk: i for i, tk in enumerate(C["tk"].to_numpy()) if need[i]}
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
V = DA.encode_child([notes[r] for r in rows_n], lg); del notes
cent = np.load(paths.get_results_dir("kg_v2") / "fixtypes" / "centroids.npy").astype(np.float32)
names = TG2.fixtype_names(); name_of = {int(i): nm for i, nm in zip(names["fixtype"], names["name"])}
for r, k in zip(rows_n, np.argmax(V @ cent.T, axis=1)):
    nm = name_of.get(int(k)); fix_idx[r] = -2 if nm in GENERIC else fpos.get(nm, -1)
pos_of = pd.Series(np.arange(n), index=C["tk"].to_numpy())
FL["row"] = pos_of.reindex(FL["tk"]).to_numpy().astype(int)
chk = FL[FL.fix_known]; lg(f"fix labels of frame tickets with a known fix in the extended world: this build agrees for {int((fix_idx[chk.row] == chk.fix_true.to_numpy()).sum())} of {len(chk)}")
hist = DA.history_before(C, team_idx, fix_idx)
for c in ("hist_n30", "hist_n90", "own_last_team"):
    assert (hist[c].to_numpy()[:n_old] == old[c].to_numpy()).all(), c
lg("history inputs of the old rows equal the saved ones")
C["team_idx"], C["fix_idx"] = team_idx, fix_idx
for c in ("hist_n30", "hist_n90", "own_last_team", "own_last_fix"):
    C[c] = hist[c].to_numpy()
C["open_wk"] = C["opened"].dt.isocalendar().week.to_numpy().astype(int)
reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model"]).drop_duplicates("pc_key").set_index("pc_key")
C["hw_model"] = reg["model"].reindex(C["pc"]).fillna("unknown").to_numpy(); assert (C["hw_model"].to_numpy()[:n_old] == old["hw_model"].to_numpy()).all()
frame_rows = FL["row"].to_numpy(); new_frame = frame_rows[frame_rows >= n_old]
rcols = [c for c in old.columns if c.startswith("r_")]
for c in rcols + ["text_len"]:
    C[c] = np.nan; C.loc[:n_old - 1, c] = old[c].to_numpy(float)


def readings_before(tk, last_week=41):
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


samp = np.sort(np.random.RandomState(0).choice(n_old, 3000, replace=False)); rb = readings_before(C.iloc[samp].reset_index(drop=True))
assert all(np.allclose(rb[c].to_numpy(float), old[c].to_numpy(float)[samp], equal_nan=True) for c in rcols), "readings copy does not reproduce the saved readings"
rt = readings_before(C.iloc[new_frame].reset_index(drop=True))
for c in rcols:
    C.loc[new_frame, c] = rt[c].to_numpy(float)
lg(f"readings copy reproduces the saved readings (3,000 old rows); computed for {len(new_frame):,} new frame tickets")


def read_open_texts_w(tks, last):
    wantt = set(tks); found = {}
    for w in range(5, last + 1):
        f = ts / f"2026-W{w:02d}.parquet"
        if not f.exists():
            continue
        d = pd.read_parquet(f, columns=["number", "short_description", "description"]); d["tk"] = [pc_key(x, "tk") for x in d["number"]]; d = d[d["tk"].isin(wantt)]
        sd = T1.clean(d["short_description"]).fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
        ds = T1.clean(d["description"]).fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip().str.slice(0, DA.TEXT_CHARS)
        for tkk, a, b in zip(d["tk"], sd, ds):
            found[tkk] = (a + " . " + b).strip(" .")
    return [found.get(t, "") for t in tks]


texts_new = read_open_texts_w(list(C["tk"].to_numpy()[new_frame]), 41)
C.loc[new_frame, "text_len"] = [len(x) for x in texts_new]
emb_rows = np.unique(np.concatenate([np.flatnonzero(((team_idx >= 0) | (fix_idx >= 0)) & (np.arange(n) < n_old)), frame_rows[frame_rows < n_old]]))
lg(f"opening texts: {len(emb_rows):,} old tickets + {len(new_frame):,} new frame tickets to embed (about 10 min)")
txt_old = read_open_texts_w(list(C["tk"].to_numpy()[emb_rows]), 36)
E = np.zeros((n, 384), dtype=np.float32); E[emb_rows] = DA.encode_child(txt_old, lg); E[new_frame] = DA.encode_child(texts_new, lg)
texts_all = {int(r): t for r, t in zip(emb_rows, txt_old)}; texts_all.update({int(r): t for r, t in zip(new_frame, texts_new)}); del txt_old
np.save(MOD / "emb_frames_setting.npy", E); C.to_parquet(WK / "C_table_k.parquet", index=False)
lg("inputs built and saved")

# ---------------------------------------------------------------- settings
wk = C["open_wk"].to_numpy(int); resolved = C["resolved"]
y = {"team": team_idx, "fix": fix_idx}
lt_saved = {k: np.load(ROOT / f"results/improve_v2/i1/ltr_{k}.npz", allow_pickle=True) for k in ("team", "fix")}
SETTINGS = {"validation": dict(op_max=31, cut=pd.Timestamp("2026-08-08"), first=22, folds=[[22, 23], [24, 25], [26, 27], [28, 29], [30, 31]]),
            "test": dict(op_max=36, cut=pd.Timestamp("2026-09-12"), first=27, folds=[[27, 28], [29, 30], [31, 32], [33, 34], [35, 36]])}
KMAP = {"team": "team", "fix": "fixtype"}
is_old = np.arange(n) < n_old
NOTE_ONLY_FLAG = dict(zip(FL["tk"], FL["fix_note_only"]))
out_rows, pair_rows = [], []
for sname, st in SETTINGS.items():
    fr = FL[FL.frame == sname].reset_index(drop=True); ev_idx = fr["row"].to_numpy()
    rs = np.load(MOD / f"ranker_scores_{sname}.npz", allow_pickle=True); assert (rs["tk"].astype(str) == fr["tk"].to_numpy().astype(str)).all()
    pcs = C["pc"].to_numpy()[ev_idx]; hrs = np.nan_to_num(C["res_hours"].to_numpy(float)[ev_idx])
    pool = np.flatnonzero((wk <= st["op_max"]) & is_old)
    tf = TfidfVectorizer(ngram_range=(1, 2), min_df=5, max_features=150000, sublinear_tf=True, lowercase=True, dtype=np.float32)
    tf.fit([texts_all[int(r)] for r in pool if int(r) in texts_all]); lg(f"[{sname}] TF-IDF fitted ({len(tf.vocabulary_):,} terms)")
    rows_x = np.unique(np.concatenate([pool[(y["team"][pool] >= 0) | (y["fix"][pool] >= 0)], ev_idx]))
    Xm = tf.transform([texts_all.get(int(r), "") for r in rows_x]).tocsr()
    Psel = sp.csr_matrix((np.ones(len(rows_x), np.float32), (rows_x, np.arange(len(rows_x)))), shape=(n, len(rows_x)))
    X = (Psel @ Xm).tocsr()
    for kind in ("team", "fix"):
        ncls = len(team_cls if kind == "team" else fix_cls)
        train_ok = (wk <= st["op_max"]) & (resolved < st["cut"]).to_numpy() & (y[kind] >= 0) & is_old
        oof_idx = np.flatnonzero(train_ok & (wk >= st["first"]))
        oof_a = np.zeros((len(oof_idx), ncls), np.float32); oof_b = np.zeros_like(oof_a)
        for weeks in st["folds"]:
            held = np.isin(wk[oof_idx], weeks); trn = np.flatnonzero(train_ok & ~np.isin(wk, weeks))
            oof_a[held] = T.scores_a(X, y[kind], trn, oof_idx[held], ncls); oof_b[held] = T.scores_b(E, y[kind], trn, oof_idx[held], ncls)
        trn = np.flatnonzero(train_ok); ev_a = T.scores_a(X, y[kind], trn, ev_idx, ncls); ev_b = T.scores_b(E, y[kind], trn, ev_idx, ncls)
        lg(f"[{sname}/{kind}] text models: {len(trn):,} training tickets, {len(oof_idx):,} stack rows, {len(ev_idx):,} frame tickets scored")
        lt = lt_saved[kind]
        ltr_tr = {"score": np.concatenate([lt["score_train"], lt["score_val"]]), "tk": np.concatenate([lt["tk_train"], lt["tk_val"]])}
        ltr_ev = {"score": rs[f"{KMAP[kind]}_LTRH"], "tk": rs["tk"].astype(str)}
        D = DD(C, {kind: list(range(ncls))}, y, wk)
        sc, rec, _ = stack_fit_predict(D, kind, train_ok, st["folds"], oof_idx, oof_a, oof_b, ltr_tr, ev_idx, ev_a, ev_b, ltr_ev, lg)
        np.save(MOD / f"triage_scores_{sname}_{kind}.npy", sc.astype(np.float32))
        true = fr["team_true"].to_numpy() if kind == "team" else fr["fix_true"].to_numpy()
        ht = T.hit_rates(sc, true); hr = T.hit_rates(rs[f"{KMAP[kind]}_LTRH"], true)
        if kind == "team":
            subsets = {"known team": fr["team_known"].to_numpy(bool)}
        else:
            subsets = {"all known types": fr["fix_known"].to_numpy(bool), "real fixes only": fr["fix_known"].to_numpy(bool) & ~fr["fix_note_only"].to_numpy(bool)}
        for sub, g in subsets.items():
            for meas, key in (("first", "h1"), ("top3", "h3")):
                if kind == "fix" and meas == "first":
                    continue
                a, b = ht[key], hr[key]
                row = dict(setting=sname, target=kind, subset=sub, base=int(g.sum()), measure=meas, triage_right=int((a & g).sum()), ranker_right=int((b & g).sum()),
                           triage_share=float((a & g).sum() / g.sum()), ranker_share=float((b & g).sum() / g.sum()))
                d = boot_diff(np.where(g, a, False), np.where(g, b, False), pcs); row.update({f"diff_{k}": v for k, v in d.items()})
                if meas == "first":
                    row["hours_share_triage"] = float(hrs[g & ht["h1"]].sum() / max(hrs[g].sum(), 1e-9)); row["hours_share_ranker"] = float(hrs[g & hr["h1"]].sum() / max(hrs[g].sum(), 1e-9)); row["base_hours"] = float(hrs[g].sum())
                out_rows.append(row)
        pd.DataFrame(out_rows).to_csv(OUT / "item8_triage_vs_ranker.csv", index=False)
pd.set_option("display.width", 250); print(pd.DataFrame(out_rows).round(3).to_string())
lg("done")
