"""Tables of step 22c beyond the Mac measures (ew.improve.i8_mac.tables): the Mac frame, the choice of the arm on the training weeks, the combined list, the hardware-model report, why the Mac signal is thin, and tables.md.
Counts, hours and issue / model names only."""

from __future__ import annotations

import json
from typing import Any, Dict

import numpy as np
import pandas as pd

from ew.direct import data as DT
from ew.direct import registry as RG
from ew.improve.i8_mac import frame as FR
from ew.improve.i8_mac import models as MD
from ew.improve.i8_mac import rows as MR
from ew.improve.i8_mac import settings as S
from ew.improve.i8_mac import tables as TB


def frame_tables(W) -> Dict[str, pd.DataFrame]:
    od = S.report_dir()
    rows_t, rows_v = W.rows_t, W.rows_v
    summ = json.loads((MR.frame_dir() / "rows_summary.json").read_text())
    blocks = []
    for nm, r in (("train W22-W31", rows_t), ("validation W32-W36", rows_v)):
        blocks.append({"block": nm, "rows": len(r), "cases": int(r["label"].sum()), "healthy_rows": int((r["label"] == 0).sum()), "distinct_pcs": int(r["pc_key"].nunique()),
                       "saturdays": int(r["wk"].nunique())})
    b = pd.DataFrame(blocks)
    cases = []
    for i in range(S.K):
        rec = {"issue": S.SHORT[i]}
        for nm, r in (("train", rows_t), ("validation", rows_v)):
            m = r[f"t{i}"] == 1
            rec[f"{nm}_positive_pc_saturdays"], rec[f"{nm}_distinct_pcs"] = int(m.sum()), int(r.loc[m, "pc_key"].nunique())
        mt = W.ctx.t["prim"].to_numpy(int) == i
        rec["validation_tickets_first_issue"], rec["validation_tickets_with_a_row"] = int(mt.sum()), int((mt & W.ctx.has_row).sum())
        rec["validation_hours_with_a_row"] = float(W.H[mt & W.ctx.has_row].sum())
        rec["status"] = "measured" if i in S.MEASURED else ("not offered on Macs" if i == WD_DRIVER else "indicative (under 30 validation positives)")
        cases.append(rec)
    c = pd.DataFrame(cases)
    t = pd.read_csv(MR.frame_dir() / "inputs_table.csv")
    g = t.groupby("group")["decision"].value_counts().unstack(fill_value=0).reindex(FR.GROUPS).fillna(0).astype(int)
    g["candidates"] = g.sum(axis=1)
    g = g.rename(columns={"kept": "kept", "dropped": "dropped"}).reset_index()
    rec = FR.record()
    clipped = rec.get("clipped_pcdays_by_column", {})
    g["note"] = ""
    b.to_csv(od / "table_mac_frame_rows.csv", index=False)
    c.to_csv(od / "table_mac_frame_cases_per_issue.csv", index=False)
    g.to_csv(od / "table_mac_frame_inputs_per_group.csv", index=False)
    arms = [{"arm": a, "groups": "+".join(FR.ARMS[a]), "inputs": len(FR.kept_columns(FR.ARMS[a]))} for a in FR.ARMS]
    pd.DataFrame(arms).to_csv(od / "table_mac_arms_inputs.csv", index=False)
    return {"rows": b, "cases": c, "inputs": g, "summary": summ}


WD_DRIVER = 5


def cv_table(W) -> pd.DataFrame:
    ch = json.loads((S.report_dir() / "chosen_arm.json").read_text())
    rows = []
    for a in ("A1", "A2", "B2", "A3r_mac", "A4_mac"):
        r = ch["cv"][a]
        rows.append({"arm": FR.ARM_TITLE[a], "inputs": r["n_inputs"], "training_cv_top3_tickets": r["cv_top3_tickets"], "training_cv_top1_tickets": r["cv_top1_tickets"], "training_scorable_tickets": r["cv_scorable_tickets"], "fit_seconds": r["fit_seconds"],
                     "candidate_for_the_Mac_arm": a != "B2", "chosen": a == ch["chosen"]})
    hc = json.loads((S.sub("methods", "hardware") / "cv.json").read_text())
    rows.append({"arm": "hardware-model list", "inputs": 0, "training_cv_top3_tickets": hc["cv_top3_tickets"], "training_cv_top1_tickets": hc["cv_top1_tickets"], "training_scorable_tickets": hc["cv_scorable_tickets"], "fit_seconds": 0.0, "candidate_for_the_Mac_arm": False, "chosen": False})
    df = pd.DataFrame(rows)
    df.to_csv(S.report_dir() / "table_mac_arm_choice_training_weeks.csv", index=False)
    return df


