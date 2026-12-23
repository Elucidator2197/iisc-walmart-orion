# A05 - Safeguards, config, results index, discrepancies, open issues (sections 13-18)

Built from the code, the result files and the Part B review notes (read-only, 2026-10-11). Paths are relative to
the repository root.

## 13. Leak and validity safeguards

This section lists every place in the code that stops a leak or enforces the
evaluation protocol. For each guard: what it does, a verbatim excerpt, where it
holds, and where it does **not** hold. "Gap" rows come from the Part B review
notes (B01-B05 "| High |" and "| Medium |" rows) or from a direct read of the
code; the source is named each time.

Reference dates used below: artifacts/model.joblib was modified 2026-10-10
14:01, artifacts/tuned_params.json 2026-10-10 13:51 (`stat`, 2026-10-11).

### 13.1 Summary

| # | Guard | Main code | Holds for | Known gap (short) |
|---|---|---|---|---|
| G1 | W37 locked (latest labelled week never used to choose) | orion_ew/tuning/common.py:week_split; orion_ew/ablation.py:selection_folds; orion_ew/model.py:evaluate | predictor, windows, onset, profile, calibration, KG, root-cause studies; ablation, issue type, linkability, M1; model card metrics | tuning study 3 (text) and study 5 (fusion) use all weeks; OOF fold W36 -> W35 runs backward in time; `text_eval` takes "latest week" without an assert |
| G2 | `LABEL_END` cap (no labels after 2026-09-13) | orion_ew/features.py:label_last_day | training set, root-cause memory cases, backtest plans | text model, control exclusion, S1/S2 templates and tuning studies 3 and 5 read tickets / logs after the cap |
| G3 | Extra Orion tables kept out of incident-vs-control comparisons | orion_ew/config.py comment at `EXTRA_GROUPS`; only reader orion_ew/tuning/root_cause.py | the predictor (core 135 features only) | enforced by convention only (no assert); the tuned `extra_groups` never reaches production |
| G4 | Calibration fitted only on out-of-fold training-week scores | orion_ew/model.py:calibrated_fit; orion_ew/calibration.py:inner_oof | every reported calibrated metric | inner folds are random (not time-blocked); calibrator from 80% fold models applied to the 100% model; "validated" tier precision is in-sample |
| G5 | Close notes kept out of model inputs | orion_ew/labels.py:text_dataset; orion_ew/memory.py:build_cases | text model, issue type, mode-B root cause | broad issue-type keywords mislabel some tickets; issue-type evaluation is circular; text data not capped at `LABEL_END` |
| G6 | Retrieval only from tickets fixed before the query | orion_ew/vectordb.py:similar, orion_ew/vectordb.py:retrieval; orion_ew/retrieval_eval.py:run | Qdrant lookups, S5 and T34 evaluations | `memory.explain` (references shown to engineers, triage) has no fixed-before check; `root_cause_eval` splits by week only |
| G7 | Known-problem exclusion (`RECENT_TICKET_DAYS`) | orion_ew/predict.py:ticket_status; orion_ew/model.py:capacity_tiers; orion_ew/frozen_eval.py:cohort | alert budgets, M5 cohort, B8 outcomes | ticket snapshot has no freshness check; backtest uses its own `KNOWN_DAYS = 14` and device-health tickets only |
| G8 | Backtest trains "as of" the backtest date | orion_ew/backtest.py:train_as_of, population | row selection by reference date, calibration on as-of rows | tuned settings were chosen on weeks after the as-of date; D11 other-ticket devices are trained on and scored |
| G9 | M5 frozen model (artifacts/frozen/2026-09-13/) | orion_ew/frozen_eval.py | new **weeks** W38-W41 | devices are not new: only 169 of 8,225 clean controls were unseen; D10 / D11 chosen with these weeks in view |
| G10 | D10 virtual-machine exclusion | orion_ew/features.py:virtual_hosts, TelemetryStore | training, scoring, alerts, log devices, fleet weights | silent fallback to "no VMs" when devices.parquet is missing |
| G11 | Window ends `GAP` days before the reference date | orion_ew/features.py:build_training_set | training set, M5, CUSUM, log fusion, KG impact | window length is 19 days, documented as 18 or 21; device profile taken from the latest row (may be after the ticket) |

Guards documented: 11. Guards with a known gap: 11.

### 13.2 Guards in detail

#### G1 - W37 locked

The latest labelled week (2026-W37) is held out. Selection uses only W35 and
W36. The package rule is written down in orion_ew/tuning/__init__.py (lines 3-7):

```python
Protocol (shared by all studies):
  * Tuning / model selection uses only the training weeks, with blocked-by-week folds
    (each training week is predicted by a model trained on the other weeks).
  * The latest week is UNTOUCHED until the final study, which reports how the chosen
    configuration performs on it - it is never used to pick anything.
```

orion_ew/tuning/common.py:week_split (lines 53-57) and blocked_folds (lines 60-63):

```python
def week_split(df):
    """(dev_mask, test_mask, dev_weeks, test_week): the latest week is held out untouched."""
    weeks = sorted(df["week"].unique())
    test = (df["week"] == weeks[-1]).to_numpy()
    return ~test, test, weeks[:-1], weeks[-1]


def blocked_folds(weeks_arr, dev_weeks):
    """Each development week is held out once and predicted by a model trained on the others."""
    idx = np.arange(len(weeks_arr))
    return [(idx[weeks_arr != w], idx[weeks_arr == w]) for w in dev_weeks]
```

orion_ew/tuning/predictor.py:run (lines 20-24) uses both on development rows only:

```python
    dev, test, dev_weeks, test_week = week_split(df)
    d, t = df[dev].reset_index(drop=True), df[test].reset_index(drop=True)
    x, y = d[C.FEATURE_COLS].to_numpy(), d["label_hw"].to_numpy()
    xt, yt = t[C.FEATURE_COLS].to_numpy(), t["label_hw"].to_numpy()
    folds = blocked_folds(d["week"].to_numpy(), dev_weeks)
```

orion_ew/ablation.py:selection_folds (lines 50-57) and the adoption rule (lines
95-96), which reads only `folds[:-1]` (the two cross-week folds):

```python
def selection_folds(df):
    """[(name, train mask, test mask)]: both cross-week folds over the selection weeks, then the locked week."""
    weeks = sorted(df["week"].unique())
    dev, test = weeks[:-1], weeks[-1]
    folds = [(f"{a} -> {b}", (df["week"] == a).to_numpy(), (df["week"] == b).to_numpy())
             for a in dev for b in dev if a != b]
    folds.append((f"{'+'.join(dev)} -> {test}", df["week"].isin(dev).to_numpy(), (df["week"] == test).to_numpy()))
    return folds, test
```

```python
        # Ground rule: a variant would replace the full model only with >= +0.02 on BOTH selection folds.
        row["meets_adoption_rule"] = all(row[f"d_auc {f}"] >= 0.02 for f, _, _ in folds[:-1])
```

orion_ew/model.py:time_split (lines 39-44) and the assertion in
orion_ew/model.py:evaluate (lines 97-100):

```python
def time_split(df):
    # Engineer feedback always trains; the held-out week is chosen from historical tickets only.
    hist = (df["source"] != "feedback").values
    weeks = sorted(df.loc[hist, "week"].unique())
    test = (df["week"] == weeks[-1]).values & hist
    return ~test, test, weeks
```

```python
def evaluate(df, label, log, name):
    tr, te, weeks = time_split(df)
    hist_tr = tr & (df["source"] != "feedback").values
    assert not (tr & te).any() and weeks[-1] not in set(df.loc[hist_tr, "week"]), "test week reached training/calibration"
```

Users of `week_split` (grep): orion_ew/kg_eval.py, kg_stats.py, retrieval_eval.py,
root_cause_eval.py, text_eval.py, tuning/calibration.py, final.py, kg.py,
onset.py, predictor.py, profile.py, root_cause.py. Users of `selection_folds`:
orion_ew/ablation.py, beyond_type.py, importance.py, issue_type.py,
linkability.py, log_fusion.py, text_eval.py.

Where it does **not** hold:

| Gap | Source |
|---|---|
| Study 3 (text model) has no time split; tickets of the locked week and later are in the tuning pool. | B02 orion_ew/tuning/text.py note 1 (Medium, lines 26-31) |
| Study 5 (fusion) has no week split; tickets and telemetry training set include the locked week. | B02 orion_ew/tuning/fusion_study.py note 2 (Medium, lines 43, 115-120) |
| `blocked_folds` does not check that the test week is absent; safe today because both callers pass development rows only. | B02 orion_ew/tuning/common.py note 1 (Medium, lines 60-63) |
| `oof_predictions` fold "2026-W36 -> 2026-W35" trains on a later week to predict an earlier one. | B01 orion_ew/model.py note 2 (Medium, lines 179-186) |
| Feedback rows of the test week go into training (`~test`); the assert checks historical rows only. 0 feedback rows today (artifacts/model_card.json `data.feedback_rows` = 0). | B01 orion_ew/model.py note 3 (Medium, lines 42-44, 99-100) |
| `text_eval` takes the latest case week as test with no assert on 2026-W37; with W38-W41 tickets present a rerun could silently test on W41. | B01 orion_ew/text_eval.py note 1 (Medium, line 96) |
| The final study scores the 400-tree tuned model; production uses 2,000 trees. | B02 orion_ew/tuning/final.py note 5 (Medium, line 31) |

#### G2 - `LABEL_END` cap

orion_ew/config.py (lines 54-56):

```python
# Tickets after this day are not used as labels: SNOW W38-W39 are missing, so telemetry after 13 Sep is used only
# for scoring and for testing the frozen model on new weeks (M5).
LABEL_END = "2026-09-13"
```

`grep LABEL_END` over orion_ew/ finds only config.py line 56, features.py lines
33-34 and a text string in log_fusion.py line 203. All real caps go through
orion_ew/features.py:label_last_day (lines 32-34):

```python
def label_last_day(store):
    """Last day whose tickets may be labels: the telemetry end, capped at config.LABEL_END."""
    return min(store.last_day, to_day(C.LABEL_END))
```

Callers (grep `label_last_day`): orion_ew/features.py:build_training_set (lines
186-187), orion_ew/memory.py:build_cases (lines 52-53), orion_ew/backtest.py:run
(line 141).

```python
    # Tickets after the last label day have no matching window; those devices are not clean controls either.
    labelled = inc[inc["opened_at"].dt.normalize() <= from_day(label_last_day(store))]
```

```python
    t = inc[inc["host"].fillna("").isin(store.index) & (inc["resolution"] != UNKNOWN_CAUSE)
            & (inc["opened_at"].dt.normalize() <= F.from_day(F.label_last_day(store)))].copy()
```

Where it does **not** hold:

| Gap | Source |
|---|---|
| incidents.parquet holds every ticket of all weekly SNOW files (W35-W41); ingest does not filter. Each consumer must cap. | B01 orion_ew/ingest.py note 1 (Medium, lines 221-224) |
| The text model is fitted on every labelled ticket, including tickets opened after `LABEL_END`. artifacts/model_card.json `text_model.n_labeled` = 84323. orion_ew/labels.py:train_text_model (lines 171-186) calls `text_dataset(inc)` with no date filter. | B01 orion_ew/labels.py note 2 (Medium, lines 171-186, 193-200) |
| Control exclusion uses every ticket, including tickets after `LABEL_END` (`ctrl_hosts = sorted(set(ctrl_hosts) - set(inc["host"]))`, features.py line 199). The negative set is "cleaner than reality". | B01 orion_ew/features.py note 3 (Medium, lines 198-199) |
| S1 Drain3 templates are mined on all weeks and all devices (27 Jul - 09 Oct); S2 vocabulary and the Critical-template rule are built on all dates. No labels leak, but post-cut-off messages shape the inputs. | B01 orion_ew/logs.py note 3; orion_ew/log_anomaly.py note 2 (Medium, lines 289-290) |
| S3 log-fusion template columns are chosen on all dates and hosts (incl. W37 and W38-W41). | B01 orion_ew/log_fusion.py note 2 (Medium, lines 43-44) |
| Tuning studies 3 and 5 read `ctx.inc = pd.read_parquet(C.INCIDENTS)` (orion_ew/tuning/common.py line 24) with no cap. | code read; B02 notes text.py 1, fusion_study.py 2 |
| scripts/freeze_model.py text still says positives are capped at the last telemetry day, not `LABEL_END`. | B04 scripts/freeze_model.py note 2 (Medium, lines 55-56) |

#### G3 - Extra Orion tables banned from incident-vs-control comparisons

orion_ew/config.py (lines 93-95, start of `EXTRA_GROUPS`):

```python
# Extra Orion tables. Locally they exist only for incident devices, so they may only be used where every
# compared row comes from that pull (root cause), never to separate incident devices from controls.
EXTRA_GROUPS = {
```

The extra store is built in orion_ew/features.py:extra_store (lines 71-76). Its
only reader (grep `extra_store|TELEMETRY_EXTRA|EXTRA_FEATURE_COLS` over orion_ew,
scripts, dashboard) is orion_ew/tuning/root_cause.py line 310 (`ext =
F.extra_store()`), i.e. the root-cause study, where all rows are ticket devices.
The predictor uses `C.MODEL_COLS` = core `FEATURE_COLS` + profile codes
(orion_ew/config.py line 196).

Where it does **not** hold:

| Gap | Source |
|---|---|
| No assert or check enforces the rule; it is a comment plus the fact that no other module reads the table. | code read (grep above) |
| Study 7 adopts `mode_c.extra_groups = ["System event log"]` (written at orion_ew/tuning/root_cause.py line 287), but orion_ew/memory.py never reads `extra_groups` (grep finds it only in tuning/root_cause.py). Production mode C uses the 135 core features. | B01 orion_ew/memory.py note 1 (High, lines 403-422, 534-543) |

#### G4 - Calibration fitted only on out-of-fold training-week scores

orion_ew/model.py:calibrated_fit (lines 56-61):

```python
def calibrated_fit(x, y):
    """(calibrated model, raw model, calibrated out-of-fold scores of the training rows for learning cut-offs)."""
    base = fit(x, y)
    oof, folds = CAL.inner_oof(x, y, fit)
    cm = CAL.CalibratedModel(C.CALIBRATION["method"], base, oof, y, folds)
    return cm, base, cm.calibrated_oof(oof, folds)
```

orion_ew/calibration.py:inner_oof (lines 110-117) and CalibratedModel.__init__
(lines 123-129):

```python
def inner_oof(x, y, fit):
    """5-fold out-of-fold scores on the training rows + the fold models (for CV-ensemble calibration)."""
    oof, models = np.zeros(len(y)), []
    for tr, te in StratifiedKFold(INNER_FOLDS, shuffle=True, random_state=C.RANDOM_STATE).split(x, y):
        m = fit(x[tr], y[tr])
        oof[te] = m.predict_proba(x[te])[:, 1]
        models.append((m, te))
    return oof, models
```

```python
    def __init__(self, method, base, oof, y, fold_models):
        self.method = method
        if method in ENSEMBLE:
            cls = ENSEMBLE[method][1]
            self.members = [(m, cls().fit(oof[te], y[te])) for m, te in fold_models]
        else:
            self.base, self.cal = base, POST_HOC[method]().fit(oof, y)
```

In orion_ew/model.py:evaluate, `calibrated_fit(x[tr], y[tr])` (line 103) runs
after the assertion of G1 (line 100), so the test week is scored only after the
calibrator is fixed. The backtest calls the same function on as-of rows only
(orion_ew/backtest.py:train_as_of, line 54).

Where it does **not** hold:

| Gap | Source |
|---|---|
| Inner folds are `StratifiedKFold(shuffle=True)`: W35 and W36 rows mix inside the calibration folds. This is inside the training weeks (no test leak) but not time-blocked. | code read (calibration.py line 113) |
| The calibrator is fitted on OOF scores of 80%-data fold models and applied to the 100%-data base model (scores a little more extreme); not measured on the deployed model, which has no held-out week. | B01 orion_ew/calibration.py note 2 (Medium, lines 123-130) |
| `validated_precision` for the `bootstrap` tier method is measured on the same OOF rows the cut-off was learned on (in-sample). | B01 orion_ew/calibration.py note 1 (Medium, lines 226, 229) |
| Tuning study 8 adopted Platt by the 1% tie rule; beta and cv_isotonic had lower development Brier. | B02 orion_ew/tuning/final.py note 1 (Medium, lines 156-159) |

#### G5 - Close notes kept out of model inputs

The text model input is title + description; the label is the resolution read
from the close note. orion_ew/labels.py:text_dataset (lines 164-168):

```python
def text_dataset(inc):
    y_all = inc["resolution"].map(resolution_target)
    lab = inc[y_all >= 0]
    x = (lab["short_description"].fillna("") + " " + lab["description"].fillna("")).values
    return lab, x, y_all[y_all >= 0].values, ticket_template(lab).values
```

The issue type (which decides device-health positives) reads only filing-time
fields. orion_ew/labels.py:ticket_text (lines 120-122):

```python
def ticket_text(df):
    return (df["short_description"].fillna("") + " " + df["description"].fillna("") + " "
            + df["category"].fillna("") + " " + df["subcategory"].fillna("")).str.lower()
```

Root-cause memory: the model text is title + description; the close note is
kept only as the displayed fix. orion_ew/memory.py:build_cases (lines 64-65):

```python
    t["text"] = (t["short_description"].fillna("") + " " + t["description"].fillna("")).str.strip()
    t["fix_note"] = [L.fix_section(n)[:240] for n in t["close_notes"].fillna("")]
```

`RootCauseMemory.__init__` fits on `self.cases["text"]` (orion_ew/memory.py line
413), not on `fix_note`. outputs/thesis/checks/text_split.md confirms: "Close
notes are **not** input."

Where it does **not** hold:

| Gap | Source |
|---|---|
| Issue-type keyword labels read the same text that the issue-type evaluation then sees (circular); stated in outputs/thesis/checks/text_split.md ("T29-T31") and outputs/thesis/results/text_eval.md section 2. | result files |
| Broad keywords (e.g. `\bpower\b` matches "Power BI") with the tie rule label non-device tickets as Boot / Power, which become device-health positives. | B01 orion_ew/labels.py note 1 (High, lines 30-31, 111-117) |
| The text model uses tickets after `LABEL_END` (see G2). | G2 |

#### G6 - Retrieval only from earlier (already fixed) tickets

Production lookup, orion_ew/vectordb.py:similar (lines 196-209):

```python
def similar(vector, before_ts, k=TOP, category=None, known_cause=False, client=None):
    """Product lookup: k most similar tickets fixed before `before_ts` (epoch s), optionally in the same category."""
    from qdrant_client import QdrantClient, models
    own = client is None
    client = client or QdrantClient(path=str(QDIR))
    must = [models.FieldCondition(key="fixed_ts", range=models.Range(lt=float(before_ts)))]
    if category:
        must.append(models.FieldCondition(key="category", match=models.MatchValue(value=category)))
    must_not = [models.FieldCondition(key="root_cause", match=models.MatchAny(any=[UNKNOWN, ""]))] if known_cause else []
    hits = client.query_points(COLLECTION, query=np.asarray(vector, dtype="float32"), limit=k,
                               query_filter=models.Filter(must=must, must_not=must_not)).points
    if own:
        client.close()
    return [(h.id, h.score, h.payload) for h in hits]
```

Tickets with no fix time get `fixed_ts` 4e9 (far future), so they are never
returned (orion_ew/vectordb.py lines 162 and 186).

S5 evaluation, orion_ew/vectordb.py:retrieval (lines 229-231):

```python
    mem = np.flatnonzero(known & meta["fixed_at"].notna().to_numpy() &
                         (meta["fixed_at"] < meta.loc[q, "opened_at"].max()).to_numpy())
    eligible = meta["fixed_at"].to_numpy()[mem][None, :] < meta["opened_at"].to_numpy()[q][:, None]
```

T34 evaluation, orion_ew/retrieval_eval.py:run (lines 77-79):

```python
        m, q = dev & scope & cases["fixed_at"].notna().to_numpy(), test & scope
        mem, qry = cases[m].reset_index(drop=True), cases[q].reset_index(drop=True)
        eligible = (mem["fixed_at"].to_numpy()[None, :] < qry["opened_at"].to_numpy()[:, None])
```

Where it does **not** hold:

| Gap | Source |
|---|---|
| `RootCauseMemory.explain` draws references from the whole memory with no fixed-before check (orion_ew/memory.py lines 441-459). Used for new tickets in triage; an evaluation that queries stored tickets can retrieve the query itself. | B01 orion_ew/memory.py note 5 (Medium) |
| orion_ew/root_cause_eval.py splits memory (W35+W36) and queries (W37) by week only; `grep fixed` finds no fix-time filter, so a W36 case fixed after a W37 query opened can still be used. | code read (grep) |
| Fix time falls back to `closed_at` when `resolved_at` is missing; items with neither are dropped (bias to quickly closed tickets). | B01 orion_ew/retrieval_eval.py note 7 (Low, line 70) |
| A crash between saving embeddings and metadata can shift vectors to the wrong ticket (no length check), which would also shift `fixed_ts`. | B01 orion_ew/vectordb.py note 1 (High, lines 141-143, 158-168) |

#### G7 - Known-problem exclusion (`RECENT_TICKET_DAYS`)

orion_ew/config.py line 53: `RECENT_TICKET_DAYS = 14`; lines 123-126 define
`KNOWN_PROBLEM` and `KNOWN_STATES`. orion_ew/predict.py:ticket_status (lines
69-77):

