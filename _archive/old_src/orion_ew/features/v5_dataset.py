"""v5 examples, built only from the data store: one training row per training PC (one week per PC); in the locked
test, every PC is scored as the product would score it (seen PCs included, known problems flagged).

Rules (configs/splits.yaml v5, docs/SPLITS.md):
  * membership is decided with data up to the freeze date (label cut-off 2026-09-27) plus a salted hash of the PC key:
    - a ticket opened by the cut-off -> training PC: positive at its first device-health ticket if it has one by the
      cut-off, else other-ticket negative at its first ticket (D11);
    - no ticket by the cut-off ("clean at freeze") -> the hash sends it to the test pool with probability
      clean_pc_test_share, else to training as a clean negative on a reference day drawn from the training positives'
      reference days (later tickets are ignored: unknown at the freeze);
    - test pool: first device-health ticket in the test weeks -> positive on that day; else first ticket there ->
      other-ticket negative; else clean negative on a day drawn from the test days (11 Oct excluded);
  * seen PCs: every PC with a training example (after the coverage filter) also gets one locked-test example by the
    same test-pool rule (labels only from tickets opened 28 Sep - 10 Oct), tagged seen=True; test-pool PCs are
    seen=False (unseen: the main check on new PCs);
  * v5 labels only: a PC with a physical-damage ticket in an example's label window is left out of that example;
  * known_problem (test rows): the alert list's rule features.recent_ticket_hosts as of the window end (ref - GAP);
  * fresh-PC test: PCs of the fresh_controls pull, all negatives, on drawn test days;
  * features: the 30-day window ending GAP days before the reference day (features.window_stats), from
    data/daily/telemetry keyed by pc_key; rows with fewer than min_coverage days are dropped (counted).
build(..., include_test=False) - what tuning uses - never loads a ticket, label or telemetry day after the cut-off
and returns training rows only (leak-checked).
"""

import hashlib
import os

import numpy as np
import pandas as pd

from orion_ew.common import config as C
from orion_ew.data import store as ST
from orion_ew.features import features as F
from orion_ew.selection import splits as SP

V5 = C.cfg("splits")["v5"]


def _u(key, salt):
    """Deterministic uniform [0, 1) from a pc_key (already a salted hash) and a purpose string."""
    return int(hashlib.sha256(f"{key}|{salt}".encode()).hexdigest()[:15], 16) / 16 ** 15


def _week(ts):
    iso = pd.to_datetime(ts).dt.isocalendar()
    return iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)


def test_days():
    t = V5["test_days"]
    days = pd.date_range(t["first"], t["last"], freq="D")
    return days[~days.isin(pd.to_datetime(t.get("exclude", [])))]