def combined_table() -> pd.DataFrame:
    r = json.loads((S.sub("combined") / "result.json").read_text())
    rows = []
    for lab, x in r.items():
        if not isinstance(x, dict) or "mac_method" not in x:
            continue
        for k, sh in (("c025", 0.25), ("c1", 1.0), ("c5", 5.0)):
            t, h = x[f"{k}_tickets"], x[f"{k}_hours"]
            rows.append({"variant": lab, "mac_method": x["mac_method"], "total_alerts_pct_of_windows_pcs": sh, "windows_only_tickets": t["windows_only_base"], "windows_only_hours": h["windows_only_base"],
                         "whole_fleet_tickets": t["whole_fleet"], "whole_fleet_tickets_lo": t["whole_fleet_ci"][0], "whole_fleet_tickets_hi": t["whole_fleet_ci"][1], "whole_fleet_hours": h["whole_fleet"],
                         "difference_tickets": t["whole_fleet_minus_base"], "difference_lo": t["whole_fleet_minus_base_ci"][0], "difference_hi": t["whole_fleet_minus_base_ci"][1], "difference_hours": h["whole_fleet_minus_base"],
                         "windows_inside_tickets": t["windows_inside"], "windows_inside_minus_base": t["windows_inside_minus_base"], "windows_inside_lo": t["windows_inside_minus_base_ci"][0], "windows_inside_hi": t["windows_inside_minus_base_ci"][1],
                         "windows_inside_hours_minus_base": h["windows_inside_minus_base"], "mac_inside_tickets": t["mac_inside"], "mac_inside_hours": h["mac_inside"], "mac_share_of_alerts_pct": x[f"{k}_mac_alert_share_pct_of_total"]})
    df = pd.DataFrame(rows)
    df.to_csv(S.report_dir() / "table_combined_list.csv", index=False)
    return df


def hardware_report(W) -> pd.DataFrame:
    reg = MR.registry().set_index("pc_key")["model"].astype(str)
    out = []
    for nm, r in (("train", W.rows_t), ("val", W.rows_v)):
        m = r["pc_key"].map(reg).fillna("?")
        w = r["weight"].to_numpy(float)
        d = pd.DataFrame({"model": m.to_numpy(), "w": w, "cw": w * r["label"].to_numpy(float), "cases": r["label"].to_numpy(float)})
        g = d.groupby("model").agg(exposure=("w", "sum"), weighted_cases=("cw", "sum"), cases=("cases", "sum"))
        g["rate_per_1000"] = 1000 * g["weighted_cases"] / g["exposure"]
        g.columns = [f"{nm}_{c}" for c in g.columns]
        out.append(g)
    t = out[0].join(out[1], how="outer").fillna(0).reset_index().rename(columns={"model": "mac_model"})
    t = t[t["train_exposure"] >= 5000].sort_values("train_rate_per_1000", ascending=False).reset_index(drop=True)
    from scipy.stats import spearmanr
    tt = t[t["mac_model"].astype(str).str.lower() != "nan"]
    rho = spearmanr(tt["train_rate_per_1000"], tt["val_rate_per_1000"])[0] if len(tt) > 3 else np.nan
    t["spearman_train_vs_validation_listed_models"] = rho
    t.to_csv(S.report_dir() / "table_hardware_model_report.csv", index=False)
    return t


