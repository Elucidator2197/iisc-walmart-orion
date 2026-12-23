"""Shared helpers for the tuning studies: data access, week-blocked splits and report writing."""

import json
from datetime import datetime

import numpy as np
import pandas as pd

from orion_ew.common import config as C
from orion_ew.features import features as F
from orion_ew.models import model as M
from orion_ew.selection import splits as SP


def quiet(*_a, **_k):
    pass


class Context:
    """Loads the shared inputs once and caches training sets per window setting.

    Protocol v4 (configs/splits.yaml): artifacts/*.parquet as before. Protocol v5: the data store only, cut at the
    label cut-off when loaded - telemetry, tickets and labels after 2026-09-27 are never read, so the locked test
    weeks cannot reach a study; every frame handed out is leak-checked (splits.check_no_leak stops the run)."""

    def __init__(self, log=print):
        self.log = log
        self._train = {}
        self.decisions = {}
        if SP.v5():
            from orion_ew.data import store as ST
            cut = SP.label_cutoff()
            self.store = F.TelemetryStore(ST.telemetry_v5(until=cut))
            self.inc = ST.tickets_v5(until=cut)
            self.devices = ST.devices_v5()
            SP.check_no_leak(self.inc, "Context.inc")
            log(f"[protocol] {SP.describe()}")
        else:
            self.store = F.TelemetryStore()
            self.inc = pd.read_parquet(C.INCIDENTS)
            self.devices = pd.read_parquet(C.DEVICES)

    def training_set(self, lookback, min_coverage):
        key = (lookback, min_coverage)
        if key not in self._train:
            if SP.v5():
                from orion_ew.features import v5_dataset as V5
                df, _ = V5.build(lookback, min_coverage, include_test=False, log=quiet, store=self.store)
                SP.check_no_leak(df, "Context.training_set")
                self._train[key] = df
            else:
                self._train[key] = F.build_training_set(self.store, self.inc, self.devices, None, quiet,
                                                        lookback=lookback, min_coverage=min_coverage, write=False)
        return self._train[key]

    def extra_store(self):
        """Extra-table metrics: v5 from data/daily/extra (both pulls, cut at the label cut-off); v4 the old file."""
        if SP.v5():
            from orion_ew.data import store as ST
            return F.TelemetryStore(ST.extra_metrics_v5(until=SP.label_cutoff()), C.EXTRA_METRICS, C.EXTRA_BAD_LOW)
        return F.extra_store()

    def window(self):
        w = self.decisions.get("window", {"lookback": C.LOOKBACK, "min_coverage": C.MIN_COVERAGE})
        return w["lookback"], w["min_coverage"]


def hw_frame(train):
    return M.target_frame(train, "hw")[0]


def ticket_week(opened_at):
    """ISO week label ("2026-W35") of each ticket, the same format as the training set's `week`."""
    iso = pd.to_datetime(opened_at).dt.isocalendar()
    return iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)


def use_profile(ctx):
    return bool(ctx.decisions.get("features", {}).get("profile"))


def model_matrix(df, profile):
    return df[C.FEATURE_COLS + (C.PROFILE_COLS if profile else [])].to_numpy()


def week_split(df):
    """(dev_mask, report_mask, fold_weeks, report_label) - splits.week_split: v4 the latest week held out untouched
    (as before); v5 every row is a development row and the report week is the last forward fold's (W39)."""
    return SP.week_split(df)


def blocked_folds(weeks_arr, dev_weeks):
    """v4: each development week held out once and predicted by a model trained on the others (as before).
    v5: the 4 forward folds (train on the weeks before each validation week)."""
    if SP.v5():
        return SP.cv_folds(weeks_arr)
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


# ------------------------------------------------------------------------------------- checkpointed grid search
def smoke():
    """ORION_SMOKE=1: one setting per contest on fold 1 only (checks the code paths and times them)."""
    import os
    return os.environ.get("ORION_SMOKE") == "1"


