"""Shared helpers for the tuning studies: data access, week-blocked splits and report writing."""

import json
from datetime import datetime

import numpy as np
import pandas as pd

from .. import config as C
from .. import features as F
from .. import model as M


def quiet(*_a, **_k):
    pass


class Context:
    """Loads the shared inputs once and caches training sets per window setting."""

    def __init__(self, log=print):
        self.log = log
        self.store = F.TelemetryStore()
        self.inc = pd.read_parquet(C.INCIDENTS)
        self.devices = pd.read_parquet(C.DEVICES)
        self._train = {}
        self.decisions = {}

    def training_set(self, lookback, min_coverage):
        key = (lookback, min_coverage)
        if key not in self._train:
            self._train[key] = F.build_training_set(self.store, self.inc, self.devices, None, quiet,
                                                    lookback=lookback, min_coverage=min_coverage, write=False)
        return self._train[key]

    def window(self):
        w = self.decisions.get("window", {"lookback": C.LOOKBACK, "min_coverage": C.MIN_COVERAGE})
        return w["lookback"], w["min_coverage"]


def hw_frame(train):
    return M.target_frame(train, "hw")[0]


def week_split(df):
    """(dev_mask, test_mask, dev_weeks, test_week): the latest week is held out untouched."""
    weeks = sorted(df["week"].unique())
    test = (df["week"] == weeks[-1]).to_numpy()
    return ~test, test, weeks[:-1], weeks[-1]


def blocked_folds(weeks_arr, dev_weeks):
    """Each development week is held out once and predicted by a model trained on the others."""
    idx = np.arange(len(weeks_arr))
    return [(idx[weeks_arr != w], idx[weeks_arr == w]) for w in dev_weeks]


def p_at(y, s, k):
    if len(y) < k:
        return None
    return float(y[np.argsort(-s)][:k].mean())


def save_json(name, obj):
    C.TUNING_OUT.mkdir(parents=True, exist_ok=True)
    with open(C.TUNING_OUT / f"{name}_results.json", "w") as f:
        json.dump(obj, f, indent=2, default=str)


def load_json(name):
    path = C.TUNING_OUT / f"{name}_results.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return None


def fmt(v, f="{:.4f}"):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "-"
    return f.format(v) if isinstance(v, (int, float, np.floating, np.integer)) else str(v)


def params_str(p):
    return ", ".join(f"{k.split('__')[-1]}={v}" for k, v in p.items()) or "(defaults)"


class Report:
    def __init__(self, title, question, protocol):
        self.lines = []
        self.add("=" * 100)
        self.add(title)
        self.add("=" * 100)
        self.add(f"Generated: {datetime.now():%Y-%m-%d %H:%M:%S}")
        self.add(f"QUESTION : {question}")
        self.add(f"PROTOCOL : {protocol}")

    def add(self, s=""):
        self.lines.append(s)

    def h(self, s):
        self.add("")
        self.add(s)
        self.add("-" * min(len(s), 100))

    def para(self, text, indent=2):
        words, line = text.split(), " " * indent
        for w in words:
            if len(line) + len(w) > 98:
                self.add(line.rstrip())
                line = " " * indent
            line += w + " "
        if line.strip():
            self.add(line.rstrip())

    def table(self, rows, cols):
        """cols: list of (header, key, width, format)."""
        self.add("  " + "".join(f"{h:<{w}}" if i == 0 else f"{h:>{w}}" for i, (h, _, w, _) in enumerate(cols)))
        for r in rows:
            cells = []
            for i, (_, k, w, f) in enumerate(cols):
                v = fmt(r.get(k), f) if f else str(r.get(k, ""))
                v = v if len(v) < w else v[: w - 2] + ".."
                cells.append(f"{v:<{w}}" if i == 0 else f"{v:>{w}}")
            self.add("  " + "".join(cells))

    def write(self, name, kind="summary"):
        C.TUNING_OUT.mkdir(parents=True, exist_ok=True)
        path = C.TUNING_OUT / f"{name}_{kind}.txt"
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(self.lines) + "\n")
        return path
