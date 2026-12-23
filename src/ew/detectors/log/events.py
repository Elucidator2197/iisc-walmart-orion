"""Raw event text -> template events: the input of the sequence detectors (Drain3, Markov chain, LSTM).

build_events() reads the raw Windows event-log rows (data/raw/orion/system_events_daily_log) of the pulls NOT selected by tickets
(option_a, backfill_extra, oct_extend; see docs/build_log/L0.md) for the PCs asked for, keeps only events dated on or before the frame
cut-off day (anything later is never read), drops duplicate rows that several pulls carry, mines one Drain3 template tree per event
type (source + event ID, masks for GUIDs, device paths, hex codes and numbers, similarity threshold and depth from the setting) over the
unique messages, and writes data/features/log_events/<tag>/sim<s>_depth<d>/events.parquet (pc_key, day, ts, template id) and
templates.parquet (id, event type, template text, events). Names are used only to find rows; only salted PC keys are written.
Ported from _archive/old_src/orion_ew/features/logs.py (S1). Setting values: the `detectors` block of the log contest YAML.
"""

from __future__ import annotations

import glob
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

import numpy as np
import pandas as pd

from ew.core import config, paths
from ew.detectors.log import l0

EPOCH = pd.Timestamp("1970-01-01")


def events_dir(tag: str, sim: float, depth: int) -> Path:
    return paths.get_features_dir() / "log_events" / tag / f"sim{sim}_depth{depth}"


def make_miner(sim: float, depth: int, masks: List[Dict[str, str]]):
    from drain3 import TemplateMiner
    from drain3.masking import MaskingInstruction
    from drain3.template_miner_config import TemplateMinerConfig
    cfg = TemplateMinerConfig()
    cfg.drain_sim_th = float(sim)
    cfg.drain_depth = int(depth)
    cfg.profiling_enabled = False
    cfg.masking_instructions = [MaskingInstruction(m["regex"], m["mask"]) for m in masks]
    return TemplateMiner(None, cfg)


def mine_templates(messages: pd.DataFrame, sim: float, depth: int, masks: List[Dict[str, str]]) -> pd.DataFrame:
    """messages: columns event_type, message (unique, in the order they are fed). Returns the same rows with cluster and template."""
    out_cluster, out_template = [], []
    miners: Dict[str, Any] = {}
    for et, msg in zip(messages["event_type"], messages["message"]):
        m = miners.get(et)
        if m is None:
            m = miners[et] = make_miner(sim, depth, masks)
        r = m.add_log_message(msg)
        out_cluster.append(int(r["cluster_id"]))
    # the final text of each cluster (templates keep generalising while messages are added)
    final = {et: {c.cluster_id: c.get_template() for c in m.drain.clusters} for et, m in miners.items()}
    res = messages.copy()
    res["cluster"] = out_cluster
    res["template"] = [final[et][c] for et, c in zip(res["event_type"], res["cluster"])]
    return res


def read_raw_text(host_set: Set[str], cutoff: str, pulls: List[str]) -> pd.DataFrame:
    """Raw rows of the given pulls for PCs whose short host is in host_set, dated on or before the cutoff day."""
    from ew.cases import folds as FO
    from ew.data.build_store import connect
    FO.assert_day_readable(pd.Timestamp(cutoff))
    raw = paths.get_raw_dir() / "orion" / "system_events_daily_log"
    files = sorted(f for p in pulls for f in glob.glob(str(raw / "*" / f"{p}.jsonl.gz")))
    if not files or not host_set:
        return pd.DataFrame(columns=["name", "load_date", "time_created", "level", "source", "event_id", "message"])
    con = connect(None, memory="6GB")
    con.register("HS", pd.DataFrame({"h": sorted(host_set)}))
    spec = ", ".join(f"'{c}': 'VARCHAR'" for c in ("computer_name", "load_date", "time_created", "level", "source", "event_id", "message"))
    df = con.execute(f"""
        SELECT lower(trim(computer_name)) AS name, substr(load_date, 1, 10) AS load_date, time_created, level, source, event_id, message
        FROM read_json({files}, format='newline_delimited', columns={{{spec}}}, ignore_errors=true)
        WHERE split_part(lower(trim(computer_name)), '.', 1) IN (SELECT h FROM HS)
          AND substr(load_date, 1, 10) <= '{cutoff}' AND message IS NOT NULL AND trim(message) != '' AND trim(message) != '[no results]'""").df()
    con.close()
    return df


