"""24-P item 2: the EVENTS group of the kept model (A4, 924 inputs), built / kept per source column. Reads docs/build_log/FRAME_V3B_INPUTS.csv and the saved column list results/direct_daily_v1/models/weekly_A4/columns.json."""
import json, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
d = pd.read_csv(ROOT / "docs/build_log/FRAME_V3B_INPUTS.csv"); e = d[d.group == "EVENTS"].copy()
cols = set(json.load(open(ROOT / "results/direct_daily_v1/models/weekly_A4/columns.json"))["names"])
e["in_kept_model"] = e["input"].isin(cols)
assert (e["in_kept_model"] == (e["decision"] == "kept")).all() and len(cols) == 924
def kind(c):
    if c in ("all_critical", "all_error", "all_warning", "all_information", "all_other_level"): return "level count (5 levels)"
    if c in ("system_error", "system_information"): return "level count of the System log (2)"
    if c in ("sys_rows", "logs"): return "totals (rows, logs)"
    if c in ("evid_none", "evid_no_results"): return "event-number columns without a number (none, no results)"
    if c.startswith("evid_"): return "numbered event (24)"
    return "Orion event category (14)"
e["kind"] = e["source_column"].map(kind)
t = e.groupby(["source_table", "kind"]).agg(source_columns=("source_column", "nunique"), built=("input", "size"), kept=("in_kept_model", "sum")).reset_index()
t.loc[len(t)] = ["TOTAL", "", t["source_columns"].sum(), t["built"].sum(), t["kept"].sum()]
t.to_csv(ROOT / "reports/p_24p/item2_events_built_kept.csv", index=False); print(t.to_string())
x = e[~e.in_kept_model][["input", "source_table", "source_column", "summary", "n_unique", "reason"]]; x.to_csv(ROOT / "reports/p_24p/item2_events_dropped.csv", index=False); print(x.to_string())
n = e[e.source_column.str.match(r"evid_\d+$")]
print("numbered events:", n.source_column.nunique(), "built", len(n), "kept", int(n.in_kept_model.sum()), "; event 18 columns:", int((e.source_column == "evid_18").sum()))
per = n.groupby("source_column").in_kept_model.sum(); print("numbered events with all 3 summaries kept:", int((per == 3).sum()), "with 2:", int((per == 2).sum()))
