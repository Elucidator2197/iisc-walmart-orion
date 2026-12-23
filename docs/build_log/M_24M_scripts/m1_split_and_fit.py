"""24-M item 1: LOGS / METRICS split of the 924 kept inputs, and the four new fits (kept XGBoost setting, W22-W31 training rows of 24-K, isotonic on W28-W31, seed 0).
Reuses the fit and scoring code of 24-K (k6_variants.py) unchanged; only the column sets, the output folders and the variant list differ.
  python m1_split_and_fit.py split | fit | score
Outputs: reports/m_24m/item1_input_split.csv, models/m_24m/variants/<name>/, models/m_24m/scores/<name>/"""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "docs/build_log/K_24K_scripts"))
import pandas as pd
import k6_variants as k6

OUT = ROOT / "reports/m_24m"; MOD = ROOT / "models/m_24m"
LOG_CORE = {"crash_count", "event_appcrash", "event_mem", "event_netlat", "event_netoutage", "event_total"}              # event and crash counts among the core readings
LOG_NEW = {"application crashes", "driver errors", "performance events"}                                                  # the three further daily tables of event records
LOG_NEW_EXTRA = {"driver and application change counts"}                                                                  # neither by the owner's lists: placed in LOGS (counts of change events), see M_24M.md


def split() -> pd.DataFrame:
    t = pd.read_csv(ROOT / "results/frame_v3b/frame/gap1/inputs_table.csv"); k = t[t["decision"] == "kept"].copy()
    def blk(r):
        if r.group == "CORE":
            return "LOGS" if r.source_column in LOG_CORE else "METRICS"
        if r.group == "EVENTS":
            return "LOGS"
        if r.group == "NEW":
            return "LOGS" if (r.source_table in LOG_NEW or r.source_table in LOG_NEW_EXTRA) else "METRICS"
        return "OTHER"
    k["block"] = [blk(r) for r in k.itertuples()]
    k["placed_by_judgement"] = k["source_table"].isin(LOG_NEW_EXTRA)
    k[["input", "group", "source_table", "source_column", "summary", "block", "placed_by_judgement"]].to_csv(OUT / "item1_input_split.csv", index=False)
    return k


def cols(k, groups, blocks=None):
    m = k["group"].isin(groups) if blocks is None else (k["group"].isin(groups) & k["block"].isin(blocks))
    return k.loc[m, "input"].tolist()


def variants():
    k = split(); g = k.groupby(["group", "block"]).size()
    allk = set(k["input"]); P = ["PRESENCE", "PROFILE", "HISTORY"]; R = ["CORE", "EVENTS", "NEW"]
    V = {"m_logs_only": cols(k, R, ["LOGS"]), "m_metrics_only": cols(k, R, ["METRICS"]),
         "m_all_without_logs": cols(k, R, ["METRICS"]) + cols(k, P), "m_all_without_metrics": cols(k, R, ["LOGS"]) + cols(k, P)}
    # keep the frame order of the kept columns
    order = {c: i for i, c in enumerate(k6.plan.base_names())}
    V = {n: sorted(c, key=order.get) for n, c in V.items()}
    assert set(cols(k, R)) == set(cols(k, R, ["LOGS"])) | set(cols(k, R, ["METRICS"])) and not (set(V["m_logs_only"]) & set(V["m_metrics_only"]))
    assert len(k) == 924 and set(order) == allk
    return V


if __name__ == "__main__":
    a = sys.argv[1]; V = variants()
    if a == "split":
        print({n: len(c) for n, c in V.items()}); print(pd.read_csv(OUT / "item1_input_split.csv").groupby(["group", "block"]).size())
        sys.exit(0)
    k6.VD = MOD / "variants"; k6.SDIR = MOD / "scores"; k6.OUT = OUT
    for d in (k6.VD, k6.SDIR):
        d.mkdir(parents=True, exist_ok=True)
    k6.G.update({n: n for n in V}); k6.cols_of = lambda groups: V[groups]                                              # a variant's "group" is its own column list
    for n in V:
        k6.VARIANTS[n] = (n, "xgboost", None, 0, False)
    if a == "fit":
        for n in V:
            k6.fit(n)
    elif a == "score":
        k6.score(list(V))