def assign(tickets, pcs_main, pcs_fresh, include_test):
    """Rows: host (pc_key), ref_date, labels, issue_type, resolution, incident_number, source, role (+ seen with
    include_test). One training row per training PC; a PC with a training row also gets one locked-test row (seen)."""
    cutoff = SP.label_cutoff()
    end_cut = cutoff + pd.Timedelta(days=1)
    tk = tickets[tickets["host"].isin(pcs_main)].sort_values("opened_at")
    before = tk[tk["opened_at"] < end_cut]
    rows = []

    def ticket_row(t, role, label_hw):
        return {"host": t["host"], "ref_date": t["opened_at"].normalize(), "label_any": 1, "label_hw": int(label_hw),
                "issue_type": t["issue_type"], "resolution": t["resolution"], "incident_number": t["number"],
                "source": "incident", "role": role}

    first_hw = before[before["is_hardware"].astype(bool)].groupby("host").first().reset_index()
    first_any = before.groupby("host").first().reset_index()
    first_any = first_any[~first_any["host"].isin(first_hw["host"])]
    for _, t in first_hw.iterrows():
        rows.append(ticket_row(t, "train", 1))
    for _, t in first_any.iterrows():
        rows.append(ticket_row(t, "train", 0))
    ticketed = set(first_hw["host"]) | set(first_any["host"])
    clean = sorted(set(pcs_main) - ticketed)
    share = float(V5["clean_pc_test_share"])
    to_test = {h for h in clean if _u(h, "v5-test-pool") < share}
    pos_days = np.sort(pd.to_datetime(first_hw["opened_at"]).dt.normalize().to_numpy())
    for h in clean:
        if h in to_test:
            continue
        d = pos_days[int(_u(h, "v5-train-day") * len(pos_days))]
        rows.append({"host": h, "ref_date": pd.Timestamp(d), "label_any": 0, "label_hw": 0, "issue_type": "None",
                     "resolution": "None", "incident_number": "", "source": "control", "role": "train"})
    tdays = test_days()
    if include_test:
        test_end = pd.Timestamp(V5["test_days"]["last"]) + pd.Timedelta(days=1)

        def test_rows(hosts, seen):
            """Locked-test examples, labels only from tickets opened 28 Sep - 10 Oct (the same rule for every PC)."""
            after = tk[(tk["opened_at"] >= end_cut) & (tk["opened_at"] < test_end) & tk["host"].isin(hosts)]
            t_hw = after[after["is_hardware"].astype(bool)].groupby("host").first().reset_index()
            t_any = after.groupby("host").first().reset_index()
            t_any = t_any[~t_any["host"].isin(t_hw["host"])]
            for _, t in t_hw.iterrows():
                rows.append({**ticket_row(t, "test", 1), "seen": seen})
            for _, t in t_any.iterrows():
                rows.append({**ticket_row(t, "test", 0), "seen": seen})
            done = set(t_hw["host"]) | set(t_any["host"])
            for h in sorted(set(hosts) - done):
                rows.append({"host": h, "ref_date": tdays[int(_u(h, "v5-test-day") * len(tdays))], "label_any": 0,
                             "label_hw": 0, "issue_type": "None", "resolution": "None", "incident_number": "",
                             "source": "control", "role": "test", "seen": seen})

        # unseen: the test half of the clean-at-freeze PCs (exactly as built); seen: every PC with a training example
        # (kept only if that training example survives the coverage filter - build() drops the others)
        test_rows(to_test, False)
        train_hosts = sorted({r["host"] for r in rows if r["role"] == "train"})
        test_rows(train_hosts, True)
        # live check W42-W43 (12-21 Oct): one example per main-pool PC, same rule, labels only from those days
        lc = V5.get("live_check")
        if lc:
            l0, l1 = pd.Timestamp(lc["first"]), pd.Timestamp(lc["last"]) + pd.Timedelta(days=1)
            ldays = pd.date_range(lc["first"], lc["last"], freq="D")
            seen_set = set(train_hosts)
            hosts = sorted(set(to_test) | seen_set)
            after = tk[(tk["opened_at"] >= l0) & (tk["opened_at"] < l1) & tk["host"].isin(hosts)]
            l_hw = after[after["is_hardware"].astype(bool)].groupby("host").first().reset_index()
            l_any = after.groupby("host").first().reset_index()
            l_any = l_any[~l_any["host"].isin(l_hw["host"])]
            for _, t in l_hw.iterrows():
                rows.append({**ticket_row(t, "live", 1), "seen": t["host"] in seen_set})
            for _, t in l_any.iterrows():
                rows.append({**ticket_row(t, "live", 0), "seen": t["host"] in seen_set})
            done = set(l_hw["host"]) | set(l_any["host"])
            for h in sorted(set(hosts) - done):
                rows.append({"host": h, "ref_date": ldays[int(_u(h, "v5-live-day") * len(ldays))], "label_any": 0,
                             "label_hw": 0, "issue_type": "None", "resolution": "None", "incident_number": "",
                             "source": "control", "role": "live", "seen": h in seen_set})
        for h in sorted(pcs_fresh):
            rows.append({"host": h, "ref_date": tdays[int(_u(h, "v5-test-day") * len(tdays))], "label_any": 0,
                         "label_hw": 0, "issue_type": "None", "resolution": "None", "incident_number": "",
                         "source": "fresh_control", "role": "fresh_test"})
    out = pd.DataFrame(rows)
    out["pull"] = out["host"].map(ST.pc_pulls()).fillna("other")       # pull provenance of every example
    n_damage = {}
    if "physical_damage" in tk:
        # v5 labels: a physical-damage ticket is neither device health nor healthy - its PC is left out of every example
        # whose label window holds the ticket (training: opened by the cut-off; locked test: 28 Sep - 10 Oct)
        dmg = tk[tk["physical_damage"].astype(bool)]
        last = pd.Timestamp(V5["test_days"]["last"]) + pd.Timedelta(days=1)
        in_win = {"train": set(dmg.loc[dmg["opened_at"] < end_cut, "host"]),
                  "test": set(dmg.loc[(dmg["opened_at"] >= end_cut) & (dmg["opened_at"] < last), "host"])}
        if V5.get("live_check"):
            lc = V5["live_check"]
            in_win["live"] = set(dmg.loc[(dmg["opened_at"] >= pd.Timestamp(lc["first"]))
                                         & (dmg["opened_at"] < pd.Timestamp(lc["last"]) + pd.Timedelta(days=1)), "host"])
        drop = np.zeros(len(out), bool)
        for role, hosts in in_win.items():
            hit = (out["role"] == role).to_numpy() & out["host"].isin(hosts).to_numpy()
            n_damage[role] = int(hit.sum())
            drop |= hit
        out = out[~drop].reset_index(drop=True)
    if include_test:  # training rows (what tuning reads) keep exactly their columns as built
        out["seen"] = out["seen"].eq(True)
    out["ref_date"] = pd.to_datetime(out["ref_date"])
    out["week"] = _week(out["ref_date"])
    st = {"clean_at_freeze": len(clean), "clean_to_test_pool": len(to_test), "ticketed_by_cutoff": len(ticketed)}
    if n_damage:
        st["left_out_physical_damage"] = n_damage
    return out, st


