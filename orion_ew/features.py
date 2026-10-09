"""Stage 2b - Device-health features from daily telemetry windows.

Each device window yields, per metric: level stats (mean/min/max/first/last) and trend
stats (std/delta/slope/cusum). CUSUM is direction-aware: it accumulates sustained
movement in the WORSE direction (e.g. disk rising, free space falling). Both classes are
computed by this one code path, so there is no processing fingerprint between them.
"""

import json
import warnings

import numpy as np
import pandas as pd

from . import config as C

N_METRICS = len(C.METRICS)
N_STATS = len(C.STATS)
SIGN = np.array([-1.0 if m in C.BAD_LOW else 1.0 for m in C.METRICS])
EPOCH = np.datetime64("1970-01-01", "D")


def to_day(ts):
    return int((np.datetime64(pd.Timestamp(ts).date(), "D") - EPOCH).astype(int))


def from_day(day):
    return pd.Timestamp(EPOCH + np.timedelta64(int(day), "D"))


class TelemetryStore:
    """All device-days in memory, indexed by host for fast window slicing."""

    def __init__(self, tel=None, metrics=None, bad_low=None):
        self.metrics = list(metrics or C.METRICS)
        bad_low = C.BAD_LOW if bad_low is None else bad_low
        self.sign = np.array([-1.0 if m in bad_low else 1.0 for m in self.metrics])
        tel = pd.read_parquet(C.TELEMETRY) if tel is None else tel
        days = ((tel["date"].values.astype("datetime64[D]") - EPOCH).astype(int))
        vals = tel[self.metrics].to_numpy(dtype=np.float64)
        hosts = tel["host"].to_numpy()
        bounds = np.flatnonzero(np.r_[True, hosts[1:] != hosts[:-1], True])
        self.index = {hosts[a]: (days[a:b], vals[a:b]) for a, b in zip(bounds[:-1], bounds[1:])}
        self.last_day = int(days.max())

    def hosts(self):
        return list(self.index)

    def window(self, host, end_day, span):
        days, vals = self.index[host]
        m = (days >= end_day - span) & (days <= end_day)
        return days[m], vals[m]


def extra_store():
    """Store over the extra Orion tables (built by ingest.ingest_extra on first use)."""
    if not C.TELEMETRY_EXTRA.exists():
        from . import ingest
        ingest.ingest_extra()
    return TelemetryStore(pd.read_parquet(C.TELEMETRY_EXTRA), C.EXTRA_METRICS, C.EXTRA_BAD_LOW)


def window_stats(days, vals, sign=SIGN):
    """[n_days x n_metrics] -> flat vector of n_metrics * N_STATS features (NaN if no data)."""
    nm = vals.shape[1]
    out = np.full((nm, N_STATS), np.nan)
    n = len(days)
    if n == 0:
        return out.ravel()
    valid = ~np.isnan(vals)
    cnt = valid.sum(0)
    has = cnt > 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        mean = np.nanmean(vals, 0)
        out[:, 0] = mean
        out[:, 1] = np.nanmin(vals, 0)
        out[:, 2] = np.nanmax(vals, 0)
        out[:, 3] = np.nanstd(vals, 0)
        med = np.nanmedian(vals, 0)
    first = vals[np.argmax(valid, 0), np.arange(nm)]
    last = vals[n - 1 - np.argmax(valid[::-1], 0), np.arange(nm)]
    out[:, 4] = np.where(has, first, np.nan)
    out[:, 5] = np.where(has, last, np.nan)
    out[:, 6] = out[:, 5] - out[:, 4]

    x = (days - days[0]).astype(float)[:, None] * valid
    xm = np.where(has, x.sum(0) / np.maximum(cnt, 1), 0.0)
    vz = np.where(valid, vals, 0.0)
    vm = np.where(has, mean, 0.0)
    dx = np.where(valid, x - xm, 0.0)
    sxx = (dx ** 2).sum(0)
    slope = np.where(sxx > 0, (dx * (vz - vm)).sum(0) / np.where(sxx > 0, sxx, 1), 0.0)
    out[:, 7] = np.where(has, slope, np.nan)

    dev = np.where(valid, sign * (vals - med), 0.0)
    running = np.zeros(nm)
    peak = np.zeros(nm)
    for row in dev:   # sustained deviation in the worse direction vs the device's own median
        running = np.maximum(0.0, running + row)
        peak = np.maximum(peak, running)
    out[:, 8] = np.where(has, peak, np.nan)
    if N_STATS > 9:
        out[:, 9] = onset_stats(vals, sign)
    return out.ravel()


ONSET_DAYS = 3


