"""Data of I1 (triage at ticket time). One row per ticket of population P opened before 7 Sep 2026 (the kg_v1 tickets table, row order kept), with the targets and the inputs that exist AT OPENING:

  text      short description + description (read from the ticket store in memory, never written); MiniLM sentence vectors of it are saved (results/improve_v2/i1/emb_open.npy; the texts are not)
  PC        hardware model and chassis (registry), the readings of the 7 days before the opening day (means of ten daily telemetry metrics, days with readings, Windows event 41 and driver-load errors in those days)
  history   tickets of the same PC opened in the 30 and 90 days before, and the team and fix type of the PC's latest ticket resolved before the opening
Targets: support team = the ticket's assignment group when it is one of the 205 teams of the step-21 target (else unknown); fix type = the step-21 41 types (generic types dropped): the stored type for the 8-issue
tickets, and for the other P tickets the nearest of the 50 centroids of the step-19e types to the MiniLM vector of the close note (a label, an OUTCOME: it is never an input).
NOT used, because the store holds one final record per ticket and cannot tell what was filled at opening: assignment group, resolution, close notes, close code, cause, category, subcategory, priority, impact, urgency,
contact type, configuration item, any field updated after opening. The description itself could have been edited after opening; the store cannot tell, so that residual risk is stated in the results."""

from __future__ import annotations

import pickle
import subprocess
import sys
import time
from typing import List

import numpy as np
import pandas as pd

from ew.core import paths
from ew.core.privacy import key as pc_key
from ew.improve import settings as S
from ew.kg import tickets as T1

TEXT_CHARS = 1500
METRICS = ["perf_score", "cpu_util", "mem_util", "mem_pressure", "disk_pct", "disk_free", "uptime", "event_total", "event_appcrash", "crash_count"]


def d1():
    return S.sub("i1")


def read_open_texts(tks: List[str]) -> List[str]:
    """short description + description of each ticket, in the order of `tks` (memory only)."""
    want = set(tks)
    ts = paths.get_ticket_store()
    found = {}
    for w in range(5, 37):
        d = pd.read_parquet(ts / f"2026-W{w:02d}.parquet", columns=["number", "short_description", "description"])
        d["tk"] = [pc_key(n, "tk") for n in d["number"]]
        d = d[d["tk"].isin(want)]
        sd = T1.clean(d["short_description"]).fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
        ds = T1.clean(d["description"]).fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip().str.slice(0, TEXT_CHARS)
        for tk, a, b in zip(d["tk"], sd, ds):
            found[tk] = (a + " . " + b).strip(" .")
    return [found.get(t, "") for t in tks]


def encode_child(texts: List[str], log=S.log) -> np.ndarray:
    """MiniLM vectors in a child process (torch and the boosting libraries crash together in one process here); the texts go over a pipe."""
    code = ("import pickle,sys,numpy as np\n"
            "from ew import algos\n"
            "texts=pickle.load(sys.stdin.buffer)\n"
            "e=algos.build('embedder','minilm',None,0).fit()\n"
            "out=np.zeros((len(texts),384),dtype=np.float32)\n"
            "for a in range(0,len(texts),2000):\n"
            "    out[a:a+2000]=e.encode(texts[a:a+2000])\n"
            "sys.stdout.buffer.write(pickle.dumps(out))\n")
    t0 = time.time()
    r = subprocess.run([sys.executable, "-W", "ignore", "-I", "-c", code], input=pickle.dumps(list(texts)), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"encoder exited with {r.returncode}")
    out = pickle.loads(r.stdout)
    log(f"  MiniLM: {len(texts):,} texts in {time.time() - t0:.0f} s")
    return out