def grid_search(study, family, make, grid, x, y, folds, scoring, *, meta=None):
    """GridSearchCV replacement that saves every finished setting to <run>/_progress/<study>__<family>.jsonl and,
    when the run is resumed, skips the settings already there (a crash loses at most the settings in flight).
    Returns [{"params", "mean_<metric>", "std_<metric>", "fold_<metric>": [...]}] in grid order.
    make() -> a fresh pipeline; scoring = {name: sklearn scorer name}. Errors score NaN, as error_score=np.nan.

    meta : dict, optional  (Step 5, Prompt 11d2)
        When provided (and ORION_SAVE_PREDICTIONS != "0"), per-example predictions are saved for every
        parameter combo and fold into <run>/predictions/<study>__<family>__all_predictions.parquet.
        Required keys: 'keys' (example identifiers, e.g. host), 'weeks' (week label per row).
        Optional: 'fold_labels' (human-readable name for each fold; derived from weeks if absent)."""
    import json
    import warnings
    from joblib import Parallel, delayed
    from sklearn.metrics import get_scorer
    from sklearn.model_selection import ParameterGrid
    from orion_ew.selection import predictions as PR
    combos = list(ParameterGrid(grid or {}))
    if smoke():
        combos = combos[:1]
    prog = C.TUNING_OUT / "_progress" / f"{study}__{family.replace(' ', '_')}.jsonl"
    prog.parent.mkdir(parents=True, exist_ok=True)
    key = lambda p: json.dumps(p, sort_keys=True, default=str)                     # noqa: E731
    done = {}
    if prog.exists():
        for line in prog.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                done[r["key"]] = r
    scorers = {k: get_scorer(v) for k, v in scoring.items()}
    save_preds = meta is not None and PR.enabled()
    if save_preds:
        fold_labels = meta.get("fold_labels")
        if fold_labels is None:
            _weeks = np.asarray(meta["weeks"])
            fold_labels = []
            for _, va in folds:
                vw = sorted(set(_weeks[va].tolist()))
                fold_labels.append("val_" + "+".join(str(w) for w in vw))

    def one(p):
        res = {m: [] for m in scorers}
        fold_preds = [] if save_preds else None
        for tr, va in folds:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    est = make().set_params(**p).fit(x[tr], y[tr])
                    for m, sc in scorers.items():
                        res[m].append(float(sc(est, x[va], y[va])))
                    if fold_preds is not None:
                        fold_preds.append((va, est.predict_proba(x[va])[:, 1]))
            except Exception:                                                  # noqa: BLE001
                for m in scorers:
                    res[m].append(float("nan"))
                if fold_preds is not None:
                    fold_preds.append(None)
        return p, res, fold_preds

    all_fold_preds = [] if save_preds else None
    todo = [p for p in combos if key(p) not in done]
    with open(prog, "a") as fh:
        for p, res, fp in Parallel(n_jobs=-1, return_as="generator_unordered")(delayed(one)(p) for p in todo):
            r = {"key": key(p), "params": {k: (list(v) if isinstance(v, tuple) else v) for k, v in p.items()},
                 "folds": res}
            fh.write(json.dumps(r, default=str) + "\n")
            fh.flush()
            done[r["key"]] = r
            if fp is not None:
                all_fold_preds.append((p, fp))
    if save_preds and all_fold_preds:
        PR.save_grid_predictions(meta["keys"], meta["weeks"], y, all_fold_preds, fold_labels, study, family)
    out = []
    for p in combos:
        r = done[key(p)]
        row = {"params": p}
        for m, vals in r["folds"].items():
            a = np.asarray(vals, float)
            row[f"mean_{m}"] = float(np.nanmean(a)) if np.isfinite(a).any() else float("nan")
            row[f"std_{m}"] = float(np.nanstd(a)) if np.isfinite(a).any() else float("nan")
            row[f"fold_{m}"] = [float(v) for v in vals]
        out.append(row)
    return out
