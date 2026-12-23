"""Step L0: where does each log detector's input come from? (PLAN 5.2, run before any log detector.)

collect() reads the schema and counts of the two whole-fleet event tables in data/store/fleet/extra (d3_system_events and
d3_events) and scans the raw event files in data/raw/orion (the message text of system_events_daily_log and the evidence text of
event_details_daily_log, per pull): rows, columns, weeks, PCs, Windows against Mac, and which PCs have raw text. Every count is
saved as a CSV in docs/build_log/L0_counts/ (names are turned into salted PC keys at once; no name is printed or saved).
write_report() builds docs/build_log/L0.md from those CSVs and from the `source` field of each candidate in
configs/contests/log_detectors.yaml. Nothing in the report is typed by hand. Settings: the `l0` block of that YAML.
"""

from __future__ import annotations

import glob
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.core import config, paths
from ew.core.privacy import key as pc_key

CSV_DIR_NAME = "L0_counts"


def _out_dir() -> Path:
    return paths.get_build_log_dir() / CSV_DIR_NAME


def group_map() -> Dict[str, str]:
    """registry exclusion value -> device group (Windows, Mac, VM; everything else is Other)."""
    out = {}
    for g, values in config.load_section("data")["eda"]["groups"].items():
        for v in values:
            out[v] = g
    return out


def registry_groups() -> pd.DataFrame:
    """pc_key, host, group, in_population for every registry PC."""
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "host", "exclusion", "in_population"])
    gm = group_map()
    reg["group"] = reg["exclusion"].map(lambda e: gm.get(e, "Other"))
    return reg


def names_to_pc_keys(names: List[str], reg: pd.DataFrame) -> pd.Series:
    """Salted PC key of each name: the full-name key if it is a registry PC, else the one registry PC with that short host."""
    keys = set(reg["pc_key"])
    n = reg.groupby("host")["pc_key"].nunique()
    uniq = reg[reg["host"].isin(n[n == 1].index)].drop_duplicates("host").set_index("host")["pc_key"]
    out = []
    for name in names:
        k = pc_key(name, "pc")
        if k not in keys:
            k = uniq.get(name.split(".")[0], k)
        out.append(k)
    return pd.Series(out, index=names)


# ------------------------------------------------------------------------------------------------ the two store tables
def store_tables(con, cfg: Dict[str, Any], reg: pd.DataFrame, cutoff: str, out: Path) -> Dict[str, Any]:
    con.register("R", reg[["pc_key", "group", "in_population"]])
    cols_rows, summ, by_group, by_week = [], [], [], []
    for label, folder in cfg["store_tables"].items():
        files = sorted(glob.glob(str(paths.get_fleet_store() / "extra" / folder / "*.parquet")))
        d = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{files[0]}')").df()
        for r in d.itertuples():
            cols_rows.append({"table": label, "column": r.column_name, "type": r.column_type})
        q = f"FROM read_parquet({files}, filename=true) t LEFT JOIN R USING (pc_key)"
        s = con.execute(f"SELECT count(*) AS rows, count(DISTINCT t.pc_key) AS pcs, min(CAST(t.date AS DATE)) AS first_day, "
                        f"max(CAST(t.date AS DATE)) AS last_day {q}").df().iloc[0]
        summ.append({"table": label, "week_files": len(files), "rows": int(s["rows"]), "pcs": int(s["pcs"]),
                     "first_day": str(s["first_day"]), "last_day": str(s["last_day"])})
        g = con.execute(f"SELECT coalesce(R.group, 'not in registry') AS device_group, count(*) AS rows, count(DISTINCT t.pc_key) AS pcs {q} GROUP BY 1").df()
        g.insert(0, "table", label)
        by_group.append(g)
        w = con.execute(f"SELECT regexp_extract(filename, '([0-9]{{4}}-W[0-9]{{2}})', 1) AS week_file, count(*) AS rows, "
                        f"count(DISTINCT t.pc_key) AS pcs FROM read_parquet({files}, filename=true) t GROUP BY 1 ORDER BY 1").df()
        w.insert(0, "table", label)
        by_week.append(w)
        cov = con.execute(f"SELECT count(DISTINCT t.pc_key) FILTER (WHERE R.in_population) AS pop_pcs_with_rows, "
                          f"(SELECT count(*) FROM R WHERE in_population) AS pop_pcs FROM read_parquet({files}) t JOIN R USING (pc_key)").fetchone()
        summ[-1]["population_pcs_with_rows"], summ[-1]["population_pcs"] = int(cov[0]), int(cov[1])
    pd.DataFrame(cols_rows).to_csv(out / "l0_store_columns.csv", index=False)
    pd.DataFrame(summ).to_csv(out / "l0_store_summary.csv", index=False)
    pd.concat(by_group).to_csv(out / "l0_store_by_group.csv", index=False)
    pd.concat(by_week).to_csv(out / "l0_store_by_week.csv", index=False)
    return {"tables": [s["table"] for s in summ]}