def readings_before(tk: pd.DataFrame) -> pd.DataFrame:
    """Means of ten daily telemetry metrics over the 7 days before the opening day (opening day not included), days with readings, event 41 and driver-load errors in those days."""
    import duckdb
    fs = paths.get_fleet_store()
    tele = [str(fs / "telemetry" / f"2026-W{w:02d}.parquet") for w in range(5, 37)]
    evf = [str(fs / "extra" / "d3_system_events__system_events_daily" / f"2026-W{w:02d}.parquet") for w in range(5, 37)]
    import os
    evf = [f for f in evf if os.path.exists(f)]
    con = duckdb.connect()
    con.execute("SET threads=8")
    q = pd.DataFrame({"i": np.arange(len(tk)), "pc_key": tk["pc"].to_numpy(), "d": pd.to_datetime(tk["opened"]).dt.normalize().to_numpy()})
    con.register("q", q)
    sel = ", ".join(f"avg(t.{m}) AS r_{m}" for m in METRICS)
    a = con.execute(f"SELECT q.i, {sel}, count(DISTINCT t.date) AS r_days FROM q JOIN read_parquet({tele}) t ON t.pc_key = q.pc_key AND CAST(t.date AS DATE) >= CAST(q.d AS DATE) - 7 AND CAST(t.date AS DATE) < CAST(q.d AS DATE) GROUP BY q.i").df()
    e = con.execute(f"SELECT q.i, sum(coalesce(s.evid_41,0)) AS r_evid41, sum(coalesce(s.evid_219,0)+coalesce(s.evid_7026,0)) AS r_driver_err FROM q JOIN read_parquet({evf}) s ON s.pc_key = q.pc_key AND CAST(s.date AS DATE) >= CAST(q.d AS DATE) - 7 AND CAST(s.date AS DATE) < CAST(q.d AS DATE) GROUP BY q.i").df()
    out = pd.DataFrame({"i": np.arange(len(tk))}).merge(a, on="i", how="left").merge(e, on="i", how="left").drop(columns=["i"])
    return out


def history_before(tk: pd.DataFrame, team_idx: np.ndarray, fix_idx: np.ndarray) -> pd.DataFrame:
    """Per ticket: tickets of the same PC opened in the 30 / 90 days before, and the team / fix of the PC's latest ticket resolved before this opening (-1 none)."""
    n = len(tk)
    pc = tk["pc"].to_numpy()
    op = pd.to_datetime(tk["opened"]).to_numpy()
    rs = pd.to_datetime(tk["resolved"]).to_numpy()
    n30, n90 = np.zeros(n), np.zeros(n)
    lt, lf = np.full(n, -1), np.full(n, -1)
    order = np.argsort(pc, kind="stable")
    i = 0
    while i < n:
        j = i
        while j < n and pc[order[j]] == pc[order[i]]:
            j += 1
        idx = order[i:j]
        if len(idx) > 1:
            o, r = op[idx], rs[idx]
            for a, ti in enumerate(idx):
                prev = o < o[a]
                n30[ti] = (prev & (o >= o[a] - np.timedelta64(30, "D"))).sum()
                n90[ti] = (prev & (o >= o[a] - np.timedelta64(90, "D"))).sum()
                done = (r < o[a]) & ~np.isnat(r)
                if done.any():
                    k = idx[np.argmax(np.where(done, r.astype("datetime64[s]").astype("int64"), -1))]
                    lt[ti], lf[ti] = team_idx[k], fix_idx[k]
        i = j
    return pd.DataFrame({"hist_n30": n30, "hist_n90": n90, "own_last_team": lt, "own_last_fix": lf})


