"""The rows of the locked test (W40 to W41) and of the live check (W42 to W43): one row per PC and set, built like the v6 rows of W35 to W39 (PLAN 2.6 and 7.7).

Ported from _archive/old_src/orion_ew/features/v5_dataset.py (`assign`: the test and live roles) and ew.cases.frame (v6_assign, v6_sample_healthy, known_flag):
  * every PC of the v6 population gets one row per set (at smoke scale: the PCs of the 1% slice);
  * label: a device-health ticket (v5 label, linked to the PC) opened in the days of the set -> 1, the reference day is the day of the PC's first such ticket;
    else any other linked ticket in those days -> 0 on the day of the first one; else a PC without a ticket -> 0 on a day drawn from the set's days by a salted hash
    of its key (the `salt_day` of the set in configs/freeze.yaml);
  * a PC with a physical-damage ticket in the set's days is left out (v5 labels);
  * healthy rows are sampled like the validation rows (ew.cases.frame.v6_sample_healthy: per week, rate min(1, healthy_per_case x cases / others), weight 1 / rate);
  * known_problem is the alert list's rule (ew.cases.frame.known_flag): any linked ticket in the recent-ticket days up to the window end;
  * seen: the PC has at least one row among the R1 rows of W05 to W39 the models were fitted on; the others are unseen;
  * inputs: the 135 inputs of the window that ends gap days before the reference day (rows with fewer than min_days days of readings are dropped and counted),
    and the four profile codes as of the window end.
Tickets of W35 to W43 are read here without the 28 Sep cutoff of ew.cases.frame (this module exists for that); ew.cases.folds.assert_readable refuses until the freeze
marker exists. No reading after `telemetry_end` is ever loaded. Every count is returned as a table (scope, item, value) and saved as CSV beside the rows.
Settings: configs/freeze.yaml (locked) and configs/frame.yaml (r1).
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Tuple

import pandas as pd

from ew.cases import features as F
from ew.cases import folds as FO
from ew.cases import frame as FR
from ew.cases import provider as P
from ew.core import config, paths
from ew.core.privacy import key as salted_key
from ew.data import gate

_R1 = config.load_section("frame")["r1"]


def week_labels(first_week: str, last_week: str) -> List[str]:
    """['2026-W35', ..., '2026-W43'] for the two end weeks."""
    year = first_week[:4]
    return [f"{year}-W{w:02d}" for w in range(int(first_week[-2:]), int(last_week[-2:]) + 1)]


def load_tickets(first_week: str, last_week: str) -> pd.DataFrame:
    """Tickets of the weeks first_week..last_week with their v5 labels and PC link: the columns of ew.cases.frame.load_tickets, without its cutoff."""
    weeks = week_labels(first_week, last_week)
    FO.assert_readable(weeks)
    tdir = paths.get_ticket_store()
    cols = ["number", "opened_at_ts", "is_device_health", "issue_type", "resolution"]
    have = [w for w in weeks if (tdir / f"{w}.parquet").exists()]
    if not have:
        raise FileNotFoundError(f"no ticket file of {first_week} to {last_week} in the ticket store")
    t = pd.concat([pd.read_parquet(tdir / f"{w}.parquet", columns=cols) for w in have], ignore_index=True)
    t["number"] = t["number"].astype(str)
    t["opened_at"] = pd.to_datetime(t.pop("opened_at_ts"))
    t = t.drop_duplicates("number").reset_index(drop=True)
    lab = pd.concat([pd.read_parquet(tdir / "labels" / f"{w}.parquet") for w in have if (tdir / "labels" / f"{w}.parquet").exists()], ignore_index=True)
    v5 = lab[lab["label_version"] == _R1["label_version"]].drop_duplicates("number").set_index("number")
    t["dh_v5"] = t["number"].map(v5["is_device_health"]).fillna(False).astype(bool)
    t["issue_v5"] = t["number"].map(v5["issue_type"]).astype(str)
    t["physical_damage"] = t["number"].map(v5["physical_damage"]).fillna(False).astype(bool)
    lk = pd.read_parquet(tdir / "ticket_links.parquet").drop_duplicates("number", keep="last").set_index("number")
    t["pc_key"] = t["number"].map(lk["pc_key_fleet"])
    t["link"] = t["number"].map(lk["link_fleet"]).fillna("none").astype(str)
    t["day"] = t["opened_at"].dt.normalize()
    t["resolution"] = t["resolution"].astype(str)
    return t.drop(columns=["is_device_health", "issue_type"])


def assign(tk: pd.DataFrame, pop: set, days: pd.DatetimeIndex, salt_day: str) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """One row per PC of `pop` (the columns of ew.cases.frame.v6_assign) and the counts of the step.

    tk: host, opened_at, is_hardware, issue_type, resolution, number, physical_damage of the tickets linked to PCs of the population."""
    first_day, stop = days[0], days[-1] + pd.Timedelta(days=1)
    tk = tk[tk["host"].isin(pop)].sort_values("opened_at", kind="mergesort")
    inside = tk[(tk["opened_at"] >= first_day) & (tk["opened_at"] < stop)]
    first_hw = inside[inside["is_hardware"].astype(bool)].groupby("host").first().reset_index()
    first_any = inside.groupby("host").first().reset_index()
    first_any = first_any[~first_any["host"].isin(first_hw["host"])]
    rows: List[Dict[str, Any]] = []

    def ticket_row(t, label_hw: int) -> Dict[str, Any]:
        return {"host": t["host"], "ref_date": t["opened_at"].normalize(), "label_any": 1, "label_hw": int(label_hw), "incident_number": t["number"]}

    rows += [ticket_row(t, 1) for _, t in first_hw.iterrows()]
    rows += [ticket_row(t, 0) for _, t in first_any.iterrows()]
    ticketed = set(first_hw["host"]) | set(first_any["host"])
    clean = sorted(set(pop) - ticketed)
    rows += [{"host": h, "ref_date": days[int(FR.salted_u(h, salt_day) * len(days))], "label_any": 0, "label_hw": 0, "incident_number": ""} for h in clean]
    out = pd.DataFrame(rows, columns=["host", "ref_date", "label_any", "label_hw", "incident_number"])
    damaged = set(inside.loc[inside["physical_damage"].astype(bool), "host"])
    hit = out["host"].isin(damaged).to_numpy()
    out = out[~hit].reset_index(drop=True)
    out["ref_date"] = pd.to_datetime(out["ref_date"])
    out["week"] = FR.iso_week_label(out["ref_date"])
    return out, {"population_pcs": len(pop), "pcs_with_device_health_ticket": len(first_hw), "pcs_with_other_ticket_only": len(first_any),
                 "pcs_without_ticket": len(clean), "left_out_physical_damage": int(hit.sum()), "tickets_in_days": int(len(inside))}


def seen_pcs(scale: str, train_first_week: str, train_last_week: str) -> set:
    """The PCs that have a row among the R1 rows the models were fitted on (weeks train_first_week to train_last_week of the frame of this scale)."""
    f = pd.read_parquet(P.frame_location(FR.FrameSettings(), scale), columns=["pc_key", "week"])
    return set(f.loc[(f["week"] >= train_first_week) & (f["week"] <= train_last_week), "pc_key"])


def counts_table(items: List[Tuple[str, str, Any]]) -> pd.DataFrame:
    """The counts as one table: scope ('set' or a week), item, value."""
    return pd.DataFrame(items, columns=["scope", "item", "value"])


def build(which: str, scale: str, lcfg: Dict[str, Any], train_weeks: Tuple[str, str], log=print) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """(rows, counts) of one set: which = 'test' (locked test, W40 to W41) or 'live' (live check, W42 to W43)."""
    gate.require_passed()
    spec = lcfg[which]
    s = P.scale_settings(FR.FrameSettings(), scale)
    reg = FR.registry()
    pop = FR.population(reg, _R1["population_v6"])
    if scale == "smoke":
        pop = pop & P.smoke_pcs()
    days = pd.date_range(spec["first_day"], spec["last_day"], freq="D")
    t = load_tickets(lcfg["ticket_first_week"], lcfg["ticket_last_week"])
    linked = t[t["pc_key"].isin(pop) & t["link"].isin(tuple(_R1["links"]))]
    tk = pd.DataFrame({"host": linked["pc_key"].to_numpy(), "opened_at": linked["opened_at"].to_numpy(), "is_hardware": linked["dh_v5"].to_numpy(),
                       "issue_type": linked["issue_v5"].to_numpy(), "resolution": linked["resolution"].to_numpy(), "number": linked["number"].to_numpy(),
                       "physical_damage": linked["physical_damage"].to_numpy()})
    rows, st = assign(tk, pop, days, spec["salt_day"])
    before = len(rows)
    rows, sampling = FR.v6_sample_healthy(rows, s)
    f = pd.DataFrame({"pc_key": rows["host"].to_numpy(), "ref_day": pd.to_datetime(rows["ref_date"]).to_numpy(), "label": rows["label_hw"].to_numpy(int),
                      "label_any": rows["label_any"].to_numpy(int), "week": rows["week"].to_numpy(), "weight": rows["sample_weight"].to_numpy(float),
                      "ticket_number": rows["incident_number"].astype(str).to_numpy(), "part": f"locked_{which}", "label_end": pd.to_datetime(rows["ref_date"]).to_numpy()})
    f["ticket_opened"] = f["ticket_number"].map(t.set_index("number")["opened_at"])
    bad = sorted(set(f["week"]) - set(spec["weeks"]))
    if bad:
        raise ValueError(f"rows of {which} fall in week(s) {bad}, outside {spec['weeks']}")
    f["end_day"] = [F.to_day(r) - s.gap_days for r in f["ref_day"]]
    f["known_problem"] = FR.known_flag(f, t, s)
    x, cov = F.compute_inputs(f[["pc_key", "end_day"]], s.feature_span, last_allowed_day=pd.Timestamp(lcfg["telemetry_end"]))
    keep = cov >= s.min_days
    dropped = {wk: int(((~keep) & (f["week"] == wk).to_numpy()).sum()) for wk in spec["weeks"]}
    f = f[keep].reset_index(drop=True)
    f["coverage"] = cov[keep]
    inputs = pd.DataFrame(x[keep].astype("float32"), columns=F.FEATURE_COLS)
    prof = pd.DataFrame(F.profile_codes(f["pc_key"], f["end_day"]).astype("float64"), columns=F.PROFILE_COLS)
    f = pd.concat([f.reset_index(drop=True), inputs, prof], axis=1)
    f["seen"] = f["pc_key"].isin(seen_pcs(scale, *train_weeks)).to_numpy()
    f["ticket_key"] = [salted_key(n, "tk") if n else "" for n in f["ticket_number"]]
    f = f.drop(columns=["ticket_number"])
    if f["pc_key"].duplicated().any():
        raise ValueError(f"the rows of {which} hold a PC twice")
    items: List[Tuple[str, str, Any]] = [("set", k, v) for k, v in st.items()]
    items += [("set", "tickets_read", int(len(t))), ("set", "tickets_linked_in_population", int(len(linked))), ("set", "days_in_set", int(len(days))),
              ("set", "rows_before_sampling", int(before)), ("set", "rows_after_sampling", int(sampling["kept_rows"])),
              ("set", "dropped_low_coverage", int(sum(dropped.values()))), ("set", "rows", int(len(f))), ("set", "cases", int(f["label"].sum())),
              ("set", "pcs", int(f["pc_key"].nunique())), ("set", "seen_rows", int(f["seen"].sum())), ("set", "unseen_rows", int((~f["seen"]).sum())),
              ("set", "known_problem_rows", int(f["known_problem"].sum()))]
    for wk in spec["weeks"]:
        info = sampling["weeks"].get(wk, {})
        m = (f["week"] == wk).to_numpy()
        items += [(wk, "device_health_before_sampling", int(info.get("device_health", 0))), (wk, "others_before_sampling", int(info.get("others", 0))),
                  (wk, "healthy_per_case", int(info.get("healthy_per_case", s.healthy_per_case))), (wk, "rate", float(info.get("rate", 1.0))),
                  (wk, "dropped_low_coverage", dropped[wk]), (wk, "rows", int(m.sum())), (wk, "cases", int(f.loc[m, "label"].sum()))]
    log(f"  {spec['label']}: {len(f)} rows, {int(f['label'].sum())} cases, {int(f['seen'].sum())} seen")
    return f, counts_table(items)


def save(f: pd.DataFrame, counts: pd.DataFrame, which: str, scale: str) -> Tuple[str, str]:
    """data/cases/locked_<which>.parquet and its counts CSV; a file that exists is never replaced."""
    fp, cp = paths.get_locked_frame_path(which, scale), paths.get_locked_counts_path(which, scale)
    for p in (fp, cp):
        if p.exists():
            raise FileExistsError(f"{p.name} exists: stored files are never overwritten")
    fp.parent.mkdir(parents=True, exist_ok=True)
    tmp = fp.with_name(fp.name + ".tmp")
    f.to_parquet(tmp, index=False, compression="zstd")
    os.replace(str(tmp), str(fp))
    counts.to_csv(cp, index=False)
    return str(fp), str(cp)
