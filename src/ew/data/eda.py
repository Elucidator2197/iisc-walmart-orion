"""Exploratory data analysis of the stores: the eight outputs of PLAN 2.10, written to reports/eda/.

Every output is a CSV and a PNG; reports/eda/README.md lists every file with its row count. The stores are read week
by week (DuckDB over one weekly file, or one weekly frame at a time) so memory stays small, and no number is typed by
hand: the README and the PNGs are built from the CSVs. Nothing here reads the W40+ tickets or readings used for the
locked test: the telemetry store ends at the build date and tickets are counted, never modelled.
Outputs: (1) reading coverage per reading and day with start dates; (2) value ranges and outliers, Windows against Mac;
(3) tickets per week by issue type and the device-health rate per week; (4) share of tickets linked, by week and by rule;
(5) device groups, chassis and hardware models; (6) correlation between the 15 readings; (7) days of data per PC in a
45-day window; (8) rows per day for every event table, Windows against Mac.
Settings: configs/data.yaml (eda, readings), configs/frame.yaml (r1.window_days, gap_days).
"""

from __future__ import annotations

import glob
import json
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.cases import folds as FO
from ew.core import config, paths

_DATA = config.load_section("data")
_FRAME = config.load_section("frame")
METRICS: List[str] = list(_DATA["readings"]["METRICS"])
_EDA = _DATA["eda"]


def _qn(q: float) -> str:
    return "q" + str(q).replace(".", "_")


def _group_sql(col: str = "r.exclusion") -> str:
    parts = []
    for name, values in _EDA["groups"].items():
        vals = ", ".join("'" + v.replace("'", "''") + "'" for v in values)
        parts.append(f"WHEN {col} IN ({vals}) THEN '{name}'")
    return "CASE " + " ".join(parts) + " ELSE 'Other' END"


def _con(tmp: Path):
    from ew.data.build_store import connect
    return connect(tmp, memory="6GB")


def _registry_con(con) -> None:
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "exclusion", "in_population",
                                                                           "chassis_type", "model", "manufacturer", "operating_system"])
    con.register("R", reg)


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _save_png(fig, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=int(_EDA["max_png_dpi"]))
    import matplotlib.pyplot as plt
    plt.close(fig)


def _tel_files() -> List[str]:
    return FO.readable_files(sorted(glob.glob(str(paths.get_fleet_store() / "telemetry" / "*.parquet"))))        # STEP 3C: never a locked week


# ------------------------------------------------------------------------------------------------- the eight outputs
def out1_coverage(con, out: Path) -> List[Path]:
    """Share of PC-days with a value, per reading and day, and the first day each reading has any value."""
    parts = []
    for f in _tel_files():
        cols = ", ".join(f"count({m}) AS {m}" for m in METRICS)
        parts.append(con.execute(f"SELECT CAST(date AS DATE) AS date, count(*) AS pc_days, {cols} FROM read_parquet('{f}') GROUP BY 1").df())
    d = pd.concat(parts).groupby("date", as_index=False).sum().sort_values("date")
    d.to_csv(out / "reading_coverage_by_day.csv", index=False)
    starts = pd.DataFrame([{"reading": m, "first_day_with_values": str(d.loc[d[m] > 0, "date"].min()),
                            "share_of_pc_days_with_value": float(d[m].sum() / d["pc_days"].sum())} for m in METRICS])
    starts.to_csv(out / "reading_start_dates.csv", index=False)
    plt = _plt()
    fig, ax = plt.subplots(figsize=(11, 5))
    for m in METRICS:
        ax.plot(pd.to_datetime(d["date"]), d[m] / d["pc_days"], label=m, lw=1)
    ax.set_ylabel("share of PC-days with a value")
    ax.set_title("Reading coverage per day")
    ax.legend(ncol=5, fontsize=7)
    _save_png(fig, out / "reading_coverage_by_day.png")
    return [out / "reading_coverage_by_day.csv", out / "reading_start_dates.csv", out / "reading_coverage_by_day.png"]


