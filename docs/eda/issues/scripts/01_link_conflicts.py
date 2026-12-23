"""Step 1 of the issues study: which tickets are tied to a PC, and which of those have rules pointing at different PCs.

The writer of ticket_links (src/ew/cases/link.py, link_tickets) stops at the first rule that fires, so the conflict
information is not stored. Here the four rules (full name, short name, serial, text name) are evaluated one by one for every
ticket with the same lookups, and a ticket is a conflict when two rules that fire point at different PCs.
Writes <scratch>/ticket_pc.parquet: number, week, pc (from ticket_links), conflict (bool). Holds ticket numbers and salted
PC keys, so it stays outside docs/.
Run from the project root: python3 -I docs/eda/issues/scripts/01_link_conflicts.py <scratch_dir>"""
import glob, os, re, sys
from multiprocessing import Pool
import pandas as pd

sys.path.insert(0, "src")  # python -I ignores PYTHONPATH
from ew.cases import link as K
from ew.core import config
from ew.core.privacy import key as pc_key

SCR = sys.argv[1]
LT = K.build_link_tables(pd.read_parquet("data/store/fleet/pcs.parquet"))
TOKEN = re.compile(config.load_section("frame")["r1"]["text_token"])
JUNK = set(config.load_section("data")["ingest"]["JUNK_SERIALS"])


def one(f):
    t = pd.read_parquet(f, columns=["number", "cmdb_ci", "u_serial_number", "short_description", "description"])
    conflict = []
    for ci, sn, sd, de in zip(t["cmdb_ci"].fillna(""), t["u_serial_number"].fillna(""), t["short_description"].fillna(""), t["description"].fillna("")):
        hits = set()
        ci_l = str(ci).strip().lower()
        if ci_l:
            full = pc_key(ci_l, "pc")
            if full in LT.keys_ok:
                hits.add(full)
            short = LT.short_to.get(ci_l.split(".")[0], [])
            if len(short) == 1:
                hits.add(short[0])
        s = str(sn).strip().lower()
        if s and s not in JUNK:
            ser = LT.serial_to.get(s, [])
            if len(ser) == 1:
                hits.add(ser[0])
        named = {LT.name2pc[w] for w in TOKEN.findall(f"{sd} {de}".lower()) if w in LT.name2pc}
        if len(named) == 1:
            hits |= named
        conflict.append(len(hits) > 1)
    return pd.DataFrame({"number": t["number"], "week": os.path.basename(f)[:-8], "conflict": conflict})


if __name__ == "__main__":
    fs = sorted(glob.glob("data/store/tickets/2026-W*.parquet"))
    with Pool(6) as p:
        d = pd.concat(p.map(one, fs), ignore_index=True)
    lk = pd.read_parquet("data/store/tickets/ticket_links.parquet")[["number", "pc_key_fleet"]].rename(columns={"pc_key_fleet": "pc"})
    d = d.merge(lk, on="number", how="left")
    d.to_parquet(os.path.join(SCR, "ticket_pc.parquet"), index=False)
    print(len(d), int(d["pc"].notna().sum()), int((d["conflict"] & d["pc"].notna()).sum()))