def history_repeat() -> pd.DataFrame:
    """Why the Mac signal is thin: the share of case rows (Slow) with an earlier ticket of the same issue in the previous 90 / 28 / 7 days, Mac against Windows."""
    out = []
    for nm, va in (("Mac", FR.load_block("validation", ["HISTORY"])), ("Windows", DT.load_block(1, "validation", ["HISTORY"]))):
        w = va["weight"].to_numpy(float)
        for i in (0, 1, 3):
            pos = va[f"t{i}"].to_numpy() == 1
            for d in (90, 28, 7):
                c = f"hx_n{d}d__{i}"
                prior = va[c].to_numpy() > 0
                out.append({"platform": nm, "issue": S.SHORT[i], "window_days": d, "positive_rows": int(pos.sum()), "positives_with_an_earlier_ticket_share": float(prior[pos].mean()), "fleet_rows_with_an_earlier_ticket_share": float((w * prior).sum() / w.sum())})
    df = pd.DataFrame(out)
    df.to_csv(S.report_dir() / "table_history_repeat_mac_vs_windows.csv", index=False)
    return df


def windows_reference() -> pd.DataFrame:
    r = RG.read_index()
    x = r[r["experiment"] == "direct_v1_A4"].iloc[-1]
    d = pd.read_csv(RG.runs_root() / x["run_id"] / "per_issue.csv")[["issue", "roc_auc", "average_precision", "validation_positive_rows"]]
    d.insert(0, "platform", "Windows (direct A4, step 16)")
    d.to_csv(S.report_dir() / "table_windows_reference_auc.csv", index=False)
    return d


def pooled_table() -> pd.DataFrame:
    """Pooled arm: Windows validation tickets against BASE (paired) and the Mac validation tickets (the pooled rows of table_mac_headline / table_mac_paired)."""
    r = json.loads((S.sub("pooled") / "result.json").read_text())["windows"]
    rows = []
    for lst in ("main", "fleet"):
        s, p = r[lst], r[f"{lst}_vs_base"]
        for k in ("h3", "h1", "c025", "c1", "c5"):
            for u in ("tickets", "hours"):
                rows.append({"platform": "Windows", "list": lst, "measure": k, "unit": u, "pooled": s[f"{k}_{u}"], "pooled_lo": s[f"{k}_{u}_lo"], "pooled_hi": s[f"{k}_{u}_hi"],
                             "difference_vs_BASE": p[f"{k}_{u}_diff"], "diff_lo": p[f"{k}_{u}_diff_lo"], "diff_hi": p[f"{k}_{u}_diff_hi"]})
    df = pd.DataFrame(rows)
    df.to_csv(S.report_dir() / "table_pooled_windows_vs_base.csv", index=False)
    return df


def run(log=S.log):
    W = MD.world()
    pooled_table()
    TB.run(log)
    frame_tables(W)
    cv_table(W)
    combined_table()
    hardware_report(W)
    history_repeat()
    windows_reference()
    log("mac_v1 report tables written")


# ------------------------------------------------------------------------------------------------ markdown
def _md(df: pd.DataFrame, fmt: Dict[str, str] = None) -> str:
    fmt = fmt or {}
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, (float, np.floating)):
                cells.append("" if pd.isna(v) else (fmt.get(c, "{:,.1f}").format(v)))
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _ci(v, lo, hi, d=0):
    f = f"{{:,.{d}f}}"
    return f"{f.format(v)} [{f.format(lo)}, {f.format(hi)}]"