def out2_ranges(con, out: Path) -> List[Path]:
    """Quantiles, extremes and outlier shares of each reading for Windows PCs against Macs (and VMs)."""
    _registry_con(con)
    files = _tel_files()
    qs = list(_EDA["quantiles"])
    rows = []
    for m in METRICS:
        qsql = ", ".join(f"approx_quantile({m}, {q}) AS {_qn(q)}" for q in qs)
        df = con.execute(f"""SELECT {_group_sql()} AS device_group, count({m}) AS n, min({m}) AS min, max({m}) AS max,
                                    avg({m}) AS mean, stddev({m}) AS std, {qsql}
                             FROM read_parquet({files}) t JOIN R r USING (pc_key) GROUP BY 1""").df()
        df.insert(0, "reading", m)
        q25, q75 = _qn(qs[2]), _qn(qs[4])
        df["iqr_upper_fence"] = df[q75] + 1.5 * (df[q75] - df[q25])
        rows.append(df)
    res = pd.concat(rows, ignore_index=True)
    # share of values above the group's upper fence (outliers), second pass per reading
    share = []
    for m in METRICS:
        fences = res[res["reading"] == m].set_index("device_group")["iqr_upper_fence"]
        con.register("F", fences.rename("fence").reset_index())
        s = con.execute(f"""SELECT {_group_sql()} AS device_group, avg(CASE WHEN t.{m} > F.fence THEN 1.0 ELSE 0.0 END) AS share
                            FROM read_parquet({files}) t JOIN R r USING (pc_key) JOIN F ON F.device_group = {_group_sql()}
                            WHERE t.{m} IS NOT NULL GROUP BY 1""").df()
        s.insert(0, "reading", m)
        share.append(s)
    res = res.merge(pd.concat(share).rename(columns={"share": "share_above_upper_fence"}), on=["reading", "device_group"], how="left")
    res.to_csv(out / "value_ranges_by_group.csv", index=False)
    plt = _plt()
    fig, ax = plt.subplots(figsize=(11, 5))
    groups = ["Windows", "Mac"]
    q50 = _qn(qs[3])
    w = 0.38
    for i, g in enumerate(groups):
        sub = res[res["device_group"] == g].set_index("reading").reindex(METRICS)
        ax.bar(np.arange(len(METRICS)) + i * w, sub[q50], w, label=g)
    ax.set_xticks(np.arange(len(METRICS)) + w / 2)
    ax.set_xticklabels(METRICS, rotation=60, ha="right", fontsize=8)
    ax.set_yscale("symlog")
    ax.set_title("Median of each reading, Windows against Mac")
    ax.legend()
    _save_png(fig, out / "value_ranges_by_group.png")
    return [out / "value_ranges_by_group.csv", out / "value_ranges_by_group.png"]


def out3_tickets(out: Path) -> List[Path]:
    """Tickets per week by issue type (v5) and the device-health rate per week (v4 and v5)."""
    tdir = paths.get_ticket_store()
    rows, rate = [], []
    for f in FO.readable_files(sorted(tdir.glob("2026-W*.parquet"))):
        lab = pd.read_parquet(tdir / "labels" / f.name)
        v5 = lab[lab["label_version"] == "v5"]
        v4 = lab[lab["label_version"] == "v4"]
        week = f.stem
        for it, n in v5["issue_type"].value_counts().items():
            rows.append({"week": week, "issue_type_v5": it, "tickets": int(n)})
        rate.append({"week": week, "tickets": int(len(v5)), "device_health_v4": int(v4["is_device_health"].sum()),
                     "device_health_v5": int(v5["is_device_health"].sum()),
                     "rate_v4": float(v4["is_device_health"].mean()), "rate_v5": float(v5["is_device_health"].mean())})
    a, b = pd.DataFrame(rows), pd.DataFrame(rate)
    a.to_csv(out / "tickets_per_week_by_issue_type.csv", index=False)
    b.to_csv(out / "device_health_rate_per_week.csv", index=False)
    plt = _plt()
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    piv = a.pivot_table(index="week", columns="issue_type_v5", values="tickets", aggfunc="sum").fillna(0)
    top = piv.sum().sort_values(ascending=False).head(8).index
    piv[top].plot(kind="bar", stacked=True, ax=ax1, width=0.9, legend=True)
    ax1.legend(fontsize=6, ncol=4)
    ax1.set_ylabel("tickets")
    ax2.plot(b["week"], b["rate_v5"], label="v5")
    ax2.plot(b["week"], b["rate_v4"], label="v4")
    ax2.set_ylabel("device-health rate")
    ax2.legend()
    ax2.tick_params(axis="x", rotation=90, labelsize=6)
    _save_png(fig, out / "tickets_per_week.png")
    return [out / "tickets_per_week_by_issue_type.csv", out / "device_health_rate_per_week.csv", out / "tickets_per_week.png"]