```python
def ticket_status(inc, now):
    inc = inc[inc["host"].fillna("").str.len() > 0]
    last = inc.groupby("host").agg(last_ticket=("opened_at", "max"), tickets=("number", "count"))
    active = inc[inc["state"].isin(C.ACTIVE_STATES)].groupby("host")["number"].first()
    last["open_ticket"] = active
    recent = now - pd.Timedelta(days=C.RECENT_TICKET_DAYS)
    last["status"] = np.where(last["open_ticket"].notna(), "Open ticket",
                              np.where(last["last_ticket"] >= recent, "Recent ticket", "Earlier ticket"))
    return last
```

orion_ew/model.py:capacity_tiers (lines 286-295), called at
orion_ew/predict.py line 149 with `alerts["status"].isin(C.KNOWN_STATES)`:

```python
    risk, known = np.asarray(risk, float), np.asarray(known, bool)
    tier = np.full(len(risk), "Normal", dtype=object)
    new = np.flatnonzero(~known & ~np.isnan(risk))
    new = new[np.argsort(-risk[new], kind="stable")]
    for name, n in reversed(C.ALERT_CAPACITY):
        tier[new[:n]] = name
    budget = new[:C.ALERT_CAPACITY[-1][1]]
    edge = float(risk[budget[-1]]) if len(budget) else np.inf
    tier[known & (risk >= edge)] = C.KNOWN_PROBLEM
    return tier, edge
```

M5 cohort, orion_ew/frozen_eval.py:cohort (lines 45-49):

```python
    # No ticket of any kind in the RECENT_TICKET_DAYS before the reference ticket: a new warning, not a known problem.
    t = inc[["host", "opened_at"]].merge(cand[["host", "opened_at"]].rename(columns={"opened_at": "ref"}), on="host")
    recent = set(t.loc[(t["opened_at"] < t["ref"]) &
                       (t["opened_at"] >= t["ref"] - pd.Timedelta(days=C.RECENT_TICKET_DAYS)), "host"])
    cand = cand[~cand["host"].isin(recent)]
```

The same rule is used in orion_ew/outcomes.py (lines 75 and 89) and
orion_ew/monitoring.py (lines 44-46).

Where it does **not** hold:

| Gap | Source |
|---|---|
| "Now" is the last telemetry day but ticket status comes from the SNOW snapshot with no freshness check; config says SNOW W38-W39 are missing, so devices with a ticket on missing days count as "new". | B01 orion_ew/predict.py note 1 (Medium, lines 69-77, 97-98) |
| The backtest uses its own `KNOWN_DAYS = 14` (orion_ew/backtest.py line 28) and only device-health tickets for "known" (lines 74-76), not `RECENT_TICKET_DAYS` and any ticket. | code read |
| orion_ew/monitoring.py uses `RECENT_TICKET_DAYS + 1` days (line 46). | code read |

#### G8 - Backtest as-of training

orion_ew/backtest.py docstring (lines 3-8) states the protocol. Training rows
are cut at the as-of date S, orion_ew/backtest.py:train_as_of (lines 51-55):

```python
def train_as_of(train, s):
    df, label = M.target_frame(train[(train["source"] != "feedback") & (train["ref_date"] <= s)], "hw")
    x, y = M.model_x(df), df[label].to_numpy()
    cm, _, learn = M.calibrated_fit(x, y)
    return cm, df, y, learn
```

Clean controls used in training are not scored, orion_ew/backtest.py:run (line
151) and population (line 71):

```python
        trained = set(tr_df.loc[tr_df["source"] == "control", "host"])
```

```python
    keep = ok & ~np.isin(hosts, list(trained_hosts))
```

Plans need the label window to fit inside the telemetry
(orion_ew/backtest.py:plans, line 46: `F.to_day(s) + h <= last_day`).

Where it does **not** hold:

| Gap | Source |
|---|---|
| Only controls are treated as "trained". D11 other-ticket devices with a ticket on or before S are training negatives and are also scored. The sentence "no device is both trained on and scored" is wrong since D11. | B01 orion_ew/backtest.py note 1 (Medium, lines 151, 71) |
| Row selection uses future knowledge: a device-health device is referenced at its first device-health ticket (D11), so a device with another ticket before S and a device-health ticket after S is missing from the as-of training set; scored controls are known-clean by construction. | B01 orion_ew/backtest.py note 2 (Medium, line 52) |
| The predictor family, window (lookback 21 / coverage 14) and calibration method come from artifacts/tuned_params.json, chosen on W35 and W36. W36 (31 Aug - 6 Sep) lies after the 30 Aug as-of date. | code read (G1 + tuned_params.json `generated_at` 2026-10-10T13:51:44) |
| Tiers in the backtest are probability cut-offs, not the product's alert budgets. | B01 orion_ew/backtest.py note 4 (Medium) |

#### G9 - M5 frozen model

orion_ew/frozen_eval.py (lines 28-30):

```python
RESULTS = C.THESIS_OUT / "results"
FROZEN = C.ARTIFACTS / "frozen" / "2026-09-13"
PERIOD = ("2026-09-14", "2026-10-10")
```

artifacts/frozen/2026-09-13/ holds model.joblib, model_card.json,
tuned_params.json, text_model.joblib, root_cause_memory.joblib, patterns.parquet,
kg_cases.parquet, fusion.joblib, population.json (folder modified 2026-10-09
20:03; model.joblib 2026-10-09 16:02). The M5 report states the reading rule
(outputs/thesis/results/m5_frozen_new_weeks.md, "How to read this report (F3)"):
frozen model = primary clean test; current model = secondary, post-hoc.

Where it does **not** hold:

| Gap | Source |
|---|---|
| Weeks are new, devices are not: the "never saw in training" table has 169 clean controls vs 8,225 in the headline. On unseen devices the frozen model is 0.657 (0.616-0.700) vs frozen-time baseline 0.738 (0.702-0.778), DeLong p 1.85e-05. | outputs/thesis/results/m5_frozen_new_weeks.md; B01 orion_ew/frozen_eval.py note 1 (High) |
| D10, D11, the retune (coverage 7 -> 14) and the Orion top-up were decided after the first M5 run on these weeks; current-model rows are post-hoc. | outputs/thesis/results/m5_frozen_new_weeks.md (F3) |
| F5 (s3_fusion_prospective) trains on all labelled log-host rows; its W38-W41 negatives are mostly the same control pool. | B01 orion_ew/log_fusion.py note 1 (High) |
| "Scores averaged over 3 seeds" is mostly a no-op; the D11 check's two arms use different seeds (44 vs 42). | B01 orion_ew/frozen_eval.py note 2 (Medium) |
| A new freeze run would overwrite outputs/thesis/FROZEN_MODEL.md, the only record of the 2026-09-13 model. | B04 scripts/freeze_model.py note 1 (High, lines 34-37, 67) |

#### G10 - D10 virtual-machine exclusion

orion_ew/config.py (lines 57-59) sets `EXCLUDE_VIRTUAL = True`.
orion_ew/features.py:virtual_hosts (lines 37-42) and TelemetryStore.__init__
(lines 53-54):

```python
def virtual_hosts():
    """D10: hosts Orion reports as virtual machines."""
    if not C.DEVICES.exists():
        return set()
    d = pd.read_parquet(C.DEVICES, columns=["host", "is_virtual"])
    return set(d.loc[d["is_virtual"] == "Yes", "host"])
```

```python
        if C.EXCLUDE_VIRTUAL:
            tel = tel[~tel["host"].isin(virtual_hosts())]
```

Also applied in orion_ew/logs.py:log_hosts (line 54), orion_ew/outcomes.py
(line 36), and counted as ineligible in fleet weights (orion_ew/backtest.py
lines 67-70; orion_ew/fleet_new_weeks.py lines 33-38; orion_ew/monitoring.py
line 81). outputs/thesis/results/fleet_new_weeks.json `assumption.virtual_excluded`
= 759.

Where it does **not** hold:

| Gap | Source |
|---|---|
| If artifacts/devices.parquet is missing, `virtual_hosts()` returns an empty set and nothing is excluded, with no warning. | code read (lines 39-40) |
| The fleet count `FLEET_ORION_DEVICES` = 367,084 counts all Orion devices, VMs included; reports correct this through an eligible share, not by removing VMs from the count. | orion_ew/config.py lines 132-136; outputs/thesis/results/fleet_new_weeks.md |

#### G11 - Prediction windows end `GAP` days before the reference date

orion_ew/config.py line 50: `GAP = 3`. orion_ew/features.py:build_training_set
(lines 213-214):

```python
    end_days = [to_day(r) - C.GAP for r in rows["ref_date"]]
    x, cov = feature_matrix(store, rows["host"].tolist(), end_days, lookback - C.GAP)
```

The same cut is used in orion_ew/frozen_eval.py:cohort (lines 59-60),
orion_ew/metric_anomaly.py:score_rows (line 92), orion_ew/log_fusion.py:log_features
(line 48), orion_ew/kg_impact.py (line 85) and memory mode C
(orion_ew/memory.py line 56, `ends - C.GAP`). In production scoring the window
ends on the last telemetry day (orion_ew/predict.py line 98), which is correct
for a forecast.

Where it does **not** hold:

| Gap | Source |
|---|---|
| The window is `lookback - GAP + 1` = 19 calendar days (ref-21 .. ref-3); the model card reports 21 and model_card.py / log_fusion.py say 18. `MIN_COVERAGE` 14 is out of 19 days. | B01 orion_ew/features.py note 1 (Medium, lines 65-68, 213-214) |
| S3 log features use an 18-day window vs the predictor's 19, although the docstring says "the SAME window". | B01 orion_ew/log_fusion.py note 2 (Medium) |
| Device-profile attributes come from the latest device-detail row (`last_detail_date`), possibly after the ticket and its fix (e.g. OS changed after a reimage). | B01 orion_ew/features.py note 4 (Medium, lines 168-176) |
| Mode-B root-cause features end on the ticket day (`ends`, memory.py line 55), by design (ticket already open). | code read |
| Research scripts (experiments/, pipeline/) use fixed windows that include days after the ticket; their numbers are not early-warning evidence. | B05 High notes for experiments/pull_incident_events.py, pull_metric_data.py, signal_b_*.py, signal_c_tuning.py, pipeline/snow_orion_*.py, orion_full_match.py |

### 13.3 Audit results (outputs/thesis/checks/)

All four audit files were written by scripts/run_audits.py on 2026-10-09,
**before** artifacts/tuned_params.json (2026-10-10 13:51) and
artifacts/model.joblib (2026-10-10 14:01). They describe the pre-D10 / pre-D11 /
pre-retune state. Each is flagged **stale** below.

| Audit | File (modified) | Verdict in file | Key numbers (copied) | Stale? Why |
|---|---|---|---|---|
| T09 calibration fit | outputs/thesis/checks/calibration_fit.md (2026-10-09 12:11) | **Pass.** "The test week never reaches the calibrator, calibration preserves the ranking, and tier cut-offs are ordered." | Calibrator rows: 2026-W35 2,309; 2026-W36 4,399; 2026-W37 (test week) 0. Deployed calibrators: hw platt, monotone yes, slope 5.980; any platt, monotone yes, slope 5.421. Tier cut-offs [0.8, 0.6, 0.4] ordered. | Yes. Current training rows: artifacts/model_card.json `targets.hw.n_train` = 8522; the audit's row counts are from an older training set. The code path it describes is unchanged (G4). |
| T10 control sampling | outputs/thesis/checks/sampling.md (2026-10-09 13:29) | No verdict line. | Controls drawn 10,000; later found with a ticket 76 devices (79 tickets via serial), 8 after the last telemetry day; controls used as negatives 9,270. Device-health tickets up to last telemetry day 67,769; linked 797; distinct linked devices 589; positives 501; first ticket not device-health but a later one was 58. Positive sampling fraction 1.0. `FLEET_NO_TICKET_DEVICES = 364303`. | Yes. Pre-D11 (other-ticket devices were excluded, now negatives) and pre-S0 / top-up. Current: artifacts/model_card.json `data.devices_in_training` = 12719, `data.device_health_tickets` = 949. The note "Devices whose FIRST ticket was not device-health ... are not device-health positives" no longer holds since D11 (features.py lines 189-191). |
| T11 text-model split | outputs/thesis/checks/text_split.md (2026-10-09 12:11) | "Going from the used key to the strongest key changes AUC by -0.0144. This is a material drop: report the stronger-key number as the honest 'unseen wording' AUC." | 36,974 labelled tickets, 67.9% hardware. Templates 13,660; largest 581 (1.6%); held-out tickets / templates 7,294 / 2,732. 439 held-out templates (34.8% of held-out tickets) have a near-duplicate in training. AUC: used key 0.9865 [0.9838, 0.9891]; stronger key 0.9851 [0.9816, 0.9884]; strongest key 0.9721 [0.9678, 0.9763]; random split 0.9886 [0.9860, 0.9910]. | Yes. Current text model (artifacts/model_card.json `text_model`, file 2026-10-10 15:08): n_labeled 84323, n_hardware 56444, unseen_template_auc 0.9871283178967866, strict_template_auc 0.9747778657299454, test_auc 0.9888304793343223. No CI for the current numbers: NOT FOUND. |
| T08 weekday leak | outputs/thesis/checks/weekday_check.md (2026-10-09 12:11) | **No weekday leak.** | χ² = 19.1, p = 0.00406 (540 positives, 9270 controls). Weekday-only AUC: W35 -> W36 0.512 [0.476, 0.551]; W36 -> W35 0.544 [0.492, 0.597]; W35+W36 -> W37 0.500 [0.456, 0.544]; no CI excludes 0.5. | Yes. Pre-D11: other-ticket negatives (whose reference date is their own ticket date) were not part of the check. Control dates are still drawn from positive reference dates (orion_ew/features.py line 201). |

Audit files: 4. Passing verdicts: 2 (T09, T08); T11 asks for a stronger-key
headline; T10 has no verdict. Stale vs the current model: 4 of 4.

## 14. Configuration

### 14.1 How a value is chosen

orion_ew/config.py sets code defaults (lines 7-154), then reads
artifacts/tuned_params.json through `load_tuned()` (lines 157-162) and overrides
some globals (lines 165-196):

```python
def load_tuned():
    # Tuning studies set ORION_IGNORE_TUNED=1 so they always start from the untuned defaults.
    if TUNED.exists() and not os.environ.get("ORION_IGNORE_TUNED"):
        with open(TUNED) as f:
            return json.load(f)
    return {}
```

```python
STABLE_TREES = 2000
if not os.environ.get("ORION_IGNORE_TUNED") and "clf__n_estimators" in PREDICTOR.get("params", {}):
    PREDICTOR = {**PREDICTOR, "params": {**PREDICTOR["params"],
                                         "clf__n_estimators": max(PREDICTOR["params"]["clf__n_estimators"],
                                                                  STABLE_TREES)}}
```

Rules that follow from the code:

- **Production** (pipeline, dashboard, reports): tuned value wins where a
  tuned key exists; otherwise the code default.
- **Tuning studies**: run_tuning.py line 23 sets `ORION_IGNORE_TUNED=1`, so
  every study starts from the code defaults (and the 2,000-tree override is off).
- Root-cause settings are not config globals: orion_ew/memory.py:run (line 542)
  reads `C.load_tuned().get("root_cause", {})` directly, and falls back to
  `DEFAULT_C` / `DEFAULT_B` (memory.py lines 510-511).
- artifacts/tuned_params.json `generated_at` = "2026-10-10T13:51:44";
  `provenance` = "run_tuning.py - see outputs/tuning/*_summary.txt for the
  evidence behind each choice". Neither is a setting.

"Used by" = number of files under orion_ew/, dashboard/, scripts/, run_pipeline.py,
run_tuning.py that reference `C.<name>` or `config.<name>` (grep, 2026-10-11).

### 14.2 Paths

All paths hang off `HOME`. No tuned key exists for any path.

| Name | Code default | Production value | Source |
|---|---|---|---|
| `ROOT` | repository root (`Path(__file__).resolve().parent.parent`) | same | config.py:11 |
| `HOME` | `ORION_HOME` env var, else `ROOT` | `ROOT` unless `ORION_HOME` is set (the synthetic demo sets it: scripts/make_demo_data.py, per the comment at lines 12-13) | config.py:14 |
| `DATA` / `MONTHLY` | HOME/data, HOME/data/monthly_pull | same | config.py:15-16 |
| `ARTIFACTS` / `OUTPUTS` | HOME/artifacts, HOME/outputs | same | config.py:17-18 |
| `TELEMETRY`, `TELEMETRY_EXTRA`, `DEVICES`, `INCIDENTS`, `TRAINING_SET` | artifacts/telemetry.parquet, telemetry_extra.parquet, devices.parquet, incidents.parquet, training_set.parquet | same | config.py:20-24 |
| `MODEL`, `MODEL_CARD`, `TEXT_MODEL`, `GRAPH`, `PATTERNS`, `KG_CASES`, `KG_EDGES` | artifacts/model.joblib, model_card.json, text_model.joblib, knowledge_graph.pkl, patterns.parquet, kg_cases.parquet, kg_edges.parquet | same | config.py:25-31 |
| `ALERTS`, `SHAP_ALERTS` | artifacts/alerts.parquet, shap_alerts.parquet | same | config.py:33-34 |
| `KG_REPLICATION` | outputs/thesis/results/kg_replication.csv (a thesis file read by production, P5) | same | config.py:35 |
| `TRIAGE`, `FEEDBACK`, `RUN_LOG`, `POPULATION`, `TUNED`, `FUSION`, `MEMORY`, `MEMORY_CASES` | artifacts/triage.parquet, feedback.jsonl, run_log.json, population.json, tuned_params.json, fusion.joblib, root_cause_memory.joblib, root_cause_cases.parquet | same | config.py:36-43 |
| `TUNING_OUT`, `EVAL`, `THESIS_OUT` | outputs/tuning, artifacts/eval, outputs/thesis | same | config.py:44-46 |

### 14.3 Settings