def write_md(log=S.log) -> str:
    od = S.report_dir()
    h = pd.read_csv(od / "table_mac_headline.csv")
    out = []
    # naming
    t = pd.DataFrame({"method": h["method"], "top 3 named (tickets)": [_ci(a, b, c) for a, b, c in zip(h["h3_tickets"], h["h3_tickets_lo"], h["h3_tickets_hi"])],
                      "top 3 hours": [_ci(a, b, c) for a, b, c in zip(h["h3_hours"], h["h3_hours_lo"], h["h3_hours_hi"])], "top 1 named (tickets)": [_ci(a, b, c) for a, b, c in zip(h["h1_tickets"], h["h1_tickets_lo"], h["h1_tickets_hi"])],
                      "top 1 hours": [_ci(a, b, c) for a, b, c in zip(h["h1_hours"], h["h1_hours_lo"], h["h1_hours_hi"])],
                      "mean ROC-AUC (3 measured issues)": [("" if pd.isna(x) else f"{x:.3f}") for x in h["roc_auc_measured_mean"]],
                      "mean average precision": [("" if pd.isna(x) else f"{x:.4f}") for x in h["average_precision_measured_mean"]]})
    out += ["### Naming on the 257 scorable Mac validation tickets (of 310)", _md(t), ""]
    for nm, tag in (("MAIN list: per-issue budgets", "main"), ("REFERENCE list: one fleet list", "fleet")):
        for u in ("tickets", "hours"):
            t = pd.DataFrame({"method": h["method"], **{f"caught at {s}% of the Macs ({u})": [_ci(a, b, c) for a, b, c in zip(h[f"{tag}_{k}_{u}"], h[f"{tag}_{k}_{u}_lo"], h[f"{tag}_{k}_{u}_hi"])] for k, s in (("c025", "0.25"), ("c1", "1"), ("c5", "5"))}})
            out += [f"### {nm}, {u} caught", _md(t), ""]
    pt = pd.read_csv(od / "table_mac_paired.csv")
    t = pd.DataFrame({"a minus b": pt["a"] + " minus " + pt["b"], "list": pt["list"], "top 3": [_ci(a, b, c) for a, b, c in zip(pt["h3_tickets_diff"], pt["h3_tickets_lo"], pt["h3_tickets_hi"])],
                      "top 1": [_ci(a, b, c) for a, b, c in zip(pt["h1_tickets_diff"], pt["h1_tickets_lo"], pt["h1_tickets_hi"])], "caught 1%": [_ci(a, b, c) for a, b, c in zip(pt["c1_tickets_diff"], pt["c1_tickets_lo"], pt["c1_tickets_hi"])],
                      "caught 5%": [_ci(a, b, c) for a, b, c in zip(pt["c5_tickets_diff"], pt["c5_tickets_lo"], pt["c5_tickets_hi"])], "5% hours": [_ci(a, b, c) for a, b, c in zip(pt["c5_hours_diff"], pt["c5_hours_lo"], pt["c5_hours_hi"])]})
    out += ["### Paired differences (tickets, 95% interval over Mac PCs)", _md(t), ""]
    pi = pd.read_csv(od / "table_mac_per_issue.csv")
    pi = pi[["method", "issue", "scorable_tickets", "h3_tickets", "h1_tickets", "c1_tickets", "c5_tickets", "roc_auc", "average_precision"]]
    out += ["### Per issue (main list; tickets by first issue)", _md(pi, {"roc_auc": "{:.3f}", "average_precision": "{:.4f}"}), ""]
    for f, ttl, fm in (("table_mac_frame_rows", "Mac frame: rows", {}), ("table_mac_frame_cases_per_issue", "Mac frame: cases per issue", {"validation_hours_with_a_row": "{:,.0f}"}), ("table_mac_frame_inputs_per_group", "Mac frame: inputs per group", {}),
                       ("table_mac_arm_choice_training_weeks", "Choice of the Mac arm on the training weeks", {"fit_seconds": "{:.0f}"}), ("table_combined_list", "Combined list", {}), ("table_history_repeat_mac_vs_windows", "Repeat tickets, Mac against Windows", {k: "{:.3f}" for k in ("positives_with_an_earlier_ticket_share", "fleet_rows_with_an_earlier_ticket_share")}),
                       ("table_hardware_model_report", "Hardware-model report", {}), ("table_pooled_windows_vs_base", "Pooled arm on Windows against BASE", {}), ("i1_on_mac_tickets", "I1 on Mac tickets", {"hit_at_1": "{:.3f}", "hit_at_3": "{:.3f}", "routed_right_first_time_hours": "{:,.0f}", "all_hours": "{:,.0f}"}),
                       ("scope_audit", "Scope audit", {})):
        d = pd.read_csv(od / f"{f}.csv")
        out += [f"### {ttl}", _md(d, fm), ""]
    text = "\n".join(out)
    (od / "tables.md").write_text(text)
    log("tables.md written")
    return text
