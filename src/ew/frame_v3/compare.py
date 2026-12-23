"""Compare the frame_v3 inputs with the issue_b2 inputs: per column the share of train + validation rows whose value changed (NaN equals NaN), and the decisions that changed. Writes
docs/build_log/FRAME_V3_CHANGED_COLUMNS.csv and FRAME_V3_DECISIONS.csv. No labels are read."""

from __future__ import annotations

import pandas as pd

from ew.frame_v3 import settings as ST


def changed_columns(gap: int = 1) -> pd.DataFrame:
    new_d = ST.frame_dir() / f"gap{gap}"
    old_d = ST.result_dir().parent / "issue_b2" / "frame" / f"gap{gap}"
    old_t = pd.read_csv(old_d / "inputs_table.csv").set_index("input")
    out = []
    for sc in ("raw", "week"):
        for g in ("CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"):
            if sc == "week" and g in ST.STATIC_GROUPS:
                continue
            frames = {}
            for tag, d in (("new", new_d), ("old", old_d)):
                parts = []
                for b in ("train", "validation"):
                    f = d / f"inputs_{b}_{sc}_{g}.parquet"
                    if g == "PRESENCE" and tag == "old":
                        f = d / f"inputs_{b}_{sc}_NEW.parquet"
                    parts.append(pd.read_parquet(f).drop(columns="row"))
                frames[tag] = pd.concat(parts, ignore_index=True)
            n = len(frames["new"])
            for c in frames["new"].columns:
                if c not in frames["old"].columns:
                    out.append({"scaling": sc, "group": g, "input": c, "status": "new column (not in issue_b2 frame)", "rows": n, "rows_changed": n, "share_changed": 1.0})
                    continue
                a, b = frames["new"][c].to_numpy(), frames["old"][c].to_numpy()
                ch = ~((a == b) | (pd.isna(a) & pd.isna(b)))
                if ch.any():
                    na_new, na_old = float(pd.isna(a).mean()), float(pd.isna(b).mean())
                    out.append({"scaling": sc, "group": g, "input": c, "status": "values changed", "rows": n, "rows_changed": int(ch.sum()), "share_changed": float(ch.mean()),
                                "share_empty_old": na_old, "share_empty_new": na_new})
    return pd.DataFrame(out)


def decisions(gap: int = 1) -> pd.DataFrame:
    new_t = pd.read_csv(ST.frame_dir() / f"gap{gap}" / "inputs_table.csv")
    old_t = pd.read_csv(ST.result_dir().parent / "issue_b2" / "frame" / f"gap{gap}" / "inputs_table.csv")
    m = new_t.merge(old_t[["input", "group", "decision", "reason"]], on="input", how="outer", suffixes=("", "_old"))
    m["group_old"] = m["group_old"].fillna("")
    return m[(m["decision"] != m["decision_old"]) | (m["group"] != m["group_old"])]
