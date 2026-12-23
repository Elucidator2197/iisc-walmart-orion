"""Documents of the Issue B frame: docs/build_log/ISSUE_B_INPUTS.csv, ISSUE_B_SPLIT.md and ISSUE_B_GATE.md, written from the saved frame (every number comes from the files)."""

from __future__ import annotations

from datetime import timedelta
from typing import List

import numpy as np
import pandas as pd

from ew.core import paths
from ew.issue_b import frame as FR
from ew.issue_b import population

BLOCKS = ("train", "validation", "test")


def md(df: pd.DataFrame) -> List[str]:
    """A pipe table."""
    return ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)] + ["| " + " | ".join("" if (isinstance(v, float) and v != v) else str(v) for v in r) + " |" for r in df.itertuples(index=False)]


def load_rows() -> pd.DataFrame:
    """All three blocks' rows (labels, weights, flags; no inputs)."""
    d = FR.frame_dir()
    return pd.concat([pd.read_parquet(d / f"rows_{b}.parquet") for b in BLOCKS], ignore_index=True)


def write_inputs() -> None:
    """ISSUE_B_INPUTS.csv: every input column with its source, share empty per block and the decision with its reason; plus the table lines at the end are in the gate document."""
    t = pd.read_csv(FR.frame_dir() / "inputs_table.csv")
    t["round_float"] = 0
    t = t.drop(columns=["round_float"])
    for c in [c for c in t.columns if c.startswith("share_empty")]:
        t[c] = t[c].round(4)
    t.to_csv(paths.get_build_log_dir() / "ISSUE_B_INPUTS.csv", index=False)
    cov = pd.read_csv(FR.frame_dir() / "table_coverage.csv")
    cov.round(4).to_csv(paths.get_build_log_dir() / "ISSUE_B_INPUTS_TABLE_COVERAGE.csv", index=False)