def out4_links(out: Path) -> List[Path]:
    """Share of tickets linked to a PC, by week and by link rule."""
    tdir = paths.get_ticket_store()
    lk = pd.read_parquet(tdir / "ticket_links.parquet").drop_duplicates("number").set_index("number")["link_fleet"]
    rows = []
    for f in FO.readable_files(sorted(tdir.glob("2026-W*.parquet"))):
        n = pd.read_parquet(f, columns=["number"])["number"].astype(str)
        k = n.map(lk).fillna("none")
        row = {"week": f.stem, "tickets": int(len(n)), "linked": int(k.isin(["full name", "short name", "serial", "text name"]).sum())}
        row["linked_share"] = row["linked"] / max(row["tickets"], 1)
        for rule, c in k.value_counts().items():
            row[rule] = int(c)
        rows.append(row)
    d = pd.DataFrame(rows).fillna(0)
    d.to_csv(out / "link_share_by_week_and_rule.csv", index=False)
    d.drop(columns=["tickets", "linked", "linked_share", "none"], errors="ignore").sum().rename("tickets").rename_axis("rule") \
        .reset_index().to_csv(out / "link_totals_by_rule.csv", index=False)
    plt = _plt()
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(d["week"], d["linked_share"])
    ax.set_ylabel("share linked")
    ax.tick_params(axis="x", rotation=90, labelsize=6)
    _save_png(fig, out / "link_share_by_week.png")
    return [out / "link_share_by_week_and_rule.csv", out / "link_totals_by_rule.csv", out / "link_share_by_week.png"]


def out5_groups(out: Path) -> List[Path]:
    """PCs by device group, chassis type and hardware model."""
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet")
    g = reg["exclusion"].value_counts().rename_axis("exclusion").reset_index(name="pcs")
    g.to_csv(out / "device_groups.csv", index=False)
    reg["chassis_type"].fillna("(none)").value_counts().rename_axis("chassis_type").reset_index(name="pcs").to_csv(out / "chassis_types.csv", index=False)
    m = reg.assign(model=reg["model"].fillna("(none)"))["model"].value_counts().head(int(_EDA["top_models"])).rename_axis("hardware_model").reset_index(name="pcs")
    m.to_csv(out / "hardware_models_top.csv", index=False)
    plt = _plt()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5))
    a1.barh(g["exclusion"].astype(str).str.slice(0, 40), g["pcs"])
    a1.set_title("PCs by registry group")
    a1.tick_params(labelsize=7)
    a2.barh(m["hardware_model"].astype(str).str.slice(0, 30), m["pcs"])
    a2.set_title("Top hardware models")
    a2.tick_params(labelsize=6)
    _save_png(fig, out / "device_groups.png")
    return [out / "device_groups.csv", out / "chassis_types.csv", out / "hardware_models_top.csv", out / "device_groups.png"]