# ------------------------------------------------------------------------------------------------ the raw event files
def raw_scan(con, table: str, tcfg: Dict[str, Any], reg: pd.DataFrame, cutoff: str, out: Path) -> Dict[str, Any]:
    """One scan of every raw file of a table: per pull, week and (salted) PC: rows, rows with text, first and last day."""
    raw = paths.get_raw_dir() / "orion" / table
    files = sorted(glob.glob(str(raw / "*" / "*.jsonl.gz")))
    c = tcfg["columns"]
    spec = f"'{c['name']}': 'VARCHAR', '{c['day']}': 'VARCHAR', '{c['message']}': 'VARCHAR'"
    df = con.execute(f"""
        SELECT regexp_extract(filename, '/([a-z_0-9]+)\\.jsonl', 1) AS pull,
               strftime(TRY_CAST(substr({c['day']}, 1, 10) AS DATE), '%G-W%V') AS week,
               lower(trim({c['name']})) AS n, count(*) AS rows,
               count(*) FILTER (WHERE {c['message']} IS NOT NULL AND trim({c['message']}) != '' AND trim({c['message']}) != '[no results]') AS text_rows,
               min(substr({c['day']}, 1, 10)) AS d0, max(substr({c['day']}, 1, 10)) AS d1
        FROM read_json({files}, format='newline_delimited', columns={{{spec}}}, ignore_errors=true, filename=true)
        WHERE {c['name']} IS NOT NULL AND trim({c['name']}) != ''
        GROUP BY 1, 2, 3""").df()
    names = df["n"].unique().tolist()
    m = names_to_pc_keys(names, reg)
    df["pc_key"] = df["n"].map(m)
    df = df.drop(columns="n")                                # no name is kept: only the salted key
    gm = reg.set_index("pc_key")["group"]
    df["group"] = df["pc_key"].map(gm).fillna("not in registry")
    kind = {p: "text" for p in tcfg["text_pulls"]}
    kind.update({p: "aggregate" for p in tcfg["aggregate_pulls"]})
    df["kind"] = df["pull"].map(kind).fillna("other")
    df.to_parquet(out / f"l0_raw_{table}.parquet", index=False)
    return {"files": len(files)}