def write_split(rec: dict) -> None:
    """ISSUE_B_SPLIT.md: rows per block and the purge counts."""
    rows = load_rows()
    c = FR.cfg()
    L = ["# Issue B: week blocks, rows and purge", "",
         f"Reference day = the Saturday of each week W{c['first_week']}-W{c['last_week']}; blocks by the week of the reference day: {c['blocks']}. Label window = {c['horizon_days']} days from the reference day; input window ends {c['gap_days']} days before it. "
         "Healthy rows are matched to each case on the same Saturday and the same number of days with readings. The test block is built and counted here and is never read by a model.", ""]
    t = []
    for b in BLOCKS:
        r = rows[rows["block"] == b]
        t.append([b, f"W{c['blocks'][b][0]}-W{c['blocks'][b][1]}", len(r), int((r["label"] == 1).sum()), int((r["label"] == 0).sum()), r["pc_key"].nunique(), int(r["purged"].sum()), int(r["reaches_next_block"].sum()), len(r) - int(r["purged"].sum())])
    L += md(pd.DataFrame(t, columns=["block", "weeks", "rows", "case rows", "healthy rows", "distinct PCs", "purged (label window reaches the validation Monday)", "label window reaches the next block", "rows after purge"]))
    L += ["", "## Purge", "",
          "- Train rows whose label window (reference day + 13 days) reaches the first Monday of the validation block are dropped from training (`purged` = True); they stay in the file.",
          "- Validation and test rows whose label window reaches the next block are counted in the last two columns above and kept: validation rows are not used to fit anything in round 1, and the test block is not read by a model. This reading of the brief (purge is for rows used for training, as in the current frame's `purge_<fold>` flags) is stated here so it can be changed: the flag `reaches_next_block` is in every rows file.", ""]
    p = rows[rows["block"] == "train"].groupby("week").agg(rows=("pc_key", "size"), purged=("purged", "sum")).reset_index()
    L += ["Train rows per Saturday:", ""] + md(p) + [""]
    L += ["Frame hashes (input set | scaling):", ""] + [f"- `{k}`: {v}" for k, v in rec["frame_hash"].items()] + [""]
    (paths.get_build_log_dir() / "ISSUE_B_SPLIT.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def gate_table() -> pd.DataFrame:
    """Positive rows and distinct PCs per issue and block next to the EDA weekly counts summed over the block's weeks, with the steps in between."""
    targets, _ = population.issues()
    rows = load_rows()
    p = population.load()
    c = FR.cfg()
    t3 = pd.read_csv(paths.get_root() / "docs/eda/issues/T3a_weekly_counts.csv").set_index("issue")
    p = p.assign(day=pd.to_datetime(p["opened"]).dt.normalize())
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
    pop = set(reg.loc[reg["in_population"], "pc_key"])
    out = []
    for i, name in enumerate(targets):
        pi = p[p[f"t{i}"]]
        for b in BLOCKS + ("live",):
            if b == "live":
                weeks, a_b = [42, 43], None
            else:
                weeks = list(range(c["blocks"][b][0], c["blocks"][b][1] + 1))
            tick = int(sum(t3.loc[name, f"2026-W{w:02d}"] for w in weeks))
            pairs = set()
            n_pairs = 0
            for w in range(weeks[0], weeks[-1] + 1):
                ref = FR.ref_day(w)
                m = pi[(pi["day"] >= ref) & (pi["day"] <= ref + timedelta(days=int(c["horizon_days"]) - 1))]
                n_pairs += len(m)
                pairs |= {(x, w) for x in m["pc"]}
            r = {"issue": name, "block": b, "tickets_opened_in_block_weeks_T3a": tick, "ticket_saturday_pairs_in_P": n_pairs, "unique_pc_saturdays_in_P": len(pairs)}
            if b != "live":
                f = rows[(rows["block"] == b) & (rows[f"t{i}"] == 1)]
                r.update(positive_rows=len(f), positive_rows_after_purge=int((~f["purged"]).sum()) if b == "train" else len(f), distinct_pcs=f["pc_key"].nunique(),
                         distinct_pcs_after_purge=f.loc[~f["purged"], "pc_key"].nunique() if b == "train" else f["pc_key"].nunique(),
                         lost_to_eligibility=len(pairs) - len(f))
                fp = set(zip(f["pc_key"], f["wk"]))
                lost = pairs - fp
                r["lost_pc_not_in_registry_population"] = sum(1 for x in lost if x[0] not in pop)
                r["lost_fewer_than_7_days_with_readings"] = len(lost) - r["lost_pc_not_in_registry_population"]
                r["flag_under_30_positives"] = bool((r["positive_rows_after_purge"] < int(c["min_positives"])))
                r["frame_vs_T3a_ratio"] = round(len(f) / tick, 3) if tick else np.nan
                r["frame_vs_pairs_pct_diff"] = round(100 * (len(f) - n_pairs) / n_pairs, 1) if n_pairs else np.nan
            out.append(r)
    return pd.DataFrame(out)


def write_gate() -> pd.DataFrame:
    """ISSUE_B_GATE.md and the CSV beside it."""
    g = gate_table()
    g.to_csv(paths.get_build_log_dir() / "ISSUE_B_GATE.csv", index=False)
    cov = pd.read_csv(FR.frame_dir() / "table_coverage.csv")
    rows = load_rows()
    cov["block"] = cov["week"].map(lambda w: FR.block_of(int(w[-2:])))
    covb = cov.groupby(["block", "table"]).apply(lambda d: pd.Series({"share_rows_with_table_data": np.average(d["share_rows_with_table_data"], weights=d["rows"]),
                                                                       "share_cases_with_data": np.nanmean(d["share_cases_with_data"]),
                                                                       "share_matched_healthy_with_data": np.nanmean(d["share_matched_healthy_with_data_weighted"])}), include_groups=False).reset_index()
    covb["case_minus_healthy_pp"] = (100 * (covb["share_cases_with_data"] - covb["share_matched_healthy_with_data"])).round(1)
    for k in ("share_rows_with_table_data", "share_cases_with_data", "share_matched_healthy_with_data"):
        covb[k] = covb[k].round(4)
    L = ["# Issue B gate: positives per issue and block (before training)", "",
         "Positive rows = PC-Saturday rows with label_i = 1 (one ticket sits in the label window of two Saturdays, so a ticket gives up to two positive rows). Compared with docs/eda/issues/T3a_weekly_counts.csv summed over the block's weeks (tickets, by the week they opened), "
         "then with the same tickets turned into PC-Saturdays in population P without any eligibility rule ('unique_pc_saturdays_in_P'); `lost_to_eligibility` = those minus the frame rows (PCs outside the registry population or with fewer than 7 days with readings in the window).", ""]
    show = g[g["block"] != "live"][["issue", "block", "tickets_opened_in_block_weeks_T3a", "ticket_saturday_pairs_in_P", "unique_pc_saturdays_in_P", "positive_rows", "positive_rows_after_purge", "distinct_pcs", "distinct_pcs_after_purge", "lost_to_eligibility", "lost_pc_not_in_registry_population", "lost_fewer_than_7_days_with_readings", "flag_under_30_positives"]]
    L += md(show) + ["", "Live check W42-W43 (tickets only; the frame is not built for these weeks):", ""]
    L += md(g[g["block"] == "live"][["issue", "tickets_opened_in_block_weeks_T3a", "ticket_saturday_pairs_in_P", "unique_pc_saturdays_in_P"]]) + [""]
    L += ["## Differences over 5% and why", ""]
    big = g[(g["block"] != "live") & (g["frame_vs_T3a_ratio"].notna())]
    L += ["Frame positive rows are not tickets: every ticket is counted in two Saturdays' label windows, so the expected ratio of positive rows to T3a tickets is about 2 before any loss. "
          "The table above reproduces the three steps: tickets (T3a) -> ticket-Saturday pairs in P (a ticket opened on day d is in the window of the Saturdays on d-13..d: two of them, except at the block edges where a Saturday outside the block's weeks is not counted) -> unique PC-Saturdays "
          "(a PC with two tickets of the issue in one window counts once) -> frame rows (eligibility). Per issue and block:", ""]
    d5 = big.assign(pairs_over_tickets=(big["ticket_saturday_pairs_in_P"] / big["tickets_opened_in_block_weeks_T3a"]).round(2), unique_over_pairs_pct=(100 * big["unique_pc_saturdays_in_P"] / big["ticket_saturday_pairs_in_P"]).round(1),
                    frame_over_unique_pct=(100 * big["positive_rows"] / big["unique_pc_saturdays_in_P"]).round(1))
    L += md(d5[["issue", "block", "pairs_over_tickets", "unique_over_pairs_pct", "frame_over_unique_pct"]]) + [""]
    L += ["- `pairs_over_tickets` near 2 (1.7 to 2.1): the two-Saturday window; below 2 at block edges (the first Saturday's earlier partner is in the previous block) and where tickets cluster on Saturdays.",
          "- `unique_over_pairs_pct` below 100: PCs with several tickets of one issue in one window (repeat tickets on the same PC) count once.",
          "- `frame_over_unique_pct` below 100: eligibility. `lost_pc_not_in_registry_population` = PCs that carry tickets but are not in the registry population (Macs, virtual machines, retired PCs); `lost_fewer_than_7_days_with_readings` = in the population but fewer than 7 days with readings in the 43-day window. Every difference of more than 5% between the frame and the EDA is one of these three effects; the three columns multiply to frame / T3a.", ""]
    L += ["## Events and system-events tables: coverage and ticket status (rows of the frame)", "",
          "Share of frame rows (PC-Saturdays, W22-W41) with at least one row of the table in the 43-day window; cases against matched healthy rows (weighted). The Orion EDA found d3_events not neutral before 5 Feb; here the windows start in mid April.", ""]
    L += md(covb) + [""]
    wk = cov.groupby(["table"]).agg(min_share=("share_rows_with_table_data", "min"), max_share=("share_rows_with_table_data", "max")).reset_index()
    L += ["Share of rows with table data per Saturday, lowest and highest over W22-W41:", ""] + md(wk.round(4)) + [""]
    flagged = g[(g["block"] != "live") & (g["flag_under_30_positives"] == True)]  # noqa: E712
    L += ["## Issues with fewer than 30 positives in a block", ""] + (md(flagged[["issue", "block", "positive_rows_after_purge", "distinct_pcs_after_purge"]]) if len(flagged) else ["None."]) + [""]
    (paths.get_build_log_dir() / "ISSUE_B_GATE.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return g
