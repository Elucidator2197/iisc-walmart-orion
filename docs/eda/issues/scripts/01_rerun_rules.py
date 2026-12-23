"""Re-run each of the four link rules (copy of the linking re-run, so this study stands alone) of src/ew/cases/link.py (link_tickets, lines 49-83) on its own for every ticket.
The writer stops at the first rule that fires, so ticket_links keeps only the winning rule. Here every rule is
evaluated independently (same lookups, same conditions) so overlaps and conflicts can be counted.
Output (scratchpad, holds ticket numbers and salted PC keys, so it is NOT put in docs/): issues_rules_per_ticket.parquet.
Run from the project root: python3 -I docs/eda/linked/scripts/01_rerun_rules.py <scratch_dir>"""
import glob, re, sys, os
from multiprocessing import Pool
import pandas as pd
sys.path.insert(0, "src")  # python -I ignores PYTHONPATH
from ew.cases import link as K
from ew.core import config
from ew.core.privacy import key as pc_key

SCR = sys.argv[1]
reg = pd.read_parquet("data/store/fleet/pcs.parquet")
LT = K.build_link_tables(reg)
TOKEN = re.compile(config.load_section("frame")["r1"]["text_token"])
JUNK = set(config.load_section("data")["ingest"]["JUNK_SERIALS"])

def one(f):
    t = pd.read_parquet(f, columns=["number", "cmdb_ci", "u_serial_number", "short_description", "description"])
    wk = os.path.basename(f)[:-8]
    r1, r2, r3, r4, n1, n2, n3 = [], [], [], [], [], [], []
    for ci, sn, sd, de in zip(t["cmdb_ci"].fillna(""), t["u_serial_number"].fillna(""), t["short_description"].fillna(""), t["description"].fillna("")):
        ci_l = str(ci).strip().lower(); a = b = c = d = None; fa = fb = fc = ""
        if ci_l:
            full = pc_key(ci_l, "pc")
            if full in LT.keys_ok: a = full
            elif full in LT.keys_amb: fa = "ambiguous"
            cand = LT.short_to.get(ci_l.split(".")[0], [])
            if len(cand) == 1: b = cand[0]
            elif len(cand) > 1: fb = "several"
        s = str(sn).strip().lower()
        if s and s not in JUNK:
            cand = LT.serial_to.get(s, [])
            if len(cand) == 1: c = cand[0]
            elif len(cand) > 1: fc = "several"
        named = {LT.name2pc[w] for w in TOKEN.findall(f"{sd} {de}".lower()) if w in LT.name2pc}
        if len(named) == 1: d = next(iter(named))
        r1.append(a); r2.append(b); r3.append(c); r4.append(d); n1.append(fa); n2.append(fb); n3.append(fc)
    return pd.DataFrame({"number": t["number"], "week": wk, "r1": r1, "r2": r2, "r3": r3, "r4": r4,
                         "r1_stop": n1, "r2_stop": n2, "r3_stop": n3})

if __name__ == "__main__":
    fs = sorted(glob.glob("data/store/tickets/2026-W*.parquet"))
    with Pool(6) as p: parts = p.map(one, fs)
    d = pd.concat(parts, ignore_index=True)
    lk = pd.read_parquet("data/store/tickets/ticket_links.parquet")
    d = d.merge(lk.rename(columns={"pc_key_fleet": "stored_pc", "link_fleet": "stored_rule"}), on="number", how="left")
    d.to_parquet(os.path.join(SCR, "issues_rules_per_ticket.parquet"), index=False)
    print(len(d))
