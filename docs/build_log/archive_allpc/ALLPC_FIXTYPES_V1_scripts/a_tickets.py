"""ALLPC_FIXTYPES_V1, script a: the tickets of the 11 issues (10 predicted + Network connectivity), each once, with their fix type and support team. Read only; no model fitting; no data change.

Population = ALLPC_SPLIT_V1 (Windows + Mac + VM, readings before the ticket, conflicting links removed, short-name links dropped, rules C1-C10, each ticket once under its first issue in the fixed order of
`reports/allpc_split_v1/issue_order.csv`); the counts per issue and block are checked against `table3_per_issue_each_once.csv` before anything else is done.
Fix type = the nearest of the 50 centroids of KG_V2 (`results/kg_v2/fixtypes/centroids.npy`; inference only, nothing refitted) to the MiniLM vector of the close note; a note counts when it has 3+ characters
(KG_V2) and a type is given only when the note holds at least one dictionary word (lower case, 3+ letters, /usr/share/dict/words minus first names, as the labels of KG_V2). Close-note text is read in memory,
embedded in a child process over a pipe and never written. The scratch table (hashed ticket key, week, hours, issue, team, flags, type) goes to the session scratchpad, never to docs/ or reports/.

Run: .venv/bin/python -I docs/build_log/ALLPC_FIXTYPES_V1_scripts/a_tickets.py <scratch dir>
"""
import glob
import pickle
import re
import shutil
import subprocess
import sys
import textwrap
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OLD = ROOT / "docs" / "build_log" / "ALLPC_EDA_V1_scripts"
sys.path.insert(0, str(OLD))
sys.path.insert(0, str(ROOT / "src"))

import duckdb
import numpy as np
import pandas as pd

import p2_tickets as P2
import p3_issues as P3

SCR = Path(sys.argv[1])
TICKETS = ROOT / "data" / "store" / "tickets_refresh_vpn1"
REG = ROOT / "data" / "store" / "fleet" / "pcs.parquet"
POP_P = ROOT / "results" / "issue_b_refresh" / "population" / "P.parquet"
SPLIT = ROOT / "reports" / "allpc_split_v1"
FIXDIR = ROOT / "results" / "kg_v2" / "fixtypes"
WORK = ["Windows", "Mac", "VM"]
FLOOR = 22 * 10 ** 9
ELEVEN = ["Slow / unresponsive", "Driver reinstall", "Component failure", "Windows OS issue", "Wi-Fi", "Freezing / hanging", "Disk space / storage", "Crash / blue screen / restart", "Boot / power", "Battery / charger",
          "Network connectivity"]
NAME_LIKE = {"tam"}
STOP_EXTRA = {"please", "thank", "thanks", "hello", "regards", "user", "ticket", "issue", "incident", "kindly", "request"}


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def guard(where=""):
    if shutil.disk_usage(str(ROOT / "data")).free < FLOOR:
        print(f"STOP: free disk under 22 GB at {where}")
        raise SystemExit(3)


def dictionary() -> set:
    words = set()
    with open("/usr/share/dict/words", encoding="utf-8", errors="ignore") as f:
        for w in f:
            w = w.strip()
            if re.fullmatch(r"[a-z]{3,}", w):
                words.add(w)
    with open("/usr/share/dict/propernames", encoding="utf-8", errors="ignore") as f:
        words -= {w.strip().lower() for w in f}
    return words - NAME_LIKE


def encode_child(texts):
    code = ("import pickle,sys,numpy as np\n"
            "from ew import algos\n"
            "texts=pickle.load(sys.stdin.buffer)\n"
            "e=algos.build('embedder','minilm',None,0).fit()\n"
            "out=np.zeros((len(texts),384),dtype=np.float32)\n"
            "for a in range(0,len(texts),2000):\n"
            "    out[a:a+2000]=e.encode(texts[a:a+2000])\n"
            "sys.stdout.buffer.write(pickle.dumps(out))\n")
    t0 = time.time()
    r = subprocess.run([str(ROOT / ".venv" / "bin" / "python"), "-W", "ignore", "-I", "-c", code], input=pickle.dumps(list(texts)), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"encoder exited with {r.returncode}")
    out = pickle.loads(r.stdout)
    log(f"  MiniLM: {len(texts):,} close notes in {time.time() - t0:.0f} s")
    return out