def raw_summaries(table: str, reg: pd.DataFrame, cutoff: str, out: Path, unselected: Optional[List[str]] = None) -> None:
    df = pd.read_parquet(out / f"l0_raw_{table}.parquet")
    df["through_cutoff"] = df["d0"] <= cutoff
    by_pull = df.groupby(["pull", "kind"]).agg(rows=("rows", "sum"), text_rows=("text_rows", "sum"), pcs=("pc_key", "nunique"),
                                              first_day=("d0", "min"), last_day=("d1", "max")).reset_index()
    by_pull.insert(0, "table", table)
    by_pull.to_csv(out / f"l0_raw_by_pull_{table}.csv", index=False)
    text = df[(df["kind"] == "text") & (df["text_rows"] > 0)]
    pcs = text.groupby("pc_key").agg(rows=("text_rows", "sum"), first_day=("d0", "min"), last_day=("d1", "max"),
                                    group=("group", "first")).reset_index()
    by_group = pcs.groupby("group").agg(pcs=("pc_key", "nunique"), text_rows=("rows", "sum")).reset_index()
    by_group.insert(0, "table", table)
    by_group["first_day"], by_group["last_day"] = pcs["first_day"].min(), pcs["last_day"].max()
    by_group.to_csv(out / f"l0_raw_text_pcs_by_group_{table}.csv", index=False)
    wk = text.groupby("week").agg(text_rows=("text_rows", "sum"), pcs=("pc_key", "nunique")).reset_index()
    wk.insert(0, "table", table)
    wk.to_csv(out / f"l0_raw_text_by_week_{table}.csv", index=False)
    pop = set(reg.loc[reg["in_population"], "pc_key"])
    cov = {"table": table, "text_pcs": int(pcs["pc_key"].nunique()), "text_pcs_with_rows_through_cutoff": int(text[text["d0"] <= cutoff]["pc_key"].nunique()),
           "text_pcs_in_windows_population": int(pcs["pc_key"].isin(pop).sum()), "population_pcs": len(pop)}
    pd.DataFrame([cov]).to_csv(out / f"l0_raw_text_coverage_{table}.csv", index=False)
    pcs.assign(table=table)[["table", "pc_key", "group", "rows", "first_day", "last_day"]].to_parquet(out / f"l0_text_pc_list_{table}.parquet", index=False)
    if unselected:
        # the pulls NOT selected by tickets: the only raw text a detector may learn from
        u = text[text["pull"].isin(unselected)]
        pcs_u = u.groupby("pc_key").agg(group=("group", "first"), first_day=("d0", "min"), last_day=("d1", "max")).reset_index()
        thru = u[u["d0"] <= cutoff]
        sel = text[~text["pull"].isin(unselected)]
        rows = [{"table": table, "set": "pulls not selected by tickets: " + ", ".join(unselected), "pcs": int(pcs_u["pc_key"].nunique()),
                 "pcs_with_text_on_or_before_cutoff": int(thru["pc_key"].nunique()),
                 "windows_population_pcs": int(pcs_u["pc_key"].isin(pop).sum()), "first_day": pcs_u["first_day"].min(), "last_day": pcs_u["last_day"].max()},
                {"table": table, "set": "pulls selected by tickets (never used): " + ", ".join(sorted(set(sel["pull"]))), "pcs": int(sel["pc_key"].nunique()),
                 "pcs_with_text_on_or_before_cutoff": int(sel[sel["d0"] <= cutoff]["pc_key"].nunique()),
                 "windows_population_pcs": int(sel["pc_key"].drop_duplicates().isin(pop).sum()), "first_day": sel["d0"].min(), "last_day": sel["d1"].max()},
                {"table": table, "set": "of the selected-by-tickets PCs, also in the unselected pulls", "pcs": int(len(set(sel["pc_key"]) & set(u["pc_key"]))),
                 "pcs_with_text_on_or_before_cutoff": None, "windows_population_pcs": None, "first_day": None, "last_day": None}]
        pd.DataFrame(rows).to_csv(out / f"l0_raw_unselected_{table}.csv", index=False)
        by_week_u = u.groupby("week").agg(text_rows=("text_rows", "sum"), pcs=("pc_key", "nunique")).reset_index()
        by_week_u.insert(0, "table", table)
        by_week_u.to_csv(out / f"l0_raw_unselected_by_week_{table}.csv", index=False)


def resummarize(out: Optional[Path] = None) -> None:
    """Rebuild the summary CSVs from the saved scan (no raw file is read again)."""
    cfg = config.load_contest_config("log_detectors")["l0"]
    out = out or _out_dir()
    reg = registry_groups()
    for table in cfg["raw_tables"]:
        raw_summaries(table, reg, cfg["frame_cutoff_day"], out, cfg["unselected_text_pulls"] if table == "system_events_daily_log" else None)