def _profile_codes(hosts, end_days, history, latest):
    """features.profile_codes with an in-memory v5 history (attributes as of each window end)."""
    import zlib
    hist = history.assign(host=history["host"].astype(str), day=history["day"].astype("int64")).sort_values("day")
    q = pd.DataFrame({"host": pd.Series(list(hosts), dtype=str), "day": np.asarray(end_days, dtype="int64"),
                      "i": np.arange(len(hosts))}).sort_values("day")
    m = pd.merge_asof(q, hist, on="day", by="host", direction="backward").sort_values("i")
    first = hist.sort_values(["host", "day"]).drop_duplicates("host").set_index("host")
    out = np.zeros((len(hosts), len(C.PROFILE_COLS)))
    for j, attr in enumerate(C.PROFILE_ATTRS.values()):
        v = m[attr].to_numpy(dtype=object)
        miss = pd.isna(v)
        v[miss] = m.loc[miss, "host"].map(first[attr]).to_numpy(dtype=object)
        miss = pd.isna(v)
        v[miss] = pd.Series(list(hosts)).map(latest[attr]).to_numpy(dtype=object)[np.asarray(m["i"])][miss] \
            if attr in latest else None
        vals = pd.Series(v).where(pd.notna(v), "unknown").astype(str).str.strip().str.lower()
        out[:, j] = [zlib.crc32(x.encode()) for x in vals]
    return out


