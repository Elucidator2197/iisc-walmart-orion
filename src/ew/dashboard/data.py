"""Readers of the dashboard. Everything is read from results/dashboard (the cache), reports/ and results/runs/index.csv; nothing is written. Parquet files are read with column and row filters."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import streamlit as st

from ew.dashboard import settings as S


def cache_ready() -> bool:
    return all((S.CACHE / f).exists() for f in ("lists.parquet", "saturdays.parquet", "by_issue.parquet", "labels.json"))


def week_label(day: pd.Timestamp) -> str:
    return f"W{S.WEEK_OF[pd.Timestamp(day)]}"


def day_of(code: Optional[str]) -> Optional[pd.Timestamp]:
    for s in S.SATURDAYS:
        if code and code.upper() == week_label(s):
            return s
    return None


def pick_label(day: pd.Timestamp) -> str:
    return f"{week_label(day)} · Saturday {day.day} {day.strftime('%b %Y')}"


@st.cache_data(show_spinner=False)
def labels() -> Dict[str, Any]:
    return json.loads((S.CACHE / "labels.json").read_text())


@st.cache_data(show_spinner=False)
def saturdays() -> pd.DataFrame:
    return pd.read_parquet(S.CACHE / "saturdays.parquet")


@st.cache_data(show_spinner=False)
def by_issue() -> pd.DataFrame:
    return pd.read_parquet(S.CACHE / "by_issue.parquet")


@st.cache_data(show_spinner=False, max_entries=8)
def lists(day: pd.Timestamp) -> pd.DataFrame:
    t = pq.read_table(S.CACHE / "lists.parquet", filters=[("day", "==", pd.Timestamp(day))]).to_pandas()
    return t.sort_values("rank").reset_index(drop=True)


@st.cache_data(show_spinner=False)
def history(pc_key: str) -> pd.DataFrame:
    return pq.read_table(S.CACHE / "pc_history.parquet", filters=[("pc_key", "==", pc_key)]).to_pandas().sort_values("day")


def series_ready() -> bool:
    return (S.CACHE / "series.parquet").exists()


@st.cache_data(show_spinner=False)
def series(pc_key: str, day: pd.Timestamp) -> pd.DataFrame:
    return pq.read_table(S.CACHE / "series.parquet", filters=[("pc_key", "==", pc_key), ("day", "==", pd.Timestamp(day))]).to_pandas()


def fix_text(i: int, full: bool = True) -> str:
    if i is None or i < 0:
        return ""
    f = labels()["fix_labels"][int(i)]
    return f"{f['name']} · {f['words']}" if full and f["words"] else f["name"]


def team_text(i: int) -> str:
    if i is None or i < 0:
        return ""
    return labels()["teams"][int(i)].strip()


@st.cache_data(show_spinner=False)
def rep(path: str) -> pd.DataFrame:
    """A saved report table (csv under reports/), or an empty frame when the file is not there."""
    p = S.REP / path
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


@st.cache_data(show_spinner=False)
def text_file(path: str) -> str:
    p = S.ROOT / path
    return p.read_text() if p.exists() else ""


@st.cache_data(show_spinner=False)
def json_file(path: str) -> Dict[str, Any]:
    p = S.ROOT / path
    return json.loads(p.read_text()) if p.exists() else {}


@st.cache_data(ttl=20, show_spinner=False)
def runs() -> pd.DataFrame:
    """The run registry (results/runs/index.csv, read only). Re-read every 20 s so that runs of another session appear by themselves; a half-written file keeps the last good read."""
    p = S.RES / "runs" / "index.csv"
    try:
        x = pd.read_csv(p)
    except Exception:
        x = pd.DataFrame()
    return x


@st.cache_data(ttl=60, show_spinner=False)
def run_per_issue(run_id: str) -> pd.DataFrame:
    p = S.RES / "runs" / run_id / "per_issue.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


@st.cache_data(ttl=300, show_spinner=False)
def algo_names() -> Dict[str, List[str]]:
    import yaml
    p = S.ROOT / "configs" / "algorithms.yaml"
    d = yaml.safe_load(p.read_text()) if p.exists() else {}
    return {k: sorted(v) for k, v in d.items() if isinstance(v, dict)}


@st.cache_data(ttl=300, show_spinner=False)
def experiment_names() -> List[str]:
    p = S.ROOT / "configs" / "experiments"
    return sorted(x.stem for x in p.glob("*.yaml")) if p.exists() else []


def parse_json(x: Any) -> Dict[str, Any]:
    try:
        return json.loads(x) if isinstance(x, str) else {}
    except Exception:
        return {}


def flat(d: Any, prefix: str = "") -> Dict[str, Any]:
    """{"a": {"b": 1}} -> {"a.b": 1}"""
    out: Dict[str, Any] = {}
    if isinstance(d, dict):
        for k, v in d.items():
            key = f"{prefix}{k}"
            if isinstance(v, dict):
                out.update(flat(v, key + "."))
            else:
                out[key] = v
    return out
