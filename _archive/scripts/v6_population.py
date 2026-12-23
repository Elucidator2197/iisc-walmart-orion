#!/usr/bin/env python3
"""v6 population, labels and examples (Prompt 11 steps 2-4; ORION_VARIANT=v6). Training weeks only: W40-W43 are
never read here.

  python3 scripts/v6_population.py [--run DIR]

* Population: data/fleet/pcs.parquet in_population (Windows desktops and laptops of the chassis types found among store
  PCs); virtual machines, Macs and the rest counted with the reason they are out.
* Labels: v5 (DECISION.md rules) joined after the download; tickets linked to fleet PCs by the current rule and by PC
  name in the ticket text. Device-health cases per week, positive rate, and the cases each link type adds.
* Examples: v5.3's design (v5_dataset.build: one example per PC, reference days, 30-day window, 3-day gap; training
  rows only) with every device-health case and >= 50 healthy examples per case (v5_dataset.sample_healthy; rate and
  sample_weight recorded). Leak check (splits.check_no_leak, check_population). Written to data/examples_v6/.
* Pull check: store PCs inside the fleet (PCs also in data/daily/pcs.parquet's store pulls) against the rest, on the 135
  inputs among training negatives (quick check model, 5-fold CV ROC-AUC; build_splits.pull_check).
Writes reports/v6/population.json and the run folder.
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_v6_population"))
    run = Path(ap.parse_args().run)
    run.mkdir(parents=True, exist_ok=True)
    if not ST.fleet():
        sys.exit("run with ORION_VARIANT=v6")
    OUT = SP.outputs()
    res = {}
    reg = ST.pcs_v5()
    res["population"] = {"pcs_in_download_W31_W39": int(len(reg)), "in_population": int(reg["in_population"].sum()),
                         "out_by_reason": {k: int(v) for k, v in reg.loc[~reg["in_population"], "exclusion"].value_counts().items()},
                         "chassis_in": {k: int(v) for k, v in reg.loc[reg["in_population"], "chassis_type"].value_counts().items()},
                         "pull_provenance": "fleet_uniform (every PC)"}
    print(res["population"], flush=True)
    # labels: tickets up to the cut-off, linked to population PCs
    t = ST.tickets_v5(until=SP.label_cutoff())
    lk = t[t["host"] != ""]
    res["labels"] = {"tickets_to_cutoff": int(len(t)), "linked_to_population_pcs": int(len(lk)),
                     "linked_by_kind": {k: int(v) for k, v in lk["match"].value_counts().items()},
                     "device_health_tickets_by_kind": {k: int(v) for k, v in lk.loc[lk["is_hardware"].astype(bool), "match"]
                                                       .value_counts().items()},
                     "physical_damage_tickets": int(lk["physical_damage"].astype(bool).sum())}
    # examples (training rows only), coverage filter at the 30 / 3 window
    frame, st = V5.build(lookback=30, min_coverage=3, include_test=False, log=lambda *x: None)
    SP.check_population(frame, "v6_population")
    SP.check_no_leak(frame, "v6_population")
    res["examples"] = {k: v for k, v in st.items() if k != "sampling"}
    res["sampling"] = st.get("sampling")
    # the link kind of each positive example's ticket: the cases each link type adds
    kind = t.set_index(t["number"].astype(str))["match"]
    pos = frame[frame["label_hw"] == 1]
    res["device_health_cases_by_link"] = {k: int(v) for k, v in pos["incident_number"].astype(str).map(kind)
                                          .value_counts().items()}
    per = frame.groupby("week").apply(lambda d: pd.Series({
        "examples": int(len(d)), "device_health": int(d["label_hw"].sum()),
        "other_ticket_negatives": int(((d["label_any"] == 1) & (d["label_hw"] == 0)).sum()),
        "positive_rate_in_sample": float(d["label_hw"].mean()),
        "positive_rate_in_fleet_reweighted": float(d["label_hw"].sum() / d["sample_weight"].sum())}),
        include_groups=False)
    res["per_week"] = per.reset_index().to_dict("records")
    print(per.round(5).to_string(), flush=True)
    # write examples
    d = OUT["examples"]
    d.mkdir(parents=True, exist_ok=True)
    for w, part in frame.groupby("week"):
        part.reset_index(drop=True).to_parquet(d / f"{w}.parquet", index=False, compression="zstd")
    # pull check: store PCs inside the fleet vs the rest (training negatives)
    from build_splits import pull_check
    store = pd.read_parquet(C.DAILY / "pcs.parquet")
    store_keys = set(store.loc[store["pool"] == "main", "pc_key"])
    neg = frame[frame["label_hw"] == 0]
    is_store = neg["host"].isin(store_keys)
    pc = pull_check(neg[is_store], neg[~is_store])
    pc = {("store_pc_negatives" if k == "fresh_negatives" else "other_fleet_negatives" if k == "unseen_locked_test_negatives"
           else k): v for k, v in pc.items()}
    res["pull_check_store_vs_rest"] = pc
    res["store_pcs_in_examples"] = {"examples": int(frame["host"].isin(store_keys).sum()),
                                    "device_health": int(frame.loc[frame["host"].isin(store_keys), "label_hw"].sum())}
    print("pull check store vs rest:", pc["roc_auc_out_of_fold"], [(x["input"], x["auc_drop_when_permuted"]) for x in pc["top5_inputs"]])
    OUT["reports"].mkdir(parents=True, exist_ok=True)
    for p in (OUT["reports"] / "population.json", run / "population.json"):
        p.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("labels", "examples", "device_health_cases_by_link")}, indent=1, default=str))


if __name__ == "__main__":
    main()