def out6_correlation(out: Path) -> List[Path]:
    """Pearson correlation between the 15 readings over all PC-days (pairwise complete), week by week sums."""
    k = len(METRICS)
    n = np.zeros((k, k)); sx = np.zeros((k, k)); sy = np.zeros((k, k)); sxx = np.zeros((k, k)); syy = np.zeros((k, k)); sxy = np.zeros((k, k))
    for f in _tel_files():
        x = pd.read_parquet(f, columns=METRICS).to_numpy(dtype=np.float64)
        v = ~np.isnan(x)
        x0 = np.where(v, x, 0.0)
        vf = v.astype(np.float64)
        n += vf.T @ vf
        sx += x0.T @ vf                    # sum of x_i where j is also present
        sy += vf.T @ x0
        sxx += (x0 ** 2).T @ vf
        syy += vf.T @ (x0 ** 2)
        sxy += x0.T @ x0
    with np.errstate(invalid="ignore", divide="ignore"):
        cov = sxy / n - (sx / n) * (sy / n)
        vx = sxx / n - (sx / n) ** 2
        vy = syy / n - (sy / n) ** 2
        corr = cov / np.sqrt(vx * vy)
    df = pd.DataFrame(corr, index=METRICS, columns=METRICS)
    df.to_csv(out / "reading_correlation.csv")
    pd.DataFrame(n, index=METRICS, columns=METRICS).to_csv(out / "reading_correlation_pairs.csv")
    plt = _plt()
    fig, ax = plt.subplots(figsize=(8, 7))
    im = ax.imshow(df.to_numpy(), vmin=-1, vmax=1, cmap="coolwarm")
    ax.set_xticks(range(k)); ax.set_xticklabels(METRICS, rotation=90, fontsize=7)
    ax.set_yticks(range(k)); ax.set_yticklabels(METRICS, fontsize=7)
    fig.colorbar(im)
    ax.set_title("Correlation between the 15 readings")
    _save_png(fig, out / "reading_correlation.png")
    return [out / "reading_correlation.csv", out / "reading_correlation_pairs.csv", out / "reading_correlation.png"]


def out7_days_in_window(con, out: Path) -> List[Path]:
    """Days with readings per PC in the 45-day window of the last reference Saturday before the cutoff."""
    _registry_con(con)
    r1 = _FRAME["r1"]
    wk = _EDA["window_reference_week"]
    ref = date.fromisocalendar(int(wk[:4]), int(wk[-2:]), 6)
    end = pd.Timestamp(ref) - pd.Timedelta(days=int(r1["gap_days"]))
    start = end - pd.Timedelta(days=int(r1["window_days"]))
    from ew.cases.features import telemetry_files
    files = [str(f) for f in telemetry_files(start, end)]
    h = con.execute(f"""SELECT days, count(*) AS pcs FROM (
                          SELECT r.pc_key, count(DISTINCT t.date) FILTER (WHERE t.date >= TIMESTAMP '{start.date()}' AND t.date <= TIMESTAMP '{end.date()}') AS days
                          FROM R r LEFT JOIN read_parquet({files}) t USING (pc_key) WHERE r.in_population GROUP BY 1) GROUP BY 1 ORDER BY 1""").df()
    h["window_start"], h["window_end"] = str(start.date()), str(end.date())
    h["share"] = h["pcs"] / h["pcs"].sum()
    h.to_csv(out / "days_in_window_per_pc.csv", index=False)
    plt = _plt()
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.bar(h["days"], h["pcs"])
    ax.axvline(int(r1["min_days"]) - 0.5, color="r", ls="--", label=f"minimum {r1['min_days']} days")
    ax.set_xlabel("days with readings in the window")
    ax.set_ylabel("PCs in the population")
    ax.legend()
    _save_png(fig, out / "days_in_window_per_pc.png")
    return [out / "days_in_window_per_pc.csv", out / "days_in_window_per_pc.png"]