| Name | Code default | Tuned value (tuned_params.json key) | Production value | Which wins and why | Source |
|---|---|---|---|---|---|
| `RANDOM_STATE` | 42 | - | 42 | code (no key) | config.py:48 |
| `LOOKBACK` | 30 | 21 (`window.lookback`) | 21 | tuned (line 166) | config.py:49, 166 |
| `GAP` | 3 | - | 3 | code | config.py:50 |
| `LEAD_TIME_GAPS` | [1, 3, 7, 14] | - | [1, 3, 7, 14] | code; used by model.py line 195 | config.py:51 |
| `LEAD_TIME_WIDTH` | 14 | - | 14 | code; used by model.py line 197, reports.py line 268 | config.py:52 |
| `RECENT_TICKET_DAYS` | 14 | - | 14 | code (G7) | config.py:53 |
| `LABEL_END` | "2026-09-13" | - | "2026-09-13" | code (G2) | config.py:56 |
| `EXCLUDE_VIRTUAL` | True | - | True | code (D10, G10) | config.py:59 |
| `OTHER_TICKETS_AS_NEGATIVES` | True | - | True | code (D11; features.py lines 189-191) | config.py:63 |
| `MIN_COVERAGE` | 7 | 14 (`window.min_coverage`) | 14 | tuned (line 167) | config.py:64, 167 |
| `ACTIVE_STATES` | {"New", "Assigned", "Work in Progress", "Pending", "On Hold"} | - | same | code | config.py:65 |
| `METRICS` | 15 core metrics (perf_score ... crash_count) | - | same | code | config.py:67-72 |
| `BAD_LOW` | {"perf_score", "disk_free"} | - | same | code | config.py:73 |
| `METRIC_LABELS` | display names for the 15 metrics | - | same + `"profile"` entry | code; line 197 adds the profile label | config.py:75-91, 197 |
| `EXTRA_GROUPS` | 8 groups of extra-table metrics | - (but see `root_cause.mode_c.extra_groups`) | same | code; only reader tuning/root_cause.py (G3) | config.py:95-106 |
| `EXTRA_METRICS` / `EXTRA_BAD_LOW` | flattened `EXTRA_GROUPS` / {"bat_health_pct", "wifi_signal"} | - | same | code | config.py:107-108 |
| `STATS` | ("mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum") | `features.onset` = false | 9 stats (no "onset") | tuned key read at line 185; false, so lines 186-190 do not run | config.py:110, 185-190 |
| `LEVEL_STATS` / `TREND_STATS` | {mean, min, max, first, last} / {std, delta, slope, cusum} | `features.onset` = false | unchanged | as above | config.py:111-112, 188 |
| `FEATURE_COLS` | every metric x every stat | `features.onset` = false | 135 columns (rq1_core.json comparison row "Logistic regression, same 135 features") | as above | config.py:113, 189 |
| `EXTRA_FEATURE_COLS` | every extra metric x every stat | - | same | code | config.py:114, 190 |
| `TIER_PRECISION` | [("Critical", 0.80), ("High", 0.60), ("Elevated", 0.40)] | - | same | code; "thesis studies only" (comment lines 116-117); read by calibration.py lines 212, 242 | config.py:118 |
| `ALERT_CAPACITY` | [("High", 10), ("Elevated", 50)] | - | same | code; product tiers (D2 / P2, model.py:capacity_tiers) | config.py:122 |
| `KNOWN_PROBLEM` / `KNOWN_STATES` | "Known problem" / ("Open ticket", "Recent ticket") | - | same | code (P4) | config.py:125-126 |
| `DISK_FULL_PCT` | 90 | - | 90 | code (P3); predict.py line 121 | config.py:129 |
| `TIER_ORDER` | ["High", "Elevated", "Known problem", "Normal"] | - | same | code | config.py:130 |
| `N_CONTROLS` | 10_000 | - | 10000 | code; used only inside config for `NEG_FRACTION` (0 external readers) | config.py:133 |
| `FLEET_ORION_DEVICES` | 367_084 (fleet_count.sql, run 2026-10-09) | - | 367084 | code (hard-coded count) | config.py:134 |
| `FLEET_TICKET_DEVICES` | 2_781 | - | 2781 | code | config.py:135 |
| `FLEET_NO_TICKET_DEVICES` | `FLEET_ORION_DEVICES - FLEET_TICKET_DEVICES` | - | 364303 (outputs/thesis/checks/sampling.md; rq1_core.json `fleet.fleet_no_ticket`) | code | config.py:136 |
| `NEG_FRACTION` | `N_CONTROLS / FLEET_NO_TICKET_DEVICES` | - | computed, 0 external readers; reports use `reports.fleet_fraction()` (comment line 137) | code (dead constant) | config.py:138 |
| `HW_ISSUE_TYPES` | {"Disk / Storage", "Performance / Slowness", "Crash / Freeze", "Boot / Power", "Hardware Fault"} | - | same | code; defines device-health positives (labels.py:label_incidents) | config.py:140-141 |
| `QUANTILES` | (5, 10, 20, 50, 80, 90, 95) | - | same | code; features.py line 235 | config.py:143 |
| `SYMPTOM_PCT` | 90 | 80 (`kg.symptom_pct`) | 80 | tuned (line 179) | config.py:144, 179 |
| `MIN_PATTERN_SUPPORT` | 30 | 30 (`kg.min_support`) | 30 | tuned (same value) | config.py:32, 180 |
| `KG_METHOD` | "pattern" | "cases" (`kg.method`) | "cases" | tuned (line 181) | config.py:145, 181 |
| `PATTERN_SCORING` | "lift_log_support" | "lift_log_support" (`kg.scoring`) | "lift_log_support" | tuned (same value) | config.py:146, 182 |
| `KG_K` | 15 | 30 (`kg.k`) | 30 | tuned (line 183) | config.py:147, 183 |
| `PREDICTOR` algorithm | "Random Forest" | "Extra Trees" (`predictor.algorithm`) | "Extra Trees" (model_card.json `algorithm`) | tuned (line 168) | config.py:148, 168 |
| `PREDICTOR` n_estimators | 400 | 400 (`predictor.params.clf__n_estimators`) | **2000** (model_card.json `params.clf__n_estimators`) | `STABLE_TREES` override (lines 172-175); not applied in tuning studies | config.py:149, 171-175 |
| `PREDICTOR` max_depth | 20 | null (`predictor.params.clf__max_depth`) | None | tuned | config.py:149, 168 |
| `PREDICTOR` max_features | "sqrt" | key absent | not set; scikit-learn `ExtraTreesClassifier` default (orion_ew/estimators.py line 56) | tuned dict replaces the whole default dict (line 168) | config.py:149 |
| `PREDICTOR` min_samples_leaf | 5 | 5 | 5 | tuned (same value) | config.py:150, 168 |
| `PREDICTOR` class_weight | "balanced" | "balanced" | "balanced" | tuned (same value) | config.py:150, 168 |
| `STABLE_TREES` | 2000 | - | 2000 | code (P12); 0 external readers | config.py:171 |
| `TEXT_MODEL_CFG` algorithm | "Logistic Regression" | "Logistic Regression" (`text_model.algorithm`) | "Logistic Regression" (model_card.json `text_model.algorithm`) | tuned (line 176) | config.py:151, 176 |
| `TEXT_MODEL_CFG` C | 30 | 10 (`text_model.params.clf__C`) | 10 | tuned | config.py:153, 176 |
| `TEXT_MODEL_CFG` class_weight | "balanced" | null | None | tuned | config.py:153, 176 |
| `TEXT_MODEL_CFG` tfidf ngram_range / min_df | [1, 2] / 1 | [1, 2] / 1 | [1, 2] / 1 | tuned (same values) | config.py:152, 176 |
| `TEXT_MODEL_CFG` tfidf sublinear_tf | True | false | False | tuned | config.py:152, 176 |
| `CALIBRATION` method | "none" | "platt" (`calibration.method`) | "platt" (model_card.json `targets.hw.calibration_method` = "Platt (sigmoid on score)") | tuned (line 177) | config.py:154, 177 |
| `CALIBRATION` tiers | "cumulative" | "bootstrap" (`calibration.tiers`) | "bootstrap"; used for the model card tier report and backtest (model.py lines 107, 240; backtest.py line 154), **not** for product alerts (budgets, `ALERT_CAPACITY`) | tuned | config.py:154, 177 |
| `ONSET` | False (`.get(..., False)`) | false (`features.onset`) | False | tuned (same value); 0 external readers | config.py:185 |
| `PROFILE_ATTRS` / `PROFILE_COLS` | 4 profile columns (model, manufacturer, chassis_type, operating_system) | - | same | code | config.py:192-194 |
| `PROFILE` | False (`.get(..., False)`) | true (`features.profile`) | True | tuned (line 195) | config.py:195 |
| `MODEL_COLS` | `FEATURE_COLS` (+ `PROFILE_COLS` if `PROFILE`) | follows `features.profile` | `FEATURE_COLS` + 4 profile columns | derived | config.py:196 |

### 14.4 Root-cause modes (read by orion_ew/memory.py, not by config.py)

| Key | Code default (memory.py) | Tuned value (tuned_params.json) | Production value | Which wins and why | Source |
|---|---|---|---|---|---|
| `root_cause.mode_c.kind` | "retrieval" (`DEFAULT_C`) | "tel_classifier" | "tel_classifier" | tuned (memory.py line 542) | memory.py:510, 481-498 |
| `root_cause.mode_c.family` / `params` | RF proximity, leaf 5, k 20 | "Random Forest"; min_samples_leaf 5, class_weight "balanced", max_depth null | same as tuned | tuned | memory.py:510; tuned key `root_cause.mode_c` |
| `root_cause.mode_c.prior_blend` | 0 (`cfg.get("prior_blend", 0)`) | 0.2 | 0.2 | tuned | memory.py:431 |
| `root_cause.mode_c.scope` | all causes | "device" | "device" (`DEVICE_SCOPE`) | tuned | memory.py:409 |
| `root_cause.mode_c.extra_groups` | - | ["System event log"] | **ignored**: mode C is fitted on `x_c` = core telemetry features (memory.py lines 56, 406, 415-418); `extra_groups` appears only in orion_ew/tuning/root_cause.py (grep) | **code** wins by omission (tuned key never read) | B01 orion_ew/memory.py note 1 (High) |
| `root_cause.mode_b.kind` | "hybrid" (`DEFAULT_B`, alpha 0.5) | "text_classifier" | "text_classifier" | tuned | memory.py:511 |
| `root_cause.mode_b.family` / `params` | - | "Text Logistic Regression"; C 10, class_weight "balanced" | same | tuned | tuned key `root_cause.mode_b` |
| `root_cause.mode_b.ref_spec` | {"sim": "cosine"} (`build_reference_sim` default) | {"sim": "text"} | text cosine references | tuned | memory.py:507 |
| text-only fallback (no telemetry) | hard-coded LR C 3, class_weight None | - | C 3, class_weight None | code (not tunable) | memory.py:419-420; B01 orion_ew/memory.py note 4 (Medium) |

Mode C is fitted and stored but not queried by predict.py, triage.py, scripts or
the dashboard (B01 orion_ew/memory.py note 2, Medium).

### 14.5 Mismatches found while checking

| Item | What differs | Source |
|---|---|---|
| Tree count | Tuned 400; production 2000; tuning studies and the final study use 400. | config.py:171-175; B02 orion_ew/tuning/final.py note 5 |
| Tuned `max_features` | Code default "sqrt" is dropped because the tuned params dict replaces the default dict. | config.py:149, 168 |
| `mode_c.extra_groups` | Tuned, never read. | 14.4 |
| `CALIBRATION.tiers` | Tuned and stored, but product tiers are budgets; probability tiers only feed the model card and backtest. | B02 orion_ew/tuning/calibration.py note 2 (Medium) |
| Window length | `LOOKBACK` 21 and `GAP` 3 give a 19-day feature window (features.py lines 65-68, 213-214), reported as 21 (model_card.json `window.lookback_days`) or 18 (model_card.py line 81). | B01 orion_ew/features.py note 1 |
| Dead constants | `N_CONTROLS`, `NEG_FRACTION`, `ONSET`, `STABLE_TREES` have 0 readers outside config.py (grep). | grep, 2026-10-11 |
| Frozen tuned file | artifacts/frozen/2026-09-13/tuned_params.json (2026-10-09 13:21, 1,476 bytes) is an older copy than artifacts/tuned_params.json (2026-10-10 13:51, 1,511 bytes); M5 uses the frozen model. Contents not compared here. | `ls -la` |

## 15. Results index

Every headline number below is copied from the named file. Values are shown as
"value (95% CI low-high)". "CI: NOT FOUND" means the file gives no interval.
"Modified" is the file's `stat` time. **Stale** = older than
artifacts/model.joblib (2026-10-10 14:01) or artifacts/tuned_params.json
(2026-10-10 13:51) while it describes the current model or product.

### 15.1 File dates

