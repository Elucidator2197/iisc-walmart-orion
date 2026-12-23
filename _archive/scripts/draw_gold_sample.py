#!/usr/bin/env python3
"""Gold sample for the old vs v4 device-health label rule (outputs/labelling/GOLD_PROTOCOL.md).

Population: tickets linked to an Orion PC, non-virtual (D10 rule), opened on or before LABEL_END. Strata by the two
rules: A both yes, B old yes / v4 no, C both no, D v4 yes / old no. Sample (seed 42): A 100, B 120, C 80, D up to 20.
Writes gold_sample.csv (rater 1, random order, no rule outputs), gold_second_rater.csv (random 50 of the same sample),
gold_key.csv (hidden key) and gold_strata.json (stratum sizes). Refuses to overwrite an existing gold_sample.csv; an
existing gold_key.csv from the T29 sample is kept as gold_key.bak-<time>.csv. Reads data only; fits nothing.
Usage: python3 scripts/draw_gold_sample.py
"""

import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from orion_ew.common import config as C  # noqa: E402
from orion_ew.labels import labels as L  # noqa: E402
from orion_ew.common.config import module_settings as _cfg  # noqa: E402

OUT = ROOT / "outputs" / "labelling"
SEED = _cfg("scripts", "draw_gold_sample")["SEED"]
TARGET = _cfg("scripts", "draw_gold_sample")["TARGET"]
N_SECOND = _cfg("scripts", "draw_gold_sample")["N_SECOND"]
DESC_CHARS = _cfg("scripts", "draw_gold_sample")["DESC_CHARS"]
BLANK = {"device_health": "", "notes": ""}


def old_issue(text):
    """The rule before v4 = the current labels.py without V1: no product-name stripping, ties go to the first class."""
    if L.NOT_DEVICE_RE.search(text):
        return "Software / Application"
    if L.PERIPHERAL_RE.search(text):
        return "Peripheral / Accessory"
    return L._best(text, L._ISSUE_RE, "Other")


def mask(text, row, hosts):
    """Hide e-mail addresses, phone-like numbers, ticket numbers, the ticket's own serial and every Orion hostname."""
    t = re.sub(r"\S+@\S+", "<email>", str(text or ""))
    t = re.sub(r"\b(INC|RITM|REQ|PRB|CHG|TASK)\d{5,}\b", "<ticket>", t, flags=re.I)
    t = re.sub(r"\+?\d[\d\s\-()]{8,}\d", "<number>", t)
    for v in (row.get("host"), row.get("u_serial_number")):
        if isinstance(v, str) and len(v) >= 4:
            t = re.sub(re.escape(v), "<device>", t, flags=re.I)
    return re.sub(r"[A-Za-z0-9][A-Za-z0-9-]{4,}", lambda m: "<device>" if m.group(0).lower() in hosts else m.group(0), t)


def population():
    inc = pd.read_parquet(C.INCIDENTS)
    dev = pd.read_parquet(C.DEVICES, columns=["host", "is_virtual"]).drop_duplicates("host")
    pcs = set(dev.loc[dev["is_virtual"] != "Yes", "host"].astype(str))
    linked_all = inc["host"].fillna("").isin(set(dev["host"].astype(str)))
    in_window = inc["opened_at"] < pd.Timestamp(C.LABEL_END) + pd.Timedelta(days=1)
    text = L.ticket_text(inc)
    old = np.array([old_issue(t) for t in text], dtype=object)
    old_hw = np.isin(old, list(C.HW_ISSUE_TYPES))
    check = int((old_hw & linked_all & in_window).sum())
    keep = (inc["host"].fillna("").isin(pcs) & in_window).to_numpy()
    pop = inc[keep].copy()
    pop["old_issue_type"], pop["old_device_health"] = old[keep], old_hw[keep]
    pop["v4_issue_type"], pop["v4_device_health"] = pop["issue_type"], pop["is_hardware"].astype(bool)
    pop["stratum"] = np.select([pop["old_device_health"] & pop["v4_device_health"],
                                pop["old_device_health"] & ~pop["v4_device_health"],
                                ~pop["old_device_health"] & pop["v4_device_health"]], ["A", "B", "D"], "C")
    return pop.reset_index(drop=True), check


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "gold_sample.csv").exists():
        raise SystemExit("outputs/labelling/gold_sample.csv exists; the gold sample is drawn once (move it away first)")
    pop, check = population()
    sizes = pop["stratum"].value_counts().reindex(list(TARGET), fill_value=0).astype(int).to_dict()
    parts = []
    for s, n in TARGET.items():
        g = pop[pop["stratum"] == s]
        parts.append(g.sample(min(n, len(g)), random_state=SEED))
    smp = pd.concat(parts).sample(frac=1, random_state=SEED).reset_index(drop=True)
    smp["sample_id"] = [f"G{i:03d}" for i in range(1, len(smp) + 1)]

    rows = []
    hosts = set(pd.read_parquet(C.DEVICES, columns=["host"])["host"].dropna().astype(str).str.lower())
    for _, r in smp.iterrows():
        rows.append({"sample_id": r["sample_id"], "title": mask(r["short_description"], r, hosts),
                     "description": mask(str(r["description"] or "")[:DESC_CHARS], r, hosts),
                     "category": r["category"], "subcategory": r["subcategory"],
                     "close_notes_fix": mask(L.fix_section(r["close_notes"] or ""), r, hosts), **BLANK})
    sheet = pd.DataFrame(rows)
    second_ids = set(sheet.sample(min(N_SECOND, len(sheet)), random_state=SEED)["sample_id"])
    second = sheet[sheet["sample_id"].isin(second_ids)].sample(frac=1, random_state=SEED + 1).reset_index(drop=True)
    key = smp[["sample_id", "number", "stratum", "old_issue_type", "old_device_health", "v4_issue_type",
               "v4_device_health"]].assign(in_second_rater=smp["sample_id"].isin(second_ids))

    if (OUT / "gold_key.csv").exists() and not (OUT / "gold_strata.json").exists():   # T29 key: kept, never deleted
        shutil.move(OUT / "gold_key.csv", OUT / f"gold_key.bak-{datetime.now():%Y%m%d-%H%M%S}.csv")
    sheet.to_csv(OUT / "gold_sample.csv", index=False)
    second.to_csv(OUT / "gold_second_rater.csv", index=False)
    key.to_csv(OUT / "gold_key.csv", index=False)
    info = {"drawn": datetime.now().isoformat(timespec="seconds"), "seed": SEED,
            "population": "tickets linked to an Orion PC, is_virtual != 'Yes', opened <= " + C.LABEL_END,
            "population_size": int(len(pop)), "stratum_sizes": sizes, "target": TARGET,
            "sampled": smp["stratum"].value_counts().reindex(list(TARGET), fill_value=0).astype(int).to_dict(),
            "second_rater": int(len(second)),
            "old_rule_check_linked_device_health_le_label_end": check}
    (OUT / "gold_strata.json").write_text(json.dumps(info, indent=2))
    print(json.dumps({k: info[k] for k in ("population_size", "stratum_sizes", "sampled", "second_rater",
                                           "old_rule_check_linked_device_health_le_label_end")}))


if __name__ == "__main__":
    main()