def out8_event_rows(con, out: Path) -> List[Path]:
    """Rows per day for every event table, Windows against Mac."""
    _registry_con(con)
    parts = []
    for t in _EDA["event_tables"]:
        fl = FO.readable_files(sorted(glob.glob(str(paths.get_fleet_store() / "extra" / t / "*.parquet"))))
        if not fl:
            continue
        d = con.execute(f"""SELECT CAST(t.date AS DATE) AS date, {_group_sql()} AS device_group, count(*) AS rows
                            FROM read_parquet({fl}) t LEFT JOIN R r USING (pc_key) GROUP BY 1, 2 ORDER BY 1, 2""").df()
        d.insert(0, "table", t)
        parts.append(d)
    df = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["table", "date", "device_group", "rows"])
    df.to_csv(out / "event_table_rows_per_day.csv", index=False)
    plt = _plt()
    fig, axes = plt.subplots(len(parts) or 1, 1, figsize=(11, 3.5 * max(len(parts), 1)), squeeze=False)
    for ax, (t, g) in zip(axes[:, 0], df.groupby("table")):
        for grp, gg in g.groupby("device_group"):
            if grp in ("Windows", "Mac"):
                ax.plot(pd.to_datetime(gg["date"]), gg["rows"], label=grp, lw=1)
        ax.set_title(t)
        ax.legend()
    _save_png(fig, out / "event_table_rows_per_day.png")
    return [out / "event_table_rows_per_day.csv", out / "event_table_rows_per_day.png"]


DESCRIPTIONS = {
    "reading_coverage_by_day": "1. Reading coverage per reading and day, with the first day each reading has values.",
    "reading_start_dates": "1. First day with values and share of PC-days with a value, per reading.",
    "value_ranges_by_group": "2. Quantiles, extremes and share above the upper fence per reading, Windows against Mac and VM.",
    "tickets_per_week_by_issue_type": "3. Tickets per week by v5 issue type.",
    "device_health_rate_per_week": "3. Device-health tickets and rate per week, v4 and v5 rules.",
    "tickets_per_week": "3. Figure of tickets per week and the device-health rate.",
    "link_share_by_week_and_rule": "4. Share of tickets linked to a PC, by week and by link rule.",
    "link_totals_by_rule": "4. Tickets per link rule over all weeks.",
    "link_share_by_week": "4. Figure of the linked share per week.",
    "device_groups": "5. PCs by registry group (and figure).",
    "chassis_types": "5. PCs by chassis type.",
    "hardware_models_top": "5. The most common hardware models.",
    "reading_correlation": "6. Correlation between the 15 readings (pairwise complete; figure too).",
    "reading_correlation_pairs": "6. Number of PC-days behind each correlation.",
    "days_in_window_per_pc": "7. Days with readings per PC in the 45-day window (and figure).",
    "event_table_rows_per_day": "8. Rows per day for every event table, Windows against Mac (and figure).",
    "reading_coverage_by_day.png": "", 
}


def write_readme(out: Path, files: List[Path]) -> Path:
    """reports/eda/README.md: every file with its description and row count (counts read from the CSVs)."""
    lines = ["# EDA outputs", "", "Written by `ew run data` (ew/data/eda.py) from the 25 Oct stores. Every table is a CSV; every figure a PNG.", "",
             "| file | rows | what it shows |", "|---|---|---|"]
    for f in sorted(set(files), key=lambda p: p.name):
        stem = f.stem
        rows = ""
        if f.suffix == ".csv":
            rows = str(sum(1 for _ in open(f, encoding="utf-8")) - 1)
        desc = DESCRIPTIONS.get(stem, "")
        lines.append(f"| {f.name} | {rows} | {desc} |")
    p = out / "README.md"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def run_eda(out: Optional[Path] = None, log=print) -> Dict[str, Any]:
    """Build all eight outputs and the README. Returns {'files': [...], 'outputs': 8}."""
    out = out or paths.get_eda_dir()
    out.mkdir(parents=True, exist_ok=True)
    con = _con(out / "_tmp")
    files: List[Path] = []
    for name, fn in (("1 coverage", lambda: out1_coverage(con, out)), ("2 ranges", lambda: out2_ranges(con, out)),
                     ("3 tickets", lambda: out3_tickets(out)), ("4 links", lambda: out4_links(out)),
                     ("5 groups", lambda: out5_groups(out)), ("6 correlation", lambda: out6_correlation(out)),
                     ("7 days in window", lambda: out7_days_in_window(con, out)), ("8 event rows", lambda: out8_event_rows(con, out))):
        got = fn()
        files += got
        log(f"EDA output {name}: {[g.name for g in got]}")
    con.close()
    write_readme(out, files)
    return {"files": [str(f) for f in files], "outputs": 8, "readme": str(out / "README.md")}
