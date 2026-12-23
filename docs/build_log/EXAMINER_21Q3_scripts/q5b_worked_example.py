"""21-Q3 item 5, first question: is the hardware model of the worked example (Driver reinstall, fix type FT25, alert day 29 Aug, 231 past tickets about the issue on the model, 125 of them FT25;
reports/kg_final/worked_example_graph_h.csv) the tower model of 21-Q item 8? Counts the past tickets of the issue with a known fix type on each hardware model, resolved before 29 Aug, from the saved ticket table
and fix-type assignments (nothing is scored). Models are masked in the output (Model A = the one with the largest count).
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q3_scripts/q5b_worked_example.py"""
import sys
sys.path.insert(0, "src")
from pathlib import Path
import numpy as np
import pandas as pd
from ew.dashboard import build_cache as BC
from ew.kg import settings as KS

K = 8
OUT = Path("reports/examiner_21q3")
DAY = pd.Timestamp("2026-08-29")
DRV = 5
TOWER = pd.read_csv("reports/examiner_21q/q8_top_models_driver.csv")["model"].iloc[0]    # the model with most Driver tickets over weeks 1-15 (21-Q item 8); read from its table so that no model name is written here
GENERIC = ["FT01", "FT17", "FT42", "FT44", "FT47", "FT48", "FT07", "FT49", "FT50"]
lab = pd.read_csv("results/kg_v2/fixtypes/labels.csv").sort_values("fixtype")
c50 = list(lab["name"])
t = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "opened", "resolved", "any_target"] + [f"t{i}" for i in range(K)])
a = pd.read_parquet("results/kg_v2/fixtypes/assignments.parquet").set_index("row")["fixtype"]
t["ft"] = [c50[int(a.loc[i])] if i in a.index else None for i in range(len(t))]
t["resolved"] = pd.to_datetime(t["resolved"])
p = t[t.any_target & t[f"t{DRV}"].astype(bool) & (t.resolved < DAY) & t.ft.notna() & ~t.ft.isin(GENERIC)].copy()
reg = BC.registry(p["pc"].drop_duplicates().to_numpy())
p["model"] = reg["model"].reindex(p["pc"]).to_numpy()
g = p.groupby("model").agg(tickets=("tk", "size"), ft25=("ft", lambda x: int((x == "FT25").sum()))).sort_values("tickets", ascending=False)
g["is_tower_model_of_21Q_item_8"] = g.index == TOWER
g = g.reset_index(drop=True).head(6)
nm_ = iter(range(1, 99))
g.insert(0, "masked_name", ["Model A (the tower model of 21-Q item 8)" if t else f"Other model {next(nm_)}" for t in g["is_tower_model_of_21Q_item_8"]])
g["matches_worked_example_231_125"] = (g["tickets"] == 231) & (g["ft25"] == 125)
g.to_csv(OUT / "q5b_worked_example_model.csv", index=False)
print(g.to_string())