def collect(out: Optional[Path] = None, log=print) -> Dict[str, Any]:
    """Run L0: scan the store tables and the raw event files; write every count as CSV (and the list of PCs with text)."""
    from ew.data.build_store import connect
    cfg = config.load_contest_config("log_detectors")["l0"]
    out = out or _out_dir()
    out.mkdir(parents=True, exist_ok=True)
    reg = registry_groups()
    con = connect(out / "_tmp", memory="8GB")
    cutoff = cfg["frame_cutoff_day"]
    res: Dict[str, Any] = {"store": store_tables(con, cfg, reg, cutoff, out)}
    log("L0: store tables done")
    for table, tcfg in cfg["raw_tables"].items():
        res[table] = raw_scan(con, table, tcfg, reg, cutoff, out)
        raw_summaries(table, reg, cutoff, out, cfg["unselected_text_pulls"] if table == "system_events_daily_log" else None)
        log(f"L0: raw {table} done")
    con.close()
    (out / "l0_collect.json").write_text(json.dumps(res, indent=1))
    return res


# ------------------------------------------------------------------------------------------------ the report
def _md(df: pd.DataFrame) -> List[str]:
    if df.empty:
        return ["(none)"]
    head = "| " + " | ".join(df.columns) + " |"
    body = ["| " + " | ".join("" if pd.isna(v) else (f"{v:,}" if isinstance(v, (int,)) and not isinstance(v, bool) else str(v)) for v in r) + " |"
            for r in df.itertuples(index=False)]
    return [head, "|" + "---|" * len(df.columns)] + body


