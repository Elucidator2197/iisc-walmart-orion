"""Recount stage 1 (items 1-4): the four link rules evaluated one by one for every ticket of the ACTIVE ticket store (the one configs/project.yaml points to),
the same lookups as docs/eda/linked/scripts/01_rerun_rules.py. Also keeps the opened/resolved/closed times and state of every ticket, and, for tickets where at least one rule fires,
the columns the issue rules need (category, subcategory, CI class, close code, title). Read-only on data/store. Output goes to the scratch folder (holds ticket numbers and salted PC keys,
so it never goes under docs/).
Run from the project root: PYTHONPATH=src .venv/bin/python docs/build_log/scripts/recount_1_rules.py <scratch_dir>"""
import glob, os, re, sys
from multiprocessing import Pool
import pandas as pd

sys.path.insert(0, "src")
from ew.cases import link as K
from ew.core import config, paths
from ew.core.privacy import key as pc_key

SCR = sys.argv[1]
STORE = paths.get_ticket_store()
LT = K.build_link_tables(pd.read_parquet(paths.get_fleet_store() / "pcs.parquet"))
TOKEN = re.compile(config.load_section("frame")["r1"]["text_token"])
JUNK = set(config.load_section("data")["ingest"]["JUNK_SERIALS"])
COLS = ["number", "opened_at", "resolved_at", "closed_at", "state", "cmdb_ci", "u_serial_number", "short_description", "description", "category", "subcategory", "u_ci_class_name",
        "close_code", "assignment_group"]


def one(f):
    t = pd.read_parquet(f, columns=COLS)
    r = {k: [] for k in ("r1", "r2", "r3", "r4", "r1_stop", "r2_stop", "r3_stop")}
    for ci, sn, sd, de in zip(t["cmdb_ci"].fillna(""), t["u_serial_number"].fillna(""), t["short_description"].fillna(""), t["description"].fillna("")):
        ci_l = str(ci).strip().lower()
        a = b = c = d = None
        fa = fb = fc = ""
        if ci_l:
            full = pc_key(ci_l, "pc")
            if full in LT.keys_ok:
                a = full
            elif full in LT.keys_amb:
                fa = "ambiguous"
            cand = LT.short_to.get(ci_l.split(".")[0], [])
            if len(cand) == 1:
                b = cand[0]
            elif len(cand) > 1:
                fb = "several"
        s = str(sn).strip().lower()
        if s and s not in JUNK:
            cand = LT.serial_to.get(s, [])
            if len(cand) == 1:
                c = cand[0]
            elif len(cand) > 1:
                fc = "several"
        named = {LT.name2pc[w] for w in TOKEN.findall(f"{sd} {de}".lower()) if w in LT.name2pc}
        if len(named) == 1:
            d = next(iter(named))
        for k, v in zip(r, (a, b, c, d, fa, fb, fc)):
            r[k].append(v)
    out = pd.DataFrame({"number": t["number"], "file_week": os.path.basename(f)[:-8], **r})
    for c in ("opened_at", "resolved_at", "closed_at"):
        out[c] = pd.to_datetime(t[c].astype("object"), errors="coerce", format="mixed")
    out["state"] = t["state"].astype("object")
    fire = out[["r1", "r2", "r3", "r4"]].notna().any(axis=1).to_numpy()
    extra = t.loc[fire, ["number", "category", "subcategory", "u_ci_class_name", "close_code", "short_description", "assignment_group"]]
    return out, extra


if __name__ == "__main__":
    fs = sorted(glob.glob(str(STORE / "2026-W*.parquet")))
    print("store", STORE.name, "weekly files", len(fs), flush=True)
    with Pool(4) as p:
        parts = p.map(one, fs)
    d = pd.concat([a for a, _ in parts], ignore_index=True)
    ex = pd.concat([b for _, b in parts], ignore_index=True)
    lk = pd.read_parquet(STORE / "ticket_links.parquet").rename(columns={"pc_key_fleet": "stored_pc", "link_fleet": "stored_rule"})
    d = d.merge(lk, on="number", how="left")
    d.to_parquet(os.path.join(SCR, "rules_per_ticket_new.parquet"), index=False)
    ex.to_parquet(os.path.join(SCR, "tied_candidate_columns_new.parquet"), index=False)
    print("tickets", len(d), "distinct numbers", d["number"].nunique(), "tied", int(d["stored_pc"].notna().sum()), "extra rows", len(ex))