| File | Modified | Stale? |
|---|---|---|
| outputs/thesis/results/rq1_core.json, rq1_core.md, capacity.csv | 2026-10-11 17:21 | no |
| outputs/thesis/results/backtest_summary.csv, backtest.json | 2026-10-10 14:13 | no |
| outputs/thesis/results/m5_frozen_new_weeks.md | 2026-10-11 17:23 | no |
| outputs/thesis/results/fleet_new_weeks.md, .json | 2026-10-11 17:24 | no |
| outputs/thesis/results/s2_log_anomaly.md, s2_b3_sections.md; artifacts/eval/b3_lstm_grid.json | 2026-10-11 20:48 | no |
| outputs/thesis/results/b1_anomaly_fusion.md | 2026-10-11 18:41 | no |
| outputs/thesis/results/s3_fusion.md | 2026-10-10 14:12 | no |
| outputs/thesis/results/s3_fusion_prospective.md | 2026-10-11 16:41 | no |
| outputs/thesis/results/s4_kg_impact.md, kg.md, b4_kg_stats.md | 2026-10-11 17:50 | no |
| outputs/thesis/results/s4_kg_examples.md | 2026-10-11 16:44 | no |
| outputs/thesis/results/vectordb_retrieval.csv | 2026-10-09 21:19 | **yes** - made on 291,885 tickets (grouping.md header) before the 10 Oct retune and the 11 Oct embedding rebuild (artifacts/ticket_embeddings.npy 2026-10-11 18:41); B01 vectordb note 4 |
| outputs/thesis/results/grouping.md | 2026-10-09 21:20 | **yes** - same reason; superseded for grouping by grouping_threshold.md and grouping_duplicates.md |
| outputs/thesis/results/retrieval.md (T34) | 2026-10-09 15:00 | **yes** - its "deployed" rows are an older tuned state (B01 orion_ew/retrieval_eval.py notes 1-2, High) |
| outputs/thesis/results/grouping_threshold.md | 2026-10-11 16:50 | no |
| outputs/thesis/results/grouping_duplicates.md, outcomes.md | 2026-10-11 18:48 | no |
| outputs/thesis/results/text_eval.md | 2026-10-11 18:06 | no |
| outputs/thesis/results/root_cause.md | 2026-10-10 14:21 | no (but see 15.9: tests a non-deployed mode C) |
| outputs/thesis/results/m1_beyond_device_type.md, m3_linkability.md, m8_error_analysis.md | 2026-10-10 14:23 / 14:24 / 14:25 | no |
| outputs/thesis/results/issue_type.md | 2026-10-10 14:19 | no |
| outputs/thesis/results/d10_d11_negatives.md | 2026-10-10 10:08 | **yes** - decision study run before the retune (tuned_params 13:51) and before the current model; it does not describe the current model |
| artifacts/model_card.json | 2026-10-10 15:08 | no |
| outputs/thesis/checks/*.md (4 files) | 2026-10-09 12:11-13:29 | **yes** (section 13.3) |

Stale result files flagged: 8 (vectordb_retrieval.csv, grouping.md,
retrieval.md, d10_d11_negatives.md and the 4 audit files).

### 15.2 W37 locked week - current model (rq1_core.json)

Test "2026-W35+2026-W36 -> 2026-W37": `n` 4197, `positives` 334, `base_rate`
0.07958065284727187.

| Result | Value (95% CI) | JSON key |
|---|---|---|
| ROC-AUC | 0.7137203718372211 (0.6859153941663656-0.7403365027645976); DeLong CI 0.6850692073157495-0.742371536358693 | `roc_auc` |
| PR-AUC (sample) | 0.2632630755647633 (0.2225844738230163-0.3108403145801804) | `pr_auc.value` |
| PR-AUC (fleet scale) | 0.05397464769462164 (0.03292069524185165-0.09717925120233295); fleet base rate 0.001079785154793897 | `pr_auc.fleet_value` |
| P@10 | 0.8 (0.490162471537-0.943317848546), lift 10.052694610778444 | `precision_at_k.10` |
| P@25 | 0.76 (0.565703166446-0.885036863066) | `precision_at_k.25` |
| P@50 | 0.62 (0.48150446931-0.741372106898) | `precision_at_k.50` |
| P@100 | 0.56 (0.462281046517-0.653279733698) | `precision_at_k.100` |
| P@200 | 0.365 (0.301405264649-0.433682973473) | `precision_at_k.200` |
| Calibration, Platt | Brier 0.06657273850423076, ECE 0.012397320274674696; CI: NOT FOUND | `calibration_platt` |
| Calibration, raw | Brier 0.09083543077064007, ECE 0.1473261227757502 | `calibration_raw` |
| Probability tiers (thesis only) | Critical: 0 devices; High: 1 device, precision 1.0 (0.206549314377-1.0); Elevated: 59 devices, precision 0.6271186440677966 (0.499535910671-0.739160012077), fleet precision 0.07263914603561729 | `tiers` |
| Baseline: hardware-model ticket rate | 0.7097532865927476 (0.6811349343766518-0.7390149967990501); DeLong p vs model 0.7372932538864314 (not significantly different) | `comparison."Hardware-model ticket rate"` |
| Runner-up Random Forest | 0.7007995399312688 (0.6708778469465418-0.7311634174054169); p 0.08063274413918174 | `comparison."Runner-up: Random Forest"` |
| Pooled out-of-sample AUC (3 folds) | 0.6984137485865818 (0.6820467459822215-0.7160262804024806) | `pooled_out_of_sample_auc` |

artifacts/model_card.json `targets.hw.auc` = 0.7137203718372211 (same value;
orion_ew/model_card.py line 48 asserts the two agree).

### 15.3 Capacity (product alert budgets) - capacity.csv

| Budget | Scale | Precision (95% CI) | Recall | CSV row |
|---|---|---|---|---|
| 10 a day (High) | sample | 0.6 (0.482937964774-0.706657422744) | 0.12574850299401197 | `alerts_per_day=10, scale=sample` |
| 10 a day (High) | fleet | 0.12630783833790127 (0.08024612365912046-0.21304602461205432) | 0.05089820359281437 | `alerts_per_day=10, scale=fleet` |
| 50 a day (Elevated) | sample | 0.25142857142857145 (0.208843648625-0.299410696188) | 0.2634730538922156 | `alerts_per_day=50, scale=sample` |
| 50 a day (Elevated) | fleet | 0.056945227569073754 (0.03623436671338616-0.11743109024800831) | 0.06287425149700598 | `alerts_per_day=50, scale=fleet` |

The same budgets in artifacts/model_card.json `targets.hw.budget_tiers` have
the same point values but different CIs (High sample `ci` [0.5,
0.7146428571428568]; High fleet `ci` [0.07962302928072258, 0.21316445512960655]).
model.py:budget_precision uses a bootstrap (line 298 docstring); the method
behind capacity.csv's CI was not traced here.

### 15.4 Backtests - backtest_summary.csv (group `new`)

| Backtest | Scale | ROC-AUC (95% CI) | PR-AUC (95% CI) | Hardware-model rate ROC-AUC |
|---|---|---|---|---|
| 30 Aug +7d | sample | 0.6514641880446539 (0.6248393023645891-0.6795695447866282) | 0.04706098507009028 (0.03960728111604671-0.05936370401405374) | 0.6361436425998489 |
| 30 Aug +7d | fleet | 0.7525826745870456 (0.729217060590754-0.7766082645388862) | 0.006548330579697633 (0.004783618243162189-0.01267375298268807) | 0.7126017115973458 |
| A: 06 Sep +7d | sample | 0.6470585315514074 (0.615708245622909-0.6783621771220328) | 0.07056406679377618 (0.05579643725255789-0.09418285860132103) | 0.6322881985299157 |
| A: 06 Sep +7d | fleet | 0.7448519536394482 (0.7178617971444542-0.7713951369599978) | 0.019565658623695643 (0.00990521053584817-0.04151287557822348) | 0.7449908475223429 |
| B: 30 Aug +14d | sample | 0.6600867997426139 (0.6395965650191555-0.6804009870716878) | 0.09815954177006964 (0.08614042820866454-0.11582715473847781) | 0.6425295433700198 |
| B: 30 Aug +14d | fleet | 0.7545293420907229 (0.7361875236840749-0.7727711589568471) | 0.01514160662387494 (0.011125482667945873-0.02758861046644276) | 0.714234942218536 |

Baseline CIs: NOT FOUND (the CSV has only point values for baselines).
backtest.json holds the same rows under `summary` and population sizes under
`populations` (e.g. "30 Aug +7d": `train_rows` 3020, `train_positives` 230).
Validity caveats: section 13.2 G8.

### 15.5 M5 frozen model on W38-W41 - m5_frozen_new_weeks.md

1,250 device-health, 8,225 clean controls, 5,535 other-ticket devices.

| Contrast | Score | ROC-AUC (95% CI) | PR-AUC (base) | DeLong p vs frozen |
|---|---|---|---|---|
| vs clean controls | Frozen model (primary) | 0.692 (0.676-0.706) | 0.305 (0.132) | - |
| vs clean controls | Current model (post-hoc) | 0.749 (0.735-0.762) | 0.358 (0.132) | 1.54e-16 |
| vs clean controls | Hardware-model rate | 0.736 (0.723-0.749) | 0.313 (0.132) | 1.96e-08 |
| vs clean controls | Hardware-model rate, frozen-time (fair baseline) | 0.682 (0.666-0.696) | 0.268 (0.132) | 0.101 |
| vs other tickets | Frozen model | 0.603 (0.585-0.620) | 0.284 (0.184) | - |
| vs everyone | Frozen model | 0.656 (0.640-0.671) | 0.177 (0.083) | - |
| vs everyone | Current model | 0.672 (0.657-0.687) | 0.190 (0.083) | 0.0373 |
| Unseen devices, vs clean (1181 / 169) | Frozen model | 0.657 (0.616-0.700) | 0.928 (0.875) | - |
| Unseen devices, vs clean | Frozen-time baseline | 0.738 (0.702-0.778) | 0.945 (0.875) | 1.85e-05 |
| D11 check, vs other tickets | Clean controls only -> D11 | 0.493 (0.474-0.513) -> 0.556 (0.538-0.576) | 0.226 -> 0.268 | 2.31e-35 |

Frozen model on its own locked week W37: ROC-AUC 0.768 (header line); CI: NOT
FOUND. PR-AUC CIs: NOT FOUND in this file.

### 15.6 F6 fleet numbers on W38-W41 - fleet_new_weeks.md / .json

| Score | Fleet PR-AUC (95% CI) | / base rate | Fleet precision @ 10/day | Fleet precision @ 50/day |
|---|---|---|---|---|
| Frozen model (primary) | 0.0175 (0.0140-0.0258) | 4.4x | 0.073 (0.018-0.153) | 0.073 (0.053-0.093) |
| Current model (post-hoc) | 0.0253 (0.0198-0.0373) | 6.4x | 0.107 (0.039-0.189) | 0.086 (0.059-0.102) |
| Hardware-model rate | 0.0162 (0.0130-0.0222) | 4.1x | 0.096 (0.042-0.184) | 0.071 (0.053-0.085) |
| Hardware-model rate, frozen-time | 0.0126 (0.0104-0.0165) | 3.2x | 0.067 (0.021-0.104) | 0.070 (0.043-0.085) |

Fleet base rate 0.00398. fleet_new_weeks.json `assumption`: `controls_scored`
8225, `eligible_share` 0.8437628231432088, `one_control_stands_for`
37.37207632334838, `virtual_excluded` 759; `n_days` 27.

### 15.7 RQ1 - log anomaly detection (s2_log_anomaly.md, s2_b3_sections.md, b1_anomaly_fusion.md)

**S2, label = Critical event 1-3 days later** (test 2026-09-01 - 2026-09-10,
151,550 device-days, base rate 0.081):

| Method | ROC-AUC (95% CI) | PR-AUC (95% CI) |
|---|---|---|
| PCA reconstruction error (counts) | 0.700 (0.690-0.709) | 0.162 (0.152-0.173) |
| Isolation Forest (counts) | 0.672 (0.662-0.683) | 0.183 (0.168-0.199) |
| Markov chain surprise | 0.609 (0.600-0.619) | 0.107 (0.102-0.112) |
| LSTM next-event surprise | 0.585 (0.574-0.597) | 0.104 (0.100-0.110) |
| Baseline: any Critical event in window | 0.695 (0.686-0.705) | 0.180 (0.170-0.191) |

**S2, label = device-health ticket 3-9 days later** (base rate 0.026): best
row "Baseline: event volume" 0.552 (0.528-0.576); Markov 0.549 (0.529-0.572);
PCA 0.532 (0.509-0.555).

**F4 sections (same file):**

| Section | Headline (copied) |
|---|---|
| F4a, WITH a Critical event in the window | Best anomaly score: PCA reconstruction error (counts) 0.642 (0.627-0.657); LSTM next-event 0.395 (0.376-0.412) |
| F4a, WITHOUT a Critical event | Best anomaly score: Markov chain surprise (sequence) 0.620 (0.610-0.631) |
| F4b, Critical label, fixed threshold | Rule F1 0.359 (0.343-0.375); PCA F1 0.250 (0.237-0.263) |
| F4b, ticket label | Event volume F1 0.071 (0.060-0.082); rule 0.056 (0.047-0.065) |
| F4c, disk errors | "Baseline: same event type in window" 0.866 (0.855-0.877) |
| F4d, LSTM setup | Text says "**Grid tried: none.**" - this contradicts the B3a section appended below it in the same file |

**B3 (LSTM grid, finished 2026-10-11).** outputs/thesis/results/s2_b3_sections.md
is identical to the part of s2_log_anomaly.md after the `<!-- B3 sections -->`
marker (`diff`: only the marker line differs). artifacts/eval/b3_lstm_grid.json
keys: `grid` (72 entries), `best`, `default`, `gains`, `adopt`, `report`,
`dominant`.

| Item | Value (copied) | Source |
|---|---|---|
| Best setting | emb 32, hidden 32, ctx 50, epochs 3, score `lstm_miss`; W35 -> W36 0.6467525570745523, W36 -> W35 0.6652516233803007, mean 0.6560020902274265 | b3_lstm_grid.json `best` |
| Default | emb 16, hidden 64, ctx 10, epochs 3, score `lstm_miss`; mean 0.6539328489449658 | `default` |
| Gains per fold | [0.0022672106256250713, 0.0018712719392961485] | `gains` |
| Adopted | False ("Adoption rule (+0.02 mean and better on both): **not adopted**") | `adopt`; s2_b3_sections.md B3a |
| W37 (locked, report only), all device-days | winner share outside top 5 0.630 (0.620-0.641); default share outside top 5 0.631 (0.621-0.642); Markov 0.611 (0.598-0.622). n 106085, pos 8495, devices 15155 | s2_b3_sections.md B3a; `report."W37 (locked, report only)"` |
| W38-W41 (prospective), all device-days | winner share outside top 5 0.658 (0.651-0.665); default 0.650 (0.643-0.657); Markov 0.623 (0.615-0.631). n 348565, pos 24125 | B3a; `report."W38-W41 (prospective)"` |
| W38-W41, with Critical in window | winner share outside top 5 0.469 (0.455-0.482) | B3a |
| B3b dominant event StorDiag 507 | as is: LSTM share outside top 5 0.636 (0.627-0.646), PCA 0.700 (0.691-0.709); removed: 0.634 (0.625-0.643), PCA 0.699 (0.690-0.708); collapsed: 0.634 (0.624-0.643) | B3b; `dominant` |

**B1 unsupervised metric anomaly (b1_anomaly_fusion.md):**

| Period | Best unsupervised (ROC-AUC) | Supervised reference |
|---|---|---|
| W35+W36 -> W37, ticket label | PCA reconstruction error 0.559 (0.528-0.589) | 0.714 (0.686-0.741) |
| W38-W41, ticket label | PCA reconstruction error 0.525 (0.509-0.543) | frozen model 0.656 (0.640-0.671) |
| 4-10 Sep, Critical label | Unusual readings 0.516 (0.510-0.523) | - |
| W38-W41, Critical label | Unusual readings 0.512 (0.508-0.516) | - |
| Optional log + metric fusion, ticket label | Markov rank average 0.575 (0.561-0.592), +0.029, p = 6.1e-06 | - |

### 15.8 RQ2 - log + metric fusion (s3_fusion.md, s3_fusion_prospective.md)

| Period | Metrics only | Early fusion | Gain (p) | File |
|---|---|---|---|---|
| W35 -> W36 (selection) | 0.698 (0.671-0.724) | 0.714 (0.686-0.740) | +0.017 (p = 0.0038) | s3_fusion.md |
| W36 -> W35 (selection) | 0.688 (0.654-0.721) | 0.698 (0.663-0.731) | +0.009 (p = 0.238) | s3_fusion.md |
| W37 (locked) | 0.714 (0.686-0.740) | 0.734 (0.707-0.760) | +0.020 (p = 5.01e-05) | s3_fusion.md |
| Adoption | mean gain +0.013 (+0.017, +0.009) -> not adopted | | | s3_fusion.md "Adoption" |
| W38-W41 vs everyone | 0.745 (0.713-0.778) | 0.765 (0.735-0.795) | +0.020 (DeLong p = 0.000114); paired bootstrap +0.0199 (+0.0100 to +0.0299) | s3_fusion_prospective.md |
| W38-W41 vs clean controls | 0.766 (0.733-0.795) | 0.787 (0.757-0.816) | +0.021 (p = 2.71e-05) | s3_fusion_prospective.md |
| W38-W41 vs other tickets | 0.577 (0.532-0.622) | 0.586 (0.541-0.631) | +0.008 (p = 0.251) | s3_fusion_prospective.md |

s3_fusion.md PR-AUC CIs: NOT FOUND. Prospective cohort: 230 device-health,
998 other-ticket, 8,225 clean controls (S0 log devices only).

### 15.9 RQ3 - knowledge graph (s4_kg_impact.md, kg.md, s4_kg_examples.md, b4_kg_stats.md)

| Result | Value (copied) | File / section |
|---|---|---|
| Implicated factors / replicate | 1,006 implicated, 892 replicate, 707 distinct device sets | s4_kg_examples.md header |
| Top replicating factor (hardware model) | W35+W36 lift 7.04 (5.39-8.67); W37 lift 8.38 (6.13-10.15) | s4_kg_examples.md top-20 table, row 1 |
| Blast radius, hardware model only | share 0.178; risk ratio 3.64 (2.98-4.45); ROC-AUC 0.655 (0.627-0.684); within-model 0.500 (0.500-0.500) | s4_kg_impact.md "Blast radius" |
| Blast radius, all factor families | share 0.938; RR 1.40 (0.85-2.31); ROC-AUC 0.650 (0.616-0.685); within-model 0.532 (0.492-0.574) | s4_kg_impact.md |
| Why-chain reach | 96% of period-B device-health devices; CI: NOT FOUND | s4_kg_impact.md "Why-chains" |
| BH 5% survivors | 518 of 5,921 tested; 305 bundles; 357 replicate at BH 5%; 17 significant after hardware-model (MH) adjustment | b4_kg_stats.md sections 1-2 |
| Linked anomalies, Critical label | linked 0.267 (0.236-0.302), RR vs neither 3.38 (2.99-3.83); linked vs log only RR 1.36 (1.19-1.55) | b4_kg_stats.md section 3 |
| Linked anomalies, ticket label | linked 0.016 (0.006-0.040), RR 0.59 (0.22-1.57) | b4_kg_stats.md section 3 |
| Why-chain accuracy, likely issue | KG 0.512 (0.459-0.565) vs majority 0.548 (0.494-0.600), McNemar p 0.000488 (KG worse) | b4_kg_stats.md section 4 |
| Why-chain accuracy, usual fix | KG 0.387 (0.300-0.482) vs majority 0.198 (0.133-0.284), p 0.00289 (KG better) | b4_kg_stats.md section 4 |
| Patterns | 455 (30 single, 425 pairs); max lift 2.281 | kg.md "Pattern strength" |
| Coverage of alerts | 70 of 70 = 100% (95%-100%) | kg.md "Coverage" |
| Replication on W37 | Spearman 0.45 (CI: NOT FOUND); 170 of 242 lift > 1 patterns keep lift > 1; matching devices 8.9% (7.9%-9.9%) vs 5.0% (3.8%-6.6%) | kg.md "Replication" |

### 15.10 Vector DB and grouping

| Result | Value (copied) | File (row) | Stale? |
|---|---|---|---|
| Retrieval MRR, W36, embeddings | 0.8128933333333332 (0.8039381666666666-0.8228205000000001) | vectordb_retrieval.csv (`method`=Embeddings (Qdrant), `week`=2026-W36) | **yes** |
| Retrieval MRR, W36, TF-IDF | 0.8105633333333333 (0.80107325-0.8204338333333333) | vectordb_retrieval.csv (TF-IDF cosine, 2026-W36) | **yes** |
| Retrieval MRR, W37, embeddings | 0.8496633333333333 (0.84076975-0.8582108333333331) | vectordb_retrieval.csv (2026-W37) | **yes** |
| Retrieval MRR, W37, TF-IDF | 0.8425333333333332 (0.8337395-0.8510552499999999) | vectordb_retrieval.csv (2026-W37) | **yes** |
| Embeddings minus TF-IDF, W36 | MRR +0.002 (-0.004 to +0.009); decision: product keeps TF-IDF | grouping.md "Decision (on 2026-W36)" | **yes** |
| Grouping threshold | 0.8 (best F1 on selection weeks: recall 0.453, purity 0.922, F1 0.608) | grouping_threshold.md "Selection weeks"; grouping.md | grouping.md **yes** |
| Text-only grouping, W37 at 0.8 | recall 0.403 (0.389-0.418); purity 0.935 (0.893-0.963); random purity 0.248 | grouping_threshold.md "2026-W37" | no |
| B5 constrained groups, W37 | grouped 78.2%; recall 0.361 (0.343-0.380); pair precision 0.012 (0.006-0.021); purity 0.921 (0.886-0.950) vs random 0.218; merged triage steps 48534 | grouping_duplicates.md results table, row "2026-W37 ... B5" | no |
| grouping.md W37 recall / purity | 0.403 / 0.935; CI: NOT FOUND in grouping.md | grouping.md "At the chosen threshold" | **yes** |

### 15.11 Text model, root cause, issue type

| Result | Value (copied) | File / key |
|---|---|---|
| Text model, random split AUC | 0.9888304793343223 | model_card.json `text_model.test_auc` |
| Text model, unseen templates | 0.9871283178967866 | `text_model.unseen_template_auc` |
| Text model, strict templates (headline) | 0.9747778657299454 | `text_model.strict_template_auc` |
| Text model, size | n_labeled 84323, n_hardware 56444 | `text_model` |
| Text model CIs | CI: NOT FOUND (only in the stale text_split.md audit, for an older model) | - |
| Root cause from new ticket (B6), macro F1 | 0.378 (0.339-0.415) vs baseline 0.054 | text_eval.md section 1 |
| Root cause from new ticket, micro F1 | 0.637 (0.602-0.672) vs 0.422 | text_eval.md section 1 |
| Issue-type head (telemetry), macro F1 | 0.276 (0.210-0.321) vs 0.142; micro 0.563 (0.512-0.614) vs 0.548 | text_eval.md section 2 |
| Root cause, new ticket, top-1 | 0.637 (0.603-0.670) vs 0.422 (0.388-0.456), p 8.07e-27 | root_cause.md row "New ticket ... top-1 accuracy" |
| Root cause, new ticket, top-3 | 0.897 (0.874-0.917) vs 0.696 (0.663-0.727), p 7e-31 | root_cause.md |
| Root cause, alert (mode C), top-1 | 0.340 (0.289-0.395) vs 0.264 (0.218-0.316), p 0.025 | root_cause.md - tests the study-7 board winner, **not** the deployed mode C (B01 orion_ew/root_cause_eval.py note 1, High) |
| Root cause, alert, top-3 | 0.772 (0.722-0.816) vs 0.789 (0.739-0.831), p 0.542 | root_cause.md |
| Issue-type head, W37 top-1 | 0.563 (0.509-0.615) vs 0.548 (0.494-0.600), McNemar p 0.125; not adopted | issue_type.md "Locked week" |
| Issue-type head, W37 top-3 | 0.904 (0.868-0.931) vs 0.859 (0.818-0.893), p 0.011 | issue_type.md |

### 15.12 M1, M3, M8, D10/D11, B8

| Result | Value (copied) | File / section | Stale? |
|---|---|---|---|
| M1 W37 full model | 0.714 (0.686-0.740); within-model 0.541 (0.499-0.584) | m1_beyond_device_type.md "Locked week" | no |
| M1 W37 telemetry only | 0.682 (0.652-0.711), DeLong p vs full 4.43e-07 | same | no |
| M1 W37 hardware-model rate | 0.710 (0.681-0.739), p 0.737 | same | no |
| M1 pooled within-model, telemetry only | 0.570 (0.546-0.596) | m1 "Pooled" | no |
| M3 device health vs other tickets, full model | 0.561 (0.523-0.598); pooled 0.518 (0.495-0.540) | m3_linkability.md | no |
| M3 full model trained on linked devices only | 0.685 (0.652-0.718) | m3_linkability.md | no |
| M3 other tickets vs clean controls, full model | 0.782 (0.767-0.797) | m3_linkability.md | no |
| M8 false alarms vs true alerts | hardware-model ticket rate median 0.277 vs 0.277 (p 0.00645); misses 0.0449 (p 1.92e-14); CI: NOT FOUND (medians and Mann-Whitney p only). "False alarms = healthy devices" is wrong since D11 (B01 orion_ew/error_analysis.py note 1, High) | m8_error_analysis.md | no |
| D10 + D11, W37 | E1 0.749, E2 0.625, E3 0.712; selection-fold gain D11 E2 +0.080 (both folds); CI: NOT FOUND | d10_d11_negatives.md | **yes** |
| B8 High (top 10/day), 14-day look-back | frozen model alerted before ticket 0.009 (0.004-0.020), median lead 12 (6-14) days; hardware-model baseline 0.018 (0.011-0.032); random 0.009 (0.004-0.020) | outcomes.md "Time to a useful signal" | no |
| B8 Elevated (top 50/day), 14-day look-back | 0.023 (0.014-0.037), lead 14 (7-14); baseline 0.037 (0.025-0.054); random 0.046 (0.032-0.065) | outcomes.md | no |
| B8 precision per alert (High, 14 days) | model 0.158 (0.118-0.207); baseline 0.085 (0.057-0.125); random 0.031 (0.016-0.060) | outcomes.md | no |
| B8 CUSUM change point | >= 1 metric: tickets 0.971 (0.933-0.987) vs no-ticket 0.948 (0.943-0.952), ratio 1.02 | outcomes.md "Change-point lead time" | no |

## 16. Discrepancies

Each row is one issue. When several parts found the same issue, all sources are
listed in one row. "Doc" = a docstring, report text, dashboard text, model card
text or THESIS_STATUS.md. Types: **number** (a quoted number differs from the
result file), **setting** (code runs a different setting than the one described
or tuned), **description** (text says the code does X, the code does Y),
**hard-coded value** (a literal that should come from config or a result file).
Stale result files are in 16.6.

Severity: **High** = a thesis claim or the deployed system is not what the text
says; **Medium** = a reader would quote a wrong number or rule; **Low** =
cosmetic, internal or research-only.

### 16.1 Hard-coded values

| # | Type | What disagrees | Sources | Severity |
|---|---|---|---|---|
| 1 | hard-coded value | Model card text "814 of 74,652 device-health tickets ... 501 become training positives". Current data: 1,273 linked tickets of 67,772 opened on or before 2026-09-13, and 949 positives. 501 is the frozen model's count (123 + 213 + 165). THESIS_STATUS.md L1 repeats 814 / 501. | orion_ew/model_card.py:120-121; A01 3.8 item 1; THESIS_STATUS.md line 106 (L1); B01 orion_ew/model_card.py note 1 | Medium |
| 2 | hard-coded value | Model card "devices with < 7 days are not scored". Production `MIN_COVERAGE` = 14; the same card's `out_of_scope` (line 103) uses `C.MIN_COVERAGE`. | orion_ew/model_card.py:108; A01 5.8 item 4; A02 8.15 item 2 | Medium |
| 3 | hard-coded value | "10,000 randomly drawn Orion devices with no ticket" (model card) and "10,000 healthy devices" (report text). Training holds 8,237 controls (10,000 - 247 with a ticket - 764 VMs - 752 low coverage). `N_CONTROLS = 10_000` has 0 readers outside config. | orion_ew/model_card.py:118; orion_ew/reports.py:159, 219; orion_ew/evaluation.py:22, 801; orion_ew/config.py:133; A01 5.8 item 3; A05 14.5 | Medium |
| 4 | hard-coded value | Typed "13 Sep", "0.52-0.53", "W35-W37" in the F7 report instead of `C.LABEL_END` and the S4 result. The same date is typed in report strings of other modules. | orion_ew/kg_examples.py:177, 180; also orion_ew/frozen_eval.py:3, 12, 85-86, 168-199; orion_ew/outcomes.py:3, 176, 204; orion_ew/metric_anomaly.py:13, 177, 245, 251; orion_ew/log_anomaly.py:16, 448 (grep); B01 orion_ew/kg_examples.py note 2 | Low |
| 5 | hard-coded value | `DEFAULT_T = 0.85` for duplicate groups; the chosen and evaluated threshold is 0.80 (`CHOSEN`, artifacts/eval/b5_threshold.json). 0.85 is used when b5_threshold.json is missing (fresh install, demo). | orion_ew/duplicates.py:30, 220; orion_ew/vectordb.py:467; A04 10.6; B01 orion_ew/duplicates.py note 1 | Medium |
| 6 | hard-coded value | S2 report: "Kernel-Power 41 (unexpected shutdown) is about 98% of all Critical events". Typed, not computed. | orion_ew/log_anomaly.py:487; A04 10.2; B01 orion_ew/log_anomaly.py note 5 | Medium |
| 7 | hard-coded value | B3 text: StorDiag 507 is "~97% of all events". S1 data: 95.9% of Critical / Error / Warning events and 67.4% of all events. THESIS_STATUS.md L24 also says 97%. | orion_ew/log_lstm_grid.py:15, 308; A04 10.2; THESIS_STATUS.md L24 | Medium |
| 8 | hard-coded value | "about 21 event types" (S1 docstring and report). The data show 19 event types. THESIS_STATUS.md L24 says "~21". | orion_ew/logs.py:3, 253; A04 10.1 | Low |
| 9 | hard-coded value | Config comment "10 a day: sample precision 0.50"; THESIS_STATUS.md P2 row "High 0.50 sample / 0.025 fleet; Elevated 0.20 / 0.041". capacity.csv now gives 0.6 / 0.12630783833790127 (High) and 0.25142857142857145 / 0.056945227569073754 (Elevated). | orion_ew/config.py:121; THESIS_STATUS.md section 6 P2; A02 8.15 item 3; B01 orion_ew/config.py "Could not verify" | Low |
| 10 | hard-coded value | Config comments describe code defaults (30-day lookback, 7-day coverage); running values are 21 and 14. | orion_ew/config.py:49, 64; B01 orion_ew/config.py note 1 | Low |
| 11 | hard-coded value | F5 report text types "6,897", "1,250" and "+0.013 (+0.017, +0.009)". | orion_ew/log_fusion.py:231-232, 244; A04 10.4; B01 orion_ew/log_fusion.py note 4 | Low |
| 12 | hard-coded value | kg.md "No pattern reaches 2x lift (max 2.28)" while its own table shows one pattern with lift >= 2 (max 2.281). | orion_ew/kg_eval.py:140; A04 10.5; B01 orion_ew/kg_eval.py note 1 | Medium |
| 13 | hard-coded value | "13 extra Orion tables" (study 7 report and Tuning page heading). `EXTRA_GROUPS` has 8 groups; no source for 13. | orion_ew/tuning/root_cause.py:468; dashboard/views/tuning.py:265; orion_ew/config.py:95-106; A03 9.12 item 8; B03 dashboard/views/tuning.py table | Low |
| 14 | hard-coded value | "26 classifier configurations"; `TELEMETRY_CLASSIFIERS` has 24. | orion_ew/tuning/root_cause.py:5; orion_ew/memory.py:275-292; A03 9.12 item 8; A04 11.2 | Low |
| 15 | hard-coded value | B5 header "filled for 99.9% of tickets" (CI class) is typed. | orion_ew/duplicates.py:177; A04 10.6; B01 orion_ew/duplicates.py "Could not verify" | Low |
| 16 | hard-coded value | LSTM learning rate 3e-3, batch 1,024 and history cap 5,000 are fixed in code but reported from `LSTM_CFG`; `"layers"` and `SEQ_CAP = 200` are unused. | orion_ew/log_anomaly.py:35, 141, 146-147, 170; A04 10.2; B01 orion_ew/log_anomaly.py note 6 | Low |
| 17 | hard-coded value | `DOM` (dominant template) is a fixed template ID; if S1 renumbers templates the "removed" check removes nothing. | orion_ew/log_lstm_grid.py:39, 233; B01 orion_ew/log_lstm_grid.py note 5 | Low |
| 18 | hard-coded value | Text-only root-cause fallback (unmonitored devices) is LR `C` 3, no class weight; tuned mode B is `C` 10, balanced. Two text models answer the same question. | orion_ew/memory.py:418-421; A05 14.4; A04 11.2; B01 orion_ew/memory.py note 4; B01 orion_ew/triage.py note 4 | Medium |
| 19 | hard-coded value | Warning horizon uses a fixed AUC bar of 0.70. | orion_ew/predict.py:82; dashboard/views/performance.py:25, 63; B01 orion_ew/predict.py note 3 | Low |
| 20 | hard-coded value | Misrouted flag cut-offs `text_hw >= 0.6` and telemetry risk `>= 0.5` are not tuned and not evaluated. | orion_ew/triage.py:100; A04 11.4; B01 orion_ew/triage.py note 2 | Low |
| 21 | hard-coded value | `FLEET_ORION_DEVICES = 367_084` and `FLEET_TICKET_DEVICES = 2_781` are typed from one SQL run (2026-10-09). The training set has 4482 rows with `label_any = 1`; the S0 pull found 16,211 devices; the M5 cohort alone has 6,785 ticket devices at weight 1. | orion_ew/config.py:132-136; A05 14.3; B01 orion_ew/reports.py note 4; B01 orion_ew/fleet_new_weeks.py note 3; B04 scripts/fleet_count.sql note 2 | Medium |
| 22 | hard-coded value | T34 rows "Deployed hybrid (0.9 text + 0.1 telemetry)" and "Deployed telemetry retrieval (PCA-whitened, 10 comps)" use `HYBRID` / `ALERT_SPEC` copied from an older tuned state; neither is deployed now. See 17.1 #5. | orion_ew/retrieval_eval.py:9-10, 30-32, 93, 95; A04 11.3; B01 orion_ew/retrieval_eval.py note 1 (High) | High |
| 23 | hard-coded value | Pull window start uses tuned `C.LOOKBACK` plus a fixed `+ 2`. | orion_ew/acquire.py:169, 242; B01 orion_ew/acquire.py note 3 | Low |
| 24 | hard-coded value | Grouping threshold `CHOSEN = 0.80` was picked among 0.80-0.95 only; on the wider F8 sweep the selection F1 peaks at 0.60 (0.748 vs 0.608 at 0.80). | orion_ew/vectordb.py:467; A04 10.6; THESIS_STATUS.md line 275 | Low |
| 25 | hard-coded value | M8 text "true alerts log far more performance events" is printed whatever the numbers are; current numbers are 153 vs 143 a day (p 0.0217). | orion_ew/error_analysis.py:121-122; A04 10.7; B01 orion_ew/error_analysis.py note 2 | Low |
| 26 | hard-coded value | feedback_sim.md text "the P1 arms add 1-2" rows; the written results show 0. | orion_ew/feedback_sim.py:155-156; B01 orion_ew/feedback_sim.py note 2 | Low |
| 27 | hard-coded value | B4 reading: fixed text "the KG does not beat ..." is softer than the result (KG significantly worse for issue, p = 0.00049); "BH keeps 518 of the 1,006 factors" counts all BH survivors among 5,921, not a subset of the 1,006. | orion_ew/kg_stats.py:311-313, 326-329; B01 orion_ew/kg_stats.py notes 1-2 | Medium |
| 28 | hard-coded value | Audit sentence "Current value: `FLEET_NO_TICKET_DEVICES = ...` -> reports stay on the sample scale" is printed whatever the value. | scripts/run_audits.py:231-233; B04 scripts/run_audits.py note 2 | Low |
| 29 | hard-coded value | Research scripts print typed figures as if measured: "the hardware model is much stronger", "~2,711 incident devices", "macro-F1 0.875", "ROC-AUC ~0.75", "Class imbalance (~87/13)", "~14% coverage today", Signal A/B/C scores, "tuned" hyperparameters, "7-day SNOW pull", "SUMMARY & KEY FINDINGS", "14K incidents" / "8.8K unique devices". B05 rates the first two High (17.1 #29, #30). | experiments/label_cleaning_compare.py:124-126; experiments/overall_eda.py:208, 213-214, 221-222; experiments/algorithm_benchmark.py:323; experiments/fleet_scoring.py:144; experiments/fusion.py:230-241; experiments/predict_watchlist.py:98-100; experiments/signal_b_event_anomaly.py:245-248; pipeline/orion_eda_online.py:486-500; pipeline/orion_full_match.py:3-4, 158, 257; B05 | Medium |

### 16.2 Settings

| # | Type | What disagrees | Sources | Severity |
|---|---|---|---|---|
| 30 | setting | Trees: code default 400, tuned 400, production 2000 (`STABLE_TREES`). Tuning grids try 200 / 400; the final check scores the 400-tree model; the model card says "every setting chosen by tuning studies" next to 2000; `regenerate_results.py` writes a fixed changelog title "400 -> 2,000 trees (P12 / M0)" when no title is given. | orion_ew/config.py:149, 171-175; orion_ew/estimators.py:57-58; orion_ew/tuning/final.py:22, 31; orion_ew/model_card.py:89; scripts/regenerate_results.py:51; A05 14.5; B01 config.py notes 2-3; B01 estimators.py note 2; B01 model_card.py note 2; B02 final.py note 5; B04 regenerate_results.py note 2 | Medium |
| 31 | setting | Tuned `root_cause.mode_c.extra_groups = ["System event log"]` is never read; production mode C is fitted on the 135 core features. Study 7 chose "Base + System event log". See 17.5. | orion_ew/memory.py:403-422, 534-543; orion_ew/tuning/root_cause.py:287; A05 14.4-14.5; A03 9.12 item 3; A04 11.2; B01 orion_ew/memory.py note 1 (High) | High |
| 32 | setting | Tuned `mode_c` has no `ref_spec` (the extra-table override builds a new dict without it); `mode_b` has one. | orion_ew/tuning/root_cause.py:267-272, 287; A03 9.12 item 4; B02 orion_ew/tuning/root_cause.py note 2 | Low |
| 33 | setting | Code default `max_features` "sqrt" is dropped because the tuned params dict replaces the default dict; the effective value is the scikit-learn default. | orion_ew/config.py:149, 168; A05 14.5 | Low |
| 34 | setting | Three tier definitions are published: probability bands 0.8 / 0.6 / 0.4 on the Platt probability (rq1_tiers), the tuned "bootstrap" tiers (model card, backtest) and the product alert budgets (`ALERT_CAPACITY`). `CALIBRATION.tiers` is tuned but not used by the product. | orion_ew/reports.py:88; orion_ew/model.py:240, 282-295; orion_ew/backtest.py:117-130, 154, 260; orion_ew/config.py:116-122; A05 14.5; B01 orion_ew/reports.py note 2; B01 orion_ew/backtest.py note 4; B02 orion_ew/tuning/calibration.py note 2 | Medium |
| 35 | setting | Fleet "precision at the tier cut-offs" applies 0.8 / 0.6 / 0.4 to the raw score, not the Platt probability: rq1_fleet_precision.csv has 12 rows at "score >= 0.8" while the calibrated Critical tier has 0 devices. | orion_ew/reports.py:109-110; A02 8.15 item 4; B01 orion_ew/reports.py note 1 | Medium |
| 36 | setting | Three meanings of "known problem": product = open ticket or any ticket in the last 14 days (`RECENT_TICKET_DAYS`); backtest = device-health ticket in the last `KNOWN_DAYS = 14`; monitoring = ticket opened in the last 15 days. | orion_ew/predict.py:69-77; orion_ew/config.py:53; orion_ew/backtest.py:28, 76-77; orion_ew/monitoring.py:43-47; A02 8.15 item 8; A04 12.3; A05 13 (G7); B01 orion_ew/monitoring.py note 2 | Medium |
| 37 | setting | Frozen-model settings: artifacts/frozen/2026-09-13/tuned_params.json (2026-10-09 13:21, 1,476 bytes) is older than artifacts/tuned_params.json (2026-10-10 13:51, 1,511 bytes). B8 scores the frozen model with today's `MIN_COVERAGE` 14 while the frozen card says `min_coverage_days` 7. | orion_ew/outcomes.py:43; A05 14.5; B01 orion_ew/outcomes.py note 2 | Medium |
| 38 | setting | Unknown hardware model: dropped from the fit and scored with the prior in rq1 and the backtest; a fitted "unknown" category in frozen_eval and outcomes. | A02 8.15 item 10 | Low |
| 39 | setting | Three tie-break rules: seeded random (`evaluation._desc_order`), default quicksort `np.argsort(-s)` in model.py and calibration.py, and stable sort in `capacity_tiers`. | orion_ew/evaluation.py:257; orion_ew/model.py:65, 289; orion_ew/calibration.py:175; B01 orion_ew/evaluation.py note 2 | Medium |
| 40 | setting | Study 5 scores telemetry without the device profile; production triage uses the profile model (no effect on scores while "Text only" is chosen). | orion_ew/tuning/fusion_study.py:52; A04 11.4 | Low |
| 41 | setting | Model bundle stores `feature_cols` = `C.FEATURE_COLS` (135) but the model expects `C.MODEL_COLS` (139); the `ColumnTransformer` outputs the 4 profile columns first, not in `MODEL_COLS` order. No reader uses the key today. | orion_ew/model.py:251; orion_ew/estimators.py:171-174; B01 orion_ew/model.py note 1; B01 orion_ew/estimators.py note 1 | Low |
| 42 | setting | `ingest_extra` reads only the older uncompressed pulls, so telemetry_extra.parquet (2026-10-04) does not use the option-A extra tables pulled for every device; `run()` does not rebuild it. | orion_ew/ingest.py:361-366, 403-408; A01 3.8 item 4; B01 orion_ew/ingest.py notes 2-3 | Medium |
| 43 | setting | Two pulled tables (`network_adapter_daily_detail`, `dhcp_interface_daily_detail`, 57.2 GB billed together) and seven pulled columns are never read. | A01 3.8 item 5 | Low |

### 16.3 Numbers

| # | Type | What disagrees | Sources | Severity |
|---|---|---|---|---|
| 44 | number | Feature window: `LOOKBACK` 21 - `GAP` 3 keeps 19 calendar days (both ends kept). The model card says 21 (`window.lookback_days`) and "over 18 days"; Device 360 says "the last 4 weeks"; S3 / F5 use an 18-day window; THESIS_STATUS.md 0.3 lists "18-day window" as fixed. | orion_ew/features.py:65-68, 213-214; orion_ew/model_card.py:81; dashboard/views/device.py:111; orion_ew/log_fusion.py:43-44; THESIS_STATUS.md line 304; A01 5.8 item 5; A02 8.15 item 1; A05 14.5; B01 orion_ew/features.py note 1; B01 orion_ew/log_fusion.py note 2; B03 dashboard/views/device.py note 1 | Medium |
| 45 | number | Text-model headline: study 3 calls the unseen-template AUC 0.9871 the "real skill"; the pipeline log and decision D1 make the strict-template AUC the headline (D1: "0.972 is the headline, 0.985 shown alongside"); the card has 0.9747778657299454 (strict) and 0.9871283178967866 (unseen). | THESIS_STATUS.md line 88 (D1), line 26 (T11); A04 11.1; B02 orion_ew/tuning/text.py note 2 | Medium |
| 46 | number | Ticket counts in the index: W37 has 94,960 tickets in grouping.md / F8 and 94,967 in B5. F8 calls W40 "the latest embedded week (partial)" with 23,933 tickets; B5 has W40 with 100,723. | A04 10.6; THESIS_STATUS.md B5 issue rows (11 Oct) | Low |
| 47 | number | Tuning page "Predictor ... unseen week 0.6835" (study 2 `test_auc`) vs 0.714 unseen-week AUC on Model Performance and in the sidebar. | dashboard/views/tuning.py:58-60; B03 dashboard/views/tuning.py note 2 | Medium |
| 48 | number | B3 text "two window scores = 72 settings x 2 folds"; the grid has 36 settings x 2 scores x 2 folds. | orion_ew/log_lstm_grid.py:278; B01 orion_ew/log_lstm_grid.py note 4 | Low |
| 49 | number | Fleet "N a day": one clean control weighs about 114 fleet devices, so the fleet rows for 5 and 10 a day (and top 25 / 50 / 100) all end near 135 weighted devices; backtest A fleet gives 0.061 at both 10 and 20 a day. | orion_ew/evaluation.py:326-330; A02 8.15 item 5; B01 orion_ew/evaluation.py note 1 | Low |
| 50 | number | Budget CIs differ between files with the same point values: capacity.csv High sample 0.482937964774-0.706657422744; model_card.json `budget_tiers` High sample `ci` [0.5, 0.7146428571428568]. | A05 15.3 | Low |
| 51 | number | THESIS_STATUS.md T22: "Levels only is +0.013 better on the selection weeks (CI excludes 0)". ablation.md: +0.003 (-0.004 to +0.009), "no detectable difference". | THESIS_STATUS.md line 37; B01 orion_ew/ablation.py note 1 | Medium |
| 52 | number | L4: profile drop "0.12 when scrambled"; permutation_importance.md: 0.0711 (0.0544 to 0.0878). | THESIS_STATUS.md line 109; B01 orion_ew/importance.py note 1 | Medium |
| 53 | number | L10: network latency events "rank high in W37 but low in the other weeks"; now W37 0.0056, other folds 0.0081 and 0.0074. | THESIS_STATUS.md line 115; B01 orion_ew/importance.py note 2 | Low |
| 54 | number | L21 quotes W37 0.608, pooled 0.545 (0.522-0.568), other vs control 0.745, health vs control 0.774, linked model 0.691. m3_linkability.md: health vs other tickets 0.561 (0.523-0.598), pooled 0.518 (0.495-0.540); linked-only model 0.685 (0.652-0.718); other tickets vs clean 0.782 (0.767-0.797). | THESIS_STATUS.md line 126; A05 15.12; B01 orion_ew/linkability.py note 1 | Medium |
| 55 | number | L23 quotes model rate 0.121 / 0.156 / 0.039, "5x", "127 a day vs 4, p = 0.004", "3 of 30 misses are virtual machines". m8_error_analysis.md: hardware-model ticket rate median 0.277 vs 0.277, misses 0.0449; 153 vs 143 events a day (p 0.0217). | THESIS_STATUS.md line 128; A05 15.12; B01 orion_ew/error_analysis.py note 3 | Medium |
| 56 | number | T28 / L13 quote "+0.014 / +0.008" and W37 top-1 "0.503 vs 0.473". issue_type.md: W37 top-1 0.563 (0.509-0.615) vs 0.548 (0.494-0.600), p 0.125. | THESIS_STATUS.md lines 43, 118; A05 15.11; B01 orion_ew/issue_type.py note 1 | Medium |
| 57 | number | T34 quotes P@3 "+0.025, p = 0.009" and MRR "p = 0.19"; retrieval.md says p 0.014 and 0.179. | THESIS_STATUS.md line 49; B01 orion_ew/retrieval_eval.py note 3 | Low |
| 58 | number | F6 row quotes the hardware-model rate "0.119 / 0.072"; fleet_new_weeks.md: 0.096 / 0.071. | THESIS_STATUS.md line 332; A05 15.6; B01 orion_ew/fleet_new_weeks.py note 1 | Low |
| 59 | number | L16 and the update log quote "452 patterns (max lift 1.63)", "Spearman 0.31", "46 of 124" / "45 of 107" with lift > 1. kg.md: 455 patterns, max 2.281, Spearman 0.45, 170 of 242. | THESIS_STATUS.md lines 121, 165, 204; A05 15.9; B01 orion_ew/kg_eval.py note 2 | Medium |
| 60 | number | L18: fleet PR-AUC "fell 0.006" at 140 reviewed alerts; feedback_sim.md shows -0.0082. | THESIS_STATUS.md line 123; A04 12.4 | Low |
| 61 | number | THESIS_STATUS.md gives 100,725 and 92,000 tickets for W40 and W41; raw files have 144,225 and 95,250 lines; incidents.parquet has 100,723 and 91,088 unique tickets opened in those weeks. | THESIS_STATUS.md line 308; A01 3.8 item 2 | Low |
| 62 | number | "~6,067 GB billed in total"; the 17 option-A markers sum to 5,978.1 GB. Top-up "92.8 GB scanned" vs markers 86.9 GB. | THESIS_STATUS.md lines 269, 308; A01 3.8 item 3 | Low |

### 16.4 Descriptions (text says one thing, code or result does another)

| # | Type | What disagrees | Sources | Severity |
|---|---|---|---|---|
| 63 | description | Model card: positives are "Devices whose first ServiceNow ticket in the window is device-health". Code uses the first **device-health** ticket; 44 positives had an earlier ticket. | orion_ew/model_card.py:115; A01 5.8 item 2 | Low |
| 64 | description | Alerts page: tiers "set where precision ... reached 80% (Critical), 60% (High) and 40% (Elevated)". Since D2 tiers are daily budgets and there is no Critical tier; capacity.csv High = 0.6 sample / 0.12630783833790127 fleet. The Tuning page "Calibration & tiers" tab also presents probability cut-offs. See 17.1 #16. | dashboard/views/alerts.py:100-103; dashboard/views/tuning.py:102-104, 278-340; B03 dashboard/views/alerts.py note 1 (High); B03 dashboard/views/tuning.py note 1 | High |
| 65 | description | root_cause.md and text_eval.md say "as deployed", but for mode Cd they score the study-7 board winner (RF proximity, k 3, λ 0.4), not the production mode C (RF classifier, λ 0.2, System event log). The decision record item 7a and the significance test describe the same board winner. | orion_ew/root_cause_eval.py:57, 125-126; orion_ew/tuning/significance.py:215-217; orion_ew/tuning/final.py:113-129; A03 9.12 item 3; A04 11.2; A05 15.11; B01 orion_ew/root_cause_eval.py note 1 (High); B02 significance.py note 3; B02 final.py note 2; B02 0_TUNING_SUMMARY.txt note | High |
| 66 | description | M5 and F5 say nothing from W38-W41 reached training, but only 169 of 8,225 clean controls are unseen by the frozen model. On unseen devices the frozen model is below the fair baseline (0.657 vs 0.738, p 1.85e-05) while the headline says they tie (0.692 vs 0.682, p 0.10). See 17.5. | orion_ew/frozen_eval.py:51, 150-154; orion_ew/log_fusion.py:154-161; A05 13 (G9), 15.5; B01 orion_ew/frozen_eval.py note 1 (High); B01 orion_ew/log_fusion.py note 1 (High) | High |
| 67 | description | M8: "False alarms = highest-scored healthy devices (clean controls)". Since D11 negatives include other-ticket devices; 29 of the 50 false alarms filed a non-device-health ticket. | orion_ew/error_analysis.py:3, 38-42, 103-106, 118-119; A04 10.7; A05 15.12; B01 orion_ew/error_analysis.py note 1 (High) | High |
| 68 | description | Mode B is described as "ticket text + telemetry" (memory docstring, triage label, Triage Queue page, B6 heading); the tuned mode B is a text-only classifier and the deployed fusion is "Text only", so `fused_risk` = `text_hw`. | orion_ew/memory.py:1-11; orion_ew/triage.py:92-98, 108; dashboard/views/triage_queue.py:12-14, 47, 130; orion_ew/text_eval.py:1-8; A04 11.2, 11.4; B01 memory.py note 3; B01 triage.py note 1; B01 text_eval.py note 2; B03 triage_queue.py note 1 | Medium |
| 69 | description | memory.py docstring says the memory is attached to predicted alerts and root_cause_eval says "what alerts show"; since P3 alerts carry no root cause (`root_cause = None`). Mode C is fitted but never queried. | orion_ew/memory.py:1, 547; orion_ew/root_cause_eval.py:5; orion_ew/predict.py:113-114, 139; A04 11.2; A05 14.4; B01 memory.py note 2; B01 root_cause_eval.py note 2 | Low |
| 70 | description | M3 calls device health vs clean controls "the production target" (production uses D11) and says "95% CIs: DeLong (locked)" while `evaluation.auc_with_ci` returns a stratified bootstrap CI. Report text about first tickets is stale under D11. | orion_ew/linkability.py:9, 43, 117, 141-142; A04 10.7; B01 orion_ew/linkability.py notes 2-3 | Medium |
| 71 | description | Backtest: "No device is both trained on and scored". Only training controls are excluded; D11 other-ticket devices with reference date <= S are training negatives and can be scored in `new`. | orion_ew/backtest.py:71, 151; A02 8.15 item 6; A05 13 (G8); B01 orion_ew/backtest.py note 1 | Medium |
| 72 | description | Backtest: "train only on what was known" / "as it would have run". Clean-control choice and the D11 reference date use tickets after S; window, Extra Trees, profile, Platt, D10 and D11 were chosen on 9-10 Oct. | orion_ew/backtest.py:52; orion_ew/features.py:199; orion_ew/config.py:165-195; A02 8.15 item 7; B01 orion_ew/backtest.py notes 2-3 | Medium |
| 73 | description | S3 and S4 docstrings describe the interim target (device health vs other-ticket devices); the runs used D11. | orion_ew/log_fusion.py:13-14; orion_ew/kg_impact.py:15-17; A04 10.4, 10.5; B01 log_fusion.py note 3; B01 kg_impact.py note 6 | Low |
| 74 | description | labels.py docstring: text model "tuned in experiments/signal_a_monthly_tuning.py (5,344 combinations)". Production uses study 3 (264 combinations). See 17.1 #39. | orion_ew/labels.py:4-6; A01 4.8 item 1; A04 11.1; B05 orion_ew/labels.py note 1 (High) | High |
| 75 | description | `build_training_set` docstring: "Positives: devices with a ticket (ref = first ticket). Negatives: clean controls." Under D11 negatives include other-ticket devices and positives are referenced at the first device-health ticket. | orion_ew/features.py:181; A01 5.8 item 1 | Low |
| 76 | description | `LABEL_END` comment says "SNOW W38-W39 are missing"; they are now pulled. The cap is kept on purpose; only the reason is out of date. | orion_ew/config.py:54-55; A01 5.8 item 8 | Low |
| 77 | description | F6 text says the hardware-model rate is "fitted on the current training set", but the table also lists the frozen-time rate. | A02 8.15 item 9 | Low |
| 78 | description | 6_final_summary.txt and 0_TUNING_SUMMARY.txt should be identical copies but differ in item 4 (KG chosen "on the untouched week" vs "on the development weeks"); 0_TUNING_SUMMARY.txt has file time 2026-10-11 16:59 but "Generated: 2026-10-10 13:51:44". | orion_ew/tuning/final.py:108, 160-161; A03 9.12 item 1; B02 final.py note 3 | Medium |
| 79 | description | Decision record item 8: Platt has the "lowest development Brier of 8 methods". In 8_calibration_results.json beta (0.06510285785333797), cv_isotonic (0.06511257569007024), logit (0.06516583368228715) and isotonic (0.06517889640388148) are lower than platt (0.06523447613260502); Platt won by the 1% tie rule. | orion_ew/tuning/final.py:152-159; orion_ew/tuning/calibration.py:90-91; A03 9.12 item 2; B02 final.py note 1 | Medium |
| 80 | description | 9_onset_summary.txt main table: base 0.7244 > onset 0.7240; appended study-11 block: base 0.6537 < onset 0.6575 (different rows, although significance.py promises "the SAME development rows"). | orion_ew/tuning/onset.py:45; orion_ew/tuning/significance.py:3-4, 264-283; A03 9.12 item 5; B02 significance.py note 1 | Low |
| 81 | description | `tied` is a string for 5_fusion and a boolean elsewhere in 11_significance_results.json; `if x["tied"]` is true for the string "False". No wrong output in this run. | orion_ew/tuning/significance.py:199-201; orion_ew/tuning/final.py:147; A03 9.12 item 6; B02 significance.py note 2 | Low |
| 82 | description | Two different "previous" references: 8_calibration_summary.txt (cut-off 0.738, 64%, 33 flagged; tuned model) and 6_final_summary.txt (0.560, 61%, 31; old Random Forest 30 d / 7 d). | orion_ew/tuning/calibration.py:108; orion_ew/tuning/final.py:20-23, 57; A03 9.12 item 9 | Low |
| 83 | description | 4_kg_summary.txt "KG AUC" column is the locked-week `kg_auc` (winner 0.5946465856792756); the tie-break is `dev_kg_auc` (0.5460978442330382), not printed. | orion_ew/tuning/kg.py:134; A03 9.12 item 10 | Low |
| 84 | description | 0_TUNING_SUMMARY.txt calls the KG "best of 36 settings" with no baseline caveat; the winner is below both development baselines (issue 0.5392433653303219 vs 0.568746470920384; fix 0.3284188034188034 vs 0.41959706959706955). See 17.1 #13. | orion_ew/tuning/kg.py:134-139; A03 9.12 item 11; B02 orion_ew/tuning/kg.py note 1 (High) | High |
| 85 | description | Progress labels "[tune 1/6]" ... "[tune 7/7]"; there are 11 studies; run_tuning.py docstring lists 8. | orion_ew/tuning/windows.py:15; predictor.py:16; text.py:25; kg.py:105; fusion_study.py:112; root_cause.py:220; run_tuning.py:4-5; A03 9.12 item 12 | Low |
| 86 | description | B02 puts windows.py `LOOKBACKS` / `MIN_COVERAGES` at lines 9-10; they are at lines 10-11. | A03 9.12 item 14 | Low |
| 87 | description | F7 says it picks "different pattern issues where possible"; all three examples share the same pattern. | A04 10.5 | Low |
| 88 | description | B1 reading: "for Critical events no fusion beats the log score alone"; the Markov weighted rank average is +0.003 above Markov alone (p = 8.2e-08). | A04 10.3 | Low |
| 89 | description | The B5 report points to outputs/labelling/group_check_50.csv for the hand check; that file (9 Oct) holds S5 text-only W37 groups at 0.80, not B5 groups. | orion_ew/duplicates.py:208-210; orion_ew/vectordb.py:384-395; B01 orion_ew/duplicates.py note 3 | Medium |
| 90 | description | B8 divides W41 merged triage steps by 7 days, but W41 is partial. | A04 10.7 | Low |
| 91 | description | Study 7 protocol "Memory = earlier incidents, queries = later incidents"; on the development folds the W35 queries use W36 as memory. | orion_ew/tuning/root_cause.py:232-238; A04 11.2 | Low |
| 92 | description | Triage Queue subtitle "Assigned · In progress · Pending"; the queue also takes New and On Hold. | dashboard/views/triage_queue.py; orion_ew/config.py:65; A04 11.4 | Low |
| 93 | description | shap_agreement.md "70 alerted devices (Elevated or High)"; `shapley.run` keeps every non-Normal row, so the 70 are 10 High + 40 Elevated + 20 Known problem. | orion_ew/shapley.py:72-74, 145; A04 12.2; B01 orion_ew/shapley.py note 1 | Low |
| 94 | description | Shapley docstring: values add up "exactly"; each permutation uses its own background row; the report shows a residual of 1.2e-02. | orion_ew/shapley.py:7-8, 37, 48; A04 12.2; B01 orion_ew/shapley.py note 2 | Low |
| 95 | description | Monitoring report: "The deployed model was trained on these weeks"; the scored days (2026-09-19 to 2026-10-09) are after `LABEL_END`, and the calibration block scores the evaluation model's W37 export, not the deployed model. | orion_ew/monitoring.py:193-195; A04 12.3; B01 orion_ew/monitoring.py note 1 | Medium |
| 96 | description | Dashboard says the likely issue comes "from Knowledge Graph patterns" and the alerts' "Usual fix" / Knowledge Graph callout suggest the KG fix; `likely_issue` / `likely_fix` come from the disk rule (P3). | dashboard/views/overview.py:74; dashboard/views/alerts.py:63, 90, 102; dashboard/views/knowledge.py:193-196; B03 overview.py note 1; B03 alerts.py note 2; B03 knowledge.py note 2 | Medium |
| 97 | description | "Top pattern lift" (2.3x) is taken over all 455 patterns while the page defaults to replicating patterns. | dashboard/views/knowledge.py:36; B03 knowledge.py note 1 | Low |
| 98 | description | "Pending for retrain" counts Confirmed and False alarm verdicts; only confirmed verdicts are trained on. | dashboard/views/feedback_loop.py:21, 25; B03 feedback_loop.py note 1 | Low |
| 99 | description | README says `--from predict` will "score the fleet, add new tickets to the vector index, rebuild the triage queue"; it also runs later steps. | README.md:39; run_pipeline.py:23-24; B04 run_pipeline.py note 2 | Low |
| 100 | description | freeze_model text: "training positives are capped at the last telemetry day"; since S0 labels are capped by `LABEL_END`. | scripts/freeze_model.py:55-56; B04 freeze_model.py note 2 | Low |
| 101 | description | Review pack heading "Limitations L1-L30"; `limitations()` copies every L row (THESIS_STATUS.md now has L1-L34). | scripts/build_review_pack.py:27-44, 139-140, 150; B04 build_review_pack.py note 4 | Low |
| 102 | description | Rating-sheet guide says results "feed the field-precision number on the Feedback page and the thesis"; no reader found. | scripts/make_rating_sheet.py; B04 make_rating_sheet.py note 2 | Low |
| 103 | description | export_clean_repo docstring says the scan covers the salt file and hostnames; `PATTERNS` has neither, nor BigQuery names, absolute paths or user IDs. See 17.1 #23. | scripts/export_clean_repo.py:6-7, 23-26; B04 export_clean_repo.py note 1 (High) | High |
| 104 | description | orion_full_match docstring / banner say "all 17 tables"; in the saved output 13 of 17 views returned errors and only 4 hold data. | pipeline/orion_full_match.py:90-108, 123-127; data/orion_match_results.json; B05 note 1 (High) | High |
| 105 | description | docs/ARCHITECTURE_PLAN.txt calls a keyword count "provably misclassified" and "confirmed misclassifications (ground truth)"; it is an unchecked heuristic. | pipeline/snow_eda.py:506-550; docs/ARCHITECTURE_PLAN.txt:19, 249, 266; B05 note 1 (High) | High |
| 106 | description | API docstring: "hostnames and serial numbers never leave the API"; `/device` and `/groups/open` return raw ticket titles and numbers. See 17.5. | orion_ew/api.py:9-10, 136-140, 180; A04 12.5; B01 orion_ew/api.py note 1 (High) | High |
| 107 | description | frozen_eval "Scores averaged over 3 seeds": the Extra Trees seed is fixed at import; only the target-encoder seed changes. | orion_ew/frozen_eval.py:132, 136; orion_ew/estimators.py:25, 56, 139; B01 frozen_eval.py note 2 | Low |
| 108 | description | acquire.py "twin" of ingest: SQL takes `MAX` per (host, day); ingest keeps the last non-null row. | orion_ew/acquire.py:31, 62-131; orion_ew/ingest.py:80-112; B01 acquire.py note 2 | Low |
| 109 | description | Triage "soft" category = anything not in `HW_CATEGORIES`, including an empty category; docstring says "software/access category". | orion_ew/triage.py:99; B01 triage.py note 3 | Low |
| 110 | description | The name "P(hardware root cause)" counts "Restart / power cycle", "Disk cleanup" and "Driver / patch update" as hardware. | orion_ew/labels.py:88-89; B01 labels.py note 4 | Low |
| 111 | description | Replication is defined slightly differently in kg_examples (unseen factors dropped) and kg_impact (lift_B > 1 among factors seen on B). | orion_ew/kg_examples.py:52-53; orion_ew/kg_impact.py:155; B01 kg_examples.py note 3 | Low |
| 112 | description | L33 compares the model only with random (0.9% / 4.6%); the hardware-model baseline covers more tickets than the frozen model at both budgets (0.018 vs 0.009; 0.037 vs 0.023). | THESIS_STATUS.md line 139; outcomes.md; A05 15.12; B01 orion_ew/outcomes.py note 4 | Medium |
| 113 | description | B3 finished (artifacts/eval/b3_lstm_grid.json, 2026-10-11 20:48) but the tracker says "Running" (line 319) and "B3 grid running" (line 277); L25 says "The LSTM was never tuned" (line 130); s2_log_anomaly.md F4d still says "Grid tried: none" above the B3a section. See 17.5. | THESIS_STATUS.md lines 130, 277, 319; outputs/thesis/results/s2_log_anomaly.md line 195; A05 15.7; B01 log_anomaly.py note 7; B01 log_lstm_grid.py notes 2-3 | Medium |
| 114 | description | Tracker rows whose status is out of date: T06 "Skipped" (line 21) but B7 built the demo (line 323); T11 "Your decision" (line 26) but D1 is decided (line 88); issue row M8 scope "Your call (D10)" (line 244) but D10 is decided (line 97); issue row S1 data "Open" (line 247) but S1 ran on S0 with controls (line 308); P7 waits on the D7 review (line 223) but D7 is "skip" (line 94). | THESIS_STATUS.md lines 21, 26, 88, 94, 97, 223, 244, 247, 308, 323 | Low |

### 16.5 Totals (rows 1-114)

| Type | High | Medium | Low | Total |
|---|---:|---:|---:|---:|
| hard-coded value | 1 | 11 | 17 | 29 |
| setting | 1 | 7 | 6 | 14 |
| number | 0 | 9 | 10 | 19 |
| description | 10 | 11 | 31 | 52 |
| **Total** | **12** | **38** | **64** | **114** |

Plus 16.6: 6 confirmed stale result-file rows (14 files) and 22 rows where the
writing code is newer than the result (not confirmed stale).

### 16.6 Result files older than the model or code they describe

Reference: artifacts/model.joblib 2026-10-10 14:01, artifacts/tuned_params.json
2026-10-10 13:51, artifacts/training_set.parquet 2026-10-10 13:54 (`stat`,
2026-10-11). "Code" = the module that writes the file (grep of the file name).
**yes** = older than the data / model / settings it describes; **possible** =
only the writing code is newer (content change not checked); **no** = newer
than every input.

| File (outputs/thesis/results/ unless stated) | Modified | Describes | Newer input | Stale? |
|---|---|---|---|---|
| retrieval.md, retrieval.csv, retrieval_paired.csv | 2026-10-09 15:00 | T34 retrieval, "deployed" methods | tuned_params.json 2026-10-10 13:51; orion_ew/retrieval_eval.py 2026-10-10 15:31; artifacts/ticket_meta.parquet 2026-10-11 18:46 | **yes** (A04 11.3; B01 retrieval_eval.py note 2, High) |
| vectordb_retrieval.csv | 2026-10-09 21:19 | S5 retrieval MRR | artifacts/ticket_embeddings.npy 2026-10-11 18:41; ticket_meta.parquet 18:46; orion_ew/vectordb.py 2026-10-11 18:46 | **yes** (A05 15.1; B01 vectordb.py note 4) |
| grouping.md, grouping.csv | 2026-10-09 21:20 | S5 grouping, embeddings vs TF-IDF decision | same as above | **yes** |
| d10_d11_negatives.md, .json | 2026-10-10 10:08 | D10 / D11 study | tuned_params.json 13:51; training_set.parquet 13:54; model.joblib 14:01; experiments/d10_d11_study.py 2026-10-10 15:31 | **yes** (A01 5.8 item 7; A04 10.7; B05 d10_d11 note 1) |
| outputs/thesis/checks/calibration_fit.md, text_split.md, weekday_check.md, sampling.md | 2026-10-09 12:11-13:29 | audits T08-T11 | S0 data, D10 / D11, retune and model of 2026-10-10 | **yes** (A05 13.3; B04 run_audits.py note 1) |
| outputs/tuning/run.log, run_root_cause.log | 2026-10-04 20:29 / 19:03 | older tuning runs (30 d / 14 d best window; 204 configs per C mode) | 10 Oct study results 13:33-13:51 | **yes** (A03 9.12 item 7) |
| s1_log_templates.md | 2026-10-10 08:56 | S1 templates (no model) | orion_ew/logs.py 2026-10-10 15:31 (artifacts/log_events.parquet 08:56, same time) | possible |
| s3_fusion.md | 2026-10-10 14:12 | S3 RQ2 | orion_ew/log_fusion.py 2026-10-11 16:38 | possible (B01 log_fusion.py "Could not verify") |
| stability.md / .csv (14:12); lead_time.*, learning_curve.* (14:15) | 2026-10-10 | T19, T21, T26 | orion_ew/reports.py 2026-10-10 15:31; orion_ew/evaluation.py 2026-10-11 18:29 | possible |
| backtest.* | 2026-10-10 14:13 | T20 backtests | orion_ew/backtest.py 2026-10-10 15:31; evaluation.py 2026-10-11 18:29 | possible (A02 8.16; B01 backtest.py "Could not verify") |
| s4_implicated_factors.csv | 2026-10-10 14:14 | S4 factors | orion_ew/kg_impact.py 2026-10-11 17:50 (s4_kg_impact.md itself 17:50) | possible |
| ablation.* | 2026-10-10 14:19 | T22 | orion_ew/ablation.py 2026-10-10 15:31 | possible |
| issue_type.* | 2026-10-10 14:19 | T28 | orion_ew/issue_type.py 2026-10-10 15:31 | possible |
| kg_nodes.csv, kg_edges.csv, kg_replication.csv | 2026-10-10 14:21 | KG evaluation; kg_replication.csv is read by production (config.py:35) | orion_ew/kg_eval.py 2026-10-11 17:50 (kg.md 17:50) | possible |
| root_cause.* | 2026-10-10 14:21 | T33 | orion_ew/root_cause_eval.py 2026-10-10 15:31 | possible |
| shap_agreement.*, shap_signals.csv | 2026-10-10 14:21 | T24 | orion_ew/shapley.py 2026-10-11 18:19 | possible |
| m1_beyond_device_type.md | 2026-10-10 14:23 | M1 | orion_ew/beyond_type.py 2026-10-10 15:31 | possible |
| m3_linkability.md | 2026-10-10 14:24 | M3 | orion_ew/linkability.py 2026-10-10 15:31 | possible |
| m8_error_analysis.md | 2026-10-10 14:25 | M8 | orion_ew/error_analysis.py 2026-10-10 15:31 | possible |
| feedback_sim.* | 2026-10-10 14:27 | T38 | orion_ew/feedback_sim.py 2026-10-10 15:31 | possible |
| permutation_importance.* | 2026-10-10 15:08 | T23 | orion_ew/importance.py 2026-10-10 15:31 | possible |
| artifacts/model_card.json, outputs/thesis/model_card.md | 2026-10-10 15:08 | model card | orion_ew/model_card.py 2026-10-10 15:31; orion_ew/config.py 2026-10-11 18:10; rq1_core.json 2026-10-11 17:21 (same AUC, A05 15.2) | possible |
| outputs/monitoring/* (7 files) | 2026-10-10 14:35 | T36 monitoring | orion_ew/monitoring.py 2026-10-11 18:10; evaluation.py 18:29 | possible |
| grouping_threshold.md / .csv | 2026-10-11 16:50 | F8 | ticket_embeddings.npy 18:41; ticket_meta.parquet 18:46; vectordb.py 18:46 | possible (index grew: 94,960 -> 94,967 W37 tickets, row 46) |
| rq1_core.*, capacity.*, rq1_*.csv | 2026-10-11 17:21 | headline RQ1, budgets | evaluation.py 2026-10-11 18:29; config.py 18:10 | possible |
| m5_frozen_new_weeks.md (17:23), fleet_new_weeks.* (17:24) | 2026-10-11 | M5, F6 | evaluation.py 2026-10-11 18:29 | possible |
| text_eval.md, text_eval_errors.csv | 2026-10-11 18:06 | B6 | config.py 2026-10-11 18:10 | possible |
| outputs/tuning/*_results.json, *_summary.txt | 2026-10-10 13:33-13:51 | studies 1-11 | calibration.py, common.py, onset.py, predictor.py, profile.py, significance.py, run_tuning.py 2026-10-10 15:31; final.py 2026-10-11 16:58 | possible (A03 9.12 item 13) |
| outputs/tuning/0_TUNING_SUMMARY.txt | 2026-10-11 16:59 | decision record | edited after the 2026-10-10 13:51 run (row 78) | edited, not regenerated |
| artifacts/frozen/2026-09-13/* | 2026-10-09 13:02-20:05 | frozen model for M5 | newer tuned_params.json | no (frozen on purpose) |
| b1_anomaly_fusion.md (18:41), grouping_duplicates.* (18:47-18:48), outcomes* (18:48), b4 / kg.md / s4_kg_impact.md (17:50), s4_kg_examples (16:44), s3_fusion_prospective.md (16:41), s2_log_anomaly.md and s2_b3_sections.md (20:48) | 2026-10-11 | B1, B5, B8, B4, F7, F5, S2 + B3 | none newer than the writing module | no |

## 17. Known bugs, TODOs and open questions

### 17.1 High review notes (Part B)

Part B has 59 "| High |" notes (B01 13, B02 2, B03 2, B04 7, B05 35; grep,
2026-10-11). Two pairs describe the same issue and are merged (rows 8 and 17),
so 57 rows. The suggested fix is one line from this report; B notes give no fix
column unless quoted.

| # | Where (file:line) | Issue | Impact | Suggested fix | Source |
|---|---|---|---|---|---|
| 1 | orion_ew/labels.py:30-31, 111-117 | Broad keywords plus the tie rule label tickets as device-health (e.g. `\bpower\b` matches "Power BI"; a tie goes to Boot / Power). | Wrong training positives. | Tighten the patterns, send ties to a non-device-health class, check against gold labels. | B01 labels.py note 1 |
| 2 | orion_ew/memory.py:403-422, 534-543 | Tuned `mode_c.extra_groups` is never read; mode C runs on core features only. | Deployed mode C is not the study-7 choice; study-7 accuracy does not describe it. | Build `x_c` with the extra groups, or drop the key and re-select on core features. | B01 memory.py note 1; 16 row 31 |
| 3 | orion_ew/error_analysis.py:3, 38-42, 103-106, 118-119 | "False alarms = clean controls" is wrong since D11 (29 of 50 filed another ticket). | M8 reading describes mostly ticket-filing devices. | Split negatives by `other_ticket`. | B01 error_analysis.py note 1; 16 row 67 |
| 4 | orion_ew/root_cause_eval.py:57, 125-126 | Mode Cd test uses the board winner, not the deployed mode C. | The top-1 p 0.025 is not about the deployed method. | Evaluate the `tuned_params.json` mode C, or relabel the row. | B01 root_cause_eval.py note 1; 16 row 65 |
| 5 | orion_ew/retrieval_eval.py:9-10, 30-31, 93, 95 | "Deployed" rows use hard-coded older configs (`HYBRID`, `ALERT_SPEC`). | T34 "deployed" numbers describe nothing deployed. | Read the configs from `tuned_params.json` or rename the rows. | B01 retrieval_eval.py note 1; 16 row 22 |
| 6 | outputs/thesis/results/retrieval.md (2026-10-09 15:00) | Results predate the top-up, retune and model (678 / 194 queries vs 799 / 303 tickets in root_cause.md); not in regenerate_results. | T34 numbers describe old data; a regenerate does not refresh them. | Add T34 to regenerate / freeze and rerun. | B01 retrieval_eval.py note 2; 16.6 |
| 7 | orion_ew/frozen_eval.py:51, 150-154 | Only 169 of 8,225 clean controls are unseen by the frozen model; on unseen devices the frozen model is below the fair baseline (0.657 vs 0.738, p 1.85e-05). | M5 headline "tie" overstates the frozen model. | Put the unseen-device result in the headline and reading guide. | B01 frozen_eval.py note 1; 16 row 66; 17.5 |
| 8 | scripts/freeze_results.py:59; orion_ew/log_anomaly.py:285-310; orion_ew/log_lstm_grid.py:320-322 | The freeze step reruns `log_anomaly.run()` and `write_md` rewrites s2_log_anomaly.md without the B3 sections; there is no B3 step. | A freeze silently drops B3 and refits the 10 Oct scores F4 used. | Add a B3 step after S2, or let `write_md` keep the marker section. | B01 log_anomaly.py note 1; B01 log_lstm_grid.py note 1 (merged); 17.5 |
| 9 | orion_ew/log_fusion.py:154-161; orion_ew/frozen_eval.py:51-54 | F5 trains on all labelled log-host rows; the W38-W41 clean controls are the same pool at new dates. | F5 absolute AUCs (0.745 / 0.765) are optimistic; the paired gain less so. | Report an unseen-device subset. | B01 log_fusion.py note 1 |
| 10 | orion_ew/kg_impact.py:203 | `chains` writes the first 4 characters of real hostnames into s4_kg_impact.md. | Privacy (prefixes can encode site / store). | Use `anonymise.key` as kg_examples does. | B01 kg_impact.py note 1; 17.5 |
| 11 | orion_ew/vectordb.py:141-143, 158-168 | A crash between `np.save(EMB)` and `meta.to_parquet(META)` leaves more vectors than metadata; nothing checks `len(EMB) == len(META)`. | Vectors can silently belong to the wrong ticket. | Assert equal lengths; write both via temp file + rename. | B01 vectordb.py note 1 |
| 12 | orion_ew/api.py:136-140, 180 | `/device` and `/groups/open` return raw ticket titles and numbers. | Privacy; docstring promise (lines 9-10) does not hold. | Mask titles (as `text_eval.safe_text`) and hash numbers. | B01 api.py note 1; 16 row 106; 17.5 |
| 13 | orion_ew/tuning/kg.py:134-139 | No adoption rule against the baseline; the chosen KG is below the majority baseline on development folds (issue 0.539 vs 0.569, fix 0.328 vs 0.420). | KG setting adopted without evidence; record says "best of 36". | Add a baseline gate; state the caveat in the record. | B02 kg.py note 1; 16 row 84 |
| 14 | orion_ew/tuning/root_cause.py:286-287, 344-359 | The extra-table winner (644 rows, dev 0.1924) replaces the board winner (999 rows, dev 0.2281) without a same-rows comparison. | Production mode C may be weaker than the study's best. | Compare both on the same rows before replacing. | B02 root_cause.py note 1 |
| 15 | dashboard/common.py:169-271 | Cached loaders name the mtime argument `_m`; Streamlit does not hash it. | A pipeline run leaves stale numbers on screen until "Reload data" or restart. | Rename `_m` to `m` (B03 suggestion). | B03 common.py note 1 |
| 16 | dashboard/views/alerts.py:100-103 | Method text says tiers are 80 / 60 / 40% precision cut-offs with a Critical tier. | Users read wrong tier meaning and numbers. | Describe daily budgets with capacity.csv precision. | B03 alerts.py note 1; 16 row 64 |
| 17 | scripts/pull_snow_weeks.py:22, 42; pipeline/snow_orion_bulk_analysis.py:30, 113 | TLS checks off (`verify=False`) with auth headers; warning silenced for the whole process (the script imports the module). | Credentials readable by a man in the middle. | Turn verification on (company CA bundle). | B04 pull_snow_weeks.py note 1; B05 snow_orion_bulk_analysis.py note 1 (merged); A01 3.8 item 7 |
| 18 | scripts/freeze_model.py:34-37, 67 | The guard checks only the folder for the current last telemetry date (now 9 Oct). | A rerun creates artifacts/frozen/2026-10-09/ and overwrites outputs/thesis/FROZEN_MODEL.md, the only record of the M5 model. | Refuse if FROZEN_MODEL.md exists unless `--force`. | B04 freeze_model.py note 1 |
| 19 | scripts/freeze_results.py:170, 176; scripts/regenerate_results.py:80-90 | Step 1 always exits 0; a failed report keeps its old file, which is copied to results_final/ as "regenerate ok". | Stale results frozen silently. | Exit non-zero on any report error and stop the freeze. | B04 freeze_results.py note 1 |
| 20 | scripts/sample_for_labelling.py:138-140, 182 | No overwrite guard; a rerun draws a different 400 and a new gold_key.csv. | Entered human labels lost or mismatched. | Refuse to overwrite unless `--force`. | B04 sample_for_labelling.py note 1 |
| 21 | scripts/misrouted_review.py:112, 67-68 | No argument means `export`, which overwrites the review sheet and key. | Half-done review lost or mismatched. | Require an explicit subcommand and a guard. | B04 misrouted_review.py note 1 |
| 22 | scripts/make_demo_data.py:237-239 | `shutil.rmtree(<out>/data/monthly_pull)` without a check. | `--out .` would delete the real S0 pull (~6,067 GB billed). | Refuse unless the folder is under demo/ or has a demo marker. | B04 make_demo_data.py note 1 |
| 23 | scripts/export_clean_repo.py:23-26 | Scan misses the salt file, hostnames, BigQuery names, absolute paths and user IDs. | Identifiers leak in a "clean" export. | Add those patterns. | B04 export_clean_repo.py note 1; 16 row 103 |
| 24 | experiments/build_temporal_features.py:98-99, 144-181 | Overlapping weekly pulls double-count (host, day); controls come from one pull. | "Data density" fingerprint in research features. | Do not quote these results (fixed in orion_ew/ingest.py). | B05 note 1 |
| 25 | experiments/build_temporal_features.py:55-60 | Range bucket "1-4" read as 1 and -4. | Wrong feature values. | Do not quote (fixed in `ingest.parse_value`). | B05 note 2 |
| 26 | experiments/control_sanity_check.py:60-61 | Inherits rows 24-25. | "COUNT only" flag likely measures duplication. | As rows 24-25. | B05 |
| 27 | experiments/fleet_scoring.py:79-84, 88-89 | Every scored device was a training row. | Not out-of-sample; "early-warning catches" claim invalid. | Label the report in-sample. | B05 |
| 28 | experiments/fusion.py:178-180 | `orient` uses test labels before the split. | Small leak into test AUC. | Orient on training rows only. | B05 |
| 29 | experiments/label_cleaning_compare.py:124-126 | Conclusion text is fixed. | Read as a measured result. | Compute it or remove it. | B05; 16 row 29 |
| 30 | experiments/overall_eda.py:208, 213-214, 221-222 | "~2,711", "macro-F1 0.875", "ROC-AUC ~0.75" typed. | Quoted as results. | Remove; point to outputs/thesis/results. | B05; 16 row 29 |
| 31 | experiments/predict_watchlist.py:6-7, 81-87 | Says scores are "honest" but inherits rows 24-25. | Inflated AUC and precision@K. | Fix the docstring; do not quote. | B05 |
| 32 | experiments/predict_will_file_tuning.py:169, 208 | Winner chosen by test AUC. | Optimistic test AUC. | Select on CV. | B05 note 1 |
| 33 | experiments/predict_will_file_tuning.py:30, 58-64 | Input built with rows 24-25; `n` features carry the fingerprint. | Inflated results. | Do not use. | B05 note 2 |
| 34 | experiments/predict_will_file.py:41-48 vs 82 | Positives rounded to 4 decimals, controls full precision. | Processing fingerprint; AUC not valid. | Do not use. | B05 note 1 |
| 35 | experiments/predict_will_file.py:152-154 | ">= 0.70 ... justifies the Predict stage" verdict fires on the leaked AUC. | outputs/predict/predict_will_file_report.txt misused as evidence. | Remove the verdict. | B05 note 2 |
| 36 | experiments/pull_incident_events.py:27-28, 47 | One fixed window for all devices, incl. days after the ticket. | Signal B scores are not early warning. | Cut each window at ticket date - `GAP`. | B05 |
| 37 | experiments/pull_metric_data.py:29-30, 62-73 | Aggregates cover days after the ticket. | Signal C can see the incident. | As row 36. | B05 |
| 38 | experiments/pull_monthly_orion.py:40-59 vs 102 | `SELECT *` despite the "cheap" comment; no dry run or byte cap. | Full scans of unpartitioned views. | Dry run + `maximum_bytes_billed`; select columns. | B05 |
| 39 | orion_ew/labels.py:4-6 | Docstring cites "5,344 combinations" tuning for the live model. | Wrong citation in the thesis. | Point to study 3. | B05; A01 4.8 item 1; A04 11.1; 16 row 74 |
| 40 | experiments/signal_b_event_anomaly.py:84-100 | Whole-window counts (2026-05-25 to 2026-08-28). | ROC-AUC measures "had an incident", not early warning. | As row 36. | B05 |
| 41 | experiments/signal_b_tuning.py:35, 112 | Same counts as row 40. | Same. | As row 36. | B05 |
| 42 | experiments/signal_c_tuning.py:86-100 | Whole-window features. | Same. | As row 36. | B05 |
| 43 | experiments/time_validation.py:90, 94, 32 | Positives from overlapping pulls, negatives from one pull, `n` as a feature; verdict quoted in docs/old/PROJECT_EXPLAINED_2026-10-09.md line 95. | Inflated AUCs; "genuine forecast" can fire. | Do not quote. | B05 |
| 44 | pipeline/snow_eda.py:506-550; docs/ARCHITECTURE_PLAN.txt:19, 249, 266 | Keyword count called "provably misclassified" / ground truth. | Taken as a verified label set. | Relabel as a heuristic. | B05; 16 row 105 |
| 45 | pipeline/snow_orion_bulk_analysis.py:199-257, 391-442 | BigQuery queries without dry run or byte cap; 3 look-ups without `load_date`. | Uncontrolled cost. | Dry run + cap (as orion_ew/acquire.py:estimate). | B05 note 2 |
| 46 | pipeline/snow_orion_bulk_analysis.py:49-50, 279-288, 583, 648 | Device state from the newest row of a window up to 3 days after the ticket. | Post-fix state used as evidence. | End windows `GAP` days before the ticket. | B05 note 3 |
| 47 | pipeline/snow_orion_deep_report.py:69-166 | Six enrichment queries return nothing (all 50 tickets empty); stale column names; errors become `[]`. | Report sections empty. | Update column names; surface errors. | B05 note 1 |
| 48 | pipeline/snow_orion_deep_report.py:611-614 | "Issue likely software/config/user-level" appears 44 times for 121 tickets, partly from missing data. | Misread as a measured software share. | Say "no data" when enrichment is empty. | B05 note 2 |
| 49 | pipeline/snow_orion_deep_report.py:37-38, 58-66 | Window up to 3 days after the ticket. | Not leak-safe. | As row 46. | B05 note 3 |
| 50 | pipeline/snow_orion_deep_report.py:171-199, 773-776 | Six queries per ticket, no dry run or cap. | Cost. | As row 45. | B05 note 4 |
| 51 | pipeline/orion_eda_online.py:17, 25-27, 50-484 | 42 queries per run, no dry run or cap. | Cost. | As row 45. | B05 |
| 52 | pipeline/orion_full_match.py:90-108, 123-127 | 13 of 17 column lists are stale ("400 Unrecognized name"); only 4 views hold data. | "All 17 tables" is false. | Update the column lists. | B05 note 1; 16 row 104 |
| 53 | pipeline/orion_full_match.py:24-25, 34-39, 113-115 | Window runs to 3 days after the ticket, newest rows first. | Post-fix state. | As row 46. | B05 note 2 |
| 54 | pipeline/orion_full_match.py:167-182, 220 | One window per device from the earliest ticket. | Later tickets get the first ticket's evidence. | One window per ticket. | B05 note 3 |
| 55 | pipeline/orion_full_match.py:42-85, 240-247 | Look-ups without a date filter for 8,815 devices; no dry run or cap. | Cost. | As row 45. | B05 note 4 |
| 56 | pipeline/orion_resolution_match.py:94-104 | "Supported" needs any matching event (network 532 of 587, app_crash 438 of 544). | Base-rate effect, not validation. | Compare with devices without that fix. | B05 note 1 |
| 57 | pipeline/orion_resolution_match.py:70-84, 86-92 | Verdicts from a window tied to the earliest ticket; uptime <= 3 days is common (median 2.0 days). | Wrong verdicts for later tickets. | Per-ticket windows and a base-rate check. | B05 note 2 |

### 17.2 Medium review notes (Part B), most important by theme

Part B has 368 "| Medium |" notes: B01 150, B02 33, B03 15, B04 37, B05 133
(grep). Items already in section 16 are not repeated. B05's 133 are research
code (experiments/, pipeline/); its main themes are whole-window leaks, BigQuery
queries without dry run or byte cap (e.g. experiments/pull_clean_controls.py:76-120,
experiments/pull_incident_events.py:43-58, experiments/pull_metric_data.py:112-116,
experiments/pull_temporal_controls.py:68-87) and typed text (16 row 29).

| # | Theme | Where (file:line) | Issue (short) | Source |
|---|---|---|---|---|
| 1 | Leak / time | orion_ew/features.py:198-199 | Control exclusion uses tickets after `LABEL_END`. | B01 features.py note 3; A05 13 (G2) |
| 2 | Leak / time | orion_ew/labels.py:171-186, 193-200; orion_ew/ingest.py:221-224 | Text model trained on tickets up to 2026-10-10 (after `LABEL_END`). | B01 labels.py note 2; B01 ingest.py note 1; A01 4.8 item 4 |
| 3 | Leak / time | orion_ew/tuning/text.py:26-31; orion_ew/tuning/fusion_study.py:43, 115-120 | No week split; the locked week is in the tuning pool (studies 3 and 5). | B02 text.py note 1; B02 fusion_study.py note 2; A05 13 (G1) |
| 4 | Leak / time | orion_ew/tuning/fusion_study.py:150-152 | Study 5 writes artifacts/fusion.joblib even with `--no-apply` / `--only fusion`. | B02 fusion_study.py note 1; B04 run_tuning.py note 2 |
| 5 | Leak / time | orion_ew/memory.py:441-459 | `explain` has no "fixed before" guard for references. | B01 memory.py note 5; A05 13 (G6) |
| 6 | Leak / time | orion_ew/features.py:168-176 | Profile attributes from the latest detail row, possibly after the fix. | B01 features.py note 4 |
| 7 | Leak / time | orion_ew/log_anomaly.py:289-290; orion_ew/log_fusion.py:43-44; orion_ew/log_lstm_grid.py:44 | Vocabulary / template columns / training events include test days (label-free). | B01 log_anomaly.py note 2; log_fusion.py note 2; log_lstm_grid.py note 6; A04 10.2, 10.4 |
| 8 | Statistics | orion_ew/tuning/common.py:53-57; orion_ew/tuning/significance.py:34-60 | Two folds; CIs ignore week-to-week variance. | B02 common.py note 2; B02 significance.py note 4 |
| 9 | Statistics | orion_ew/evaluation.py:126-157 | Bootstrap ignores correlation (week, site, model); CIs likely too narrow. | B01 evaluation.py note 3 |
| 10 | Statistics | orion_ew/reports.py:95-105; orion_ew/ablation.py:87-88; orion_ew/beyond_type.py:94 | Pooled AUCs mix raw scores of different models. | B01 reports.py note 3; ablation.py note 2; beyond_type.py note 2 |
| 11 | Statistics | orion_ew/calibration.py:226, 229, 123-130 | "Validated" tier precision is in-sample; calibrator from fold models applied to the full model. | B01 calibration.py notes 1-2; A05 13 (G4) |
| 12 | Statistics | orion_ew/beyond_type.py:128-133 | "Real signal beyond device type" verdict from a pooled CI that includes the selection weeks. | B01 beyond_type.py note 1 |
| 13 | Statistics | orion_ew/tuning/final.py:57-58; orion_ew/tuning/windows.py:21-31 | Previous vs tuned (and windows) scored on different device sets. | B02 final.py note 4; B02 windows.py note 1 |
| 14 | Statistics | orion_ew/tuning/fusion_study.py:97, 107 | SE treats 25 overlapping folds as independent. | B02 fusion_study.py note 3 |
| 15 | Statistics | orion_ew/outcomes.py:186-189 | Alert precision is right-censored at the end of the ticket data. | B01 outcomes.py note 3 |
| 16 | Product | orion_ew/predict.py:69-77, 97-98 | Ticket status from the SNOW snapshot with no freshness check. | B01 predict.py note 1; A05 13 (G7) |
| 17 | Product | orion_ew/predict.py:58-59 | Six metrics with negative importance can never be shown as drivers. | B01 predict.py note 2; B01 shapley.py note 4 |
| 18 | Product | orion_ew/monitoring.py:157; orion_ew/evaluation.py:611-613 | Staleness alarm only for "device*" sources; PSI forced to 0.0 for zero-heavy counts. | B01 monitoring.py note 3; B01 evaluation.py note 4 |
| 19 | Product | run_pipeline.py:60; orion_ew/shapley.py:27, 102-111, 167 | Routine pipeline runs overwrite thesis result files (rq1_core, shap_agreement). | B04 run_pipeline.py note 1; B01 shapley.py note 3 |
| 20 | Product | orion_ew/kg_eval.py:92; orion_ew/graph.py:226 | Production alert filtering reads a thesis CSV (kg_replication.csv). | B01 kg_eval.py note 3; A05 14.2 |
| 21 | Product | orion_ew/vectordb.py:141, 176-182 | 514 MB embeddings file rewritten in place (not atomic); collection rebuilt when counts differ. | B01 vectordb.py notes 2-3 |
| 22 | Product | orion_ew/api.py:191-198 | No auth, TLS or rate limit; `--host 0.0.0.0` exposes all data. | B01 api.py note 2 |
| 23 | Product | dashboard/views/feedback_loop.py:55-65 | Retrain runs inside the web request, no timeout or lock. | B03 feedback_loop.py note 2 |
| 24 | Product | orion_ew/outcomes.py:33-34; orion_ew/kg_impact.py:47-48 | Caches reused whenever present (no date or settings check). | B01 outcomes.py note 1; B01 kg_impact.py note 4 |
| 25 | Data | orion_ew/ingest.py:93-98, 154-155, 175-180 | Last non-null row wins (not MAX); count metrics 0.0 when the source had no row. | B01 ingest.py notes 4-5 |
| 26 | Data | orion_ew/logs.py:108, 117, 136-138 | No de-duplication in option-A mode; `day` = `load_date`, not event date. | B01 logs.py notes 1-2 |
| 27 | Privacy | orion_ew/anonymise.py:18-21 | Missing salt file is silently recreated; every published key changes. | B01 anonymise.py note 1 |
| 28 | Privacy | orion_ew/graph.py:109, 272-274; orion_ew/memory.py:524-528; orion_ew/predict.py:125, 158-162; dashboard/views/device.py:28-31, 36-56, 176-195 | Raw incident numbers and hosts reach the dashboard and artifacts. | B01 graph.py note 4; memory.py note 6; predict.py note 4; B03 device.py note 2 |
| 29 | Privacy | scripts/hooks/pre-commit:11-12, 19-20, 28-34, 59 | Check fails open; no rules for BigQuery names, paths, user IDs; misses hosts with `-`, `_`, `.`. | B04 pre-commit notes 1-3 |
| 30 | Privacy | scripts/build_review_pack.py:5, 47-62, 76, 98-108; scripts/sample_for_labelling.py:74-81; orion_ew/text_eval.py:42-48 | Masking covers only known identifiers or is frequency-based; personal names can remain. | B04 build_review_pack.py notes 1-2; B04 sample_for_labelling.py note 2; B01 text_eval.py note 3 |
| 31 | Ops | scripts/pull_option_a.py:295-304 | `--approved` bills without comparing to the approved budget; each dry run overwrites the approved plan file. | B04 pull_option_a.py notes 1-2 |
| 32 | Ops | scripts/pull_snow_weeks.py:38 | `"date_filter": "Last 60 days"` sent with every request; older weeks may return fewer tickets. | B04 pull_snow_weeks.py note 2 |

### 17.3 TODO / FIXME comments

`grep -rnI -E "TODO|FIXME|XXX|HACK"` over orion_ew/, dashboard/, scripts/,
experiments/, pipeline/, run_pipeline.py and run_tuning.py (2026-10-11): **0
matches**.

### 17.4 Open items in THESIS_STATUS.md

"Out of date" = the row still reads open, but another row or a file shows it is
done or decided.

| # | Item | Tracker rows | Status | Evidence |
|---|---|---|---|---|
| 1 | Gold labels (400 + 100 double), label-quality report, gold-label reruns, publication approval | T29 (line 44), T30 (45), T31 (46), D6 (93), P11 (227), M10 (316) | Open (human) | "Waiting on you"; B04 sample_for_labelling.py "Could not verify" (filled columns not inspected) |
| 2 | M8 error sheet hand check (130 rows) | M8 (line 315) | Open (human) | outputs/labelling/m8_error_review.csv |
| 3 | Hand check of 50 duplicate groups | B5 (line 321), L34 (138) | Open (human) | No result (NOT FOUND, A04 10.6); file holds S5 groups, not B5 (16 row 89) |
| 4 | B6: 30 error cases need a human check | B6 (line 322) | Open (human) | text_eval_errors.csv |
| 5 | Fleet count for W38-W41 (4.13 GB dry run) | F6 (line 332) | Open: "not run, waiting for your OK" | fleet_new_weeks.json uses the 27 Jul - 13 Sep count |
| 6 | Rolling retrain simulation | B-S (line 325) | Open: "not done ... ask if wanted" | - |
| 7 | Final freeze | F2-prep (line 329) | Open: "Built 11 Oct, not run" | results_final/ absent (B04 freeze_results.py "Could not verify"); 17.1 rows 8 and 19 must be fixed first |
| 8 | Grouping threshold below 0.80 | issue row F8 (line 275) | Open, "your call" | 16 row 24 |
| 9 | Budget ranks monitored devices, not the 367k fleet | issue row P2 (line 243) | Open | - |
| 10 | Misrouted flag redesign | P7 (line 223), T32 (47) | Out of date: waits on the D7 review, but D7 = "skip" (line 94) | 16 row 114 |
| 11 | Daily run script | T37 (line 52), P10 (226) | Skipped / "Your call" | - |
| 12 | LightGBM / XGBoost | T25 (line 40) | Blocked; D5 = skip (line 92) | - |
| 13 | Pinned environment | T02 (line 17) | Skipped | requirements.txt asks for `scikit-learn>=1.5` (A02 8.16) |
| 14 | Seed name and run metadata | T03 (line 18), ground rule 5 (78) | Skipped | `RANDOM_STATE = 42` (config.py:48) |
| 15 | Raw-data manifest | T04 (line 19) | Skipped | - |
| 16 | Tests and CI, leak-rule tests | T05 (20), T07 (22), ground rule 4 (77), T09 / T12 gaps (24, 27) | Skipped | No tests/ folder |
| 17 | Demo | T06 (line 21) | Out of date: "Skipped", but B7 built the demo (line 323) | 16 row 114 |
| 18 | Anonymisation of thesis outputs | T41 (line 56) | Deferred | 17.5 items 4-5 |
| 19 | Figures | T42 (line 57) | Deferred | - |
| 20 | Tables | T43 (line 58) | Deferred | - |
| 21 | `run_thesis.py` + RESULTS.json | T44 (line 59), definition of done (80) | Deferred / not started | - |
| 22 | Data report | T45 (line 60) | Deferred | - |
| 23 | Decision record | T46 (line 61) | Deferred | - |
| 24 | README + reproducibility | T47 (line 62) | Deferred | - |
| 25 | CI and baseline for every number in older reports | ground rule 3 (line 76) | Open | section 15 rows marked "CI: NOT FOUND"; 18.2 item 18 |
| 26 | Old tier table in docs/PROJECT_EXPLAINED.md | 0.3 (line 304) | Open ("except") | - |
| 27 | B3 / LSTM status | B3 (line 319), issue row F4 (277), L25 (130) | Out of date: reads "Running" / "Open"; results exist | 17.5 item 3 |
| 28 | Issue rows still "Your call" / "Open" after decisions | M8 scope (line 244), S1 data (247); T11 (26) | Out of date | 16 row 114 |

28 items: 24 open and 4 out of date (rows 10, 17, 27, 28; they cover 6 tracker
entries: P7 / T32, T06, B3 / F4 / L25, M8 scope, S1 data, T11).

### 17.5 Specific items

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Capacity tie-break (F6) | **Closed** in the shared code by B2. `evaluation._desc_order` (orion_ew/evaluation.py:257) is used at lines 267, 303 and 327 (P@k, fleet precision, capacity). rq1_core and capacity were regenerated; "no reported number moved". Remaining: model.py:65 and calibration.py:175 still sort with `np.argsort(-s)` (16 row 39). evaluation.py (2026-10-11 18:29) is newer than rq1_core / capacity (17:21). | THESIS_STATUS.md line 274 (F6 tie-break issue row); B01 evaluation.py note 2 |
| 2 | M5 baseline | **Closed** for the headline by B2: fair frozen-time hardware-model rate 0.682 (0.666-0.696) vs frozen model 0.692 (0.676-0.706) vs clean controls, p 0.101; vs everyone 0.656 vs 0.653, p 0.60 (tracker). **Open** for the reading: only 169 of 8,225 M5 clean controls are unseen by the frozen model; on unseen devices (1181 / 169) the frozen model scores 0.657 (0.616-0.700) vs the frozen-time baseline 0.738 (0.702-0.778), p 1.85e-05; the reading guide does not mention it. | m5_frozen_new_weeks.md; THESIS_STATUS.md lines 273, 318; A05 15.5; B01 frozen_eval.py note 1 (High) |
| 3 | B3 LSTM grid | **Finished**, not adopted (gains 0.0022672106256250713 and 0.0018712719392961485 < +0.02). Tracker still says "Running" (line 319) and "B3 grid running" (line 277); L25 "The LSTM was never tuned" (line 130); s2_log_anomaly.md F4d "Grid tried: none" (line 195). scripts/freeze_results.py has no B3 step and its S2 step (line 59) rewrites s2_log_anomaly.md without the B3 sections. | artifacts/eval/b3_lstm_grid.json and s2_b3_sections.md (2026-10-11 20:48); grep of scripts/freeze_results.py (only `orion_ew.log_anomaly`, lines 7, 59); A05 15.7; B01 notes (17.1 row 8) |
| 4 | Hostname prefixes in s4_kg_impact.md | **Open** (privacy). `kg_impact.chains` writes `host[:4]` (orion_ew/kg_impact.py:203) into the "Examples" of s4_kg_impact.md (2026-10-11 17:50; 5 example lines per B01, not copied here). F7 uses salted hashes. | A04 10.5; B01 kg_impact.py note 1 (High) |
| 5 | API returns raw ticket titles | **Open** (privacy). `/device` and `/groups/open` return raw `short_description` and ticket numbers (orion_ew/api.py:136-140, 180); the docstring (lines 9-10) promises hostnames and serials never leave the API, which holds, but titles are free text. | A04 12.5; B01 api.py note 1 (High) |
| 6 | Mode C `extra_groups` never read | **Open**. Set by orion_ew/tuning/root_cause.py:287 (`"extra_groups": fs_summary["adopt"]`); grep of orion_ew/*.py finds no reader; memory.py fits mode C on `x_c` = core telemetry features (memory.py:56, 406, 415-418). Mode C is also not shown on alerts (P3). | A05 14.4; A03 9.12 item 3; A04 11.2; B01 memory.py note 1 (High); B02 root_cause.py note 1 (High) |

### 17.6 Counts

| Item | Count |
|---|---:|
| High notes in Part B / rows listed (after merging 2 pairs) | 59 / 57 |
| Medium notes in Part B / rows listed in 17.2 | 368 / 32 |
| TODO / FIXME / XXX / HACK comments | 0 |
| Open THESIS_STATUS.md items (17.4) | 28 (24 open, 4 out of date) |

## 18. Could not verify

Read-only rules meant that no pipeline, study, dashboard, API, BigQuery query or
data scan was run. Items below are what the parts could not confirm from code
or result files. Duplicates are merged; the raising parts are listed.

### 18.1 Could not confirm

| # | Group | Item | Raised by |
|---|---|---|---|
| 1 | Environment | Which Python runs the pipeline (the project .venv has no scikit-learn; system python3 has 1.5.2), so library defaults and the effective Extra Trees `max_features` are assumed. | A01 5.9; A02 8.16; B01 orion_ew/estimators.py |
| 2 | Environment | Whether lightgbm / xgboost were installed when study 2 last ran (`MISSING_FAMILIES` is set at import). | B01 orion_ew/estimators.py |
| 3 | Environment | Whether `tabulate` is installed for the results; which `python3` git uses for the pre-commit hook. | B01 orion_ew/evaluation.py; B04 scripts/hooks/pre-commit |
| 4 | Data / pulls | Which option-A tables were billed 0.0 GB because of the BigQuery cache. | A01 3.9 |
| 5 | Data / pulls | Whether all 669,597 unique tickets had `opened_at` before `dropna`. | A01 3.9 |
| 6 | Data / pulls | The causes of the tracker vs file gaps for W40 / W41 ticket counts and GB billed (16 rows 61-62). | A01 3.8 items 2-3 |
| 7 | Data / pulls | How often a (host, day) has several rows with different values; how often a system event repeats over `load_date`; whether the S0 pull used `--message`. | B01 orion_ew/ingest.py, orion_ew/logs.py |
| 8 | Data / pulls | Whether data/bq/control_hosts.json was built by `acquire` or copied from experiments/pull_temporal_controls.py. | B01 orion_ew/acquire.py |
| 9 | Data / pulls | `load_date` column type; that the views are unpartitioned; how the SNOW endpoint combines `date_filter` with `filter`. | B04 scripts/pull_option_a.py, scripts/pull_snow_weeks.py |
| 10 | Data / pulls | Whether a SNOW `description` can be edited after the ticket opens (later text in the text model / mode B). | A04 sections 11-12; B01 orion_ew/memory.py |
| 11 | Data / pulls | Whether the 116,494 triage tickets are still open in ServiceNow. | A04 sections 11-12 |
| 12 | Data / pulls | The fleet_count.sql result itself; why `FLEET_TICKET_DEVICES` (2,781) is below the 4482 ticket devices in training; whether the fleet count includes VMs; the fleet size for W38-W41 (dry run only). | B01 orion_ew/reports.py; B04 scripts/fleet_count.sql; A04 10.7 |
| 13 | Data / pulls | Whether artifacts/devices.parquet has one row per host. | B01 orion_ew/graph.py |
| 14 | Data / pulls | Qdrant point count after the upserts (also NOT FOUND, 18.2 item 10); whether local Qdrant blocks a second process; client memory. | A04 10.6; B01 orion_ew/vectordb.py, orion_ew/api.py |
| 15 | Data / pulls | Whether the W38-W39 SNOW gap named in config.py still exists. Answered since: the weeks are pulled (A01 5.8 item 8). | B01 orion_ew/predict.py |
| 16 | Provenance | The exact code behind the 10 Oct tuning results (profile.py, significance.py untracked; 7 files changed later); whether one `run_tuning.py` call made them and a pipeline rerun followed. | A03 9.13 |
| 17 | Provenance | Who edited outputs/tuning/0_TUNING_SUMMARY.txt on 2026-10-11 and what else changed. | A03 9.13; B02 orion_ew/tuning/final.py |
| 18 | Provenance | What changed in orion_ew/backtest.py between 14:13 and 15:31 on 10 Oct; whether backtest.md matches the current code. | A02 8.16; B01 orion_ew/backtest.py |
| 19 | Provenance | What changed in orion_ew/kg_impact.py on 2026-10-11 17:50; whether `C.LOOKBACK` was 21 at the S4 run. | B01 orion_ew/kg_impact.py |
| 20 | Provenance | Whether artifacts/log_anomaly_scores.parquet (10 Oct) and s3_fusion.md come from the current code; whether log_events.parquet is the same run as s1_log_templates.md. | B01 orion_ew/log_anomaly.py, orion_ew/log_fusion.py; A04 10.1 |
| 21 | Provenance | Whether artifacts/model_card.json was written by the current model.py and outputs/thesis/model_card.md rendered from the current card. | B01 orion_ew/model.py, orion_ew/model_card.py |
| 22 | Provenance | Whether artifacts/frozen/2026-09-13/ came from the current freeze_model.py; whether artifacts/pre_s0/training_set.parquet is exactly the frozen model's training set; whether results_pre_s0/ came from the frozen model. | B04 scripts/freeze_model.py; B01 orion_ew/frozen_eval.py, orion_ew/fleet_new_weeks.py |
| 23 | Provenance | That the B3 run finished without errors (only outputs and the absence of a process checked); json and md from the same run (same time 20:48). | B01 orion_ew/log_lstm_grid.py |
| 24 | Provenance | Whether the cached B8 daily scores used `MIN_COVERAGE` 14 (the cache stores no settings). | B01 orion_ew/outcomes.py |
| 25 | Provenance | The settings and data snapshot behind the D10 / D11 study counts (967 / 3,668 / 8,593). | A01 5.8 item 7, 5.9 |
| 26 | Typed figures | Not traced to a result file: "about 98%" Kernel-Power 41; "about 97%" StorDiag 507; "6,897 ticket devices"; "99.9%" CI class; "13 extra Orion tables"; "135" in detector names; "814 of 74,652", "about 0.60 (M1)", "about 0.68 / 0.57 (M3)", "about 0.55 (T20)" in the model card; numbers in config.py comments (lines 121, 127-128, 169-170). | B01 log_anomaly.py, log_lstm_grid.py, duplicates.py, model_card.py, config.py; A04 10.3, 10.4, 10.6; B02 root_cause.py |
| 27 | Typed figures | Dashboard static claims: the "Validation history" callout; rule texts "needs +0.02 and a win every week", "within 1% = tie", "one-standard-error rule"; the five model-card `limitations` strings; the cause of 0.6835 vs 0.714 (inferred, not recomputed). | B03 dashboard/views/performance.py, dashboard/views/tuning.py |
| 28 | Analyses not run | How many D11 other-ticket training devices are scored per backtest and how much they lift AUC; the size of the ticket-device overlap effect on fleet numbers. | A02 8.16; B01 orion_ew/backtest.py |
| 29 | Analyses not run | How many M8 false alarms are clean controls vs other-ticket devices. Partly answered: 29 of 50 filed a non-device-health ticket (B01). | A04 10.7 |
| 30 | Analyses not run | Whether the adopted mode C beats the mode Cd board winner on the same cases; significance for the production mode C (also NOT FOUND, 18.2 item 16); how production builds "System event log" features (answered: it does not, 17.5 item 6). | A03 9.13; A04 sections 11-12; B02 orion_ew/tuning/root_cause.py; B01 orion_ew/root_cause_eval.py |
| 31 | Analyses not run | Locked-week device and positive counts for the two study-6 configurations (also NOT FOUND, 18.2 item 9). | A03 9.13 |
| 32 | Analyses not run | Fitted Platt coefficients of the deployed model; how many of 200 resamples reached 0.80 for Critical. | B01 orion_ew/calibration.py |
| 33 | Analyses not run | Test-week devices with a hardware model unseen in training; the size of the sampling distortion in graph rates. | B01 orion_ew/baselines.py, orion_ew/graph.py |
| 34 | Analyses not run | Whether the 518 BH survivors lie inside the 1,006 S4 factors; W38-W41 positives with an earlier device-health ticket beyond the 69 "seen"; templates seen only in test days; overlap of F5 training negatives with cohort controls; why the hardware-model-rate medians are equal in M8. | B01 kg_stats.py, frozen_eval.py, log_anomaly.py, log_fusion.py, error_analysis.py |
| 35 | Analyses not run | Evaluation internals: any call with `bootstrap_ci(stratified=False)`; whether `pr_auc_with_ci` resamples weights with rows; fixed seeds of `auc_with_ci`; whether `mcnemar_test` is exact; every training row has an OOF / W37 prediction. | B01 evaluation.py, fleet_new_weeks.py, metric_anomaly.py, kg_stats.py |
| 36 | Analyses not run | Feedback: whether rows ever existed (artifacts/feedback.jsonl absent); whether `feedback.usable` applies `LABEL_END`; the practical effect of the feedback design. | A01 5.9; B01 features.py, feedback.py, memory.py |
| 37 | Analyses not run | Why artifacts/run_log.json has no `vectordb` step; per-step run times (not opened). | A01 5.9; B04 run_pipeline.py |
| 38 | Human files | Whether any gold columns in gold_sample_400.csv are already filled; rows and tier sizes in the engineer rating sheet. | B04 scripts/sample_for_labelling.py, scripts/make_rating_sheet.py |
| 39 | Live behaviour | Dashboard and API not started (stale-cache effect, memory, latency, Qdrant `similar()`); full demo run; a real clean export; whether `python -m orion_ew.<module>` exits non-zero on errors; current audit results on S0 data; keys in the model bundle `tiers`. | A04 sections 11-12; B03 dashboard/common.py; B04 make_demo_data.py, export_clean_repo.py, freeze_results.py, run_audits.py |
| 40 | Privacy | Whether included reports quote personal names in free text; whether alert `drivers` / `symptoms` contain device or user names. | B04 scripts/build_review_pack.py; B01 orion_ew/api.py |
| 41 | Code not read in that part | `text_hardware_proba` callers after `LABEL_END`; whether `build_cases` includes W38-W41; `RC.method_scores` inputs; `CAL.cutoffs` 4th argument; `calibration_report` binning; `profile_codes` mapping and de-duplication; `TelemetryStore` VM exclusion; `backtest.population` `c2`; how text_eval picks `best`; `MEM.TextCosine` settings; cause of 678 vs 799 queries; profile column order in `M.fit`; graph.py matching of kg_replication.csv and `MIN_PATTERN_SUPPORT`; salt secrecy of `A.key`; example counts excluding the device; S0 `first_seen` meaning; files read by `kg_examples.population` / `kg_impact.edges`; `retrieval_eval.per_query` metrics; daily scoring window match; `G.Explainer.load` needs kg_edges.parquet; study seeds; whether M3's clean-control choice is stated to readers; source of the tracker "+0.013"; identical models for importance; fusion.joblib `cv_auc`; `telemetry_risk >= 0.5` count. | B01 (labels, predict, triage, fusion, shapley, monitoring, backtest, issue_type, retrieval_eval, log_fusion, kg_eval, kg_examples, vectordb, outcomes, linkability, ablation, importance sections); B04 freeze_model.py, run_tuning.py |

Resolved since the part was written (not counted): B3 grid winner, adoption and
dominant-event results (A04 10.2, "not yet produced") now exist (15.7); the tier
mix of the 70 Shapley devices (B01 shapley.py) is 10 High + 40 Elevated + 20
Known problem (A04 12.2); whether `feature_matrix` keeps the end day (B01
memory.py) is answered by A02 (window = `LOOKBACK - GAP + 1` days).

### 18.2 NOT FOUND

| # | Group | Item | Where raised |
|---|---|---|---|
| 1 | Data | "Tickets pulled" for W35, W36, W37 (the tracker gives only W38-W41). | A01 counts-per-week table |
| 2 | Data | Any reader of `network_adapter_daily_detail` and `dhcp_interface_daily_detail` in orion_ew/ or dashboard/. | A01 table of pulled tables |
| 3 | Cost | BigQuery cost of the older pulls (`orion_week_2026-W35..W37`, `controls/`) and of the research pull scripts (only "earlier budget" in docs/PROJECT_EXPLAINED.md section 3.3). | A01 3.9; B05 pull-script tables |
| 4 | Data | Date window of the older control pull; fixed dates in research pull scripts (computed from run date / tickets). | A01 pull table; B05 pull-script tables |
| 5 | Runtime | Runtimes of tuning studies 1, 4, 5, 6 and totals of studies 2, 3 for the 10 Oct run; total tuning runtime. | A03 9.0 and study sections; B04 run_tuning.py |
| 6 | Runtime | Per-step pipeline run times (not opened), full regeneration time (log overwritten), freeze time (never run). | B04 run_pipeline.py, regenerate_results.py, freeze_results.py |
| 7 | Result | The run behind "retrain-noise SD 0.005 -> 0.002" (P12). | A02 P12 section, 8.16 |
| 8 | Result | Source for `SMOOTH = 20` (orion_ew/baselines.py:15): no study or result file. | A02 8.13, 8.16 |
| 9 | Result | Locked-week device / positive counts of the two study-6 configurations (computed, not saved). | A03 study 6 |
| 10 | Result | Current number of Qdrant points. | A04 10.6 |
| 11 | Result | Result of the hand check of 50 groups (outputs/labelling/group_check_50.csv). | A04 10.6 |
| 12 | Result | Strict-template macro-F1 and a CI for the strict-template AUC of the text model. | A04 11.1, sections 11-12 |
| 13 | Result | outputs/thesis/results/misrouted.md; precision of the misrouted flag. | A04 11.4, sections 11-12 |
| 14 | Result | Reference quality under the production rule "same cause as the top answer". | A04 11.3, sections 11-12 |
| 15 | Result | Live field precision (artifacts/feedback.jsonl does not exist). | A04 12.4; B03 dashboard/common.py, dashboard/views/device.py, dashboard/views/feedback_loop.py |
| 16 | Result | Significance tests (CIs, McNemar) for the production mode C. | A04 sections 11-12 |
| 17 | Result | A source for "13" extra Orion tables on the Tuning page. | B03 dashboard/views/tuning.py |
| 18 | CI | No interval in the result file for: Platt Brier / ECE (rq1_core.json); backtest baselines; frozen model W37 0.768 and M5 PR-AUCs; s3_fusion.md PR-AUCs; why-chain reach 96%; kg.md Spearman 0.45; grouping.md W37 recall / purity; text-model AUCs (only in the stale text_split.md); M8 medians; D10 / D11 study AUCs. | A05 15.2, 15.4, 15.5, 15.8, 15.9, 15.10, 15.11, 15.12 |
| 19 | Result | Class-balance counts printed by experiments/profile_labels.py (not saved). | B05 experiments/profile_labels.py note 3 |

Resolved since raised (not counted): "B3 results: NOT FOUND" (A04 10.2) - the
files now exist (artifacts/eval/b3_lstm_grid.json, s2_b3_sections.md, 2026-10-11
20:48).

Totals: 41 could-not-verify items (18.1) and 19 NOT FOUND items (18.2; item 18
groups 10 missing CIs).


