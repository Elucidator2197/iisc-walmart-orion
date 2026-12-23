"""Recount stage 7: for the tickets that entered or left the population between OLD and NEW (blocks validation and test), did the fields the link rules read change between the old raw pulls
(data/raw/snow/incidents) and the new store? Counts only. Run: PYTHONPATH=src .venv/bin/python docs/build_log/scripts/recount_7_linkfields.py <scratch_dir>"""
import glob, gzip, json, re, sys
import pandas as pd
sys.path.insert(0, "src")
from ew.core import paths
from ew.core.privacy import key as pc_key
from ew.issue_b import measures as ME, ticket_hours as TH
SCR = sys.argv[1].rstrip("/") + "/"


def prep(P):
    P = P[P["any_target"]].copy()
    P["opened"] = pd.to_datetime(P["opened"])
    P["block"] = TH.block_of_week(TH.sat_week(ME.saturday_on_or_before(P["opened"].dt.normalize())))
    return P.set_index("tk")


o, n = prep(pd.read_parquet("results/issue_b/population/P.parquet")), prep(pd.read_parquet("results/issue_b_refresh/population/P.parquet"))
_s = lambda v: "" if v is None or v is pd.NA or (isinstance(v, float) and v != v) else str(v)
B = ["validation W32-W36", "test W37-W41"]
oo, nn = o[o["block"].isin(B)], n[n["block"].isin(B)]
only_o, only_n = set(oo.index) - set(nn.index), set(nn.index) - set(oo.index)
want = {k: "left" for k in only_o} | {k: "joined" for k in only_n}
store = paths.get_ticket_store()
L = ["cmdb_ci", "u_serial_number", "short_description", "description"]
F = L + ["category", "subcategory", "u_ci_class_name"]
new = {}
for wk in range(32, 43):
    t = pd.read_parquet(store / f"2026-W{wk:02d}.parquet", columns=["number"] + F + ["sys_updated_on", "opened_at"])
    k = [pc_key(x, "tk") for x in t["number"]]
    m = pd.Series(k).isin(want).to_numpy()
    for row, kk in zip(t[m].itertuples(index=False), pd.Series(k)[m]):
        new[row.number] = (kk, {f: getattr(row, f) for f in F}, str(row.sys_updated_on))
print("found in new store", len(new), "of", len(want))
rx = re.compile('"number": "(' + "|".join(re.escape(x) for x in new) + ')"')
old = {}
for fpath in sorted(glob.glob("data/raw/snow/incidents/2026-W3[2-9]/*.jsonl.gz") + glob.glob("data/raw/snow/incidents/2026-W4[0-3]/*.jsonl.gz")):
    with gzip.open(fpath, "rt", encoding="utf-8") as fh:
        for line in fh:
            if rx.search(line) is None:
                continue
            j = json.loads(line)
            if j["number"] not in old or str(j.get("sys_updated_on", "")) >= old[j["number"]][1]:
                old[j["number"]] = ({f: j.get(f) for f in F}, str(j.get("sys_updated_on", "")))
res = []
for num, (kk, nf, nupd) in new.items():
    if num not in old:
        res.append((want[kk], "no old raw record"))
        continue
    of, oupd = old[num]
    ch = [f for f in L if _s(of[f]) != _s(nf[f])]
    ch2 = [f for f in F[4:] if _s(of[f]) != _s(nf[f])]
    res.append((want[kk], "link or title fields changed" if ch else ("category / subcategory / CI class changed (issue rules)" if ch2 else ("no rule field changed, ticket updated later" if nupd != oupd else "record unchanged"))))
R = pd.Series(res).value_counts().rename_axis(["group", "what"]).reset_index(name="tickets") if False else pd.DataFrame(res, columns=["group", "what"]).value_counts().reset_index(name="tickets")
R.to_csv(SCR + "linkfields_change.csv", index=False)
print(R.to_string(index=False))