def build(lookback=None, min_coverage=None, include_test=False, log=print, store=None):
    """(frame, stats). include_test=False (tuning): data cut at the label cut-off, training rows only, leak-checked."""
    if include_test and os.environ.get("ORION_IGNORE_TUNED"):
        raise SP.LeakError("v5 test rows cannot be built from a tuning run")
    lookback = lookback or C.LOOKBACK
    min_coverage = C.MIN_COVERAGE if min_coverage is None else min_coverage
    until = None if include_test else SP.label_cutoff()
    tickets = ST.tickets_v5(until=until)
    pcs_main = ST.usable_pcs_v5(("main",))
    pcs_fresh = ST.usable_pcs_v5(("fresh",)) if include_test else set()
    rows, st = assign(tickets, pcs_main, pcs_fresh, include_test)
    if ST.fleet():
        rows, st["sampling"] = sample_healthy(rows)
    if store is None:
        store = F.TelemetryStore(ST.telemetry_v5(until=until, pools=("main", "fresh") if include_test else ("main",)))
    end_days = [F.to_day(r) - C.GAP for r in rows["ref_date"]]
    x, cov = F.feature_matrix(store, rows["host"].tolist(), end_days, lookback - C.GAP)
    rows["coverage_days"] = cov
    keep = cov >= min_coverage
    st["dropped_low_coverage"] = {r: int(((~keep) & (rows["role"] == r).to_numpy()).sum()) for r in rows["role"].unique()}
    rows = rows[keep].reset_index(drop=True)
    feat = pd.DataFrame(x[keep], columns=C.FEATURE_COLS)
    reg = ST.pcs_v5().set_index("pc_key")
    feat[C.PROFILE_COLS] = _profile_codes(rows["host"], np.asarray(end_days)[keep], ST.profile_history_v5(until), reg)
    out = pd.concat([rows, feat], axis=1)
    SP.check_population(out, "v5_dataset.build")
    if include_test:
        kept_train = set(out.loc[out["role"] == "train", "host"])
        lost = out["role"].isin(["test", "live"]) & out["seen"] & ~out["host"].isin(kept_train)
        st["seen_test_dropped_no_training_example"] = int(lost.sum())
        out = out[~lost].reset_index(drop=True)
        out["known_problem"] = known_problem(out, tickets)
    if not include_test:
        out = out[out["role"] == "train"].reset_index(drop=True)
        SP.check_no_leak(out, "v5_dataset.build")
    st.update({"rows": len(out), "window": {"lookback": lookback, "min_coverage": min_coverage, "gap": C.GAP}})
    return out, st


def sample_healthy(rows, per_case=None):
    """Fleet population (v6): every device-health training example and a random sample of the others, per week at
    rate min(1, per_case * device-health / others) (>= per_case per case); deterministic (salted hash of the PC key).
    sample_weight = 1 / rate (1 for kept device-health rows), so precision can be reweighted to the fleet.
    Non-training rows are not sampled here."""
    per_case = per_case or int(SP.VAR.get("healthy_per_case", 50))
    tr = (rows["role"] == "train").to_numpy()
    wk = _week(rows["ref_date"])
    keep = np.ones(len(rows), bool)
    w = np.ones(len(rows))
    rates = {}
    for week in sorted(wk[tr].unique()):
        m = tr & (wk == week).to_numpy()
        pos = int(rows.loc[m, "label_hw"].sum())
        neg = int(m.sum() - pos)
        rate = min(1.0, per_case * pos / neg) if neg else 1.0
        rates[week] = {"device_health": pos, "others": neg, "rate": rate}
        others = m & (rows["label_hw"] == 0).to_numpy()
        u = np.array([_u(h, "v6-sample") for h in rows.loc[others, "host"]])
        keep[np.flatnonzero(others)[u >= rate]] = False
        w[others] = 1.0 / rate if rate > 0 else 1.0
    out = rows.assign(sample_weight=w)[keep].reset_index(drop=True)
    return out, {"per_case": per_case, "weeks": rates, "kept_rows": int(len(out)), "rows_before": int(len(rows))}


def known_problem(rows, tickets):
    """The alert list's known-problem rule (features.recent_ticket_hosts, V6) for every test / fresh-test example:
    the product scores the PC on its window end (reference day - GAP) and lists it as a known problem - not an alert -
    if any ticket of any kind was opened in the RECENT_TICKET_DAYS days up to and including that day."""
    flag = np.zeros(len(rows), bool)
    test = rows["role"].isin(["test", "fresh_test", "live"]).to_numpy()
    q = pd.DataFrame({"i": np.flatnonzero(test), "host": rows.loc[test, "host"].to_numpy(),
                      "asof": (rows.loc[test, "ref_date"] - pd.Timedelta(days=C.GAP)).dt.normalize().to_numpy()})
    t = tickets.loc[tickets["host"] != "", ["host", "opened_at"]].assign(d=lambda x: x["opened_at"].dt.normalize())
    m = q.merge(t[["host", "d"]], on="host")
    hit = (m["d"] > m["asof"] - pd.Timedelta(days=C.RECENT_TICKET_DAYS)) & (m["d"] <= m["asof"])
    flag[m.loc[hit, "i"].unique()] = True
    return flag


def fold_of(week):
    """Validation fold number (1-4) a development week is validated in, or '' (W35 only trains)."""
    for i, f in enumerate(V5["folds"], 1):
        if f["validate"] == week:
            return i
    return ""