def onset_stats(vals, sign=SIGN):
    """Per metric: (mean of the last ONSET_DAYS readings - mean of the earlier ones) / the device's own std.

    Positive = getting worse. Measures a problem STARTING, which level stats (current state) cannot.
    """
    nm = vals.shape[1]
    if len(vals) < ONSET_DAYS + 3:
        return np.full(nm, np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        recent = np.nanmean(vals[-ONSET_DAYS:], 0)
        before = np.nanmean(vals[:-ONSET_DAYS], 0)
        sd = np.nanstd(vals, 0)
    d = sign * (recent - before)
    out = np.divide(d, sd, out=np.zeros_like(d), where=sd > 0)
    out[np.isnan(d) | np.isnan(sd)] = np.nan
    return out


def onset_matrix(store, hosts, end_days, span):
    """Onset features only, for the same windows feature_matrix() uses."""
    out = np.full((len(hosts), len(store.metrics)), np.nan)
    for i, (h, end) in enumerate(zip(hosts, end_days)):
        if h in store.index:
            _, v = store.window(h, end, span)
            out[i] = onset_stats(v, store.sign)
    return out


def feature_matrix(store, hosts, end_days, span):
    feats = np.full((len(hosts), len(store.metrics) * N_STATS), np.nan)
    coverage = np.zeros(len(hosts), dtype=int)
    for i, (h, end) in enumerate(zip(hosts, end_days)):
        if h not in store.index:
            continue
        d, v = store.window(h, end, span)
        coverage[i] = len(d)
        feats[i] = window_stats(d, v, store.sign)
    return feats, coverage


def build_training_set(store, inc, devices, feedback=None, log=print, lookback=None, min_coverage=None,
                       write=True):
    """Positives: devices with a ticket (ref = first ticket). Negatives: clean controls."""
    lookback = lookback or C.LOOKBACK
    min_coverage = C.MIN_COVERAGE if min_coverage is None else min_coverage
    inc = inc[inc["host"].fillna("").str.len() > 0]
    inc = inc[inc["host"].isin(store.index)].sort_values("opened_at")
    first = inc.groupby("host").first().reset_index()
    # Tickets after the last telemetry day have no matching window; those devices are not clean controls either.
    first = first[first["opened_at"].dt.normalize() <= from_day(store.last_day)]
    pos = pd.DataFrame({"host": first["host"], "ref_date": first["opened_at"].dt.normalize(),
                        "label_any": 1, "label_hw": first["is_hardware"].astype(int),
                        "issue_type": first["issue_type"], "resolution": first["resolution"],
                        "incident_number": first["number"], "source": "incident"})

    ctrl_hosts = devices.loc[devices["pool"] == "control_pull", "host"]
    ctrl_hosts = sorted(set(ctrl_hosts) - set(inc["host"]))
    rng = np.random.default_rng(C.RANDOM_STATE)
    refs = rng.choice(pos["ref_date"].values, size=len(ctrl_hosts), replace=True)
    neg = pd.DataFrame({"host": ctrl_hosts, "ref_date": pd.to_datetime(refs), "label_any": 0,
                        "label_hw": 0, "issue_type": "None", "resolution": "None",
                        "incident_number": "", "source": "control"})
    parts = [pos, neg]
    if feedback is not None and len(feedback):
        parts.append(feedback)
    rows = pd.concat(parts, ignore_index=True)

    end_days = [to_day(r) - C.GAP for r in rows["ref_date"]]
    x, cov = feature_matrix(store, rows["host"].tolist(), end_days, lookback - C.GAP)
    rows["coverage_days"] = cov
    keep = cov >= min_coverage
    rows = rows[keep].reset_index(drop=True)
    feat = pd.DataFrame(x[keep], columns=C.FEATURE_COLS)
    iso = rows["ref_date"].dt.isocalendar()
    rows["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    out = pd.concat([rows, feat], axis=1)
    if write:
        out.to_parquet(C.TRAINING_SET, index=False)
        log(f"  training set: {len(out):,} devices ({int(out['label_any'].sum()):,} with a ticket, "
            f"{int(out['label_hw'].sum()):,} device-health) - {int((~keep).sum()):,} dropped for <{min_coverage} days")
    return out


def feature_quantiles(frame):
    """{feature: {'5': v, '10': v, ...}} from a frame of (healthy) devices."""
    out = {}
    for c in C.FEATURE_COLS:
        v = frame[c].dropna().to_numpy()
        out[c] = {str(q): (float(np.percentile(v, q)) if len(v) else None) for q in C.QUANTILES}
    return out


def population_stats(store, training, log=print):
    """'Normal fleet' reference ranges from clean controls - used by the KG and the dashboard."""
    ctrl = training[training["label_any"] == 0]
    feat_q = feature_quantiles(ctrl)
    ctrl_hosts = set(ctrl["host"])
    daily = [v for h, (d, v) in store.index.items() if h in ctrl_hosts]
    daily = np.vstack(daily) if daily else np.empty((0, N_METRICS))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        metric_q = {m: [float(np.nanpercentile(daily[:, i], q)) for q in (10, 50, 90)]
                    for i, m in enumerate(C.METRICS)}
    pop = {"feature_quantiles": feat_q, "metric_daily_quantiles": metric_q}
    with open(C.POPULATION, "w") as f:
        json.dump(pop, f)
    log("  population reference ranges saved")
    return pop


def load_population():
    with open(C.POPULATION) as f:
        return json.load(f)