def build(log=S.log):
    """tickets table (saved: no text) and the MiniLM vectors of the opening text (saved). Returns (table, vectors, World)."""
    from ew.compare_v1 import kgw as KW
    p = d1() / "tickets.parquet"
    w = KW.World(log)
    if p.exists():
        return pd.read_parquet(p), np.load(d1() / "emb_open.npy"), w
    S.check_disk("i1 data")
    t0 = time.time()
    D = w.D
    t = D.t.reset_index(drop=True)
    n = len(t)
    team_cls, fix_cls = list(w.target["team"].classes), list(w.target["fixtype"].classes)
    tpos, fpos = {c: j for j, c in enumerate(team_cls)}, {c: j for j, c in enumerate(fix_cls)}
    res_ok = (t["resolved"].notna() & (t["resolved"] < S.END_VAL)).to_numpy()
    team_lab = np.where(res_ok, t["assignment_group"].to_numpy(dtype=object), None)
    team_idx = np.array([tpos.get(x, -1) if x is not None else -2 for x in team_lab])
    fix_lab = w.target["fixtype"].labels
    fix_idx = np.array([fpos.get(x, -1) if x is not None else -2 for x in fix_lab])
    # fix type of the P tickets that are not among the 8 issues: nearest centroid of the close-note vector
    other = res_ok & ~D.target
    log(f"i1 data: {n:,} P tickets, {int(D.target.sum()):,} of the 8 issues, {int(other.sum()):,} other resolved tickets get a fix type from their close note")
    notes = {}
    ts = paths.get_ticket_store()
    want = {tk: i for i, tk in enumerate(t["tk"].to_numpy()) if other[i]}
    for wk in range(5, 37):
        d = pd.read_parquet(ts / f"2026-W{wk:02d}.parquet", columns=["number", "close_notes"])
        d["tk"] = [pc_key(x, "tk") for x in d["number"]]
        d = d[d["tk"].isin(want)]
        txt = T1.clean(d["close_notes"]).fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
        for tkk, x in zip(d["tk"], txt):
            if len(x) >= 3:
                notes[want[tkk]] = x
    rows_n = np.array(sorted(notes), dtype=np.int64)
    V = encode_child([notes[r] for r in rows_n], log)
    cent = np.load(paths.get_results_dir("kg_v2") / "fixtypes" / "centroids.npy")
    from ew.kg_v2 import targets as TG2
    names = TG2.fixtype_names()
    name_of = {int(i): nm for i, nm in zip(names["fixtype"], names["name"])}
    ty = np.argmax(V @ cent.T.astype(np.float32), axis=1)
    from ew.compare_v1.kgw import GENERIC
    for r, k in zip(rows_n, ty):
        nm = name_of.get(int(k))
        fix_idx[r] = fpos.get(nm, -1) if nm not in GENERIC else -2
    del notes
    tk = t[["tk", "pc", "opened", "resolved", "res_hours", "any_target", "any_excluded"] + [f"t{i}" for i in range(S.K)]].copy()
    tk["row"] = np.arange(n)
    tk["team_idx"], tk["fix_idx"] = team_idx, fix_idx
    tk["prim"] = np.where(tk[[f"t{i}" for i in range(S.K)]].any(axis=1), tk[[f"t{i}" for i in range(S.K)]].to_numpy(bool).argmax(1), -1)
    tk["open_wk"] = pd.to_datetime(tk["opened"]).dt.isocalendar().week.to_numpy().astype(int)
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model", "chassis_type"]).drop_duplicates("pc_key").set_index("pc_key")
    tk["hw_model"] = reg["model"].reindex(tk["pc"]).fillna("unknown").to_numpy()
    tk["chassis"] = reg["chassis_type"].reindex(tk["pc"]).fillna("unknown").to_numpy()
    tk = pd.concat([tk.reset_index(drop=True), readings_before(tk).reset_index(drop=True), history_before(tk.reset_index(drop=True), team_idx, fix_idx)], axis=1)
    texts = read_open_texts(list(tk["tk"]))
    tk["text_len"] = [len(x) for x in texts]
    emb = encode_child(texts, log)
    del texts
    tk.to_parquet(p, index=False, compression="zstd")
    np.save(d1() / "emb_open.npy", emb)
    log(f"i1 data built in {time.time() - t0:.0f} s: {n:,} tickets; team labels {int((team_idx >= 0).sum()):,}, fix labels {int((fix_idx >= 0).sum()):,}")
    return tk, emb, w
