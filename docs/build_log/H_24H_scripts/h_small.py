"""24-H items 2 (ranker part), 4, 5 (a-c) and 6: read from saved files only (nothing fitted, no new scoring).
item 2: results/final_v1/kg/v2_test_primary_tickets.parquet (per-ticket hit flags of the saved rankers on the test weeks 16-18; hashed ticket keys, no PC or ticket identifiers are printed).
item 4: results/algo_wide_v1/val/p1_direct_XGB_cur_s{0..4}.npz (h3 = ticket named right in the PC's top 3, one entry per ticket of the 1,798; scorable ones only carry a value).
item 5c: results/algo_wide_v1/p1/direct/{XGB,LGBM}/_records/family.json.   item 6: reports/final_v1/v2_test_primary/lists.csv and v2_validation/lists.csv."""
import json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
os.chdir(ROOT)
import numpy as np, pandas as pd
OUT = ROOT / "reports" / "h_24h"; OUT.mkdir(parents=True, exist_ok=True)
# ---- item 2: ranker on the test-week tickets with a known team
t = pd.read_parquet(ROOT / "results/final_v1/kg/v2_test_primary_tickets.parquet")
# true_team coding of block2.py: -2 = no known team, -1 = known team outside the 205 saved teams (never a hit), >= 0 = one of the 205
kt = (t["true_team"] >= -1).to_numpy()
rows = []
rows.append(dict(set="all tickets of the 8 issues, test weeks 16-18", n=len(t)))
for k in ("B1", "B2", "B3", "PRH", "LTRH"):
    rows.append(dict(set="known team (resolved)", n=int(kt.sum()), model=k, team_first_choice=int(t.loc[kt, f"h1_team_{k}"].sum()), team_top3=int(t.loc[kt, f"h3_team_{k}"].sum()),
                     team_in_205_saved=int((t.loc[kt, "true_team"] >= 0).sum())))
pd.DataFrame(rows).to_csv(OUT / "item2_ranker_test_team.csv", index=False)
print(pd.DataFrame(rows).to_string())
# ---- item 4
rows = []
for s in range(5):
    z = np.load(ROOT / f"results/algo_wide_v1/val/p1_direct_XGB_cur_s{s}.npz")
    rows.append(dict(seed=s, named_right_top3=int(z["h3"].sum()), named_first=int(z["h1"].sum()), of_scorable=1359))
R = pd.DataFrame(rows); R.to_csv(OUT / "item4_seed_band.csv", index=False)
print(R.to_string(), R.named_right_top3.min(), R.named_right_top3.max())
# ---- item 5c
S5 = {}
for fam in ("XGB", "LGBM"):
    d = json.load(open(ROOT / f"results/algo_wide_v1/p1/direct/{fam}/_records/family.json"))
    S5[fam] = dict(chosen=d["chosen"], chosen_setting=d["chosen_setting"], record_of_chosen=d["candidates"][d["chosen"]]["setting"])
json.dump(S5, open(OUT / "item5c_chosen_settings.json", "w"), indent=1)
print(json.dumps(S5, indent=1))
# ---- item 6
out = []
for per, base, f in (("test weeks 16-18", 747, "v2_test_primary"), ("validation weeks 11-15", 1346, "v2_validation")):
    d = pd.read_csv(ROOT / f"reports/final_v1/{f}/lists.csv")
    m = d[d["method"].str.startswith("frozen list")].set_index("list_pct"); r = d[d["method"].str.startswith("rule list: most tickets")].set_index("list_pct")
    for pct in (0.1, 0.25, 1.0, 5.0):
        out.append(dict(period=per, list_pct=pct, base=base, model_predicted=int(m.loc[pct, "tickets_predicted"]), model_lo=m.loc[pct, "lo"], model_hi=m.loc[pct, "hi"], rule90_predicted=int(r.loc[pct, "tickets_predicted"]),
                        rule_lo=r.loc[pct, "lo"], rule_hi=r.loc[pct, "hi"], model_minus_rule=int(r.loc[pct, "direct_minus_this"]), diff_lo=r.loc[pct, "diff_lo"], diff_hi=r.loc[pct, "diff_hi"],
                        model_hours=m.loc[pct, "hours_predicted"], rule_hours=r.loc[pct, "hours_predicted"]))
O = pd.DataFrame(out); O.to_csv(OUT / "item6_model_vs_rule90.csv", index=False); print(O.round(1).to_string())
