"""The channels of the sequences: daily counts from the tables already held, as kept in frame_v3b (docs/build_log/FRAME_V3B_INPUTS.csv). Each count channel is log(1 + count); each table has a 0/1
'day present' channel (the table has a row for the PC on that day); a missing day is 0 in the count channels."""

from __future__ import annotations

from typing import Dict, List, Tuple

import pandas as pd

from ew.direct_daily import features as DF

# table (spec name of ew.frame_v3b.features) -> columns taken; all are kept columns of the frame
TABLES: Dict[str, List[str]] = {
    "system_events": ["all_critical", "all_error", "all_warning", "all_information", "all_other_level", "system_error", "system_information", "sys_rows"],      # + the numbered events below
    "events": [],                                                                                                                                            # all kept ev_* columns
    "crash": ["cr_total", "cr_rows", "cr_processes", "cr_max"],
    "appperf": ["app_crashes_sum", "app_crashes_max"],
    "drverr": [],                                                                                                                                            # all kept de_* columns
    "changes": ["app_changes", "driver_changes"],
}
GROUP_OF = {"system_events": "Windows system events", "events": "Orion event categories", "crash": "Application crashes", "appperf": "Application crashes", "drverr": "Driver errors", "changes": "Driver and application changes"}
PRESENT = {"system_events": "present: system events", "events": "present: Orion events", "crash": "present: crash table", "drverr": "present: driver errors", "changes": "present: change counts"}


def channel_list() -> Tuple[List[Tuple[str, str]], List[str]]:
    """([(table, column)] count channels in order, [present channel names])."""
    plan = DF.Plan(1)
    out: List[Tuple[str, str]] = []
    for sn, cols in TABLES.items():
        if sn == "changes":
            have = ["app_changes", "driver_changes"]
        else:
            kept = plan.cols[sn]
            if sn == "system_events":
                have = [c for c in cols if c in kept] + [c for c in kept if c.startswith("evid_")]
            elif sn == "events":
                have = list(kept)
            elif sn == "drverr":
                have = list(kept)
            else:
                have = [c for c in cols if c in kept]
        out += [(sn, c) for c in have]
    return out, list(PRESENT.values())


def names() -> List[str]:
    ch, pr = channel_list()
    return [f"{t}.{c}" for t, c in ch] + pr


def groups() -> List[str]:
    ch, pr = channel_list()
    return [GROUP_OF[t] for t, _ in ch] + ["present"] * len(pr)


def plain_names() -> List[str]:
    """Plain meaning of each channel (from ISSUE_B2_INPUTS_PLAIN.csv where a summary input of the column exists)."""
    from ew.core import paths
    d = pd.read_csv(paths.get_build_log_dir() / "ISSUE_B2_INPUTS_PLAIN.csv")
    base = d.dropna(subset=["base_reading_label"]).drop_duplicates("base_reading")
    lab = dict(zip(base["base_reading"], base["base_reading_label"]))
    ch, pr = channel_list()
    out = []
    for t, c in ch:
        out.append(str(lab.get(c, c)))
    return out + pr