def main():
    guard("start")
    SCR.mkdir(parents=True, exist_ok=True)
    files = sorted(glob.glob(str(TICKETS / "2026-W*.parquet")))
    t = pd.concat([pd.read_parquet(f, columns=["number", "opened_at", "resolved_at"]) for f in files], ignore_index=True)
    t["opened"] = pd.to_datetime(t["opened_at"], errors="coerce")
    t["resolved"] = pd.to_datetime(t["resolved_at"], errors="coerce")
    t["h"] = (t["resolved"] - t["opened"]).dt.total_seconds() / 3600
    t["week"] = t["opened"].dt.isocalendar().week.astype(int)
    lk = pd.read_parquet(TICKETS / "ticket_links.parquet")[["number", "pc_key_fleet", "link_fleet"]].rename(columns={"pc_key_fleet": "pc", "link_fleet": "link_rule"})
    t = t.merge(lk, on="number", how="left")
    tied = t["pc"].notna()
    with Pool(6, initializer=P2._init, initargs=(set(t.loc[tied, "number"]),)) as pool:
        k = pd.concat(pool.map(P2.one, files), ignore_index=True)
    tt = t[tied].merge(k, on="number", how="left")
    tt["conflict"] = (tt[["k_full", "k_short", "k_serial", "k_text"]].nunique(axis=1) > 1).to_numpy()
    con = duckdb.connect()
    con.execute(f"SET memory_limit='8GB'; SET threads=6; SET temp_directory='{SCR}'; SET max_temp_directory_size='3GB'")
    reg = con.execute(f"""SELECT pc_key AS pc, CASE exclusion WHEN 'in' THEN 'Windows' WHEN 'Mac' THEN 'Mac' WHEN 'virtual machine' THEN 'VM'
        WHEN 'retired' THEN 'retired' WHEN 'Mac (retired)' THEN 'retired' WHEN 'other (retired)' THEN 'retired' WHEN 'virtual machine (retired)' THEN 'retired'
        WHEN 'not Windows' THEN 'other' WHEN 'chassis type not among store PCs' THEN 'other' WHEN 'ambiguous name (case variants with disjoint serials)' THEN 'other' ELSE 'no profile' END AS ptype
        FROM read_parquet('{REG}')""").df()
    tt = tt.merge(reg, on="pc", how="left")
    P = pd.read_parquet(POP_P, columns=["pc", "opened"])
    P["opened"] = pd.to_datetime(P["opened"])
    pk = set(zip(P["pc"], P["opened"]))
    tt["readings"] = [(a, b) in pk for a, b in zip(tt["pc"], tt["opened"])]
    Pm = tt[tt["readings"] & ~tt["conflict"] & tt["ptype"].isin(WORK)].copy()
    log(f"P (short-name links still in): {len(Pm):,}")
    need = set(Pm["number"])
    cols = ["number", "category", "subcategory", "u_ci_class_name", "short_description", "assignment_group", "close_notes"]
    parts = []
    for f in files:
        x = pd.read_parquet(f, columns=cols)
        parts.append(x[x["number"].isin(need)])
    Pm = Pm.merge(pd.concat(parts), on="number", how="left").reset_index(drop=True)
    cat = Pm["category"].fillna("").astype(str)
    sub = Pm["subcategory"].fillna("").astype(str)
    ci = Pm["u_ci_class_name"].fillna("").astype(str)
    title = Pm["short_description"].fillna("").astype(str).str.lower()
    mod = P3.load_rules()
    rules = mod.build(cat, sub, ci, title)
    OLDF = {r[0]: r[3].to_numpy() for r in rules}
    has = lambda *w: title.str.contains(mod._rx(*w), regex=True)
    src = (OLD / "p3b_proposal.py").read_text().splitlines()
    a = next(i for i, l in enumerate(src) if l.strip().startswith("vpn = has("))
    b = next(i for i, l in enumerate(src) if l.strip().startswith('NEW["Component failure"]'))
    env = {"has": has, "OLD": OLDF, "sub": sub, "cat": cat, "NEW": {}}
    exec(textwrap.dedent("\n".join(src[a:b + 1])).replace("NEW = {}", ""), env)
    NEWF = env["NEW"]
    FL = {n: NEWF.get(n, OLDF[n]) for n in OLDF}
    for nme, want in {"Network connectivity": 2140, "Slow / unresponsive": 6408, "Component failure": 2093, "Freezing / hanging": 1390, "Battery / charger": 638}.items():
        assert int(FL[nme].sum()) == want, (nme, int(FL[nme].sum()), want)
    keep = ~(Pm["link_rule"] == "short name").to_numpy()
    Pu = Pm[keep].reset_index(drop=True)
    FU = {n: v[keep] for n, v in FL.items()}
    order = pd.read_csv(SPLIT / "issue_order.csv")["issue"].tolist()
    once = np.full(len(Pu), "", dtype=object)
    for n in reversed(order):
        once[FU[n]] = n
    sel = np.isin(once, ELEVEN)
    U = Pu[sel].reset_index(drop=True)
    U["issue"] = once[sel]
    pw = U["week"].to_numpy()
    # ---- check against ALLPC_SPLIT_V1 table 3 (each ticket once)
    T3 = pd.read_csv(SPLIT / "table3_per_issue_each_once.csv")
    bad = 0
    for blk, (lo, hi) in {"whole period": (0, 99), "history W05-W21": (5, 21), "development W22-W37": (22, 37), "test W38-W42": (38, 42), "dropped W43+": (43, 99)}.items():
        for n in ELEVEN:
            want = int(T3[(T3["issue"] == n) & (T3["block"] == blk)]["tickets"].iloc[0])
            got = int(((U["issue"] == n) & (pw >= lo) & (pw <= hi)).sum())
            if got != want:
                bad += 1
                print("MISMATCH", n, blk, got, want)
    assert bad == 0
    log(f"11-issue tickets {len(U):,}; counts per issue and block equal ALLPC_SPLIT_V1 table 3 (all {5 * 11} cells)")
    # ---- close notes -> fix types (memory only)
    nt = U["close_notes"].astype("object")
    nt = nt.where(nt.notna() & (nt.astype(str).str.strip() != "") & (nt.astype(str) != "nan"), None)
    txt = nt.fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    U["note_ok"] = (txt.str.len() >= 3).to_numpy()
    U["note_any"] = (txt.str.len() > 0).to_numpy()
    D = dictionary() - STOP_EXTRA
    tok = re.compile(r"\b[a-z]{3,}\b")
    U["note_dict"] = [bool(ok) and any(w in D for w in tok.findall(x.lower())) for ok, x in zip(U["note_ok"], txt)]
    idx = np.flatnonzero(U["note_ok"].to_numpy())
    V = encode_child([txt.iat[i] for i in idx])
    cent = np.load(FIXDIR / "centroids.npy")
    sims = V @ cent.T
    U["ft_all"] = -1                                           # type of every note of 3+ characters (the KG_V2 rule)
    U["cos_all"] = np.nan
    U.loc[idx, "ft_all"] = sims.argmax(1)
    U.loc[idx, "cos_all"] = sims.max(1)
    U["ft"] = np.where(U["note_dict"], U["ft_all"], -1)        # type given only when the note holds a dictionary word
    del V, txt, nt
    U = U.drop(columns=["close_notes", "short_description", "category", "subcategory", "u_ci_class_name"])
    # ---- sanity check against the stored assignments of KG_V2 (Windows, 8 issues, resolved before 7 Sep)
    from ew.core.privacy import key as pc_key
    U["tk"] = [pc_key(n, "tk") for n in U["number"]]
    old = pd.read_parquet(FIXDIR / "assignments.parquet")[["tk", "fixtype"]]
    m = U.merge(old, on="tk", how="inner")
    agree = float((m["ft_all"] == m["fixtype"]).mean())
    log(f"sanity: {len(m):,} tickets also typed in KG_V2; same type {agree:.4f}")
    U["g"] = U["assignment_group"].astype("object")
    U["g"] = U["g"].where(U["g"].notna() & (U["g"].astype(str).str.strip() != "") & (U["g"].astype(str) != "nan"), None)
    U["team"] = U["g"]
    out = U[["tk", "week", "h", "issue", "ptype", "note_any", "note_ok", "note_dict", "ft_all", "cos_all", "ft", "team"]].copy()
    out.to_parquet(SCR / "fx_tickets.parquet", index=False)
    log(f"saved {len(out):,} rows to the scratchpad; type given {int((out['ft'] >= 0).sum()):,}; agreement with KG_V2 {agree:.4f}; free disk {shutil.disk_usage(str(ROOT / 'data')).free / 1e9:.1f} GB")


if __name__ == "__main__":
    main()