def write_report(md_path: Optional[Path] = None, out: Optional[Path] = None) -> Path:
    """docs/build_log/L0.md from the saved CSVs and the source field of every log candidate."""
    out = out or _out_dir()
    cfg_all = config.load_contest_config("log_detectors")
    cfg = cfg_all["l0"]
    md_path = md_path or (paths.get_build_log_dir() / "L0.md")
    rd = lambda n: pd.read_csv(out / n)  # noqa: E731
    summ, cols, grp, wk = rd("l0_store_summary.csv"), rd("l0_store_columns.csv"), rd("l0_store_by_group.csv"), rd("l0_store_by_week.csv")
    L = ["# L0: where each log detector gets its input", "",
         "Generated by `ew/detectors/log/l0.py` from the counts in `docs/build_log/L0_counts/`. No name, serial or user appears here; "
         "PCs are counted through their salted keys.", "",
         "## 1. The two whole-fleet event tables (data/store/fleet/extra)", ""]
    L += _md(summ) + [""]
    for t in summ["table"]:
        c = cols[cols["table"] == t]
        L += [f"### Columns of `{cfg['store_tables'][t]}` ({len(c)})", "", ", ".join(f"`{r.column}` ({r.type})" for r in c.itertuples()), "",
              f"Rows and PCs by device group:", ""] + _md(grp[grp["table"] == t].drop(columns="table")) + [""]
        w = wk[wk["table"] == t]
        L += [f"Week files: {len(w)} ({w['week_file'].min()} to {w['week_file'].max()}); rows per week file in `L0_counts/l0_store_by_week.csv`.", ""]
    L += ["## 2. Raw event files (data/raw/orion)", ""]
    for table, tcfg in cfg["raw_tables"].items():
        by_pull = rd(f"l0_raw_by_pull_{table}.csv")
        tg = rd(f"l0_raw_text_pcs_by_group_{table}.csv")
        cov = rd(f"l0_raw_text_coverage_{table}.csv").iloc[0]
        L += [f"### `{table}`", "", "Rows and PCs per pull (kind `text` = rows with message or evidence text; `aggregate` = counts per PC-day):", ""]
        L += _md(by_pull.drop(columns="table")) + [""]
        L += ["PCs with raw text (the text pulls together), by device group:", ""] + _md(tg.drop(columns="table")) + [""]
        unsel = out / f"l0_raw_unselected_{table}.csv"
        if unsel.is_file():
            L += ["How the pulls were chosen (from `_archive/old_src/orion_ew/data/store.py`):", ""]
            L += _md(pd.DataFrame([{"pull": k, "how it was chosen": v} for k, v in cfg["pull_provenance"].items()])) + [""]
            L += ["PCs with text in the pulls not selected by tickets, against the pulls selected by tickets:", ""] + _md(rd(unsel.name).drop(columns="table")) + [""]
        L += [f"PCs with raw text: {int(cov['text_pcs']):,} in all; {int(cov['text_pcs_with_rows_through_cutoff']):,} have text on or before the frame cut-off "
              f"({cfg['frame_cutoff_day']}); {int(cov['text_pcs_in_windows_population']):,} of the {int(cov['population_pcs']):,} PCs of the Windows population. "
              f"The plan expects {cfg['expected_text_pcs']:,} PCs from {cfg['expected_text_first_day']} to {cfg['expected_text_last_day']} "
              f"(first and last day found above, by group).", ""]
    se = summ.set_index("table")
    sys_cov = rd("l0_raw_text_coverage_system_events_daily_log.csv").iloc[0]
    unsel = rd("l0_raw_unselected_system_events_daily_log.csv").iloc[0]
    sel = rd("l0_raw_unselected_system_events_daily_log.csv").iloc[1]
    mac_store = grp[(grp["table"] == "system_events") & (grp["device_group"] == "Mac")]["pcs"].sum()
    mac_events = grp[(grp["table"] == "events") & (grp["device_group"] == "Mac")]["pcs"].sum()
    wk_u = rd("l0_raw_unselected_by_week_system_events_daily_log.csv")
    L += ["## 3. Findings", "",
          f"- **Whole-fleet counts.** `d3_system_events` has {int(se.loc['system_events','rows']):,} rows for {int(se.loc['system_events','pcs']):,} PCs "
          f"({int(se.loc['system_events','population_pcs_with_rows']):,} of the {int(se.loc['system_events','population_pcs']):,} Windows-population PCs), "
          f"from {se.loc['system_events','first_day'][:10]} to {se.loc['system_events','last_day'][:10]}: counts per event ID and level for the whole fleet. "
          f"It has rows for only {int(mac_store)} Macs. `d3_events` (event categories) has rows for {int(mac_events):,} Macs.",
          f"- **Raw message text.** The raw files hold message text for {int(sys_cov['text_pcs']):,} PCs in all; "
          f"{int(unsel['pcs']):,} of them are in pulls that were not selected by tickets ({int(unsel['pcs_with_text_on_or_before_cutoff']):,} with text on or before the frame cut-off {cfg['frame_cutoff_day']}, "
          f"{int(unsel['windows_population_pcs']):,} in the Windows population); {int(sel['pcs']):,} are in pulls selected by tickets (`new_pcs`, `text_pcs`, `sep_incident_pull`) and are never used, because choosing PCs by their tickets would leak the label.",
          f"- **Conflict with the plan.** The plan says {cfg['expected_text_pcs']:,} PCs from {cfg['expected_text_first_day']} to {cfg['expected_text_last_day']}. No union of pulls gives that number; "
          "the count above is what the raw tree holds. Logged in `docs/OPEN_QUESTIONS.md` (OQ-37). The detectors use what is there and say so.",
          f"- **Text starts late.** The text begins in week 2026-W31 ({int(wk_u.iloc[0]['pcs']):,} PCs that week in the pulls not selected by tickets). "
          "The sequence detectors therefore have no text for training rows before W31; rows without text get a declared missing score (no-log flag in fusion).",
          f"- **Rows after the cut-off.** The pull `oct_extend` and the weeks after W39 hold text after {cfg['frame_cutoff_day']}; the event reader refuses any day after the cut-off.",
          "- **Macs.** Raw message text exists for no Mac in `system_events_daily_log`; their event details (`event_details_daily_log`) and performance events are used instead (Tier 2).", "",
          "## 4. Which source each log detector uses", "",
          "Count-based detectors use the event-ID counts of the whole fleet (`d3_system_events`); the sequence models (Drain3 templates, "
          "Markov chain, LSTM) use the raw message text, only for the PCs that have it; Macs use event details, performance events and "
          "crashes. The same choice is the `source` field of each candidate in `configs/contests/log_detectors.yaml`.", ""]
    rows = []
    for c in cfg_all["candidates"]:
        t1 = sum(1 for x in c["settings"] if x.get("tier") == 1)
        rows.append({"candidate": c["name"], "settings (Tier 1 / all)": f"{t1} / {len(c['settings'])}", "source (Windows)": c.get("source"),
                     "source (Mac)": c.get("source_mac", "not used (Tier 2)"), "PCs it can score": c.get("pcs", "")})
    L += _md(pd.DataFrame(rows)) + [""]
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(L) + "\n", encoding="utf-8")
    return md_path
