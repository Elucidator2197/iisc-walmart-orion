"""24-H item 3: Table 3.10 test row, total ticket hours of ALL test-week tickets of the 8 issues (not only scorable), same definition as the other rows.
Definition = ew.issue_b.ticket_hours (ISSUE_B_TICKET_HOURS_refresh.md): population P tickets of the 8 issues, each ticket once, block = Saturday window (Saturday S up to S+7 days), hours = resolved minus opened
(uncapped), a ticket with no resolved time or an unusable one has no hours. Checks: the validation block W32-W36 must give 1,798 tickets and 131,373.7 h (the saved table). Test Saturdays 12, 19, 26 Sep = ISO weeks 37-39.
Second basis (24-E/24-F weeks): tickets opened day 1-7 after the Saturday, from the saved ticket flags results/final_v1/kg/v2_test_primary_tickets.parquet. Read-only, local store."""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
OUT = ROOT / "reports" / "h_24h"; OUT.mkdir(exist_ok=True, parents=True)
from ew.frame_v3b import settings as ST, tickets as TK
P = ST.load_population()                       # the refreshed population of the frame (the one behind the 1,798 validation tickets of 21-N / 24-E)
order = TK.train_order(P)
rows = []
def cell(name, t, basis="Saturday window S..S+7 (frame_v3b tickets, each ticket once)"):
    h = t["res_hours"].to_numpy(float)
    rows.append(dict(basis=basis, block=name, tickets=len(t), with_hours=int((~np.isnan(h)).sum()), no_hours=int(np.isnan(h).sum()), hours_uncapped=float(np.nansum(h))))
V = TK.block_tickets(P, "validation", order); cell("validation W32-W36 (check: must be 1,798 and 131,373.7)", V)
assert len(V) == 1798 and abs(np.nansum(V["res_hours"]) - 131373.68666666668) < 0.01, (len(V), np.nansum(V["res_hours"]))
T = TK.block_tickets(P, "test", order)
cell("test W37-W41 (the 5 Saturdays of the test block)", T)
cell("test Saturdays 12, 19, 26 Sep (W37-W39) = weeks 16-18", T[T["sat"].isin(pd.to_datetime(["2026-09-12", "2026-09-19", "2026-09-26"]))])
for d in ("2026-09-12", "2026-09-19", "2026-09-26", "2026-10-03", "2026-10-10"):
    cell("  Saturday " + d, T[T["sat"] == pd.Timestamp(d)])
t = pd.read_parquet(ROOT / "results/final_v1/kg/v2_test_primary_tickets.parquet")
for name, m in (("test weeks 16-18, all tickets", np.ones(len(t), bool)), ("  of them scorable by the direct model", t["scor"].to_numpy())):
    rows.append(dict(basis="opened day 1-7 after the Saturday (24-E/24-F)", block=name, tickets=int(m.sum()), with_hours=int((m & t["hours"].notna().to_numpy()).sum()), no_hours=int((m & t["hours"].isna().to_numpy()).sum()), hours_uncapped=float(t["hours"][m].sum())))
v = pd.read_parquet(ROOT / "results/final_v1/kg/v2_validation_nofam_tickets.parquet")
for name, m in (("validation weeks 11-15, all tickets", np.ones(len(v), bool)), ("  of them scorable", v["scor"].to_numpy())):
    rows.append(dict(basis="opened day 1-7 after the Saturday (24-E/24-F)", block=name, tickets=int(m.sum()), with_hours=int((m & v["hours"].notna().to_numpy()).sum()), no_hours=int((m & v["hours"].isna().to_numpy()).sum()), hours_uncapped=float(v["hours"][m].sum())))
R = pd.DataFrame(rows); R.to_csv(OUT / "item3_test_hours.csv", index=False)
pd.set_option("display.width", 250); print(R.round(1).to_string())