def build_events(pc_keys: Set[str], tag: str, sim: float, depth: int, log=print) -> Dict[str, Any]:
    """Build (or return the stats of) the template events of the PCs in pc_keys. Returns {rows, pcs, templates, path}."""
    cfg = config.load_contest_config("log_detectors")
    d, l0cfg = cfg["detectors"], cfg["l0"]
    out = events_dir(tag, sim, depth)
    if (out / "events.parquet").is_file():
        ev = pd.read_parquet(out / "events.parquet", columns=["pc_key"])
        return {"rows": int(len(ev)), "pcs": int(ev["pc_key"].nunique()), "path": str(out), "built": False}
    reg = l0.registry_groups()
    hosts = reg[reg["pc_key"].isin(pc_keys)]["host"].dropna().unique().tolist()
    raw = read_raw_text(set(hosts), l0cfg["frame_cutoff_day"], l0cfg["unselected_text_pulls"])
    names = raw["name"].unique().tolist()
    keymap = l0.names_to_pc_keys(names, reg)
    raw["pc_key"] = raw["name"].map(keymap)
    raw = raw[raw["pc_key"].isin(pc_keys)].drop(columns="name")
    raw["event_type"] = raw["source"].astype(str) + "|" + raw["event_id"].astype(str)
    raw = raw.drop_duplicates(["pc_key", "time_created", "event_type", "message"])
    raw["ts"] = pd.to_datetime(raw["time_created"], errors="coerce")
    raw = raw.dropna(subset=["ts"])
    raw["day"] = raw["ts"].dt.normalize()
    raw = raw[raw["day"] <= pd.Timestamp(l0cfg["frame_cutoff_day"])]
    uniq = (raw.sort_values(["event_type", "ts", "message"], kind="mergesort").drop_duplicates(["event_type", "message"])[["event_type", "message"]])
    mined = mine_templates(uniq, sim, depth, d["drain"]["masks"])
    ids = {k: i for i, k in enumerate(sorted({(et, c) for et, c in zip(mined["event_type"], mined["cluster"])}))}
    mined["tid"] = [ids[(et, c)] for et, c in zip(mined["event_type"], mined["cluster"])]
    ev = raw.merge(mined[["event_type", "message", "tid", "template"]], on=["event_type", "message"], how="left")
    ev = ev.sort_values(["pc_key", "ts"], kind="mergesort")
    ev["day"] = (ev["day"] - EPOCH).dt.days.astype("int32")
    ev = ev[["pc_key", "day", "ts", "level", "tid"]].reset_index(drop=True)
    ev["tid"] = ev["tid"].astype("int32")
    tpl = (mined.groupby("tid").agg(event_type=("event_type", "first"), template=("template", "first")).reset_index()
           .merge(ev.groupby("tid").size().rename("events").reset_index(), on="tid", how="left"))
    out.mkdir(parents=True, exist_ok=True)
    ev.to_parquet(out / "events.parquet", index=False, compression="zstd")
    tpl.to_parquet(out / "templates.parquet", index=False)
    counts = pd.DataFrame([{"tag": tag, "drain_sim": sim, "drain_depth": depth, "raw_rows_read": int(len(raw)), "event_rows": int(len(ev)),
                            "pcs": int(ev["pc_key"].nunique()), "templates": int(len(tpl)), "unique_messages": int(len(uniq))}])
    counts.to_csv(out / "build_counts.csv", index=False)
    log(counts.to_string())
    return {"rows": int(len(ev)), "pcs": int(ev["pc_key"].nunique()), "templates": int(len(tpl)), "path": str(out), "built": True}


def load_events(tag: str, sim: float, depth: int) -> pd.DataFrame:
    return pd.read_parquet(events_dir(tag, sim, depth) / "events.parquet")


def seq_provider(tag: str, pc_keys: Set[str], log=print):
    """A function params -> SeqData for the Drain setting of those params (drain_sim, drain_depth); events are built on first use."""
    from ew.detectors.log.seq import SeqData
    cache: Dict[Any, Any] = {}
    cap = int(config.load_contest_config("log_detectors")["detectors"]["lstm"]["history_cap"])

    def get(params: Dict[str, Any]):
        sim, depth = float(params.get("drain_sim", 0.5)), int(params.get("drain_depth", 4))
        if (sim, depth) not in cache:
            build_events(pc_keys, tag, sim, depth, log=log)
            cache[(sim, depth)] = SeqData(load_events(tag, sim, depth), history_cap=cap)
        return cache[(sim, depth)]
    return get
