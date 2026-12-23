# A04 - Research analyses, ticket side and product (sections 10-12)

Built from the code and the result files (read-only, 2026-10-11). Paths are relative to the repository root.

## 10. Research analyses

This section covers the research studies behind RQ1 (log anomaly detection), RQ2 (log + metric fusion), RQ3
(knowledge graph) and the vector DB. Each part gives the method, the inputs, the settings, the exact results (copied
from `outputs/thesis/results/`), the source files and what could not be verified. Reference dates for staleness checks:
`artifacts/model.joblib` 2026-10-10 14:01, `artifacts/tuned_params.json` 2026-10-10 13:51.

### 10.1 RQ1 S1 - Log templates (Drain3)

**Method.** Raw Windows event-log rows are turned into a small set of event templates. Variable parts of each
message (GUIDs, device paths, hex codes, numbers) are masked, then Drain3 groups the masked messages into templates.
One Drain3 miner is run per event type (source + event ID), over unique messages only. Event-detail rows (Orion's own
categories such as "App Crash") have no message, so each category becomes one token `ED:<category>`.
Finally, repeats of the same template on the same device and day are stored as one "run" with a count `n`.

**Inputs.**

| Input | Where read | Code |
|---|---|---|
| Orion system-event table (Windows events: source, event ID, level, message) | S0 pull `data/monthly_pull/option_a/orion_week_*/` when complete, else the older ticket-device pulls `data/monthly_pull/orion_week_*/` (exact repeats dropped) | `orion_ew/logs.py:sources` (lines 57-61), `read_all` (lines 121-139) |
| Orion event-detail table (category + start time) | same folders | `orion_ew/logs.py:_read` (lines 82-118) |

**Filters.** Only `Critical`, `Error` and `Warning` system events with a source are kept (`LEVELS`, line 36;
`_read`, lines 94-97). Event-detail rows need a category and a valid start time (lines 101-104); they get level
`Event`. Rows without a valid load date are dropped (lines 114-117).

**Masking** - `orion_ew/logs.py` (lines 38-41 and `mask`, lines 64-67), verbatim:

```python
MASKS = [(re.compile(r"\{?[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\}?"), "<GUID>"),
         (re.compile(r"\b(?:[A-Z]+\\)+\S+"), "<DEVPATH>"),
         (re.compile(r"0x[0-9A-Fa-f]+"), "<HEX>"),
         (re.compile(r"\b\d+(?:[.:]\d+)*\b"), "<NUM>")]

def mask(msg):
    for rx, tok in MASKS:
        msg = rx.sub(tok, msg)
    return " ".join(msg.split())
```

**Templating** - `orion_ew/logs.py:mine` (lines 146-147 and 152-168), verbatim:

```python
    cfg = TemplateMinerConfig()
    cfg.drain_sim_th, cfg.drain_depth, cfg.profiling_enabled = 0.5, 4, False
    ...
    for t in np.unique(p_typ):
        tname = names["typ"][t]
        src, eid = tname.split("|", 1)
        idx = np.flatnonzero(p_typ == t)
        if src == "EventDetails":
            tmpl_of_pair[idx] = text_id = f"ED:{eid}"
            text[text_id] = eid
            continue
        msgs = [masked.setdefault(m, mask(names["msg"][m])) for m in p_msg[idx]]
        miner = TemplateMiner(config=cfg)
        for m in dict.fromkeys(msgs):
            miner.add_log_message(m)
        for i, m in zip(idx, msgs):
            c = miner.match(m)
            tid = f"{src}:{eid}:{c.cluster_id if c else 0}"
            tmpl_of_pair[i] = tid
            text[tid] = c.get_template() if c else m
```

Runs are built in `orion_ew/logs.py:collapse_runs` (lines 179-187): events sorted by device and time; a new run
starts when device, day or template changes.

**Settings.**

| Setting | Code default | Tuned | Production |
|---|---|---|---|
| Levels kept | Critical, Error, Warning | not tuned | same |
| Drain3 similarity threshold | 0.5 | not tuned | 0.5 |
| Drain3 tree depth | 4 | not tuned | 4 |
| Miner scope | one miner per event type, unique masked messages | - | same |
| Parse workers | `min(6, cpu count)` (`read_all`, line 127) | - | - |

**Results** (`outputs/thesis/results/s1_log_templates.md`).

| Measure | Value |
|---|---|
| Critical / Error / Warning events | 131,696,725 |
| Event-detail events | 55,693,177 |
| Devices | 16,078 |
| Period | 27 Jul - 09 Oct 2026 |
| Distinct raw messages | 39,469 |
| After masking | 1,637 |
| Templates | 140, over 19 event types |
| Event-detail categories | 11 |
| Stored runs (same template, device and day) | 37,024,977 |
| Coverage | 5,969 ticket devices and 9,802 of 9,919 clean controls have at least one event |

Largest event types:

| source | event ID | events | templates | max devices |
|---|---|---:|---:|---:|
| Microsoft-Windows-StorDiag | 507 | 126,339,580 | 1 | 1,674 |
| Microsoft-Windows-Kernel-PnP | 219 | 1,352,625 | 11 | 8,077 |
| Microsoft-Windows-WindowsUpdateClient | 20 | 1,246,236 | 61 | 8,054 |
| Microsoft-Windows-Kernel-Processor-Power | 37 | 699,873 | 3 | 1,663 |
| Microsoft-Windows-StorDiag | 505 | 485,325 | 1 | 328 |
| Microsoft-Windows-WHEA-Logger | 17 | 483,284 | 8 | 778 |
| Microsoft-Windows-Kernel-Power | 41 | 59,471 | 4 | 6,936 |

**The dominant event.** `Microsoft-Windows-StorDiag:507:1` ("Completing a failed non-ReadWrite SCSI SRB request",
level Error) has 126,339,580 events on 1,674 devices. Computed from the S1 file: 95.9% of the 131,696,725
Critical / Error / Warning events, or 67.4% of all 187,389,902 events (including event details).

Largest event-detail categories: `Process Network Latency` 43,218,933 events (15,437 devices), `App Crash`
4,296,844 (14,753), `Memory` 3,007,870 (5,309), `WiFi Signal` 2,208,746 (7,541), `Network Outage` 1,107,832 (14,405).

**Observations from the code and the result.**

- The `<DEVPATH>` mask only matches path parts in upper case (`[A-Z]+\\`). Mixed-case driver paths stay in the text:
  the second-largest template is "The driver \Driver\WUDFRd failed to <*> <*> <*> <*> <*>".
- Templates depend on the message language. The same event gets separate templates in English, Spanish, French and
  Chinese (for example Kernel-Power 41:1 English vs 41:3 Spanish; Windows Update 20:1 vs 20:4).
- The S1 device count (16,078) is all devices with events. Later steps use `logs.log_hosts()` (lines 48-54), which
  removes virtual machines when `EXCLUDE_VIRTUAL` is on, so S2 reports 15,070 devices.

**Source files.** `orion_ew/logs.py`; `outputs/thesis/results/s1_log_templates.md` (modified 2026-10-10 08:56,
older than `model.joblib` and `tuned_params.json`; S1 does not use the model).

**Could not verify.**

- The text "about 21 event types" (S1 docstring line 3 and `write_md`, lines 253-254) is hard-coded. The data show
  19 event types.
- Whether the current `artifacts/log_events.parquet` (2026-10-10 08:56) is the same run as the S1 file: the dates
  match, but no run id links them.

### 10.2 RQ1 S2 - Log anomaly detection, F4 and B3

**Method.** The unit is a **device-day** (device *h*, day *d*). Each device-day gets anomaly scores from the device's
S1 events in the 7 days *d-6 .. d*. All anomaly models are unsupervised: they are fitted without labels, on the fit
period only. The scores are then checked against two labels on later test days.

**Population.** Every device in `logs.log_hosts()` (S0 log devices, VMs excluded) times every day, also devices with
no events (no events = a quiet, normal state) - `orion_ew/log_anomaly.py:device_days` (lines 71-75).

**Scores** (`orion_ew/log_anomaly.py:score_split`, lines 263-282; `per_event_scores`, lines 164-180).

| Score | Input | Settings |
|---|---|---|
| PCA reconstruction error | log1p template-count vector over the 7-day window (counts include run length `n`), standardised on fit days | `n_components = min(10, templates - 1)`, seed 42 |
| Isolation Forest | same | 300 trees, seed 42 |
| Local Outlier Factor | same | 35 neighbours, novelty mode, fitted on a random 20,000 fit device-days |
| Markov chain surprise | event sequence per device, consecutive repeats of a template dropped (`collapse`, lines 65-68) | first order, add-one smoothing, start state; mean `-log P(next | previous)` over the window |
| LSTM next-event surprise | same sequence | mean `-log P(true next)` over the window |
| LSTM share outside top 5 | same sequence | share of events whose true next template is not in the top 5 |
| Baseline: event volume | raw counts | sum over the window |
| Baseline: any Critical event | raw counts | the one-line rule below |

A window with no events gets score 0 for the sequence scores (`window_mean`, lines 183-197).

**Labels** - `orion_ew/log_anomaly.py:labels` (lines 200-221), verbatim:

```python
def labels(ev, dd):
    crit = ev[ev["level"] == "Critical"].groupby("host")["d"].apply(lambda s: np.sort(s.unique()))
    inc = pd.read_parquet(C.INCIDENTS, columns=["host", "opened_at", "is_hardware"]).dropna(subset=["host"])
    hw = inc[inc["is_hardware"]].assign(d=lambda x: x["opened_at"].dt.normalize()).groupby("host")["d"] \
        .apply(lambda s: np.sort(s.unique()))
    (a0, a1), (b0, b1) = SPLITS["critical"][2], SPLITS["ticket"][2]

    def any_in(arr, lo, hi):
        if arr is None or not len(arr):
            return False
        lo, hi = np.datetime64(lo, "ns"), np.datetime64(hi, "ns")
        arr = np.asarray(arr).astype("datetime64[ns]")
        i = np.searchsorted(arr, lo)
        return i < len(arr) and arr[i] <= hi

    y_crit, y_tick, known = [], [], []
    for h, d in zip(dd["host"], dd["d"]):
        c, t = crit.get(h), hw.get(h)
        y_crit.append(any_in(c, d + pd.Timedelta(days=a0), d + pd.Timedelta(days=a1)))
        y_tick.append(any_in(t, d + pd.Timedelta(days=b0), d + pd.Timedelta(days=b1)))
        known.append(any_in(t, d + pd.Timedelta(days=b0 - 14), d + pd.Timedelta(days=b0 - 1)))
    return np.array(y_crit, int), np.array(y_tick, int), np.array(known)
```

In words:

| Label | Positive when | Left out |
|---|---|---|
| Critical | at least one Critical-level event on days *d+1 .. d+3* | - |
| Ticket | a device-health (`is_hardware`) ticket opened on days *d+3 .. d+9* | device-days with a device-health ticket on *d-11 .. d+2* ("known problems") |

**Splits** (`SPLITS`, lines 37-39; `THRESHOLD_DAYS`, lines 40-41). Dates are 2026.

| Label | Fit period (count models) | Sequence models learn from | Test | F4b threshold chosen on | F4b reported on |
|---|---|---|---|---|---|
| Critical | 7 - 31 Aug | events up to 31 Aug | 1 - 10 Sep | 24 Aug - 3 Sep | 4 - 10 Sep |
| Ticket | 21 - 28 Aug | events up to 28 Aug | 29 Aug - 4 Sep | 21 - 28 Aug | 29 Aug - 4 Sep |

Tickets are known 24 Aug - 13 Sep only, so the ticket test ends on 4 Sep (4 Sep + 9 = 13 Sep).

**Metrics.** ROC-AUC and PR-AUC with 95% bootstrap CIs (1,000 resamples of devices, `boot_ci`, lines 225-234) and
the precision of the top 5% device-days (`top_precision`, lines 237-239).

**The one-line rule** - `orion_ew/log_anomaly.py:run` (line 290) and `score_split` (lines 277-280), verbatim:

```python
    crit_templates = set(ev.loc[ev["level"] == "Critical", "template_id"].astype(str).unique())
    ...
    crit_cols = [j for t, j in vocab.items() if t in crit_templates]
    raw = np.expm1(x)
    dd["volume"] = raw.sum(1)
    dd["any_critical"] = (raw[:, crit_cols].sum(1) > 0).astype(float) if crit_cols else 0.0
```

So the rule is: score = 1 if the device logged any template that ever occurs at level Critical in the 7 days
*d-6 .. d*, else 0. The S2 file lists 25 such templates: 21 user-mode driver framework templates (event IDs 10110,
10111) and 4 Kernel-Power 41 templates (unexpected shutdown, four languages).

**LSTM architecture and training** - `orion_ew/log_anomaly.py:LSTMNext` (lines 112-151), verbatim:

```python
class LSTMNext:
    """DeepLog-style next-template model: embedding -> LSTM -> softmax over templates."""

    def __init__(self, k, emb=LSTM_CFG["emb"], hidden=LSTM_CFG["hidden"], epochs=LSTM_CFG["epochs"],
                 seed=C.RANDOM_STATE):
        import torch
        torch.manual_seed(seed)
        self.k, self.epochs, self.torch = k, epochs, torch
        nn = torch.nn

        class Net(nn.Module):
            def __init__(s):
                super().__init__()
                s.e, s.l, s.o = nn.Embedding(k + 1, emb), nn.LSTM(emb, hidden, batch_first=True), nn.Linear(hidden, k)

            def forward(s, x):
                h, _ = s.l(s.e(x))
                return s.o(h[:, -1])
        self.net = Net()

    def _windows(self, s):
        pad = np.r_[np.full(CTX, self.k), s]
        idx = np.arange(len(s))[:, None] + np.arange(CTX)[None, :]
        return pad[idx], s

    def fit(self, seqs):
        torch = self.torch
        xs, ys = zip(*(self._windows(np.asarray(s)) for s in seqs if len(s)))
        x, y = torch.tensor(np.vstack(xs)), torch.tensor(np.concatenate(ys))
        opt = torch.optim.Adam(self.net.parameters(), lr=3e-3)
        loss_f = torch.nn.CrossEntropyLoss()
        g = torch.Generator().manual_seed(C.RANDOM_STATE)
        for _ in range(self.epochs):
            perm = torch.randperm(len(y), generator=g)
            for b in range(0, len(y), 1024):
                i = perm[b:b + 1024]
                opt.zero_grad()
                loss_f(self.net(x[i]), y[i]).backward()
                opt.step()
        return self
```

| LSTM setting | Code default (`LSTM_CFG`, lines 42-43) | Tuned | Production |
|---|---|---|---|
| Embedding size | 16 (vocabulary = templates + 1 padding token) | not tuned (B3 grid running, see below) | 16 |
| LSTM | 1 layer, 64 hidden units | not tuned | same |
| Context | previous 10 events, left-padded | not tuned | 10 |
| Epochs | 3 | not tuned | 3 |
| Optimiser | Adam, lr 3e-3, batch 1,024, cross-entropy | - | same |
| History per device | last 5,000 collapsed events up to the fit end (`per_event_scores`, line 170) | - | same |
| Top-g for the "miss" score | 5 | - | 5 |
| Seed | 42 (`C.RANDOM_STATE`) | - | 42 |

Training data (from the S2 file): Critical label 4,058,085 events on 14,260 devices, 27 Jul - 31 Aug; ticket label
3,784,926 events on 14,198 devices, 27 Jul - 28 Aug. Device histories are scored in full, so each test event sees its
real predecessors (`per_event_scores`, lines 164-180).

**Results** (`outputs/thesis/results/s2_log_anomaly.md`): 15,070 devices with event logs (5,834 of them filed a ticket
at some point), 27 Jul - 09 Oct 2026; 8,921 clean controls have at least one event.

*Critical event 1-3 days later.* Test 2026-09-01 - 2026-09-10: 151,550 device-days on 15,155 devices, 12,212
positive (base rate 0.081).

| Method | ROC-AUC | PR-AUC | Precision top 5% |
|---|---|---|---:|
| PCA reconstruction error (counts) | 0.700 (0.690-0.709) | 0.162 (0.152-0.173) | 0.204 |
| Isolation Forest (counts) | 0.672 (0.662-0.683) | 0.183 (0.168-0.199) | 0.265 |
| Local Outlier Factor (counts) | 0.630 (0.621-0.641) | 0.122 (0.115-0.129) | 0.139 |
| Markov chain surprise (sequence) | 0.609 (0.600-0.619) | 0.107 (0.102-0.112) | 0.123 |
| LSTM next-event surprise (sequence) | 0.585 (0.574-0.597) | 0.104 (0.100-0.110) | 0.110 |
| LSTM share outside top-5 (sequence) | 0.611 (0.602-0.622) | 0.106 (0.101-0.112) | 0.116 |
| Baseline: event volume | 0.520 (0.509-0.531) | 0.085 (0.081-0.091) | 0.111 |
| Baseline: any Critical event in window | 0.695 (0.686-0.705) | 0.180 (0.170-0.191) | 0.307 |

*Device-health ticket 3-9 days later.* Test 2026-08-29 - 2026-09-04: 102,317 device-days on 14,815 devices, 2,628
positive (base rate 0.026).

| Method | ROC-AUC | PR-AUC | Precision top 5% |
|---|---|---|---:|
| PCA reconstruction error (counts) | 0.532 (0.509-0.555) | 0.028 (0.025-0.032) | 0.028 |
| Isolation Forest (counts) | 0.537 (0.515-0.560) | 0.032 (0.027-0.041) | 0.033 |
| Local Outlier Factor (counts) | 0.511 (0.492-0.530) | 0.025 (0.023-0.028) | 0.019 |
| Markov chain surprise (sequence) | 0.549 (0.529-0.572) | 0.029 (0.026-0.033) | 0.027 |
| LSTM next-event surprise (sequence) | 0.540 (0.519-0.562) | 0.029 (0.026-0.032) | 0.033 |
| LSTM share outside top-5 (sequence) | 0.538 (0.519-0.557) | 0.028 (0.025-0.031) | 0.030 |
| Baseline: event volume | 0.552 (0.528-0.576) | 0.031 (0.027-0.036) | 0.020 |
| Baseline: any Critical event in window | 0.521 (0.507-0.534) | 0.027 (0.025-0.030) | 0.035 |

**F4 sections** (`orion_ew/log_anomaly.py:f4_extras`, lines 394-426; `thresholded`, lines 371-391; `f4_lines`,
lines 473-544).

*F4a - Critical label, split by whether the window already holds a Critical event.* The rule is constant inside
each group, so it scores 0.500 there by construction.

| Method | ROC-AUC, WITH Critical in window (22,327 device-days, 3,855 devices, base rate 0.277) | ROC-AUC, WITHOUT (129,223 device-days, 14,591 devices, base rate 0.047) |
|---|---|---|
| PCA reconstruction error | 0.642 (0.627-0.657) | 0.601 (0.590-0.613) |
| Isolation Forest | 0.629 (0.612-0.645) | 0.541 (0.529-0.553) |
| Local Outlier Factor | 0.594 (0.580-0.611) | 0.545 (0.534-0.556) |
| Markov chain surprise | 0.412 (0.394-0.430) | 0.620 (0.610-0.631) |
| LSTM next-event surprise | 0.395 (0.376-0.412) | 0.590 (0.579-0.601) |
| LSTM share outside top-5 | 0.416 (0.398-0.433) | 0.586 (0.576-0.597) |
| Baseline: event volume | 0.550 (0.532-0.567) | 0.482 (0.470-0.493) |
| Baseline: any Critical event | 0.500 (0.500-0.500) | 0.500 (0.500-0.500) |

*F4b - fixed thresholds.* One threshold per method maximises F1 over score percentiles 50-99.9 on the selection
device-days (`best_threshold`, lines 353-357); the rule uses 0.5. CIs: bootstrap over devices (1,000).

Critical label - chosen on 2026-08-24 - 2026-09-03 (166,705 device-days, 13,875 positive); reported on 2026-09-04 -
2026-09-10 (106,085 device-days, 8,453 positive, base rate 0.080):

| Method | Threshold | Flagged share | Precision | Recall | F1 |
|---|---:|---:|---|---|---|
| PCA reconstruction error | 26.004 | 0.223 | 0.170 (0.160-0.180) | 0.475 (0.455-0.495) | 0.250 (0.237-0.263) |
| Isolation Forest | 0.374 | 0.179 | 0.184 (0.173-0.196) | 0.415 (0.396-0.438) | 0.255 (0.242-0.270) |
| Local Outlier Factor | 1.225 | 0.269 | 0.131 (0.124-0.139) | 0.444 (0.425-0.462) | 0.203 (0.192-0.213) |
| Markov chain surprise | 1.808 | 0.491 | 0.107 (0.102-0.112) | 0.662 (0.644-0.680) | 0.185 (0.177-0.192) |
| LSTM next-event surprise | 1.278 | 0.332 | 0.112 (0.105-0.118) | 0.467 (0.448-0.485) | 0.181 (0.171-0.189) |
| LSTM share outside top-5 | 0.026 | 0.346 | 0.122 (0.116-0.129) | 0.532 (0.512-0.553) | 0.199 (0.189-0.208) |
| Baseline: event volume | 114.000 | 0.488 | 0.078 (0.074-0.083) | 0.480 (0.458-0.501) | 0.135 (0.127-0.142) |
| Baseline: any Critical event | 0.500 | 0.146 | 0.277 (0.262-0.291) | 0.510 (0.490-0.529) | 0.359 (0.343-0.375) |

Ticket label - chosen on 2026-08-21 - 2026-08-28 (120,313 device-days, 3,092 positive); reported on 2026-08-29 -
2026-09-04 (102,317 device-days, 2,628 positive, base rate 0.026). Best F1: Baseline event volume 0.071
(0.060-0.082); Markov 0.059 (0.051-0.067); any Critical event 0.056 (0.047-0.065); PCA 0.055 (0.049-0.061).

*F4c - per event type* (label: the same event type 1-3 days later, test 1-10 Sep; ROC-AUC):

| Method | Unexpected shutdown (Kernel-Power 41; 11,815 positive) | System crash (Orion event detail; 1,701 positive) | Disk errors (StorDiag 500-510; 5,195 positive) |
|---|---|---|---|
| PCA reconstruction error | 0.696 (0.686-0.706) | 0.752 (0.731-0.772) | 0.783 (0.770-0.796) |
| Isolation Forest | 0.672 (0.662-0.683) | 0.777 (0.754-0.800) | 0.765 (0.749-0.781) |
| Local Outlier Factor | 0.627 (0.618-0.638) | 0.626 (0.600-0.653) | 0.623 (0.600-0.643) |
| Markov chain surprise | 0.609 (0.599-0.618) | 0.634 (0.611-0.655) | 0.485 (0.459-0.507) |
| LSTM next-event surprise | 0.582 (0.571-0.594) | 0.660 (0.632-0.687) | 0.424 (0.401-0.444) |
| LSTM share outside top-5 | 0.608 (0.599-0.619) | 0.686 (0.664-0.708) | 0.584 (0.568-0.598) |
| Baseline: event volume | 0.516 (0.505-0.527) | 0.573 (0.550-0.598) | 0.694 (0.675-0.713) |
| Baseline: any Critical event | 0.695 (0.686-0.705) | 0.732 (0.710-0.754) | 0.501 (0.490-0.514) |
| Baseline: same event type in window | 0.696 (0.687-0.706) | 0.732 (0.707-0.757) | 0.866 (0.855-0.877) |

Event counts in the logs: Kernel-Power 41 54,878 events on 7,684 devices; System Crash 8,435 on 1,465; StorDiag
errors 127,625,889 on 1,738.

*F4d* documents the LSTM setup (table above) and states "Grid tried: none".

**Reading.** On the Critical label the best anomaly score (PCA 0.700) is level with the one-line rule (0.695), and
the rule has the best F1 (0.359). Inside each F4a group the sequence models rank devices without a Critical event
(Markov 0.620) but fall below 0.5 for devices that already had one. On the ticket label every score is near chance
(0.511-0.552).

**B3 - LSTM grid and dominant-event check** (`orion_ew/log_lstm_grid.py`).

| Item | Setting (code) |
|---|---|
| Grid | embedding 16 / 32 x hidden 32 / 64 / 128 x context 10 / 20 / 50 x epochs 3 / 10 = 36 settings, each with 2 window scores (`GRID`, line 40) |
| Default compared against | embedding 16, hidden 64, context 10, 3 epochs (`DEFAULT`, line 41) |
| Training budget | 300,000 event windows sampled per fit (seed 42), Adam lr 3e-3, batch 1,024, history cap 5,000 (line 42) |
| Selection folds | W35 -> W36: learn from events to 30 Aug, score 31 Aug - 3 Sep; W36 -> W35: learn from 31 Aug - 6 Sep, score 24 - 30 Aug (`FOLDS`, lines 43-44) |
| Report once | W37: learn to 6 Sep, score 7 - 13 Sep; W38-W41: learn to 13 Sep, score 14 Sep - 6 Oct (`REPORT`, lines 45-46) |
| Label | Critical event 1-3 days later; results split with / without Critical in window |
| Dominant-event check | `Microsoft-Windows-StorDiag:507:1` as is / removed / collapsed to one per device-day; PCA, Markov and LSTM rerun under the S2 protocol (`dominant_check`, lines 239-265) |

Adoption rule - `orion_ew/log_lstm_grid.py:run_grid` (lines 202-206), verbatim:

```python
    best = long.sort_values(["mean"], ascending=False).iloc[0]
    is_def = np.all([long[p] == v for p, v in DEFAULT.items()], axis=0)
    default = long[is_def & (long["score"] == best["score"])].iloc[0]
    gains = [best[f] - default[f] for f in FOLDS]
    adopt = bool(np.mean(gains) >= 0.02 and min(gains) > 0)
```

**B3 status: not finished.** `artifacts/eval/b3_lstm_grid.json` and `outputs/thesis/results/s2_b3_sections.md` do
not exist, and a `python -m orion_ew.log_lstm_grid` process was still running when this section was written
(2026-10-11). The current `s2_log_anomaly.md` has no `<!-- B3 sections -->` marker. **B3 results: NOT FOUND.**

**Source files.** `orion_ew/log_anomaly.py`, `orion_ew/log_lstm_grid.py`; `outputs/thesis/results/s2_log_anomaly.md`
(modified 2026-10-11 16:46, newer than the model; it is rebuilt from `artifacts/log_anomaly_scores.parquet`, modified
2026-10-10 13:48, by `report_only`, lines 313-327). S2 does not use the tuned predictor, so the older score file is
not stale for this purpose.

**Discrepancies and notes.**

- The B3 docstring and report text say StorDiag 507 is "~97% of all events" (`log_lstm_grid.py` lines 14-15 and
  `write`, line 308). S1 gives 95.9% of Critical / Error / Warning events and 67.4% of all events (computed above).
- The S2 report says "Kernel-Power 41 (unexpected shutdown) is about 98% of all Critical events". This is hard-coded
  text in `f4_lines` (line 487), not computed.
- `LSTM_CFG` holds `lr` and `batch`, but `LSTMNext.fit` hard-codes 3e-3 and 1,024 (same values). `SEQ_CAP = 200`
  (line 35) is defined but not used.
- Mild look-ahead in unsupervised parts: the template vocabulary and the list of Critical-level templates are built
  from all dates, including test days (`run`, lines 289-290). No labels are involved.
- The F4b Critical threshold days (24 Aug - 3 Sep) overlap the main S2 test period (1-10 Sep) on 1-3 Sep; the F4b
  report days (4-10 Sep) do not.

**Could not verify.** B3 grid winner, adoption decision and dominant-event results (not yet produced).

### 10.3 B1 - Unsupervised metric anomaly baselines

**Method.** Four unsupervised detectors score devices from telemetry only. They are fitted on clean controls of the
selection weeks (no labels). Two thresholds per detector are chosen on the selection weeks and then applied
unchanged: the max-F1 threshold (percentiles 50-99.9, `f1_threshold`, lines 103-105) and the top-5% threshold
(`thresholds`, lines 111-118). The aim is to show how far anomaly detection alone gets, as the evidence for moving to
supervised fusion.

**Detectors** (`orion_ew/metric_anomaly.py:Detectors`, lines 45-61; `cusum_scores`, lines 64-87).

| Detector | Input | Settings |
|---|---|---|
| Isolation Forest | the telemetry feature columns (`C.FEATURE_COLS`), median-imputed, standardised, clipped to +-10 | 300 trees, seed 42 |
| PCA reconstruction error | same | components for 90% variance |
| Unusual readings | symptom count beyond the healthy fleet's 80th percentile (`graph.symptoms_frame`, `pct=80`) | quantiles from the fit rows |
| CUSUM change detector | each metric's daily series in the window, per device | baseline = device's first 7 days; k = 0.5, h = 4 |

CUSUM - `orion_ew/metric_anomaly.py:cusum_scores` (lines 64-87), verbatim:

```python
def cusum_scores(store, hosts, end_days):
    out = np.zeros(len(hosts))
    for i, (h, e) in enumerate(zip(hosts, end_days)):
        if h not in store.index:
            continue
        d, v = store.window(h, e, SPAN)
        if len(d) < BASE_DAYS + 3:
            continue
        v = v * store.sign
        base, rest = v[:BASE_DAYS], v[BASE_DAYS:]
        with np.errstate(all="ignore"):
            mu, sd = np.nanmean(base, 0), np.nanstd(base, 0)
        sd = np.where(np.isfinite(sd), np.maximum(sd, 0.1 * np.abs(np.nan_to_num(mu)) + 1e-3), 1.0)
        z = np.nan_to_num((rest - np.nan_to_num(mu)) / sd)
        s = np.zeros(z.shape[1])
        alarm_any, last = np.zeros(z.shape[1], bool), -1
        for t in range(len(z)):
            s = np.maximum(0, s + z[t] - K_CUSUM)
            hit = s > H_CUSUM
            if hit.any():
                last = t
            alarm_any |= hit
        out[i] = alarm_any.sum() + (1.0 / (1 + (len(z) - 1 - last)) if last >= 0 else 0.0)
    return out
```

Score = number of metrics that alarm + 1 / (1 + days since the latest alarm).

**Settings.**

| Setting | Code default | Tuned | Production / used |
|---|---|---|---|
| Window `SPAN = LOOKBACK - GAP` (line 36) | 30 - 3 = 27 days | lookback 21 (`tuned_params.json`) | 18 days (report header) |
| CUSUM k, h, baseline days (line 37) | 0.5, 4.0, 7 | not tuned | same |
| Symptom percentile | 80 (hard-coded in `score`, line 58) | KG `symptom_pct` 80 | 80 |
| Minimum telemetry days per device-day (label b) | `MIN_COVERAGE` 7 | 14 | 14 |
| Bootstrap | 1,000 (label a), 300 (label b) | - | - |

**Labels and periods.**

| Label | Rows | Detector fit | Thresholds chosen on | Reported |
|---|---|---|---|---|
| (a) Device-health ticket | training-set rows (D11 target: device health vs everyone), window ends 3 days before the reference date (`ticket_part`, lines 149-189) | clean controls of the other selection week | W35 -> W36 and W36 -> W35 pooled | W35+W36 -> W37; W38-W41 (M5 cohort, detectors fitted on every labelled week's clean controls) |
| (b) Critical event 1-3 days after a device-day | S0 log devices with telemetry, device-days (`crit_part`, lines 192-223) | clean controls of W35 + W36 | device-days 24 Aug - 3 Sep | 4 - 10 Sep; W38-W41 (14 Sep - 6 Oct) |

Reference row for label (a) = the supervised production model on the same rows: out-of-fold for W35 / W36, the locked
W37 export, the frozen 13 Sep model on W38-W41. Its thresholds on W38-W41 flag the same share of rows as on the
selection weeks (`share_matched`, lines 121-146), because it is a different model on another score scale.

**Results** (`outputs/thesis/results/b1_anomaly_fusion.md`; ROC-AUC with 95% CI).

Label (a), device-health ticket:

| Detector | W35 -> W36 (5,502 devices, 385 positive) | W36 -> W35 (3,020; 230) | W35+W36 -> W37 (4,197; 334) | W38-W41 (15,010; 1,250) |
|---|---|---|---|---|
| Isolation Forest | 0.535 (0.506-0.562) | 0.565 (0.525-0.603) | 0.558 (0.527-0.588) | 0.512 (0.496-0.531) |
| PCA reconstruction error | 0.536 (0.506-0.565) | 0.554 (0.516-0.592) | 0.559 (0.528-0.589) | 0.525 (0.509-0.543) |
| Unusual readings | 0.516 (0.489-0.544) | 0.530 (0.494-0.564) | 0.556 (0.527-0.585) | 0.508 (0.490-0.526) |
| CUSUM | 0.484 (0.455-0.514) | 0.532 (0.494-0.570) | 0.557 (0.528-0.589) | 0.508 (0.492-0.525) |
| Supervised model (reference) | 0.698 (0.670-0.724) | 0.688 (0.654-0.723) | 0.714 (0.686-0.741) | 0.656 (0.640-0.671) |

At the max-F1 threshold the detectors flag 42%-64% of devices, for example on W37: Isolation Forest 50% flagged,
precision 0.095, recall 0.605, 496 (480-512) false alarms per 1,000 devices per day; supervised model 15% flagged,
precision 0.208, recall 0.386, 127 (117-138).

Label (b), Critical event 1-3 days ahead:

| Detector | 4-10 Sep (96,016 device-days, 8,100 positive) | W38-W41 (321,599; 23,520) |
|---|---|---|
| Isolation Forest | 0.484 (0.477-0.491) | 0.486 (0.482-0.489) |
| PCA reconstruction error | 0.480 (0.474-0.487) | 0.476 (0.471-0.479) |
| Unusual readings | 0.516 (0.510-0.523) | 0.512 (0.508-0.516) |
| CUSUM | 0.496 (0.489-0.503) | 0.480 (0.477-0.485) |

For comparison, the S2 one-line log rule scored 0.695 on 1-10 Sep.

**Optional part: unsupervised log + metric fusion** (`fusion`, lines 307-357). Per device-day the S2 log score (PCA or
Markov) and the B1 Isolation Forest are turned into percentiles of their 24-31 Aug distribution (`_ecdf`, lines
301-304). Methods: max, rank average, weighted rank average (weight in 0, 0.1, ..., 1 chosen on 24-31 Aug with the
Critical label), noisy-OR. Reported once on 1-10 Sep (136,875 device-days), DeLong vs the better single score.

| Label | Log score | Log only | Telemetry only | Rank average | Weighted (w_log) | Noisy-OR |
|---|---|---|---|---|---|---|
| Critical 1-3 days | PCA | 0.691 (0.686-0.696) | 0.486 (0.481-0.491) | 0.620 (0.614-0.625) | 0.691 (0.686-0.696), w = 1.0 | 0.610 (0.604-0.615) |
| Ticket 3-9 days | PCA | 0.530 (0.517-0.545) | 0.541 (0.527-0.555) | 0.553 (0.539-0.567), +0.012, p = 0.038 | 0.530 (0.517-0.545), w = 1.0 | 0.539 (0.526-0.556) |
| Critical 1-3 days | Markov | 0.593 (0.588-0.598) | 0.486 (0.481-0.491) | 0.573 (0.567-0.578) | 0.596 (0.591-0.601), w = 0.8, +0.003, p = 8.2e-08 | 0.551 (0.545-0.557) |
| Ticket 3-9 days | Markov | 0.546 (0.532-0.560) | 0.541 (0.527-0.555) | 0.575 (0.561-0.592), +0.029, p = 6.1e-06 | 0.559 (0.545-0.573), w = 0.8 | 0.546 (0.531-0.562) |

**Source files.** `orion_ew/metric_anomaly.py`; `outputs/thesis/results/b1_anomaly_fusion.md` and
`b1_anomaly_fusion_optional.csv` (modified 2026-10-11 18:41, newer than the model); `artifacts/eval/b1_thresholds.json`,
`artifacts/eval/b1_metric_anomaly_devicedays.parquet`.

**Discrepancies.**

- The fusion reading says "for Critical events no fusion beats the log score alone", but the Markov weighted rank
  average is +0.003 above Markov alone (p = 8.2e-08). The gain is tiny, but the sentence is not exact.
- The weight for the ticket label is the one chosen on the Critical label (`fusion`, line 322); no separate
  ticket-label selection.

**Could not verify.** The feature count "135" in the detector names (`DETECTORS`, lines 38-39) is hard-coded text;
the length of `C.FEATURE_COLS` was not checked.

### 10.4 RQ2 S3 and F5 - Log + metric fusion (supervised)

**Method.** The same supervised predictor as production is trained on four inputs and compared on the same rows:
metrics only, logs only, early fusion (metrics + logs in one model) and late fusion (mean of two models' rank
scores). S3 uses the cross-week folds; F5 trains once on all labelled weeks and scores the new weeks W38-W41.

**How log features are built** - `orion_ew/log_fusion.py:log_features` (lines 43-61), verbatim:

```python
    seen = ev.groupby("template_id", observed=True)["host"].nunique()
    keep_t = sorted(seen[seen >= MIN_TEMPLATE_DEVICES].index.astype(str))
    ev["template_id"] = ev["template_id"].astype(str)
    ev["level"] = ev["level"].astype(str)
    win = pd.DataFrame({"host": rows["host"], "start": rows["ref_date"] - pd.Timedelta(days=C.LOOKBACK),
                        "end": rows["ref_date"] - pd.Timedelta(days=C.GAP), "row": np.arange(len(rows))})
    daily = ev.groupby(["host", "day", "template_id", "level"])["n"].sum().reset_index().merge(win, on="host")
    daily = daily[(daily["day"] > daily["start"]) & (daily["day"] <= daily["end"])]
    t = daily[daily["template_id"].isin(keep_t)]
    cnt = t.pivot_table(index="row", columns="template_id", values="n", aggfunc="sum", fill_value=0)
    cnt = cnt.reindex(index=range(len(rows)), columns=keep_t, fill_value=0)
    feats = np.log1p(cnt).add_prefix("log_")
    feats["log_distinct_templates"] = (cnt > 0).sum(1)
    feats["log_volume"] = np.log1p(daily.groupby("row")["n"].sum().reindex(range(len(rows)), fill_value=0))
    lv = daily.pivot_table(index="row", columns="level", values="n", aggfunc="sum", fill_value=0)
    for c in ("Critical", "Error", "Warning", "Event"):
        s = lv[c] if c in lv else pd.Series(dtype=float)
        feats[f"log_{c.lower()}"] = np.log1p(s.reindex(range(len(rows)), fill_value=0)).to_numpy()
    feats["log_active_days"] = daily.groupby("row")["day"].nunique().reindex(range(len(rows)), fill_value=0)
```

So the log window is the predictor's window: days in (reference date - LOOKBACK, reference date - GAP]. Features:
log1p count per template seen on >= 20 devices, number of distinct templates, log1p total volume, log1p counts per
level (Critical, Error, Warning, Event), and active log days. Devices with no events get zeros.

**Early vs late fusion** - `orion_ew/log_fusion.py:variants` (lines 68-73) and `run` (lines 98-102), verbatim:

```python
def variants(rows, feats):
    lg = feats.to_numpy()
    return {"Metrics only (production features)": (rows[C.FEATURE_COLS + C.PROFILE_COLS].to_numpy(), True),
            "Logs only": (lg, False),
            "Early fusion (metrics + logs)": (np.hstack([rows[C.FEATURE_COLS].to_numpy(), lg,
                                                         rows[C.PROFILE_COLS].to_numpy()]), True)}
...
    for name, tr, te in folds:
        out = pd.DataFrame({"fold": name, "y": y[te]})
        for v, (x, prof) in V.items():
            out[v] = M.fit(x[tr], y[tr], profile=prof).predict_proba(x[te])[:, 1]
        out["Late fusion (mean rank)"] = (rank(out[list(V)[0]]) + rank(out["Logs only"])) / 2
```

`rank(s) = rankdata(s) / len(s)` (line 96), computed inside each test fold.

**Folds** - `orion_ew/ablation.py:selection_folds` (lines 50-57): every ordered pair of selection weeks (W35 -> W36,
W36 -> W35), then all selection weeks -> the last week (W35+W36 -> W37, locked, report only).

**Adoption rule** - `orion_ew/log_fusion.py:write_md` (lines 140-144), verbatim:

```python
    lines += ["## Adoption (selection folds only; rule: mean gain >= +0.02 ROC-AUC and better on both)", ""]
    for m, v in sel.items():
        ok = np.mean(v) >= 0.02 and min(v) > 0
        lines.append(f"- {m}: mean gain {np.mean(v):+.3f} ({', '.join(f'{x:+.3f}' for x in v)}) -> "
                     f"{'**adopt**' if ok else 'not adopted'}")
```

**Target.** `run` (lines 82-90) picks the target from the data: with >= 100 log-holding controls and
`OTHER_TICKETS_AS_NEGATIVES` on (config line 63), the target is device health vs clean controls + other-ticket devices
(D11). The S3 file confirms this target.

**Settings.**

| Setting | Code default | Tuned | Production |
|---|---|---|---|
| LOOKBACK / GAP (log and telemetry window) | 30 / 3 days | lookback 21 | 21 / 3 -> 18-day window |
| `MIN_TEMPLATE_DEVICES` (line 31) | 20 | not tuned | 20 |
| Predictor (`model.fit` -> `estimators.build_predictor`) | - | Extra Trees, 400 trees, min_samples_leaf 5, class_weight balanced, max_depth None | same |
| Profile codes | - | `features.profile` true | included for metrics only and early fusion; not for logs only |
| Bootstrap for CIs | 2,000 | - | - |

**S3 results** (`outputs/thesis/results/s3_fusion.md`). 12,719 devices, 949 device-health; 84 log feature columns
(77 template columns + 7 summary columns, computed from the code).

| Method | W35 -> W36 (5,502; 385) | W36 -> W35 (3,020; 230) | W35+W36 -> W37, locked (4,197; 334) |
|---|---|---|---|
| Metrics only | 0.698 (0.671-0.724) | 0.688 (0.654-0.721) | 0.714 (0.686-0.740) |
| Logs only | 0.653 (0.625-0.680), -0.045, p = 0.00203 | 0.655 (0.620-0.693), -0.033, p = 0.0676 | 0.713 (0.685-0.741), -0.001, p = 0.952 |
| Early fusion | 0.714 (0.686-0.740), +0.017, p = 0.0038 | 0.698 (0.663-0.731), +0.009, p = 0.238 | 0.734 (0.707-0.760), +0.020, p = 5.01e-05 |
| Late fusion (mean rank) | 0.695 (0.667-0.721), -0.003, p = 0.692 | 0.693 (0.659-0.727), +0.005, p = 0.638 | 0.732 (0.705-0.759), +0.018, p = 0.0118 |

ROC-AUC (95% CI), difference vs metrics only, paired DeLong p. Adoption (selection folds only): logs only -0.039
(-0.045, -0.033) not adopted; early fusion +0.013 (+0.017, +0.009) not adopted; late fusion +0.001 (-0.003, +0.005)
not adopted.

**F5 - prospective** (`orion_ew/log_fusion.py:prospective`, lines 148-174; `outputs/thesis/results/s3_fusion_prospective.md`).
Same features and variants, trained once on W35-W37 (labels <= 2026-09-13; 12,719 S0 log devices, 949 device-health)
and scored on the M5 cohort for W38-W41, restricted to `log_hosts()`: 230 device-health, 998 other-ticket, 8,225 clean
controls. Nothing was chosen on these weeks.

| Method | vs everyone (9,453; 230) | vs clean controls (8,455; 230) | vs other-ticket devices (1,228; 230) |
|---|---|---|---|
| Metrics only | 0.745 (0.713-0.778) | 0.766 (0.733-0.795) | 0.577 (0.532-0.622) |
| Logs only | 0.726 (0.695-0.757), p = 0.134 | 0.753 (0.723-0.782), p = 0.313 | 0.504 (0.459-0.550), p = 9.05e-05 |
| Early fusion | 0.765 (0.735-0.795), +0.020, p = 0.000114 | 0.787 (0.757-0.816), +0.021, p = 2.71e-05 | 0.586 (0.541-0.631), +0.008, p = 0.251 |
| Late fusion | 0.754 (0.723-0.785), +0.008, p = 0.184 | 0.780 (0.748-0.809), +0.014, p = 0.0218 | 0.540 (0.493-0.585), -0.037, p = 0.000195 |

Per week, vs everyone (early fusion minus metrics only): W38 +0.009 (p = 0.544, 19 positive), W39 +0.006 (p = 0.597,
39), W40 +0.023 (p = 0.000888, 144), W41 +0.012 (p = 0.289, 28; partial).

Pooled gain: +0.0199 ROC-AUC (paired bootstrap 95% CI +0.0100 to +0.0299; DeLong p = 0.000114). The product rule
still says **not adopted**, because the +0.02 bar is applied on the selection weeks only (+0.013 there).

**Source files.** `orion_ew/log_fusion.py`, `orion_ew/ablation.py`; `outputs/thesis/results/s3_fusion.md` (modified
2026-10-10 14:12, after the model), `s3_fusion_prospective.md` (2026-10-11 16:41); `artifacts/eval/s3_fusion_predictions.parquet`,
`artifacts/eval/s3_fusion_prospective_predictions.parquet`.

**Discrepancies and notes.**

- The module docstring (lines 13-14) describes the interim target (device health vs other-ticket devices). The
  reported run used the D11 target.
- The template filter (seen on >= 20 devices) counts devices over the whole event file, including weeks after the
  training weeks (lines 43-44). No labels are used, so the effect is small, but it is a look-ahead in feature
  selection.
- In F5, "Metrics only" is retrained on log devices only; it is not the production model.
- F5 covers 230 of the 1,250 M5 positives (log data exist only for S0 log devices).

**Could not verify.** The figure "6,897 ticket devices" in the F5 coverage note (hard-coded in `write_prospective`).

### 10.5 RQ3 S4, KG, F7 and B4 - Knowledge graph

There are two graphs in the code:

| Graph | Built by | Nodes and edges | Used for |
|---|---|---|---|
| Product KG (T35) | `orion_ew/graph.py:run` (lines 175-199), `build_graph` (lines 118-154) | device -IS_MODEL-> hwmodel; device -HAD-> incident; incident -IS_TYPE-> issue; incident -RESOLVED_BY-> resolution; incident -PRECEDED_BY-> symptom; symptom -INDICATES-> issue | alert explanations (patterns, similar cases) |
| Factor graph (S4 / F7 / B4) | `orion_ew/kg_impact.py:edges` (lines 81-104) | device -> hardware model, OS, driver@version, app@version, log template (S1); a link counts only if the factor was present in the device's prediction window | linking, replication, blast radius |

#### Product KG: symptoms and patterns

**Symptoms** - `orion_ew/graph.py:symptoms_frame` (lines 42-55), verbatim:

```python
def symptoms_frame(feat, quantiles, pct=None):
    """Boolean frame [rows x symptoms]: a symptom fires beyond the healthy fleet's pct-th percentile."""
    pct = pct or C.SYMPTOM_PCT
    hi, lo = str(pct), str(100 - pct)
    out = {}
    for sid, meta in CATALOG.items():
        m = meta["metric"]
        col = f"{m}_mean" if meta["kind"] == "level" else f"{m}_slope"
        q, v = quantiles[col], feat[col]
        if meta["kind"] == "level":
            out[sid] = (v < q[lo]) if m in C.BAD_LOW else (v > q[hi])
        else:
            out[sid] = ((v < q[lo]) & (v < 0)) if m in C.BAD_LOW else ((v > q[hi]) & (v > 0))
    return pd.DataFrame(out, index=feat.index).fillna(False).astype(bool)
```

**Patterns** (`mine_patterns`, lines 72-115): every single symptom and every pair of frequent symptoms with at
least `MIN_PATTERN_SUPPORT` devices. Per pattern: device-health rate, lift = rate / base rate, Wilson lower bound
(`wilson_lower`, lines 279-285), most common issue and fix among its device-health tickets. The explainer
(`Explainer`, lines 209-276) takes issue / fix from the best pattern (`method = "pattern"`) or from a vote of the k
most similar past device-health cases by Jaccard on symptoms (`method = "cases"`). `Explainer.load(replicated_only=True)`
keeps only patterns with >= 30 devices on the test week and lift > 1 on both periods (line 231).

| KG setting (`orion_ew/config.py`) | Code default | Tuned (`tuned_params.json` `kg`) | Production |
|---|---|---|---|
| `SYMPTOM_PCT` (line 144) | 90 | 80 | 80 |
| `MIN_PATTERN_SUPPORT` (line 32) | 30 | 30 | 30 |
| `KG_METHOD` (line 145) | pattern | cases | cases |
| `PATTERN_SCORING` (line 146) | lift_log_support | lift_log_support | lift_log_support |
| `KG_K` (line 147) | 15 | 30 | 30 |

**Pattern replication (T35)** - `orion_ew/kg_eval.py:replication` (lines 46-64), verbatim:

```python
def replication(train, log):
    dev, test, dev_weeks, test_week = week_split(train)
    d, t = train[dev].reset_index(drop=True), train[test].reset_index(drop=True)
    q = F.feature_quantiles(d[d["label_any"] == 0])
    sd = G.symptom_lists(G.symptoms_frame(d[C.FEATURE_COLS], q, C.SYMPTOM_PCT))
    st = [set(s) for s in G.symptom_lists(G.symptoms_frame(t[C.FEATURE_COLS], q, C.SYMPTOM_PCT))]
    pat, base_dev = G.mine_patterns(d, sd, quiet)
    y = t["label_hw"].to_numpy()
    base_t = y.mean()
    rows = []
    for r in pat.itertuples(index=False):
        m = members(st, r.pattern_id)
        n, k = int(m.sum()), int(y[m].sum())
        rows.append({"pattern": r.pattern, "dev_support": r.support, "dev_lift": r.lift_hw, "test_support": n,
                     "test_hw": k, "test_lift": (k / n / base_t) if n else np.nan})
    rep = pd.DataFrame(rows)
    ok = rep["test_support"] >= 30
    rho = spearmanr(rep.loc[ok, "dev_lift"], rep.loc[ok, "test_lift"]).statistic
    up = rep[ok & (rep["dev_lift"] > 1)]
```

Leak guard: symptom thresholds come from the selection weeks' clean controls only (line 49).

**T35 results** (`outputs/thesis/results/kg.md`; production graph: symptom p80, support 30, method `cases`).

| Item | Value |
|---|---|
| Nodes | device 12,719; incident 6,240; hwmodel 213; symptom 30; resolution 12; issue 10 |
| Edges | PRECEDED_BY 27,783; IS_MODEL 12,718; HAD 6,240; IS_TYPE 6,240; RESOLVED_BY 6,240; INDICATES 30 |
| Patterns | 455 (30 single symptoms, 425 pairs) |
| Lift bands | < 1: 218; 1-1.5: 225; 1.5-2: 11; >= 2: 1 |
| Lift distribution | min 0.327, median 1.021, p90 1.324, max 2.281 |
| Coverage | alerted devices with a matching pattern: 70 of 70 = 100% (95%-100%); all scored devices: 87% |
| Replication | 452 patterns mined on W35 + W36; 431 have >= 30 devices on W37; Spearman of lift 0.45; 170 of 242 patterns with lift > 1 keep lift > 1 on W37 |
| W37 devices matching any lift > 1 pattern | device-health rate 8.9% (7.9%-9.9%, 3,204 devices) vs 5.0% (3.8%-6.6%, 993 devices) for the rest |

#### Factor graph: S4 linking, replication, blast radius

**Population** (`kg_impact.run`, lines 133-148). Training-set rows on S0 log devices, D11 target when >= 100 clean
controls have driver / app data. Period A = all weeks but the last (W35 + W36), period B = the last week (W37).
`MIN_SUPPORT = 20` devices (line 39).

**Screening rule** - `orion_ew/kg_impact.py:run` (lines 150-155), verbatim:

```python
    sa, base_a = factor_stats(e, y, A)
    imp = sa[(sa["devices"] >= MIN_SUPPORT) & (sa["wilson_low"] > base_a)].copy()
    sb, base_b = factor_stats(e, y, B)
    imp = imp.merge(sb[["family", "factor", "devices", "health", "lift"]], on=["family", "factor"], how="left",
                    suffixes=("_A", "_B"))
    imp["replicates"] = imp["lift_B"] > 1
```

A factor is **implicated** when it has >= 20 devices in period A and the Wilson 95% lower bound of its device-health
rate is above the period-A base rate. It **replicates** when its lift on period B is above 1.

**Blast radius** - `orion_ew/kg_impact.py:run` (lines 159-174), verbatim:

```python
    lift_of = {(f, x): l for f, x, l in zip(imp["family"], imp["factor"], imp["lift_A"])}
    eb = e[B[e["row"].to_numpy()]]
    eb = eb.assign(lift=[lift_of.get(k, np.nan) for k in zip(eb["family"], eb["factor"])])
    rows_b = np.flatnonzero(B)
    model_b = e[(e["family"] == "model")].set_index("row")["factor"].reindex(rows_b).fillna("unknown").to_numpy()
    blast = []
    for name, fams in [("Hardware model only (device-type baseline)", ["model"]),
                       *[(f"+ {FAMILY_NAMES[f]}", ["model", f]) for f in FAMILIES[1:]],
                       ("All factor families", FAMILIES), ("Log templates only", ["log"]),
                       ("Drivers + apps + logs (no device type)", ["driver", "app", "log"])]:
        sc = eb[eb["family"].isin(fams)].groupby("row")["lift"].max().reindex(rows_b).fillna(0).to_numpy()
        inside = sc > 0
        rr, lo, hi = risk_ratio(y[rows_b], inside)
        a = EV.auc_with_ci(y[rows_b], sc, 2000)
        w = within_auc(y[rows_b], sc, model_b)
        wl, wh = boot_within(y[rows_b], sc, model_b, 1000)
```

A device is inside the blast radius when it shares at least one implicated factor. The score is the largest
period-A lift among its factors. The risk ratio uses the log method (`risk_ratio`, lines 121-127).

**Within-model ROC-AUC** - `orion_ew/beyond_type.py:within_auc` (lines 30-39), verbatim:

```python
def within_auc(y, s, g):
    """ROC-AUC over (positive, negative) pairs that share a group; NaN if no group has both classes."""
    num = den = 0.0
    for _, idx in pd.Series(np.arange(len(y))).groupby(g):
        yy, ss = y[idx.to_numpy()], s[idx.to_numpy()]
        p, n = int(yy.sum()), int((1 - yy).sum())
        if p and n:
            num += roc_auc_score(yy, ss) * p * n
            den += p * n
    return num / den if den else np.nan
```

Only (positive, negative) pairs on the same hardware model are compared, so device type alone scores 0.5. The CI
comes from `boot_within` (lines 42-47; resampling positives and negatives).

**Why-chains** (`run`, lines 185-189; `chains`, lines 196-206): share of period-B device-health devices reached by a
path device -> implicated factor -> earlier device-health devices.

**S4 results** (`outputs/thesis/results/s4_kg_impact.md`). 12,719 devices; D11 target; period A base rate 0.072,
period B base rate 0.080.

| Factor family | Links | Factors | Implicated | Seen on B | Replicate (lift > 1 on B) |
|---|---:|---:|---:|---:|---:|
| Hardware model | 12,719 | 214 | 11 | 11 | 10 |
| Operating system | 12,719 | 14 | 1 | 1 | 1 |
| Driver version | 513,447 | 6,465 | 377 | 377 | 355 |
| Application version | 2,649,435 | 43,004 | 600 | 594 | 511 |
| Log template | 74,936 | 120 | 17 | 17 | 15 |

Blast radius on period B (W37):

| Graph | Devices inside | Share | Rate inside | Rate outside | Risk ratio | ROC-AUC of max lift | Within-model ROC-AUC |
|---|---:|---:|---:|---:|---|---|---|
| Hardware model only (device-type baseline) | 745 | 0.178 | 0.197 | 0.054 | 3.64 (2.98-4.45) | 0.655 (0.627-0.684) | 0.500 (0.500-0.500) |
| + Operating system | 808 | 0.193 | 0.186 | 0.054 | 3.42 (2.80-4.18) | 0.654 (0.626-0.683) | 0.499 (0.498-0.500) |
| + Driver version | 2,921 | 0.696 | 0.087 | 0.063 | 1.39 (1.09-1.77) | 0.637 (0.603-0.673) | 0.521 (0.491-0.554) |
| + Application version | 3,890 | 0.927 | 0.082 | 0.049 | 1.68 (1.01-2.78) | 0.639 (0.605-0.673) | 0.531 (0.493-0.572) |
| + Log template | 2,789 | 0.665 | 0.093 | 0.053 | 1.77 (1.38-2.28) | 0.660 (0.626-0.694) | 0.522 (0.490-0.553) |
| All factor families | 3,938 | 0.938 | 0.081 | 0.058 | 1.40 (0.85-2.31) | 0.650 (0.616-0.685) | 0.532 (0.492-0.574) |
| Log templates only | 2,772 | 0.660 | 0.093 | 0.053 | 1.75 (1.36-2.24) | 0.607 (0.576-0.639) | 0.530 (0.496-0.560) |
| Drivers + apps + logs (no device type) | 3,938 | 0.938 | 0.081 | 0.058 | 1.40 (0.85-2.31) | 0.650 (0.616-0.684) | 0.533 (0.493-0.574) |

Why-chains: 96% of period-B device-health devices are reached. By family: hardware model 44%, OS 7%, driver
version 76%, application version 94%, log template 77%.

#### F7 - Replicating factors and worked why-chains

`orion_ew/kg_examples.py:top_factors` (lines 45-78) uses the same rule; factors installed on exactly the same
W35+W36 device set are merged into one cluster (hash of the sorted device rows, lines 55-59). `why_chain` /
`example_md` (lines 81-137) explain three High-tier alerts; device IDs are salted hashes (`anonymise.key`).

Results (`outputs/thesis/results/s4_kg_examples.md`): 1,006 factors implicated, 892 replicate, forming 707 distinct
device sets. Top replicating factors (W35+W36 devices (device-health), lift with 95% CI -> W37):

| Family | Factor | W35+W36 | Lift W35+W36 | W37 | Lift W37 |
|---|---|---|---|---|---|
| Hardware model | OptiPlex Tower Plus 7010 | 65 (33) | 7.04 (5.39-8.67) | 30 (20) | 8.38 (6.13-10.15) |
| App version | PuTTY release@0.75.0.0 | 59 (26) | 6.11 (4.46-7.86) | 21 (15) | 8.98 (6.29-10.83) |
| App version | Citrix Authentication Manager@20.2.0.3 (+10 co-installed) | 40 (18) | 6.24 (4.25-8.34) | 18 (10) | 6.98 (4.24-9.48) |
| App version | Speech Pack - English (United States)@1.0.24.0 | 49 (21) | 5.94 (4.16-7.86) | 33 (20) | 7.62 (5.49-9.46) |
| Driver version | NVMe Firmware 25.50.02.02@25.50.2.2 | 74 (28) | 5.24 (3.83-6.82) | 37 (19) | 6.45 (4.51-8.36) |

The three worked alerts (as of 2026-10-09, risk 0.668, 0.646, 0.641) all match the same best replicating pattern
"Performance events high" (2,881 devices, 288 device-health, rate 0.100 (0.090-0.111), lift 1.34; replication 1.28 on
W35+W36 -> 1.46 on W37, 957 devices). The product shows likely issue "Unknown" for all three.

#### B4 - Statistics: BH, bundles, Mantel-Haenszel, linked anomalies, why-chain accuracy

**Benjamini-Hochberg** - `orion_ew/kg_stats.py:bh` (lines 38-47), verbatim:

```python
def bh(p):
    """Benjamini-Hochberg adjusted p-values (q-values)."""
    p = np.asarray(p, float)
    n = len(p)
    order = np.argsort(p)
    q = p[order] * n / np.arange(1, n + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.minimum(q, 1.0)
    return out
```

| B4 step | Rule (code) |
|---|---|
| Screen (`screen`, lines 82-144) | every factor with >= 20 devices on W35+W36 gets a one-sided binomial p-value (rate above base rate, `binom_p`, lines 50-52); BH at 5% (`FDR`, line 34) |
| Replication | BH-survivors seen on W37 get a one-sided binomial test; BH over them |
| Bundles | survivors whose W35+W36 device sets have Jaccard >= 0.9 are joined (connected components, lines 112-123) |
| Device-type adjustment | Mantel-Haenszel odds ratio stratified by hardware model, Robins-Breslow-Greenland CI, one-sided continuity-corrected CMH test (`mantel_haenszel`, lines 55-74); BH at 5% |
| Linked anomalies (`linked`, lines 164-205) | per device-day, S2 PCA log score and B1 Isolation Forest flagged at their top-5% thresholds from 24-31 Aug (line 172); "linked" = both flagged at least once in the last 3 days (`LINK_DAYS`); groups both / log only / metric only / neither (line 179) |
| Why-chain accuracy (`why_chain_accuracy`, lines 208-249) | production KG setting mined on W35+W36 names issue / fix of W37 device-health tickets; compared with the majority answer; exact McNemar test |

Results (`outputs/thesis/results/b4_kg_stats.md`; base rates 0.072 on W35+W36, 0.080 on W37):

| Family | Tested (>= 20 devices) | S4 rule | BH 5% survivors | Seen on W37 | Lift > 1 on W37 | Replicate at BH 5% | Significant after MH (BH 5%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hardware model | 66 | 11 | 7 | 7 | 7 | 5 | 0 |
| Operating system | 4 | 1 | 1 | 1 | 1 | 0 | 0 |
| Driver version | 1,484 | 377 | 200 | 200 | 196 | 148 | 0 |
| App version | 4,316 | 600 | 301 | 299 | 274 | 197 | 14 |
| Log template | 51 | 17 | 9 | 9 | 8 | 7 | 3 |
| Total | 5,921 | 1,006 | 518 | 516 | 486 | 357 | 17 |

43,192 factors are seen on W35+W36 devices; counting all of them as tests, 280 survive BH. The 518 survivors form
305 bundles; 9 survivors stay significant after the hardware-model adjustment and also replicate. Example: the top
bundle "RightNow CX@1.0.0 (+4 in bundle)" has W35+W36 lift 3.60 (2.99-4.28) but a hardware-model-adjusted OR of
1.02 (0.52-2.01), MH q = 1.

Linked anomalies (thresholds: log 171.26, telemetry 0.472):

| Group | Critical 1-3 days ahead: device-days / positives / rate (95% CI) / RR vs neither | Device-health ticket 3-9 days ahead: device-days / positives / rate / RR |
|---|---|---|
| both (linked) | 688 / 184 / 0.267 (0.236-0.302) / 3.38 (2.99-3.83) | 252 / 4 / 0.016 (0.006-0.040) / 0.59 (0.22-1.57) |
| log only | 7,331 / 1,441 / 0.197 (0.188-0.206) / 2.49 (2.37-2.61) | 2,706 / 80 / 0.030 (0.024-0.037) / 1.11 (0.89-1.38) |
| metric only | 7,810 / 487 / 0.062 (0.057-0.068) / 0.79 (0.72-0.86) | 2,888 / 86 / 0.030 (0.024-0.037) / 1.11 (0.90-1.38) |
| neither | 121,046 / 9,567 / 0.079 (0.078-0.081) / 1 | 46,353 / 1,239 / 0.027 (0.025-0.028) / 1 |

Critical label: linked vs log only RR 1.36 (1.19-1.55); linked vs any single anomaly RR 2.10 (1.84-2.39). Ticket
label: linked vs single 0.53 (0.20-1.43).

Why-chain accuracy (W37 device-health tickets; setting: cases, symptom p80, support 30, k = 30):

| What | Tickets | KG accuracy | Majority answer | Majority accuracy | KG right, majority wrong | Majority right, KG wrong | McNemar p |
|---|---:|---|---|---|---:|---:|---:|
| Likely issue type | 334 | 0.512 (0.459-0.565) | Hardware Fault | 0.548 (0.494-0.600) | 0 | 12 | 0.000488 |
| Usual fix | 106 | 0.387 (0.300-0.482) | Hardware replaced / repaired | 0.198 (0.133-0.284) | 31 | 11 | 0.00289 |

**Source files.** `orion_ew/graph.py`, `orion_ew/kg_eval.py`, `orion_ew/kg_impact.py`, `orion_ew/kg_examples.py`,
`orion_ew/kg_stats.py`, `orion_ew/beyond_type.py`; results `kg.md`, `kg_nodes.csv`, `kg_edges.csv`,
`kg_replication.csv` (CSVs 2026-10-10 14:21), `s4_kg_impact.md`, `s4_implicated_factors.csv` (2026-10-10 14:14),
`s4_kg_examples.md`, `s4_kg_top_factors.csv` (2026-10-11 16:44), `b4_kg_stats.md`, `b4_factor_tests.csv`
(2026-10-11 17:50), `artifacts/eval/b4_summary.json`. `kg.md` and `s4_kg_impact.md` show 2026-10-11 17:50 because B4
appended its summary (`kg_stats.run`, lines 364-370); their main bodies match the 2026-10-10 14:14-14:21 CSVs, after
the model.

**Discrepancies.**

- `kg.md` says "No pattern reaches 2x lift (max 2.28)" (hard-coded in `kg_eval.write_md`, line 140), but its own tables show one
  pattern with lift >= 2 and a maximum of 2.281.
- `kg_impact.py` docstring (lines 16-17) describes the interim target; the run used the D11 target.
- **Anonymisation gap:** the S4 why-chain examples print the first 4 characters of the device host name
  (`kg_impact.chains`, line 203). F7 uses salted hashes instead.
- F7 says it picks "different pattern issues where possible"; all three examples share the same pattern.

**Could not verify.** Nothing else; every number above is copied from the result files.

### 10.6 Vector DB - S5 retrieval and grouping, F8 threshold curve, B5 duplicate groups

**Method.** Every ServiceNow ticket is embedded and stored in a local Qdrant collection. Two uses: (1) retrieval of
similar past tickets with a known root cause, (2) grouping of near-duplicate tickets by leader clustering in time
order. S5 groups by text only; B5 adds same team and same CI class and leaves out templated tickets.

**Embedding and store** (`orion_ew/vectordb.py`).

| Item | Value (code) |
|---|---|
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2`, CPU, offline cache (`MODEL`, line 30; `embed`, lines 60-65) |
| Embedded text | ticket title + ". " + first 300 characters of the description (`ticket_text`, lines 56-57; `DESC_CHARS`, line 35) |
| Vectors | L2-normalised, stored as float16 in `artifacts/ticket_embeddings.npy`, batch 256 |
| Collection | local Qdrant in `artifacts/qdrant/`, collection `tickets`, cosine distance, vector size = embedding width, point id = row position (`index`, lines 174-193) |
| Payload | `number`, `opened_ts`, `fixed_ts` (4e9 when not fixed), `category`, `assignment_group`, `host`, `root_cause` (resolution class) |
| Product lookup | `similar` (lines 196-210): top 5 tickets with `fixed_ts` before the query time; optional same-category filter; optional "known cause only" |
| Daily update | `upsert_new` (lines 114-171): embeds new tickets, refreshes fixed time / root cause of open ones, appends points; nothing is rebuilt |

Note: the payload holds the device name and the ticket number. It is an internal store.

**Retrieval protocol** (`retrieval`, lines 221-274). Queries: 5,000 random tickets of the week with a known root
cause (seed 42). Candidates: tickets with a known root cause fixed before the query was opened. Leak guard
(lines 229-231), verbatim:

```python
    mem = np.flatnonzero(known & meta["fixed_at"].notna().to_numpy() &
                         (meta["fixed_at"] < meta.loc[q, "opened_at"].max()).to_numpy())
    eligible = meta["fixed_at"].to_numpy()[mem][None, :] < meta["opened_at"].to_numpy()[q][:, None]
```

Relevant = same root cause. Methods: embeddings (exact cosine as a matrix product), embeddings + same-category
filter, TF-IDF cosine (1-2 grams, min_df 2, sublinear, 200,000 features, fitted on the candidates), random, random in
the same category. A sample of 30 queries is replayed through Qdrant (`qdrant_check`, lines 277-290). W36 decides
whether embeddings replace TF-IDF in the product; W37 is report only.

**Leader clustering** - `orion_ew/vectordb.py:leader_groups` (lines 293-322), verbatim:

```python
def leader_groups(emb, opened, threshold, window_days=WINDOW_DAYS, batch=256):
    """Group ids for tickets in time order: join the best leader opened within the window if cosine >= threshold."""
    order = np.argsort(opened, kind="stable")
    gid = np.full(len(order), -1)
    leaders, leader_t = [], []
    win = np.timedelta64(window_days, "D")
    for a in range(0, len(order), batch):
        chunk = order[a:a + batch]
        if leaders:
            lt = np.array(leader_t)
            live = np.flatnonzero(lt >= opened[chunk[0]] - win)
            if len(live):
                sims = emb[chunk] @ emb[np.array(leaders)[live]].T
                sims[(lt[live][None, :] < opened[chunk][:, None] - win)] = -1
                best = sims.argmax(1)
                hit = sims[np.arange(len(chunk)), best] >= threshold
                gid[chunk[hit]] = gid[np.array(leaders)[live][best[hit]]]
        new = []   # a chunk spans minutes, so leaders started inside it are always within the window
        for i in chunk[gid[chunk] < 0]:
            if new:
                s = emb[new] @ emb[i]
                j = int(s.argmax())
                if s[j] >= threshold:
                    gid[i] = gid[new[j]]
                    continue
            gid[i] = i
            new.append(i)
        leaders += new
        leader_t += [opened[i] for i in new]
    return gid
```

**Truth pairs** - `orion_ew/vectordb.py:truth_pairs` (lines 325-343), verbatim:

```python
def truth_pairs(meta, idx, window_days=WINDOW_DAYS):
    """Linked ticket pairs (positions within idx): in each parent / problem group, each ticket paired with the
    previous one in time if opened within the window (linear in group size; a problem can link hundreds)."""
    m = meta.iloc[idx].reset_index(drop=True)
    pos = {n: i for i, n in enumerate(m["number"])}
    t = m["opened_at"].to_numpy()
    win = np.timedelta64(window_days, "D")
    pairs = set()
    for key in ("parent_incident", "problem_id"):
        groups = defaultdict(set)
        for i, v in enumerate(m[key]):
            if v:
                groups[v].add(i)
                if key == "parent_incident" and v in pos:
                    groups[v].add(pos[v])
        for g in groups.values():   # consecutive pairs in time: linear in group size
            g = sorted(g, key=lambda i: t[i])
            pairs.update((a, b) for a, b in zip(g, g[1:]) if t[b] - t[a] <= win)
    return pairs
```

**Recall and purity** - `orion_ew/vectordb.py:score_groups` (lines 346-358), verbatim:

```python
def score_groups(gid, pairs, cause):
    found = sum(gid[a] == gid[b] for a, b in pairs)
    sizes = pd.Series(gid).value_counts()
    grouped = sizes[sizes > 1]
    d = pd.DataFrame({"g": gid, "c": cause})
    d = d[d["g"].isin(grouped.index) & (d["c"] != UNKNOWN)]
    same = d.groupby(["g", "c"]).size().pipe(lambda n: n * (n - 1) / 2).sum()
    total = d.groupby("g").size().pipe(lambda n: n * (n - 1) / 2).sum()
    return {"tickets": len(gid), "groups_of_2plus": len(grouped), "share_grouped": float(grouped.sum() / len(gid)),
            "largest_group": int(sizes.max()), "truth_pairs": len(pairs),
            "truth_pair_recall": found / len(pairs) if pairs else np.nan,
            "cause_purity": same / total if total else np.nan,
            "chance_purity": float((pd.Series(cause[cause != UNKNOWN]).value_counts(normalize=True) ** 2).sum())}
```

Recall = share of ServiceNow-linked pairs (same parent incident or same problem, opened within 3 days) that land in
one group. Purity = share of within-group pairs (both with a known root cause) that share the root cause.

**B5 constraint** - `orion_ew/duplicates.py:constrained_groups` (lines 55-64): leader clustering runs separately
inside each (assignment group, CI class) partition. Templated tickets (the same normalised title - lower case,
digits as `#` - more than 20 times on one day) are left out (`templated`, lines 49-52). B5 also reports pair precision
against ServiceNow links (`link_precision`, lines 67-88), a lower bound.

**Threshold choice.**

| Setting | Code default | Chosen (selection weeks W35 + W36) | Production |
|---|---|---|---|
| S5 grouping threshold | candidates 0.80 / 0.85 / 0.90 / 0.95 (`THRESHOLDS`, line 34) | 0.8 (best F1 of truth-pair recall and cause purity) | `CHOSEN = 0.80` (line 467, hard-coded) |
| F8 sweep | 0.60 ... 0.975 (`SWEEP`, line 466) | selection F1 peaks at 0.6 | kept at 0.8 (no retuning) |
| B5 threshold | `DEFAULT_T = 0.85` if no choice file (duplicates.py line 30) | 0.8 (`artifacts/eval/b5_threshold.json`) | 0.8 via `open_groups` (lines 215-235) |
| Window | 3 days (`WINDOW_DAYS`) | - | 3 days |
| Templated cut-off | 20 per day (`TEMPLATE_N`) | not tuned | 20 |

**Retrieval results** (`outputs/thesis/results/grouping.md`, `vectordb_retrieval.csv`).

| Method | W36 (selection) Recall@3 | W36 Precision@3 | W36 MRR | W37 (locked) Recall@3 | W37 Precision@3 | W37 MRR |
|---|---|---|---|---|---|---|
| Embeddings (Qdrant) | 0.861 (0.852-0.871) | 0.753 (0.742-0.763) | 0.813 (0.804-0.823) | 0.896 (0.887-0.904) | 0.799 (0.789-0.808) | 0.850 (0.841-0.858) |
| Embeddings, same-category filter | 0.870 (0.861-0.880) | 0.760 (0.751-0.770) | 0.822 (0.813-0.831) | 0.897 (0.888-0.905) | 0.801 (0.792-0.810) | 0.853 (0.844-0.861) |
| TF-IDF cosine | 0.861 (0.851-0.870) | 0.747 (0.737-0.757) | 0.811 (0.801-0.820) | 0.892 (0.883-0.900) | 0.783 (0.773-0.793) | 0.843 (0.834-0.851) |
| Random past ticket | 0.445 (0.431-0.458) | 0.209 (0.201-0.216) | 0.344 (0.334-0.354) | 0.495 (0.482-0.509) | 0.228 (0.221-0.236) | 0.376 (0.366-0.386) |
| Random, same category | 0.694 (0.680-0.706) | 0.489 (0.478-0.501) | 0.600 (0.588-0.612) | 0.733 (0.721-0.746) | 0.527 (0.516-0.538) | 0.635 (0.624-0.646) |

W36: 5,000 queries (of 42,049), 61,146 candidates, chance precision 0.239. W37: 5,000 queries (of 29,671), 96,895
candidates, chance precision 0.256. Embeddings minus TF-IDF (paired): W36 MRR +0.002 (-0.004 to +0.009), precision@3
+0.006 (+0.000 to +0.011); W37 MRR +0.007 (+0.001 to +0.014), precision@3 +0.015 (+0.010 to +0.021). Decision on
W36: embeddings do not beat TF-IDF on both, so the product keeps TF-IDF. Qdrant replay: 20 of 30 queries return the
same top 5 in the same order, 30 of 30 the same top-5 similarity values. 291,885 tickets were embedded at that run.

**S5 grouping at the chosen threshold 0.8** (`grouping.md`):

| Week | Tickets | Groups 2+ | Share grouped | Largest | Truth pairs | Recall | Cause purity | Chance purity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| W35 | 65,800 | 5,877 | 0.848 | 1,175 | 4,082 | 0.457 | 0.898 | 0.205 |
| W36 | 107,192 | 9,228 | 0.860 | 1,471 | 8,278 | 0.450 | 0.946 | 0.200 |
| W37 | 94,960 | 8,355 | 0.857 | 1,321 | 4,386 | 0.403 | 0.935 | 0.242 |
| W40 (partial) | 23,933 | 2,301 | 0.834 | 884 | 511 | 0.450 | 0.965 | 0.273 |

S5 threshold selection (W35 + W36 mean): 0.80 recall 0.453 / purity 0.922 / F1 0.608; 0.85: 0.376 / 0.923 / 0.535;
0.90: 0.319 / 0.937 / 0.476; 0.95: 0.227 / 0.943 / 0.366.

**F8 threshold curve** (`threshold_curve`, lines 486-528; `grouping_threshold.md`). Selection-week means:

| Threshold | Recall | Purity | F1 |
|---:|---:|---:|---:|
| 0.600 | 0.653 | 0.875 | 0.748 |
| 0.650 | 0.647 | 0.883 | 0.747 |
| 0.700 | 0.578 | 0.898 | 0.703 |
| 0.750 | 0.500 | 0.913 | 0.646 |
| **0.800 (chosen)** | 0.453 | 0.922 | 0.608 |
| 0.850 | 0.376 | 0.923 | 0.535 |
| 0.900 | 0.319 | 0.937 | 0.476 |
| 0.950 | 0.227 | 0.943 | 0.366 |
| 0.975 | 0.160 | 0.958 | 0.274 |

W37 at 0.8: recall 0.403 (0.389-0.418), random recall 0.001; purity 0.935 (0.893-0.963), random purity 0.248; open
share grouped 0.783 (29,007 tickets still open).

**B5 results** (`grouping_duplicates.md`). Selection: 0.80 recall 0.378 / purity 0.911 / F1 0.534; 0.85: 0.308 /
0.914 / 0.461; 0.90: 0.250 / 0.924 / 0.394; 0.95: 0.173 / 0.943 / 0.293. Chosen 0.8.

| Week (role) | Tickets (templated removed) | Grouped | Group size median / p95 / max | SNOW-linked pair recall | Pair precision vs SNOW links (lower bound) | Root-cause purity | Random purity | Merged triage steps |
|---|---:|---|---|---|---|---|---|---:|
| W35 (selection) | 51,482 | 77.0% | 3 / 25 / 331 | 0.389 (0.372-0.408) | 0.027 (0.012-0.049) | 0.914 (0.878-0.942) | 0.186 | 34,032 |
| W36 (selection) | 80,345 | 78.6% | 3 / 25 / 395 | 0.366 (0.351-0.380) | 0.027 (0.013-0.045) | 0.908 (0.866-0.938) | 0.181 | 54,675 |
| W37 (locked) | 72,053 | 78.2% | 3 / 25 / 310 | 0.361 (0.343-0.380) | 0.012 (0.006-0.021) | 0.921 (0.886-0.950) | 0.218 | 48,534 |
| W38 (new) | 75,793 | 77.7% | 3 / 25 / 276 | 0.391 (0.377-0.406) | 0.046 (0.011-0.107) | 0.919 (0.886-0.944) | 0.189 | 50,849 |
| W39 (new) | 79,745 | 77.9% | 3 / 26 / 339 | 0.357 (0.342-0.371) | 0.013 (0.009-0.020) | 0.898 (0.867-0.926) | 0.186 | 53,634 |
| W40 (new) | 77,463 | 78.4% | 3 / 26 / 645 | 0.367 (0.351-0.382) | 0.010 (0.006-0.018) | 0.916 (0.874-0.946) | 0.205 | 52,585 |
| W41 (new) | 64,071 | 76.5% | 3 / 25 / 337 | 0.289 (0.271-0.308) | 0.005 (0.004-0.008) | 0.909 (0.866-0.950) | 0.206 | 42,155 |

W37 comparison: S5 text only, all 94,967 tickets: grouped 85.7%, size 3 / 31 / 1,321, recall 0.403 (0.389-0.418),
purity 0.935 (0.889-0.962). Text only, templated removed: 81.6%, 3 / 24 / 382, recall 0.372 (0.354-0.391), purity 0.913
(0.863-0.948). Templated tickets left out per week: W35 14,318; W36 26,847; W37 22,914; W38 29,470; W39 24,819; W40
23,260; W41 27,017.

**Source files.** `orion_ew/vectordb.py`, `orion_ew/duplicates.py`, `orion_ew/retrieval_eval.py` (T34, the older
retrieval study with the deployed hybrid; results `retrieval.md`, 2026-10-09); results `grouping.md`, `grouping.csv`
(2026-10-09 21:20), `vectordb_retrieval.csv` (2026-10-09 21:19), `grouping_threshold.md` (2026-10-11 16:50),
`grouping_duplicates.md` (2026-10-11 18:48). These do not use the predictor, so model staleness does not apply;
but the ticket index changed after them (`artifacts/ticket_meta.parquet` 2026-10-11 18:46).

**Discrepancies.**

- W37 has 94,960 tickets in `grouping.md` / F8 but 94,967 in B5: the index grew between runs.
- F8 calls W40 "the latest embedded week (partial)" with 23,933 tickets; B5 (later) has W40 with 100,723 tickets and
  W41. F8 ran before the index top-up.
- On the wider F8 sweep the selection F1 peaks at 0.6, not at the chosen 0.8; the code keeps 0.8 by design.
- `duplicates.DEFAULT_T = 0.85` differs from the chosen 0.8; it is used only if `b5_threshold.json` is missing.
- B5 W39 text-only pair precision is 0.366 (0.015-0.523) with a largest group of 3,471 tickets, an outlier against
  the other weeks (0.009-0.059).

**Could not verify.** The current number of Qdrant points after the daily upserts (**NOT FOUND** in any result file);
the hand check of 50 groups (`outputs/labelling/group_check_50.csv`) has no reported result (**NOT FOUND**); the
"99.9% of tickets have a CI class" figure in the B5 header is hard-coded text.

### 10.7 Model checks - M1, M3, M5, M8, D10/D11, F6, B8

These studies test the production predictor itself: what it adds beyond device type (M1), whether it learns
"files tickets" rather than device health (M3), how it does on new weeks (M5, F6, B8), what its errors look like
(M8), and the D10 / D11 design decisions.

Common settings (production, from `orion_ew/config.py` and `artifacts/tuned_params.json`):

| Setting | Code default | Tuned | Production |
|---|---|---|---|
| LOOKBACK / GAP | 30 / 3 days | lookback 21 | 21 / 3 (18-day window) |
| MIN_COVERAGE (telemetry days) | 7 | 14 | 14 |
| Predictor | - | Extra Trees, 400 trees, min_samples_leaf 5, class_weight balanced, max_depth None; profile codes on | same |
| `EXCLUDE_VIRTUAL` (D10, config line 59) | True | - | True |
| `OTHER_TICKETS_AS_NEGATIVES` (D11, config line 63) | True | - | True |
| `RECENT_TICKET_DAYS` (config line 53) | 14 | - | 14 |
| Hardware-model ticket rate baseline | m-estimate, `SMOOTH = 20` (`baselines.py`, line 15) | - | - |

#### M1 - What telemetry adds beyond device type

**Method** (`orion_ew/beyond_type.py`). Four scores per fold (W35 -> W36, W36 -> W35, W35+W36 -> W37), each trained
on the training fold only (`predictions`, lines 50-66): full model (telemetry + profile), telemetry only, profile only,
hardware-model ticket rate. Paired DeLong and paired bootstrap PR-AUC vs the full model (`compare`, lines 69-83).
Within-model ROC-AUC as in 10.5 (`within_auc`, lines 30-39); pooled pairs must share fold and model (line 71).

**Results** (`outputs/thesis/results/m1_beyond_device_type.md`; 66 hardware models have both classes).

| Score | Locked W37 ROC-AUC | Locked within-model | Pooled ROC-AUC (12,719 rows, 949 positive) | Pooled DeLong p vs full | Pooled within-model |
|---|---|---|---|---|---|
| Full model | 0.714 (0.686-0.740) | 0.541 (0.499-0.584) | 0.698 (0.682-0.715) | - | 0.573 (0.548-0.600) |
| Telemetry only | 0.682 (0.652-0.711) | 0.538 (0.495-0.580) | 0.664 (0.646-0.681) | 1.74e-25 | 0.570 (0.546-0.596) |
| Profile only | 0.671 (0.641-0.699) | 0.509 (0.504-0.516) | 0.653 (0.637-0.671) | 2.98e-07 | 0.505 (0.499-0.510) |
| Hardware-model ticket rate | 0.710 (0.681-0.739) | 0.500 (0.500-0.500) | 0.684 (0.667-0.701) | 0.083 | 0.500 (0.500-0.500) |

On W37 the full model and the hardware-model rate are level (DeLong p = 0.737). Pooled, telemetry alone ranks devices
within the same hardware model at 0.570 (0.546-0.596); the CI excludes 0.5.

#### M3 - Linkability control

**Method** (`orion_ew/linkability.py`). Three groups: device-health ticket, other ticket (first ticket not device
health), clean control. Models are trained on device health vs clean controls only (`predictions`, line 43:
`prod = grp != "other"`), plus one full model trained on linked devices only (device health vs other tickets).
Contrasts: health vs other (the control), other vs clean, health vs clean. Pooled = fold-stratified ROC-AUC.

**Results** (`outputs/thesis/results/m3_linkability.md`; W37: 334 device-health, 1,153 other-ticket, 2,710 clean).

| Score | Health vs other, W37 | Health vs other, pooled | Other vs clean, pooled | Health vs clean, pooled |
|---|---|---|---|---|
| Full model | 0.561 (0.523-0.598) | 0.518 (0.495-0.540) | 0.791 (0.782-0.800) | 0.782 (0.766-0.798) |
| Telemetry only | 0.557 (0.520-0.595) | 0.505 (0.482-0.529) | 0.755 (0.746-0.764) | 0.739 (0.722-0.757) |
| Profile only | 0.538 (0.500-0.574) | 0.503 (0.479-0.526) | 0.776 (0.767-0.785) | 0.761 (0.746-0.776) |
| Hardware-model ticket rate | 0.560 (0.523-0.597) | 0.524 (0.501-0.546) | 0.756 (0.747-0.765) | 0.753 (0.736-0.770) |
| Full model trained on linked devices only | 0.685 (0.652-0.718) | 0.676 (0.655-0.696) | - | - |

Per other-ticket type (full model, W37, vs device health): Access / Account 0.537 (0.493-0.580); Network 0.634
(0.570-0.692); Peripheral / Accessory 0.625 (0.578-0.669); Software / Application 0.534 (0.491-0.577).

#### M5 - Frozen model on the new weeks W38-W41

**Method** (`orion_ew/frozen_eval.py`). The model frozen on 13 Sep (`artifacts/frozen/2026-09-13/`) scores
14 Sep - 10 Oct. Positives: first device-health ticket in the period; other-ticket negatives: first ticket in the period
is not device health and no device-health ticket in the period; clean controls: no ticket in any pulled SNOW week,
reference dates drawn from the positives' dates (`cohort`, lines 35-68). Leak guard (lines 45-49), verbatim:

```python
    # No ticket of any kind in the RECENT_TICKET_DAYS before the reference ticket: a new warning, not a known problem.
    t = inc[["host", "opened_at"]].merge(cand[["host", "opened_at"]].rename(columns={"opened_at": "ref"}), on="host")
    recent = set(t.loc[(t["opened_at"] < t["ref"]) &
                       (t["opened_at"] >= t["ref"] - pd.Timedelta(days=C.RECENT_TICKET_DAYS)), "host"])
    cand = cand[~cand["host"].isin(recent)]
```

Scores compared (`scores`, lines 71-90): frozen model (primary, clean test), current model (secondary, post-hoc),
hardware-model rate on the current training set, and the same rate fitted on the frozen-time training set
(`artifacts/pre_s0/`, the fair baseline). The D11 check (`d11_check`, lines 125-141) retrains the current setup with
and without other-ticket negatives, averaged over 3 seeds.

**Results** (`outputs/thesis/results/m5_frozen_new_weeks.md`; 1,250 device-health, 5,535 other-ticket, 8,225 clean
controls; frozen model on its own W37: ROC-AUC 0.768).

| Contrast | Frozen model | Current model (post-hoc) | HW rate (current) | HW rate, frozen-time |
|---|---|---|---|---|
| vs clean controls | 0.692 (0.676-0.706) | 0.749 (0.735-0.762), p = 1.54e-16 | 0.736 (0.723-0.749) | 0.682 (0.666-0.696), p = 0.101 |
| vs other tickets | 0.603 (0.585-0.620) | 0.557 (0.538-0.577), p = 6.85e-07 | 0.558 (0.539-0.577) | 0.609 (0.590-0.628), p = 0.434 |
| vs everyone | 0.656 (0.640-0.671) | 0.672 (0.657-0.687), p = 0.0373 | 0.664 (0.650-0.679) | 0.653 (0.637-0.668), p = 0.6 |

ROC-AUC (95% CI), DeLong p vs the frozen model. PR-AUC vs everyone: frozen 0.177, current 0.190 (base 0.083).
By week (frozen vs everyone): W38 0.679, W39 0.666, W40 0.655, W41 0.616. D11 check vs other tickets: clean controls
only 0.493 (0.474-0.513) vs with other-ticket negatives 0.556 (0.538-0.576), p = 2.31e-35; vs clean controls 0.772
(0.759-0.785) vs 0.749 (0.736-0.762), p = 2.25e-13.

#### M8 - Error analysis on the locked week

**Method** (`orion_ew/error_analysis.py:groups`, lines 31-43). From `artifacts/eval/w37_predictions.parquet`: the 50
highest-scored negatives (false alarms), the 30 lowest-scored positives (misses), the 50 highest-scored positives
(true alerts), and 200 random negatives from the lower half of scores. Mann-Whitney tests vs true alerts; Fisher exact
test per issue type for the misses. A review sheet goes to `outputs/labelling/m8_error_review.csv` (internal).

**Results** (`outputs/thesis/results/m8_error_analysis.md`; W37: 4,197 devices, 334 positives; false alarms score
>= 0.228, misses <= 0.045).

| Reading (median) | True alert | False alarm | Miss | Healthy, low score | p false alarm vs true | p miss vs true |
|---|---:|---:|---:|---:|---:|---:|
| Hardware-model ticket rate | 0.277 | 0.277 | 0.0449 | 0.0449 | 0.00645 | 1.92e-14 |
| Perf events / day | 153 | 143 | 13.4 | 12.5 | 0.0217 | 4.51e-06 |
| App crashes / day | 1.42 | 0.158 | 0.395 | 0.553 | 0.0117 | 0.0923 |
| Memory use % | 48.6 | 43.4 | 65.7 | 65.1 | 0.0798 | 3.8e-05 |
| CPU use % | 3.05 | 2.95 | 13 | 11.7 | 0.117 | 1.34e-08 |
| Disk free GB (last) | 295 | 302 | 166 | 158 | 0.495 | 0.000176 |

Hardware models: true alerts 3 distinct models (top 3 = 100%); false alarms 11 (80%); misses 17 (50%; top: Mac16,7
with 8). Issue types among misses: no Fisher p below 0.05 (smallest 0.184, Hardware Fault 20 of 30 misses).

#### D10 / D11 - Exclude VMs, add other-ticket negatives

**Method** (`experiments/d10_d11_study.py`). Four training settings (current, D10, D11, D10 + D11) on the protocol
folds, all scored on the same D10 + D11 test rows. E1 = vs clean controls, E2 = vs other tickets, E3 = vs everyone
with fleet weights. Leak guard (lines 58-59), verbatim:

```python
            trm = (df["week"].isin([w_ for w_ in fname.split(" -> ")[0].split("+")])).to_numpy()
            trm &= ~df["host"].isin(t["host"]).to_numpy()   # control weeks differ by setting: no test host trains
```

**Results** (`outputs/thesis/results/d10_d11_negatives.md`; 967 device-health, 3,668 other-ticket, 8,593 clean rows).
Mean gain vs current on the selection folds:

| Setting | E1 vs controls | E2 vs other tickets | E3 vs all | E3 fleet PR-AUC | E3 top-50 fleet precision |
|---|---|---|---|---|---|
| D10 VMs out | +0.002 (both folds) | +0.005 | +0.002 | +0.000 (both folds) | -0.003 |
| D11 other-ticket negatives | -0.045 | +0.080 (both folds) | -0.008 | +0.001 | -0.002 |
| D10 + D11 | -0.030 | +0.071 (both folds) | +0.000 | +0.001 | +0.000 |

Locked W37, D10 + D11: E1 0.749, E2 0.625, E3 0.712, fleet PR-AUC 0.041, top-50 fleet precision 0.061 (current: 0.791,
0.566, 0.724, 0.050, 0.061).

#### F6 - Fleet-scale numbers on W38-W41

**Method** (`orion_ew/fleet_new_weeks.py`). Uses the M5 predictions. Each clean control stands for a share of the
eligible no-ticket fleet (`fleet_weights`, lines 26-39); device-health and other-ticket devices count once. "N alerts a
day" = top N x 27 fleet devices over the 27-day period.

**Fleet assumption** (from the result file): 367,084 Orion devices (27 Jul - 13 Sep; `FLEET_ORION_DEVICES`, config
line 134) minus 2,781 ticket devices = 364,303; eligible share 84.4% of 9,748 clean controls -> 307,385 eligible fleet
devices; one control stands for 37. Fleet base rate 0.00398.

| Score | Role | Fleet PR-AUC | / base rate | Precision @ 10/day | Precision @ 50/day | Recall @ 50/day |
|---|---|---|---|---|---|---|
| Frozen model | primary (clean test) | 0.0175 (0.0140-0.0258) | 4.4x | 0.073 (0.018-0.153) | 0.073 (0.053-0.093) | 0.080 |
| Current model | secondary (post-hoc) | 0.0253 (0.0198-0.0373) | 6.4x | 0.107 (0.039-0.189) | 0.086 (0.059-0.102) | 0.093 |
| HW rate (current) | baseline | 0.0162 (0.0130-0.0222) | 4.1x | 0.096 (0.042-0.184) | 0.071 (0.053-0.085) | 0.077 |
| HW rate, frozen-time | baseline | 0.0126 (0.0104-0.0165) | 3.2x | 0.067 (0.021-0.104) | 0.070 (0.043-0.085) | 0.076 |

#### B8 - Operational outcomes

**Method** (`orion_ew/outcomes.py`). The frozen model scores the whole monitored fleet every day from 14 Sep
(`fleet_scores`, lines 32-60); High = top 10 / day, Elevated = top 50 / day. Known problems are not ranked
(`alerts`, lines 70-79), verbatim:

```python
def alerts(df, inc, score, k):
    """Daily top-k devices by score, known problems (ticket in the previous 14 days) excluded."""
    t = inc[["host", "day"]].drop_duplicates()
    out = []
    for d, g in df.groupby("d"):
        recent = set(t.loc[(t["day"] < d) & (t["day"] >= d - pd.Timedelta(days=C.RECENT_TICKET_DAYS)), "host"])
        g = g[~g["host"].isin(recent)]
        top = g.iloc[EV._desc_order(g[score].to_numpy())[:k]]
        out.append(top[["host", "d"]])
    return pd.concat(out, ignore_index=True)
```

Tickets: first device-health ticket with no ticket in the 14 days before, kept only if the whole look-back lies in the
scoring period (`new_tickets`, lines 82-90). Lead time = days from the first alert in the look-back to the ticket.

**Results** (`outputs/thesis/results/outcomes.md`; 14 Sep - 09 Oct, 26 days, about 19,853 devices a day; look-back 14
days, tickets from 28 Sep, 655 tickets).

| Budget | Score | Alerted before the ticket | Median lead, days (95% CI) | Distinct devices alerted | Alerts followed by a device-health ticket within 14 days |
|---|---|---|---|---:|---|
| High (10/day) | Frozen model | 0.009 (0.004-0.020) | 12 (6-14) | 66 | 0.158 (0.118-0.207) |
| High (10/day) | HW rate, frozen-time | 0.018 (0.011-0.032) | 12 (10-14) | 171 | 0.085 (0.057-0.125) |
| High (10/day) | Random | 0.009 (0.004-0.020) | 4 (2-12) | 259 | 0.031 (0.016-0.060) |
| Elevated (50/day) | Frozen model | 0.023 (0.014-0.037) | 14 (7-14) | 186 | 0.112 (0.096-0.130) |
| Elevated (50/day) | HW rate, frozen-time | 0.037 (0.025-0.054) | 12 (11-14) | 300 | 0.085 (0.071-0.102) |
| Elevated (50/day) | Random | 0.046 (0.032-0.065) | 7 (4-10) | 1,260 | 0.030 (0.022-0.041) |

CUSUM change-point lead (B1 detector, 171 new device-health tickets vs 8,659 no-ticket devices): ">= 1 metric" alarm
before the ticket 0.971 (0.933-0.987) vs 0.948 (0.943-0.952), ratio 1.02; ">= 3 metrics" 0.953 (0.910-0.976) vs 0.930
(0.924-0.935), ratio 1.03. Triage steps saved come from B5 (10.6), for example W37 48,534 (6,933 per day).

**Source files and staleness.**

| Result file | Modified | vs model (2026-10-10 14:01) / tuned params (13:51) |
|---|---|---|
| `m1_beyond_device_type.md` | 2026-10-10 14:23 | newer |
| `m3_linkability.md` | 2026-10-10 14:24 | newer |
| `m5_frozen_new_weeks.md` | 2026-10-11 17:23 | newer |
| `m8_error_analysis.md` | 2026-10-10 14:25 | newer; reads `w37_predictions.parquet` (2026-10-10 13:54, after tuned params, 7 min before `model.joblib` was saved) |
| `d10_d11_negatives.md` / `.json` | 2026-10-10 10:08 | **older than both - stale**; trained with the settings in force before the 13:51 retune |
| `fleet_new_weeks.md` | 2026-10-11 17:24 | newer |
| `outcomes.md` | 2026-10-11 18:48 | newer |

Other result files of section 10 older than the model: `s1_log_templates.md` (2026-10-10 08:56), `grouping.md` /
`grouping.csv` (2026-10-09 21:20), `vectordb_retrieval.csv` (2026-10-09 21:19). None of these uses the predictor.

**Discrepancies.**

- M3 trains "the production target (device health vs clean controls)" (`linkability.py`, line 43), but production
  uses D11 (other-ticket devices as negatives, config line 63). M3 numbers describe the pre-D11 target.
- M3 says "95% CIs: DeLong (locked)", but `evaluation.auc_with_ci` (lines 160-170) returns a stratified bootstrap CI.
- M8: the docstring calls false alarms "clean controls", but under D11 the negatives in `w37_predictions.parquet`
  include other-ticket devices (`groups`, line 38 takes all `y == 0`). The report text "true alerts log far more
  performance events (153 a day vs 143 ...)" (line 121) overstates a small gap.
- B8 divides W41 merged triage steps by 7 days, but W41 is partial.

**Could not verify.** How many M8 false alarms are clean controls vs other-ticket devices (not reported); the fleet
size for W38-W41 (dry run only, as the F6 file states).

## 11. Ticket side

This section covers what the product does with ServiceNow tickets: the text model (Signal A), the root-cause
memory, similar-incident retrieval and the triage queue. Settings are read from the code, from
`artifacts/tuned_params.json` and, where possible, from the saved production objects. Reference dates:
`artifacts/tuned_params.json` 2026-10-10 13:51, `artifacts/text_model.joblib` 2026-10-10 13:54,
`artifacts/root_cause_memory.joblib` 2026-10-10 14:01.

How a setting is chosen (`orion_ew/config.py:load_tuned`, lines 157-162, and lines 165-176): the code default is
used only when `artifacts/tuned_params.json` is missing or `ORION_IGNORE_TUNED` is set (the tuning studies set it).
Otherwise the tuned value wins.

### 11.1 Text model (Signal A)

**What it predicts.** The probability that a ticket will need a hardware-type fix, from the words the user wrote.
It is trained in the pipeline step `labels` (`orion_ew/labels.py:run`, lines 193-201) and used by the triage queue
(`orion_ew/labels.py:text_hardware_proba`, lines 204-207).

**Target (label).** The label comes from how the ticket was fixed, not from what it says.

1. `label_incidents` (lines 125-136) reads the fix part of the close notes (`fix_section`, lines 96-108) plus the
   close code, and gives each ticket one of 11 resolution classes by keyword rules (`RESOLUTION_RULES`, lines
   45-79), or "Unresolved / other".
2. `resolution_target` (lines 139-144) turns the class into a label:
   - 1 = hardware-type fix (`HW_RES`, lines 88-89): Hardware replaced / repaired, Reimage / rebuild, Disk cleanup,
     Restart / power cycle, Driver / patch update.
   - 0 = software-type fix (`SW_RES`, line 90): Software fix / reinstall, Access / account fix.
   - -1 = dropped: Network fix, Auto-cleared / monitoring, Known problem / workaround, User guidance / no fault,
     Unresolved / other.

**Inputs (features).** Only the ticket title and description, joined with a space (`text_dataset`, line 167). No
category, no close notes, no telemetry. The text goes through TF-IDF (at most 50,000 terms) and then the classifier.
Logistic regression has `predict_proba`, so no extra calibration is added (`orion_ew/estimators.py:_with_proba`,
lines 152-154).

Close notes are kept out of the inputs. They feed only the label (`resolution`), verbatim
`orion_ew/labels.py:label_incidents` (lines 125-136):

```python
def label_incidents(inc):
    text = ticket_text(inc)
    res_text = [(fix_section(n) + " " + c).lower() if fix_section(n) or not n.strip() else ""
                for n, c in zip(inc["close_notes"].fillna(""), inc["close_code"].fillna(""))]
    out = inc.copy()
    out["issue_type"] = ["Software / Application" if NOT_DEVICE_RE.search(t) else
                         "Peripheral / Accessory" if PERIPHERAL_RE.search(t) else _best(t, _ISSUE_RE, "Other")
                         for t in text]
    out["resolution"] = [_best(t, _RES_RE, "Unresolved / other") if t.strip() else "Unresolved / other"
                         for t in res_text]
    out["is_hardware"] = out["issue_type"].isin(C.HW_ISSUE_TYPES)
    return out
```

Target, templates and inputs, verbatim `orion_ew/labels.py` (lines 139-168):

```python
def resolution_target(resolution):
    if resolution in HW_RES:
        return 1
    if resolution in SW_RES:
        return 0
    return -1


def ticket_template(df):
    """Ticket title with digits removed - catalog tickets share a template, so splits can hold whole templates out."""
    return df["short_description"].fillna("").str.lower().str.replace(r"\d+", "#", regex=True).str.strip()


def strict_template(df):
    """First 4 words of the title with digits and punctuation removed: also merges near-duplicate templates (T11)."""
    words = df["short_description"].fillna("").str.lower().str.replace(r"[^a-z ]", " ", regex=True).str.split()
    return words.str[:4].str.join(" ")


def strict_template_auc(lab, x, y):
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=C.RANDOM_STATE)
                  .split(x, y, strict_template(lab).values))
    return float(roc_auc_score(y[te], E.build_text().fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]))


def text_dataset(inc):
    y_all = inc["resolution"].map(resolution_target)
    lab = inc[y_all >= 0]
    x = (lab["short_description"].fillna("") + " " + lab["description"].fillna("")).values
    return lab, x, y_all[y_all >= 0].values, ticket_template(lab).values
```

The model pipeline, verbatim `orion_ew/estimators.py:text_pipeline` (lines 143-145) and `build_text`
(lines 176-179):

```python
def text_pipeline(name):
    est, _, _ = TEXT_FAMILIES[name]
    return Pipeline([("tfidf", TfidfVectorizer(max_features=50000)), ("clf", clone(est))])
```

```python
def build_text(cfg=None):
    cfg = cfg or C.TEXT_MODEL_CFG
    pipe = text_pipeline(cfg["algorithm"]).set_params(**_fix(cfg["params"]))
    return _with_proba(pipe)
```

**Settings.** Production values were read from the saved pipeline in `artifacts/text_model.joblib`.

| Setting | Code default (`orion_ew/config.py`, lines 151-153) | Tuned (`artifacts/tuned_params.json` `text_model`) | Production (saved pipeline) | Which wins |
|---|---|---|---|---|
| Algorithm | Logistic Regression | Logistic Regression | Logistic Regression | same |
| `C` | 30 | 10 | 10 | tuned |
| `class_weight` | balanced | None | None | tuned |
| `ngram_range` | (1, 2) | [1, 2] | (1, 2) | same |
| `min_df` | 1 | 1 | 1 | same |
| `sublinear_tf` | True | False | False | tuned |
| `max_features` | 50,000 (fixed in `text_pipeline`, line 145) | not tuned | 50,000 | code |
| `max_iter` | 3,000 (`orion_ew/estimators.py:TEXT_FAMILIES`, line 91) | not tuned | 3,000 | code |
| Random seed for splits | 42 (`config.py` line 48) | - | 42 | code |

The final model is refit on all labelled tickets after the test splits (`train_text_model`, line 185).

**The three split types.** `train_text_model` scores the same settings three ways. Verbatim
`orion_ew/labels.py:train_text_model` (lines 171-186):

```python
def train_text_model(inc, log=print):
    """Signal A: learn P(hardware root cause) from ticket words, labeled by how it was fixed."""
    lab, x, y, groups = text_dataset(inc)
    pipe = E.build_text()
    x_tr, x_te, y_tr, y_te = train_test_split(x, y, test_size=0.2, stratify=y, random_state=C.RANDOM_STATE)
    proba = pipe.fit(x_tr, y_tr).predict_proba(x_te)[:, 1]
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=C.RANDOM_STATE).split(x, y, groups))
    g_proba = E.build_text().fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]
    metrics = {"algorithm": C.TEXT_MODEL_CFG["algorithm"], "n_labeled": int(len(y)), "n_hardware": int(y.sum()),
               "test_auc": float(roc_auc_score(y_te, proba)),
               "test_f1_macro": float(f1_score(y_te, (proba >= 0.5).astype(int), average="macro")),
               "unseen_template_auc": float(roc_auc_score(y[te], g_proba)),
               "strict_template_auc": strict_template_auc(lab, x, y),
               "unseen_template_f1_macro": float(f1_score(y[te], (g_proba >= 0.5).astype(int), average="macro"))}
    pipe = E.build_text().fit(x, y)
    joblib.dump({"pipeline": pipe, "metrics": metrics}, C.TEXT_MODEL)
```

Results from `artifacts/model_card.json` (`text_model` block, copied from `text_model.joblib`): 84,323 labelled
tickets, 56,444 with a hardware-type fix. Values rounded to 4 decimals.

| Split | How the 20% test set is drawn | ROC-AUC | Macro-F1 (threshold 0.5) |
|---|---|---:|---:|
| Random | stratified by label; the same template can be in train and test | 0.9888 | 0.9593 |
| Unseen template | whole templates held out; template = title with digits replaced by `#` | 0.9871 | 0.9527 |
| Strict template | whole groups held out; group = first 4 words of the title, letters only | 0.9748 | NOT FOUND (not computed) |

The pipeline log calls the strict-template AUC the "headline" (`train_text_model`, lines 187-189).

**Tuning (study 3)** - `orion_ew/tuning/text.py:run` (lines 24-105), results in `outputs/tuning/3_text_summary.txt`.

- Data: the same 84,323 tickets. 28,211 distinct templates; the largest covers 1.4% of tickets.
- Final test: 20% of templates held out (`GroupShuffleSplit`, seed 42, line 27).
- Selection: 3-fold `GroupKFold` by template on a 15,000-ticket sample of the training part (`TUNE_SAMPLE`,
  `FOLDS`, lines 20-21); highest mean CV ROC-AUC wins.
- Grid: 7 families x the TF-IDF grid (`orion_ew/estimators.py`: `TFIDF_GRID`, line 88; `TEXT_FAMILIES`,
  lines 90-104), 264 combinations.

| Family | Combos | CV AUC | ± std | Held-out AUC (unseen templates) | Held-out F1 |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 80 | 0.9800 | 0.0001 | 0.9871 | 0.9527 |
| SGD | 48 | 0.9796 | 0.0003 | 0.9859 | 0.9481 |
| Linear SVM | 32 | 0.9794 | 0.0001 | 0.9859 | 0.9513 |
| Ridge | 24 | 0.9788 | 0.0003 | 0.9846 | 0.9495 |
| Passive Aggressive | 24 | 0.9775 | 0.0008 | 0.9813 | 0.9424 |
| Multinomial NB | 32 | 0.9743 | 0.0009 | 0.9749 | 0.9082 |
| Complement NB | 24 | 0.9739 | 0.0008 | 0.9746 | 0.9008 |

Memorisation gap of the chosen model: random split 0.9888 vs unseen templates 0.9871. Statistical ties (T16): the
winner is tied with three other logistic-regression settings (for example `C=10`, balanced, `sublinear_tf=True`:
diff -0.0002, p 0.158); one setting is worse (p 0.046).

**Discrepancies.**

- The module docstring says the text model is "tuned in experiments/signal_a_monthly_tuning.py (5,344
  combinations)" (`orion_ew/labels.py`, lines 5-6). The settings in use come from study 3 (264 combinations).
- Study 3 selects on the looser template groups and calls 0.9871 the "real skill"; the pipeline log calls the
  strict-template AUC (0.9748) the headline. Both are in the card; they measure different held-out groups.

### 11.2 Root-cause memory (modes B, C and Cd)

**What it is.** A library of past tickets on monitored devices whose fix is known. For a new case it returns the
likely root cause, the top-3 causes with a confidence, and up to 3 past incidents to refer to. Built in the pipeline
step `memory` (`orion_ew/memory.py:run`, lines 534-549) and saved to `artifacts/root_cause_memory.joblib` and
`artifacts/root_cause_cases.parquet`.

**Root cause.** The resolution class from 11.1 (what fixed the ticket). Classes with fewer than 15 cases become
"Other fix" (`MIN_CLASS`, line 36). "Unresolved / other" is not in the library (line 52).

**Modes.**

| Mode | When | Inputs | Causes |
|---|---|---|---|
| B | a ticket has just been opened | ticket text; telemetry window ending on the ticket day (`x_b`) | all 11 classes |
| C | a device is predicted to fail (no ticket yet) | telemetry window ending 3 days before the ticket (`x_c`) | all classes |
| Cd | same as C, the setting used for alerts | `x_c` | 6 device causes (`DEVICE_SCOPE`, lines 39-40): Hardware replaced / repaired, Restart / power cycle, Driver / patch update, Disk cleanup, Software fix / reinstall, Network fix |

The case library, verbatim `orion_ew/memory.py:build_cases` (lines 44-68):

```python
def build_cases(store, inc, lookback=None, min_coverage=None):
    """Every ticket on a monitored device with a known root cause.

    Returns (cases, x_b, x_c): x_b = telemetry up to the ticket (mode B, ticket just opened);
    x_c = telemetry ending GAP days earlier (mode C, what a prediction would have seen).
    """
    lookback = lookback or C.LOOKBACK
    min_cov = max(1, (C.MIN_COVERAGE if min_coverage is None else min_coverage) // 2)
    t = inc[inc["host"].fillna("").isin(store.index) & (inc["resolution"] != UNKNOWN_CAUSE)
            & (inc["opened_at"].dt.normalize() <= F.from_day(F.label_last_day(store)))].copy()
    ends = np.array([F.to_day(x) for x in t["opened_at"]])
    x_b, cov = F.feature_matrix(store, t["host"].tolist(), ends, lookback - C.GAP)
    x_c, cov_c = F.feature_matrix(store, t["host"].tolist(), ends - C.GAP, lookback - C.GAP)
    keep = (cov >= min_cov) & (cov_c >= 1)
    t, x_b, x_c = t[keep].reset_index(drop=True), x_b[keep], x_c[keep]
    counts = t["resolution"].value_counts()
    rare = set(counts[counts < MIN_CLASS].index)
    t["root_cause"] = t["resolution"].where(~t["resolution"].isin(rare), "Other fix")
    iso = t["opened_at"].dt.isocalendar()
    t["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    t["text"] = (t["short_description"].fillna("") + " " + t["description"].fillna("")).str.strip()
    t["fix_note"] = [L.fix_section(n)[:240] for n in t["close_notes"].fillna("")]
    cols = ["number", "host", "opened_at", "week", "root_cause", "issue_type", "short_description", "text",
            "fix_note", "category"]
    return t[cols], x_b, x_c
```

As in 11.1, the close notes are not an input: `text` is title + description; `fix_note` (first 240 characters of
the fix part) is only shown to engineers with the references.

**Methods compared (study 7).** `orion_ew/tuning/root_cause.py:evaluate` (lines 99-166):

- Case-based retrieval: 15 telemetry similarity functions (`TEL_SPECS`, lines 27-32: Jaccard on symptoms p80 / p90 /
  p95; Euclidean, Manhattan, cosine on z-scored telemetry; PCA-whitened 10 / 20 / 40 components; importance-weighted
  Euclidean; NCA 10 / 30 dims; random-forest proximity, min leaf 1 / 5 / 20) x k in {1, 3, 5, 10, 20, 40} x vote
  weighting {uniform, similarity} (lines 34-35). The class scores are a vote of the k nearest cases
  (`orion_ew/memory.py:knn_scores`, lines 261-271).
- Telemetry classifiers: 6 families, 24 settings including the class-prior baseline (`TELEMETRY_CLASSIFIERS`,
  `orion_ew/memory.py` lines 275-292).
- Mode B only: TF-IDF cosine retrieval, text classifiers (logistic regression 8 settings, Complement NB 3;
  lines 294-298), hybrid text + telemetry similarity (α 0 to 1 in steps of 0.1), late fusion (text weight 0.1 to
  0.9), early fusion (text SVD 50 / 100 + telemetry, LogReg or HistGB), stacking.
- Modes C / Cd only: every configuration also blended with the class prior, `(1-λ)·scores + λ·prior`,
  λ in {0.2, 0.4, 0.6} (`LAMBDAS`, line 42; lines 110-114).

**Protocol.** 2,745 cases (`outputs/tuning/7_root_cause_summary.txt`). Development weeks 2026-W35 and 2026-W36; the
untouched week 2026-W37 is scored once with memory = W35 + W36 (`run`, lines 239-243). On the development folds each
week is the query set and the other development week is the memory (lines 232-238). Selection,
`floor_pick` (lines 190-200): highest mean development macro-F1 among configurations whose development top-1 and
top-3 accuracy are at least the class-prior baseline's; if none, top-3 only; if none, highest top-3.

**Extra-table check (mode Cd).** `feature_sets` (lines 303-369) compares base telemetry with + each extra Orion table
on the same 644 of 999 device-cause cases that have extra data. Rule: adopt only if the best extra set beats the best
base set on every development week and by at least +0.02 macro-F1 (`MIN_GAIN`, line 43). Result: "ADOPTED - System
event log", mean gain +0.079, best method Random Forest with prior λ=0.2. This overrides the Cd board winner
(line 287).

**Settings.** Production values were read from the saved `RootCauseMemory` object.

| Setting | Code default (`orion_ew/memory.py`) | Tuned (`tuned_params.json` `root_cause`) | Production (saved object) | Which wins |
|---|---|---|---|---|
| Mode B method | hybrid α_text 0.5 + random-forest proximity (min leaf 5), k 20, similarity vote (`DEFAULT_B`, line 511) | Text Logistic Regression, `C=10`, `class_weight=balanced` | same as tuned | tuned |
| Mode B references | the hybrid neighbours | `ref_spec` = text (TF-IDF cosine) | `TextCosine` | tuned |
| Mode B, device not monitored | - | - | Text Logistic Regression `C=3`, `class_weight=None`, hard-coded (lines 419-421) | code |
| Mode C method | random-forest proximity (min leaf 5), k 20, similarity vote (`DEFAULT_C`, line 510) | Random Forest classifier (min leaf 5, balanced, no depth limit), prior λ 0.2, scope device, `extra_groups` = System event log | Random Forest, 300 trees, prior λ 0.2, 6 device causes, **135 inputs (base telemetry only)** | tuned, except `extra_groups` (ignored) |
| Mode C references | the retrieval neighbours | none saved | z-scored cosine (`build_reference_sim` fallback, line 507) | code |
| References per answer | 3, same cause as the top answer (`explain`, lines 434, 451-452) | - | 3 | code |
| Text features inside the memory | TF-IDF 1-2 grams, `min_df` 1, sublinear, 50,000 terms (`TextClassifier.fit`, lines 320-323; `TextCosine`, lines 228-239) | not tuned | same | code |
| Library size | - | - | 2,745 cases (mode B); 999 cases (mode C, device scope) | - |

How the memory scores and picks references, verbatim `orion_ew/memory.py:RootCauseMemory._scores` and `explain`
(lines 424-459):

```python
    def _scores(self, mode, x, text):
        cfg, m = self.cfg[mode], self.models[mode]
        if cfg["kind"] in ("retrieval", "hybrid"):
            y_mem = self.cases["root_cause"].to_numpy()[self.idx[mode]]
            sc = knn_scores(m.sim(x, text), y_mem, self.classes[mode], cfg["k"], cfg["weighting"])[0]
        else:
            sc = m.proba(x, text, self.classes[mode])
        lam = cfg.get("prior_blend", 0)
        return (1 - lam) * sc + lam * self.prior[mode] if lam else sc

    def explain(self, mode, x, text=None, k_refs=3):
        """Returns one dict per query row: root cause, confidence, top-3 causes and reference incidents."""
        n = len(x) if x is not None else len(text)
        text = np.array(text if text is not None else [""] * n, dtype=object)
        classes = self.classes[mode]
        if mode == "B" and x is None:
            scores = self.text_only.proba(None, text, classes)
            sim = self.text_refs.sim(None, text)
        else:
            scores = self._scores(mode, x, text)
            sim = self.refs[mode].sim(x, text)
        mem = self.cases.iloc[self.idx[mode]].reset_index(drop=True)
        y_mem = mem["root_cause"].to_numpy()
        out = []
        for i in range(n):
            order = np.argsort(-scores[i])[:3]
            cause = classes[order[0]]
            same = np.flatnonzero(y_mem == cause)
            ref_idx = same[np.argsort(-sim[i, same])[:k_refs]] if len(same) else []
            refs = [{"incident": mem.at[j, "number"], "date": str(mem.at[j, "opened_at"])[:10],
                     "device": mem.at[j, "host"], "title": mem.at[j, "short_description"],
                     "root_cause": mem.at[j, "root_cause"], "fix": mem.at[j, "fix_note"],
                     "similarity": float(sim[i, j])} for j in ref_idx]
            out.append({"root_cause": cause, "confidence": float(scores[i, order[0]]),
                        "top3": [(classes[o], float(scores[i, o])) for o in order], "references": refs})
        return out
```

The chosen mode-B model is a text classifier. Its `proba` uses only the text (`TextClassifier.proba`, lines
325-326), so the telemetry passed in for monitored devices does not change the answer.

**Study 7 winners** (`outputs/tuning/7_root_cause_summary.txt`, untouched week W37).

| Board | Winner (selection rule) | Test top-1 | Test top-3 | Test macro-F1 | Baseline top-1 / top-3 / macro-F1 |
|---|---|---:|---:|---:|---|
| B (new ticket) | Text Logistic Regression `C=10`, balanced | 63.7% | 89.7% | 0.378 | 42.2% / 69.6% / 0.054 |
| C (all causes) | Random Forest (min leaf 5, balanced) | 41.9% | 74.5% | 0.159 | 42.2% / 69.6% / 0.054 |
| Cd (device causes) | Random-forest proximity (min leaf 1), k 3, similarity, prior λ 0.4 | 34.0% | 77.2% | 0.219 | 26.4% / 78.9% / 0.070 |

Mode C over all causes does no better than the baseline at top-1, so it is not used. The production mode-C setting
(Random Forest, λ 0.2, base telemetry) also appears on the Cd board (`outputs/tuning/7_root_cause_results.json`,
`boards.Cd`): development macro-F1 0.1788, test top-1 0.3696, top-3 0.8185, macro-F1 0.2069.

**Results vs baseline on the locked week** - `orion_ew/root_cause_eval.py:run` (lines 46-101),
`outputs/thesis/results/root_cause.md` (2026-10-10 14:21). Memory and models from W35 + W36 only; baseline = list the
causes in training-frequency order; Wilson 95% CIs; exact McNemar test on the same tickets; macro-F1 with a paired
bootstrap (2,000). The file has no "data changed since study 7" note, so its numbers match the study.

| Mode | Metric | n | Model (95% CI) | Baseline (95% CI) | Diff | Model right only | Baseline right only | p |
|---|---|---:|---|---|---:|---:|---:|---|
| B: new ticket | top-1 | 799 | 0.637 (0.603-0.670) | 0.422 (0.388-0.456) | +0.215 | 223 | 51 | 8.07e-27 |
| B: new ticket | top-3 | 799 | 0.897 (0.874-0.917) | 0.696 (0.663-0.727) | +0.202 | 188 | 27 | 7e-31 |
| B: new ticket | macro-F1 | 799 | 0.378 (0.339-0.415) | 0.054 | +0.325 | - | - | < 0.0005 |
| Cd: alert | top-1 | 303 | 0.340 (0.289-0.395) | 0.264 (0.218-0.316) | +0.076 | 60 | 37 | 0.025 |
| Cd: alert | top-3 | 303 | 0.772 (0.722-0.816) | 0.789 (0.739-0.831) | -0.017 | 19 | 24 | 0.542 |
| Cd: alert | macro-F1 | 303 | 0.219 (0.173-0.263) | 0.070 | +0.149 | - | - | < 0.0005 |

The B6 report (`outputs/thesis/results/text_eval.md`, 2026-10-11 18:06) scores the same mode-B model on the same 799
tickets: macro precision 0.389 (0.350-0.431), macro recall 0.384 (0.345-0.421), macro F1 0.378 (0.339-0.415), micro F1
(accuracy) 0.637 (0.602-0.672); baseline macro F1 0.054, micro F1 0.422. Best classes: Access / account fix F1 0.855,
Hardware replaced / repaired 0.695. Never predicted: Auto-cleared / monitoring, Disk cleanup, Other fix.

Issue type (5 classes) is a different task (T28 telemetry head, `outputs/thesis/results/issue_type.md`): locked-week
top-1 0.563 (0.509-0.615) vs baseline 0.548 (0.494-0.600), McNemar p 0.125; top-3 0.904 vs 0.859, p 0.011. The
per-week gain (+0.008 / +0.004) is below the +0.02 rule, so it is **not adopted**.

**Reference retrieval.** When the winner is a classifier, study 7 picks a separate similarity for the references:
the retrieval configuration with the highest development reference precision@5 (`run`, lines 267-272). Mode B: TF-IDF
cosine on ticket text (dev ref P@5 53.8%). For mode Cd the board winner was a retrieval method, so its neighbours were
the references; the extra-table override (line 287) replaced the configuration without a `ref_spec`, so production
falls back to z-scored cosine. Retrieval quality is in 11.3.

**Where it is used.** Mode B in the triage queue (`orion_ew/triage.py:attach_root_cause`, lines 27-49). Mode C is
built but not attached to alerts: `predict.py` writes `root_cause = None` and `references = "[]"` for every device
(lines 113-114, 139; decision P3). `artifacts/alerts.parquet` has a null `root_cause` in all 19,990 rows.

**Discrepancies.**

- Production mode C comes from the extra-table study (Random Forest + System event log, λ 0.2), but `memory.run`
  never adds extra-table features: the saved forest has 135 inputs. So production runs a setting that was not the
  base-board winner, without the extra data that made it win.
- `root_cause.md` and `text_eval.md` say "as deployed", but for Cd they score the board winner (random-forest
  proximity, λ 0.4), not the production setting.
- Mode B is described as "text + telemetry" (triage, dashboard), but the chosen text classifier ignores telemetry.
  Unmonitored tickets use an untuned model (`C=3`, no class weight).
- The study 7 protocol says "Memory = earlier incidents, queries = later incidents", but on the development folds the
  W35 queries use W36 as memory (lines 232-238).
- `memory.py` docstring (line 1) says the memory is attached to predicted alerts; since P3 it is not. The study 7
  docstring says "26 classifier configurations"; the grid has 24.

### 11.3 Similar-incident retrieval

There are two lookups for "past incidents like this one".

| Lookup | Where in code | Similarity | Candidates | Used by |
|---|---|---|---|---|
| Memory references | `orion_ew/memory.py:RootCauseMemory.explain` (lines 434-459) | mode B: TF-IDF cosine on title + description (`TextCosine`, lines 228-239) | the 2,745 library cases **with the same cause as the top answer**; top 3 | triage queue (`references` column; dashboard `references_panel`) |
| Vector DB | `orion_ew/vectordb.py:similar` (lines 196-210) | cosine of all-MiniLM-L6-v2 embeddings in local Qdrant (see 10.6) | tickets fixed before the query time; optional same category; optional known cause only | read-only API `/ticket/{number}/similar` (`orion_ew/api.py:Similar`, lines 144-164) |

The Device 360 tab "Similar symptom cases" is a third, different list: knowledge-graph cases matched on symptoms
(`dashboard/views/device.py`, line 175), not text.

**"Only earlier tickets" guard.** A fix is known only once the ticket is resolved. The vector DB lookup filters on
it, verbatim `orion_ew/vectordb.py:similar` (lines 196-210):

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

The API calls it with the query ticket's own opened time, `known_cause=True`, no category filter, and `k` clamped to
1-20 (default 5) (`api.py`, lines 148-160). Unfixed tickets carry `fixed_ts` = 4e9, so they never pass the filter.

The evaluation of the memory references uses the same rule, verbatim `orion_ew/retrieval_eval.py:run`
(lines 77-79):

```python
        m, q = dev & scope & cases["fixed_at"].notna().to_numpy(), test & scope
        mem, qry = cases[m].reset_index(drop=True), cases[q].reset_index(drop=True)
        eligible = (mem["fixed_at"].to_numpy()[None, :] < qry["opened_at"].to_numpy()[:, None])
```

In production, `RootCauseMemory.explain` has **no** time filter: it searches the whole library. The library holds
only tickets with a known fix (closed tickets), so an open ticket is never its own reference, but a reference may have
been fixed after the query ticket was opened.

**Results - memory references (T34).** `outputs/thesis/results/retrieval.md` (2026-10-09 15:00). Queries = W37
incidents; memory = W35 + W36 incidents fixed before the query opened; relevant = same root cause; top 5 per query;
bootstrap CIs over queries (2,000). This test ranks all eligible incidents; it does not apply the production
"same cause as the top answer" restriction.

| Mode | Method | Queries | hit@1 | hit@3 | precision@3 | MRR | Chance precision |
|---|---|---:|---|---|---|---|---:|
| New ticket (all causes) | TF-IDF cosine (text) | 678 | 0.625 (0.587-0.661) | 0.763 (0.732-0.794) | 0.598 (0.566-0.629) | 0.701 (0.670-0.731) | 0.299 |
| New ticket (all causes) | Sentence embeddings (all-MiniLM-L6-v2) | 678 | 0.642 (0.606-0.677) | 0.786 (0.754-0.816) | 0.623 (0.593-0.653) | 0.716 (0.687-0.745) | 0.299 |
| New ticket (all causes) | "Deployed hybrid" (0.9 text + 0.1 telemetry) | 678 | 0.619 (0.584-0.655) | 0.761 (0.730-0.791) | 0.597 (0.564-0.628) | 0.696 (0.665-0.726) | 0.299 |
| New ticket (all causes) | Random past incidents | 678 | 0.308 (0.273-0.341) | 0.566 (0.529-0.603) | 0.302 (0.279-0.326) | 0.445 (0.413-0.474) | 0.299 |
| Alert (device causes) | "Deployed telemetry retrieval" (PCA-whitened, 10) | 194 | 0.309 (0.242-0.376) | 0.613 (0.546-0.680) | 0.328 (0.282-0.369) | 0.467 (0.414-0.523) | 0.255 |
| Alert (device causes) | Random past incidents | 194 | 0.232 (0.170-0.294) | 0.546 (0.479-0.619) | 0.258 (0.218-0.299) | 0.404 (0.352-0.460) | 0.255 |

Paired comparisons (same queries): embeddings vs TF-IDF, MRR +0.015 (-0.007 to +0.038), p 0.179; precision@3 +0.025
(+0.005 to +0.043), p 0.014. Hybrid vs TF-IDF, MRR -0.005 (-0.015 to +0.006), p 0.377. Telemetry retrieval vs random,
MRR +0.063 (-0.007 to +0.131), p 0.078; precision@3 +0.070 (+0.015 to +0.122), p 0.015. The hybrid result is why
mode-B references use text only (decision P6, `orion_ew/memory.py:build_reference_sim` docstring, lines 501-502).

**Results - vector DB (S5).** `outputs/thesis/results/vectordb_retrieval.csv` (2026-10-09 21:19), all tickets, W37
(report-only week; method in 10.6). Values rounded to 4 decimals.

| Method | MRR | hit@1 | precision@3 |
|---|---:|---:|---:|
| Embeddings (Qdrant) | 0.8497 | 0.7988 | 0.7986 |
| Embeddings, same-category filter | 0.8526 | 0.8030 | 0.8009 |
| TF-IDF cosine | 0.8425 | 0.7910 | 0.7832 |
| Random past ticket (baseline) | 0.3760 | 0.2316 | 0.2283 |
| Random, same category (baseline) | 0.6351 | 0.5280 | 0.5267 |

**Discrepancies.**

- `retrieval.md` is older than the 2026-10-10 retune. Its rows "Deployed hybrid (0.9 text + 0.1 telemetry)" and
  "Deployed telemetry retrieval (PCA-whitened, 10 comps)" (`retrieval_eval.py`, lines 31-32) are no longer deployed:
  mode-B references are TF-IDF cosine, mode-C references are z-scored cosine and are not shown on alerts.
- Production references have no "fixed before the ticket opened" check (see above); the evaluations do.
- Production references are restricted to the predicted cause; no evaluation measures that exact setting
  (NOT FOUND).

### 11.4 Triage queue

**What goes in.** Every ticket whose state is open: New, Assigned, Work in Progress, Pending or On Hold
(`ACTIVE_STATES`, `orion_ew/config.py` line 65; `orion_ew/triage.py:run`, line 68). Built in the pipeline step
`triage` (`run`, lines 62-120) and saved to `artifacts/triage.parquet`, sorted by fused risk (line 113).

**Per ticket, step by step** (`orion_ew/triage.py:run`):

1. `text_hw` = Signal A on title + description (line 70).
2. `telemetry_risk` = the production device-health model (calibrated, with the device profile) on the telemetry
   window that ends on the ticket's open day, only if the window has at least `MIN_COVERAGE // 2` days
   (lines 76-90). Otherwise the ticket is "Text only".
3. Knowledge-graph pattern and likely fix for monitored devices (lines 86-89).
4. `fused_risk` from the tuned fusion (lines 92-98).
5. `misrouted` flag (lines 99-100).
6. Root cause, top-3 causes and 3 references from the memory, mode B (line 101; `attach_root_cause`, lines 27-49).
7. B5 duplicate group (lines 102-106).
8. `age_days` and the `signals` label (lines 107-108).

Columns written (schema of `artifacts/triage.parquet`): `number`, `host`, `opened_at`, `age_days`, `state`,
`priority`, `category`, `subcategory`, `assignment_group`, `short_description`, `issue_type`, `text_hw`,
`telemetry_risk`, `fused_risk`, `signals`, `has_telemetry`, `misrouted`, `pattern`, `likely_fix`, `root_cause`,
`root_cause_conf`, `root_cause_top3`, `references`, `dup_group`, `dup_group_size` (25 columns; list in lines
109-112).

Fusion, misrouted rule and duplicate groups, verbatim `orion_ew/triage.py:run` (lines 92-106):

```python
    fz = load_fusion(card)
    tel = q["telemetry_risk"]
    both = tel.notna().to_numpy()
    fused = q["text_hw"].to_numpy().copy()
    if both.any():
        fused[both] = fz["fusion"].score(q.loc[both, "text_hw"].to_numpy(), tel[both].to_numpy())
    q["fused_risk"] = np.clip(fused, 0, 1)
    soft = ~q["category"].fillna("").isin(HW_CATEGORIES)
    q["misrouted"] = soft & (q["text_hw"] >= 0.6) & (tel.fillna(0) >= 0.5)
    attach_root_cause(q, store)
    from .duplicates import open_groups   # B5: near-duplicate open tickets (text + 3 days + team + CI class)
    grp = open_groups(q["number"])[["number", "dup_group", "dup_group_size"]].drop_duplicates("number")
    q = q.merge(grp, on="number", how="left")
    q["dup_group"] = q["dup_group"].fillna(q["number"])
    q["dup_group_size"] = q["dup_group_size"].fillna(1).astype(int)
```

Fallback when no tuned fusion exists, verbatim `orion_ew/triage.py:load_fusion` (lines 52-59):

```python
def load_fusion(card=None):
    if C.FUSION.exists():
        return joblib.load(C.FUSION)
    card = card or M.load_card()
    a = max(card["text_model"]["test_auc"] - 0.5, 0.01)
    t = max(card["targets"][M.PRIMARY]["auc"] - 0.5, 0.01)
    f = FU.FixedWeight(a / (a + t), "AUC-proportional weights (untuned)", "Architecture plan · Method A")
    return {"fusion": f, "name": f.name, "description": f.describe(), "tuned": False}
```

**Text + telemetry fusion (study 5).** `orion_ew/tuning/fusion_study.py:run` (lines 111-220), methods in
`orion_ew/fusion.py` (16 candidates, `candidates`, lines 231-235). Results in `outputs/tuning/5_fusion_summary.txt`
and `artifacts/fusion.joblib` (both 2026-10-10 13:39).

- Ground truth: tickets on monitored devices with a hardware-type (1) or software-type (0) fix, the 11.1 target.
  5,176 tickets on 4,302 devices, 33% hardware.
- Both inputs are out-of-fold: text scores from 5-fold models (`text_oof`, lines 32-38), telemetry scores from a
  predictor that never saw the device (`telemetry_oof`, lines 41-56).
- 5 x 5 repeated cross-validation grouped by device (25 folds; `repeated_group_folds`, lines 59-67).
- Selection: one-standard-error rule, simplest method within one SE of the best (`one_se_choice`, lines 105-108):

```python
def one_se_choice(rows):
    best = rows[0]
    near = [r for r in rows if r["auc"] >= best["auc"] - best["auc_se"]]
    return min(near, key=lambda r: (r["complexity"], -r["auc"]))
```

Signals on their own: text (production-like) ROC-AUC 0.9636, text on unseen templates 0.9530, telemetry risk 0.5120;
rank correlation between them 0.078.

| Method | CV AUC | ± std | Δ vs previous rule | Wins / 25 | w_text |
|---|---:|---:|---:|---:|---:|
| Rank average (Borda) | 0.9635 | 0.0047 | +0.0007 | 24 | 1.00 |
| **Text only (Signal A)** | 0.9635 | 0.0047 | +0.0007 | 24 | - |
| Tuned weight (grid search) | 0.9635 | 0.0047 | +0.0007 | 24 | 1.00 |
| Stacking (logistic + interaction) | 0.9635 | 0.0048 | +0.0006 | 20 | - |
| Stacking (logistic) | 0.9634 | 0.0047 | +0.0005 | 21 | - |
| AUC-proportional weights (previous rule) | 0.9628 | 0.0047 | +0.0000 | 0 | 0.97 |
| Equal weights (0.5 / 0.5) | 0.9438 | 0.0058 | -0.0190 | 0 | 0.50 |
| Max (OR logic) | 0.9315 | 0.0078 | -0.0314 | 0 | - |
| Telemetry only | 0.5116 | 0.0165 | -0.4513 | 0 | - |

(9 of the 16 rows shown; the full board is in the summary file.)

**Decision.** Text only (Signal A). Best overall was Rank average 0.9635; the one-SE band is 0.0009 and Text only is
the simplest method inside it (`TextOnly` has complexity 0, `orion_ew/fusion.py` lines 27-47). The best fixed weight
on the weight curve is w_text = 1.00. Moving the weight by ±15% changes AUC by at most 0.0025. Under the stress test
(weaker text, unseen templates) the winner is also Text only. T16 ties: Rank average, Tuned weight and both logistic
stackings are tied with the winner.

**Settings.**

| Setting | Code default | Tuned | Production | Which wins |
|---|---|---|---|---|
| Fusion method | AUC-proportional fixed weight from the card when `fusion.joblib` is missing (`load_fusion`, lines 55-59) | Text only (`fusion.joblib`, written by study 5, line 150) | Text only: `fused_risk` equals `text_hw` on all 116,494 rows of `triage.parquet` | tuned |
| Misrouted: text threshold | 0.6 (line 100) | not tuned | 0.6 | code |
| Misrouted: telemetry threshold | 0.5 (line 100) | not tuned | 0.5 | code |
| Hardware categories (not "soft") | Hardware, End user equipment, Store equipment, Server (`HW_CATEGORIES`, line 24) | - | same | code |
| Telemetry coverage needed | `MIN_COVERAGE // 2` = 7 // 2 = 3 days (code default 7) | `min_coverage` 14 -> 7 days | 7 days | tuned |
| Telemetry window | `LOOKBACK - GAP` = 30 - 3 days | `lookback` 21 -> 21 - 3 days | 21 - 3 days | tuned |
| Duplicate threshold (cosine) | 0.85 (`DEFAULT_T`, `orion_ew/duplicates.py` line 30) | 0.8 (`artifacts/eval/b5_threshold.json`, chosen on W35 + W36) | 0.8 | tuned file |
| Duplicate window / templated cut | 3 days (`vectordb.WINDOW_DAYS`) / more than 20 same titles a day (`TEMPLATE_N`, line 29) | - | same | code |

**Misrouted flag.** A ticket filed under a non-hardware category is flagged when the text says hardware
(`text_hw` >= 0.6) **and** the device telemetry agrees (`telemetry_risk` >= 0.5; missing telemetry counts as 0). It
does not use the fusion. The thresholds are not tuned and the flag has no evaluation result: the hand-review script
`scripts/misrouted_review.py` exists and its review sheet is in `outputs/labelling/`, but
`outputs/thesis/results/misrouted.md` does not exist (NOT FOUND).

**B5 duplicate-group column.** `orion_ew/duplicates.py:open_groups` (lines 215-231) groups the currently open
tickets the B5 way: a ticket joins an earlier group leader when the embedding cosine is at least the threshold, the
leader was opened in the last 3 days, and both have the same assignment group and the same CI class
(`constrained_groups`, lines 55-64). Templated tickets and tickets not yet embedded get a group of 1. `dup_group` is
the leader's ticket number; `dup_group_size` is the group size. The column is shown in the Triage Queue, the
Duplicate Groups page and the API `/groups/open`. Evaluation: section 10.6.

**Current queue** (`artifacts/triage.parquet`, 2026-10-11 18:49; counts read from the file).

| Item | Value |
|---|---:|
| Open tickets | 116,494 |
| With telemetry ("Text + telemetry") | 1,106 |
| Text only | 115,388 |
| Flagged misrouted | 1 |
| Tickets in a duplicate group of 2 or more | 57,060 (8,948 groups; largest 256) |
| Fused risk >= 0.7 | 68,735 |

**Discrepancies.**

- The Triage Queue page subtitle says "Assigned · In progress · Pending", but the queue also takes New and On Hold.
- Study 5 scores telemetry without the device profile (`telemetry_oof` fits on `C.FEATURE_COLS`, line 52);
  production triage uses the profile model. With "Text only" chosen, this does not change any score.
- The triage page and root-cause note label monitored tickets "Ticket text + telemetry", but the root cause and
  the fused risk both use text only.

## 12. Product

This section covers what runs every day and what engineers see: daily scoring, Shapley reasons, monitoring, the
feedback loop, the read-only API and the dashboard. Reference dates: `artifacts/alerts.parquet` and
`artifacts/shap_alerts.parquet` 2026-10-10 14:02, `outputs/monitoring/` 2026-10-10 14:35, `artifacts/triage.parquet`
2026-10-11 18:49, `artifacts/model_card.json` 2026-10-10 15:08.

Product flow (`run_pipeline.py`, `STEPS`, lines 23-24; step dispatch, lines 40-88):

```mermaid
flowchart LR
  subgraph PIPE["Daily pipeline: run_pipeline.py"]
    direction LR
    ING[ingest] --> LAB["labels + text model"] --> FEA[features] --> MOD[model] --> GRA[graph] --> MEM[memory]
    MEM --> PRE[predict] --> VDB["vectordb upsert"] --> TRI[triage] --> SHA["shapley report"] --> MON[monitoring] --> CAR[card]
  end
  PRE --> ALE[("alerts.parquet + shap_alerts.parquet")]
  TRI --> TRQ[("triage.parquet")]
  VDB --> QDR[("Qdrant ticket index")]
  MON --> MOO[("outputs/monitoring/")]
  CAR --> MCJ[("model_card.json")]
  ALE --> DSH["Dashboard (Streamlit)"]
  TRQ --> DSH
  MOO --> DSH
  MCJ --> DSH
  ALE --> API["Read-only API (tornado)"]
  TRQ --> API
  QDR --> API
  DSH -->|"engineer verdict"| FBK[("feedback.jsonl")]
  FBK -->|"new confirmations only (P1)"| FEA
  FBK -->|"confirmed root cause"| MEM
```

### 12.1 Daily scoring

**What `orion_ew/predict.py:run` does** (lines 86-168), step by step:

1. Load the model bundle, the model card, population statistics, incidents, devices, the training-set device list and
   the knowledge-graph explainer with replicated patterns only (lines 87-93).
2. "Today" = the last telemetry day (lines 95-96). Build the feature window for every monitored device ending today
   (line 98) and keep devices with at least `MIN_COVERAGE` days of data (lines 99-101). Add the device-profile codes
   when the profile is on (lines 103-104).
3. Score: `risk` = device-health model, `risk_any` = any-ticket model (lines 105-106).
4. Explain: symptoms and the matched knowledge-graph pattern (lines 108-109, 119); "drivers" = the top 3 metrics
   furthest outside the healthy range, weighted by permutation importance (`drivers`, lines 44-66).
5. Ticket status per device: "Open ticket", "Recent ticket" (last 14 days), "Earlier ticket" or "No ticket"
   (`ticket_status`, lines 69-77).
6. Likely issue: "Disk / Storage" with fix "Disk cleanup" only when disk used >= 90%; otherwise "Unknown"
   (lines 121-122). No telemetry root cause or references (P3, lines 113-114, 139).
7. Recommended action from the fix or issue type (`recommended_action`, lines 39-41). Horizon = the longest lead time
   with AUC >= 0.70 in the card (`lead_time_hint`, lines 80-83).
8. Sort by risk, add `rank`, assign tiers with the alert budget (lines 147-149), add `scored_at` / `window_end`, write
   `artifacts/alerts.parquet` (lines 150-154).
9. Shapley values for every non-Normal device -> `artifacts/shap_alerts.parquet` (lines 156-162; see 12.2).

The disk rule, verbatim `orion_ew/predict.py:run` (lines 118-122):

```python
    for i, h in enumerate(hosts):
        ex = explainer.explain(sym_lists[i])
        st = status.loc[h] if h in status.index else None
        disk = feat_records[i].get("disk_pct_last", 0) >= C.DISK_FULL_PCT
        issue, fix = ("Disk / Storage", "Disk cleanup") if disk else ("Unknown", "Unknown")
```

**Tiers and budgets.** Tiers are alert budgets, not probability cut-offs. Verbatim
`orion_ew/model.py:capacity_tiers` (lines 282-295):

```python
def capacity_tiers(risk, known):
    """P2 + P4: tiers are alert budgets, not probability cut-offs. Among devices with no open or recent ticket, the
    top N by risk are High / Elevated (C.ALERT_CAPACITY, cumulative). Devices with an open or recent ticket that score
    at least the last Elevated device are 'Known problem' and do not use the budget. Returns (tiers, edge risk)."""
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

`known` = status is "Open ticket" or "Recent ticket" (`KNOWN_STATES`, `orion_ew/config.py` line 126; call at
`predict.py` line 149).

| Tier | Rule | Budget |
|---|---|---|
| High | top 10 by risk among devices with no open or recent ticket | 10 a day |
| Elevated | ranks 11-50 of the same list (cumulative budget of 50) | 40 a day |
| Known problem | open or recent ticket and risk >= the risk of the 50th new device (the "edge") | no budget |
| Normal | everything else | - |

**Settings.**

| Setting | Code default (`orion_ew/config.py`) | Tuned | Production | Which wins |
|---|---|---|---|---|
| `ALERT_CAPACITY` | High 10, Elevated 50 (line 122) | not tuned (from the T18 capacity curve, comment lines 119-121) | same | code |
| `RECENT_TICKET_DAYS` | 14 (line 53) | not tuned | 14 | code |
| `KNOWN_STATES` | Open ticket, Recent ticket (line 126) | - | same | code |
| `DISK_FULL_PCT` | 90 (line 129) | not tuned | 90 | code |
| `MIN_COVERAGE` | 7 days (line 64) | 14 | 14 (card `min_coverage_days`) | tuned |
| `LOOKBACK` | 30 days (line 49) | 21 | 21 (card `lookback_days`) | tuned |
| `CALIBRATION` | method none, tiers cumulative (line 154) | Platt, bootstrap | Platt; the stored probability cut-offs are not used for product tiers (budgets instead) | tuned (method) |
| Horizon | `GAP` = 3 if no lead time reaches AUC 0.70 | - | 14 days (card lead time: 1 d 0.728, 3 d 0.720, 7 d 0.720, 14 d 0.701) | data |

**What an alert row contains** (schema of `artifacts/alerts.parquet`, 46 columns):

| Group | Columns |
|---|---|
| Rank and score | `rank`, `risk`, `risk_any`, `tier`, `scored_at`, `window_end` |
| Device id and data | `host`, `coverage_days`, `in_training` |
| Ticket status | `status`, `open_ticket`, `last_ticket`, `tickets_in_window` |
| Symptoms and KG | `symptoms`, `symptom_ids`, `n_symptoms`, `pattern`, `pattern_lift`, `pattern_support`, `pattern_rate`, `pattern_issue`, `pattern_fix` |
| Issue, fix, action | `likely_issue`, `likely_fix`, `action`, `horizon_days`, `drivers` (JSON) |
| Root cause (empty since P3) | `root_cause`, `root_cause_conf` (both type null), `root_cause_top3`, `references` (`"[]"`) |
| Evidence values | `disk_pct_last`, `disk_pct_slope`, `disk_free_last`, `mem_util_mean`, `cpu_util_mean`, `crash_count_mean`, `event_total_mean`, `perf_score_last`, `uptime_last` |
| Device profile | `model`, `manufacturer`, `chassis_type`, `operating_system`, `country`, `ram_gb` |

**Latest run** (`artifacts/alerts.parquet`, counts read from the file): 19,990 devices scored as of 2026-10-09;
High 10, Elevated 40, Known problem 20 (19 recent ticket, 1 open ticket), Normal 19,920. Likely issue "Disk /
Storage" on 614 devices (3 of the 70 flagged), "Unknown" on the rest. `horizon_days` = 14 for all rows.

The pipeline's last step `card` (`run_pipeline.py`, lines 58-69) runs `orion_ew/model_card.py`, which writes a
`model_card` section into `artifacts/model_card.json` and `outputs/thesis/model_card.md` from the thesis result
files (lines 175-176, 257).

### 12.2 Shapley reasons per alert

**Where it runs.** In production, `predict.run` calls `orion_ew/shapley.py:explain` for every device whose tier is
not Normal and writes `artifacts/shap_alerts.parquet` (`predict.py`, lines 156-162). Device 360 shows the top 5
positive contributions ("Why the model scored it high", `dashboard/views/device.py`, lines 75-91). The pipeline step
`shapley` runs `shapley.run` (lines 69-116), which recomputes the same values and writes the thesis check
`outputs/thesis/results/shap_agreement.md` (+ `shap_agreement.csv`, `shap_signals.csv`).

**Method.** Permutation-sampling Shapley values (the estimator behind `shap`'s PermutationExplainer; `shap` is not
installed). The model output is the deployed calibrated device-health risk. Players are signal groups, not single
features. A player that is "absent" takes its values from a random healthy background device (interventional
Shapley). Verbatim `orion_ew/shapley.py` (lines 30-54):

```python
def shapley(f, x, background, grp, n_perm=N_PERM, seed=C.RANDOM_STATE):
    """phi [n_devices x n_groups], its standard error, f(x) and mean f(background)."""
    rng = np.random.default_rng(seed)
    names, idx = list(grp), list(grp.values())
    g = len(names)
    phi, se, fx = np.zeros((len(x), g)), np.zeros((len(x), g)), f(x)
    for i, row in enumerate(x):
        z = np.repeat(background[rng.integers(0, len(background), n_perm)][:, None, :], g + 1, axis=1)
        orders = np.array([rng.permutation(g) for _ in range(n_perm)])
        for step in range(g):
            for p in range(n_perm):
                cols = idx[orders[p, step]]
                z[p, step + 1:][:, cols] = row[cols]
        out = f(z.reshape(-1, x.shape[1])).reshape(n_perm, g + 1)
        gains = np.diff(out, axis=1)
        contrib = np.zeros((n_perm, g))
        np.put_along_axis(contrib, orders, gains, axis=1)
        phi[i], se[i] = contrib.mean(0), contrib.std(0, ddof=1) / np.sqrt(n_perm)
    return pd.DataFrame(phi, columns=names), pd.DataFrame(se, columns=names), fx, f(background).mean()


def background_matrix():
    train = pd.read_parquet(C.TRAINING_SET)
    clean = train[train["label_any"] == 0]
    return M.model_x(clean.sample(min(N_BACKGROUND, len(clean)), random_state=C.RANDOM_STATE))
```

**Settings** (none are tuned; code = production).

| Setting | Value | Source |
|---|---|---|
| Players | 16 signal groups: the 15 telemetry metrics (each with its 9 window statistics) + "profile" (the 4 device-profile codes) | `explain`, line 59: `groups(C.MODEL_COLS, "metric")`; `orion_ew/importance.py:metric_of` and `groups` (lines 26-36) |
| Permutations per device | 128 | `N_PERM`, line 24 |
| Background set | 200 clean control devices (`label_any == 0`) from the training set | `N_BACKGROUND`, line 25; `background_matrix`, lines 51-54 |
| Background sample seed | 42 | `random_state=C.RANDOM_STATE`, line 54 |
| Permutation / draw seed | 42 (`np.random.default_rng(seed)`) | line 32 |
| Output | per device: one value per player + `background_risk` | `predict.py`, lines 160-162 |

**Latest values** (`outputs/thesis/results/shap_agreement.md`, 2026-10-10 14:21; 70 devices): mean background risk
0.051; additivity check max |sum(phi) - (f(x) - background)| = 1.2e-02; median per-value sampling SE 0.0107.

| Comparison with the dashboard's top-3 "unusual readings" | Mean overlap (of 3) | Chance overlap | Share with >= 1 shared |
|---|---:|---:|---:|
| Shapley top-3 telemetry signals | 2.043 | 0.600 | 1.000 |
| Shapley top-3 including profile | 1.700 | 0.562 | 1.000 |

Top-1 telemetry driver matches the dashboard's first driver for 97% (90%-99%). The device profile is the largest
Shapley driver for 96% of alerts and carries on average 34% of the positive Shapley mass.

**Discrepancies.**

- `shap_agreement.md` says "70 alerted devices (Elevated or High)", but `shapley.run` keeps every non-Normal row
  (line 74), so the 70 are 10 High + 40 Elevated + 20 Known problem.
- The docstring says the values "add up to f(device) - mean f(background) exactly" (lines 7-8). Each permutation
  starts from its own random background device, so the sum only approximates the mean; the report shows a residual
  of 1.2e-02.

### 12.3 Monitoring

**Run.** Pipeline step `monitoring` -> `orion_ew/monitoring.py:run` (lines 70-142). It rescores every monitored device
with the deployed model for each of the last 21 days (`DAYS`, line 27; `snapshot`, lines 34-40).

**What is tracked.**

| Check | How | Code |
|---|---|---|
| Alert budget per day | tiers by `capacity_tiers` each day; columns `date`, `scored`, `fleet_scored`, `mean_risk`, `edge_risk`, `new_alerts`, `edge_High`, `edge_Elevated`, `Known problem`, `fleet_above_edge` (clean controls above the edge, weighted to the no-ticket fleet) | lines 88-103 |
| Feature drift | PSI of each of the 135 telemetry features (`C.FEATURE_COLS`; profile codes not included) between consecutive week-end (Sunday) snapshots | lines 104-112 |
| Score drift | PSI of the risk score, mean and 90th percentile risk, device counts, number of shifted / moderate features per pair | lines 113-119 |
| Data freshness | last day with data and devices per day for the 4 core Orion daily tables, and the last ticket day | `freshness`, lines 50-67 |
| Calibration | Brier, ECE, MCE and a 10-bin quantile reliability table on the newest `artifacts/eval/w*_predictions.parquet` | lines 125-128; `orion_ew/evaluation.py:calibration_report`, line 392 |

**PSI.** Bins come from the earlier week's quantiles (10 bins), open-ended at both sides, with a small floor so empty
bins do not divide by zero. Verbatim `orion_ew/evaluation.py:psi` (lines 604-617):

```python
def psi(expected, actual, n_bins: int = 10, eps: float = 1e-4):
    """Population Stability Index of one feature, bins from expected quantiles.

    Conventional reading: < 0.1 stable, 0.1-0.25 moderate shift, > 0.25 shifted.
    """
    e = pd.Series(expected, dtype=float).dropna().to_numpy()
    a = pd.Series(actual, dtype=float).dropna().to_numpy()
    edges = np.unique(np.quantile(e, np.linspace(0, 1, n_bins + 1)))
    if len(edges) < 3:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    pe = np.histogram(e, edges)[0] / len(e) + eps
    pa = np.histogram(a, edges)[0] / len(a) + eps
    return float(((pa - pe) * np.log(pa / pe)).sum())
```

The labels come from `psi_table` (lines 626-627): `pd.cut(t["psi"], [-np.inf, 0.1, 0.25, np.inf],
labels=["stable", "moderate", "shifted"])`.

**Overall status** (`status`, lines 145-168):

| Condition | Status |
|---|---|
| any feature "shifted" in the latest week pair | WATCH |
| fewer devices than 0.8 x the 14-day median on the last day, for any source | WATCH |
| ECE > 0.05 on the latest labelled week | WATCH |
| risk-score PSI > 0.25 in the latest pair | ACT |
| an Orion device source more than 1 day behind the telemetry | ACT |
| none of the above | OK |

**Settings** (none tuned; code = production): 21 days; 10 PSI bins; `eps` 1e-4; PSI cut-offs 0.1 / 0.25; Sunday
snapshots (line 104); ECE limit 0.05; freshness limits 1 day and 0.8 x median.

**Where written** (lines 130-138, 220): `outputs/monitoring/daily_alerts.csv`, `feature_psi.csv`, `score_drift.csv`,
`freshness.csv`, `calibration_reliability.csv`, `summary.json`, `report.md`. The dashboard Monitoring page reads all
of them except `report.md`.

**Latest report** (`outputs/monitoring/summary.json` and `report.md`, generated 2026-10-10 14:35:22; latest day
2026-10-09; snapshots 2026-W38, W39, W40; 21 daily rows).

- Status **WATCH**: "2 features shifted (PSI > 0.25) in 2026-W39 -> 2026-W40: event_netoutage_std,
  event_netoutage_slope".
- Feature status counts: W38 -> W39: 3 shifted, 3 moderate, 129 stable; W39 -> W40: 2 shifted, 1 moderate, 132 stable.
- Score PSI: 0.003 for both pairs (mean risk 0.081 -> 0.080 -> 0.081; 19,691 / 19,874 / 19,944 devices).
- Calibration on 2026-W37: Brier 0.0666, ECE 0.0124, MCE 0.0286; mean predicted 0.073 vs observed 0.080 (4,197
  devices, 334 positives).

**Discrepancies.**

- "Known problem" in monitoring (`known_on`, lines 43-47) means a ticket opened in the last 15 days
  (`RECENT_TICKET_DAYS + 1`). In the product (`predict.ticket_status`) it means an open ticket of any age or a ticket
  in the last 14 days. Daily known-problem counts and edges in `daily_alerts.csv` therefore use a slightly different
  rule from `alerts.parquet`.
- The calibration block scores `w37_predictions.parquet`, which holds the evaluation model's scores (trained on the
  earlier weeks), not the deployed model's. The report's note "The deployed model was trained on these weeks"
  (`write_md`, lines 193-194) does not fit the W38-W40 snapshots, which are after the label end (2026-09-13,
  `orion_ew/config.py` line 56).

### 12.4 Feedback loop

**Recording.** On the Device 360 page an engineer picks a verdict, an optional confirmed root cause and a note
(`dashboard/views/device.py`, lines 200-210). `orion_ew/feedback.py:record` (lines 23-32) appends one JSON line to
`artifacts/feedback.jsonl` with: `ts`, `host`, `verdict`, `note` (max 500 characters), `user`, `root_cause`, `risk`,
`tier`, `likely_issue`, `pattern`, `window_end`.

**Verdicts** (`orion_ew/feedback.py`, lines 18-20).

| Verdict | Counted in field precision | Becomes a training row | Becomes a memory case |
|---|---|---|---|
| Confirmed issue | yes (label 1) | yes, only if the device is not already a device-health training positive | yes, if a root cause was chosen and the device is monitored |
| False alarm | yes (label 0) | no (tracked only) | no |
| Already fixed | no | no | no |
| Needs follow-up | no | no | no |

Field precision on the Feedback & Learning page = confirmed / (confirmed + false alarm)
(`dashboard/views/feedback_loop.py`, line 24).

**Into training.** `training_rows` (lines 45-60) takes the latest learnable verdict per device and builds a row in the
training-set schema: `ref_date` = `window_end` + `GAP`, `label_any` = `label_hw` = the verdict label, `source` =
"feedback". `features.build_training_set` then filters them with `usable` (`orion_ew/features.py`, line 208). This
filter is decision P1. Verbatim `orion_ew/feedback.py:usable` (lines 63-73):

```python
def usable(fb, ticket_hosts):
    """Keep only feedback rows that add a new positive. Returns (rows, {reason: dropped}).

    ticket_hosts: devices already in training as device-health positives (their ticket is the label).
    """
    if fb is None or fb.empty:
        return fb, {}
    neg = fb["label_hw"] == 0
    dup = ~neg & fb["host"].isin(ticket_hosts)
    return fb[~neg & ~dup], {"false alarm (tracked, not trained on)": int(neg.sum()),
                             "confirmed, device already a training positive": int(dup.sum())}
```

**Into the root-cause memory.** `orion_ew/memory.py:feedback_cases` (lines 514-531): "Confirmed issue" verdicts with a
root cause, on monitored devices, latest per device, become cases named `FEEDBACK-<device>` with the telemetry window
ending at `window_end`. This path does not use `usable`.

**Retraining.** The Feedback & Learning page button "Retrain with feedback" runs `run_pipeline.py --from features`
(`dashboard/views/feedback_loop.py`, lines 55-66). The button is disabled when there is no learnable verdict.

**Why P1** (`outputs/thesis/results/feedback_sim.md`, 2026-10-10 14:27; simulation: review on 2026-08-30, verdict =
real outcome within 7 days, retrain on 2026-09-06). At 140 reviewed alerts (16 confirmed, 124 false alarms), fleet
scale:

| Feedback rule | PR-AUC | Diff vs no feedback (95% CI) | p | Beyond retrain noise | Precision@10/day | Diff | p |
|---|---:|---|---:|---|---:|---:|---:|
| All verdicts as rows (before P1) | 0.0059 | -0.0082 (-0.0216 to -0.0006) | 0.035 | yes | 0.0085 | -0.0549 | 0.012 |
| P1 filter | 0.0141 | +0.0000 | 1 | no | 0.0634 | +0.0000 | 1 |

In every simulated round all confirmations were on devices that were already training positives, so P1 kept 0 rows
(review table: 35 / 70 / 140 reviewed -> 0 rows used).

**Current state.** `artifacts/feedback.jsonl` does not exist, and the card shows `feedback_rows` = 0
(`artifacts/model_card.json`, `data`). Live field precision: NOT FOUND (no verdicts yet).

**Discrepancies.**

- `THESIS_STATUS.md` (L18) says fleet PR-AUC "fell 0.006" at 140 reviewed alerts; the current `feedback_sim.md`
  shows -0.0082.
- `TRAINED` (line 20) is defined but not used anywhere; the rule lives in `usable`.

### 12.5 Read-only API

`orion_ew/api.py` (tornado; run `python3 -m orion_ew.api`). Defaults: host 127.0.0.1, port 8765 (`main`,
lines 191-198). Only GET handlers exist; no endpoint writes a file. Responses are JSON with `nosniff` and `no-store`
headers, and errors never include tracebacks (`Base`, lines 83-97). Alerts and triage are cached and reloaded when the
file changes (lines 35-56). Devices are identified only by a salted hash `dev_` + 12 hex characters
(`orion_ew/anonymise.py`).

| Endpoint | Input checks | Returns | Reads | Code |
|---|---|---|---|---|
| `GET /health` | - | status, data date, devices scored; 503 if no alerts | `alerts.parquet` | `Health`, lines 100-105 |
| `GET /alerts?date=&tier=` | date `YYYY-MM-DD`; only the latest date is kept (404 otherwise); tier in High / Elevated / Known problem (default: all three) | ranked alerts with 16 fields (`ALERT_COLS`, lines 31-32): rank, device key, tier, risk, status, likely issue / fix, action, symptoms, pattern, root cause, confidence, coverage, model, chassis, OS | `alerts.parquet` | `Alerts`, lines 108-123 |
| `GET /device/{device_key}` | key must match `dev_[0-9a-f]{12}`; 404 if not in the alert file | the alert fields + drivers, top-3 causes, horizon, window end, and the device's 20 latest tickets (number, opened, state, title, issue type, resolution) | `alerts.parquet`, `incidents.parquet` | `Device`, lines 126-141 |
| `GET /ticket/{number}/similar?k=5` | ticket-number pattern (line 29); `k` clamped to 1-20; 503 if the index is missing; 404 if the ticket is not indexed | up to k tickets fixed before this one opened, with a known cause: number, score, category, assignment group, root cause, device key | `ticket_embeddings.npy`, `ticket_meta.parquet`, Qdrant | `Similar`, lines 144-164 (see 11.3) |
| `GET /groups/open` | - | open near-duplicate groups (size >= 2): group id, ticket count, assignment group, first opened, max fused risk, members (number, opened, state, title) | `triage.parquet` | `Groups`, lines 167-182 |

Note: hostnames and serial numbers never leave the API, but ticket numbers, titles and assignment-group names do
(`/device`, `/ticket/.../similar`, `/groups/open`).

### 12.6 Dashboard

Streamlit app, `dashboard/app.py`: 10 pages in three sections (`SECTIONS`, lines 10-27). All file access goes
through cached loaders in `dashboard/common.py` (lines 160-282) that reload when a file changes. A page stops with an
error unless 7 artifacts exist: `alerts.parquet`, `model_card.json`, `patterns.parquet`, `triage.parquet`,
`kg_cases.parquet`, `kg_edges.parquet`, `population.json` (`artifacts_ready`, lines 164-166; `require_data`,
lines 403-406).

| Section | Page (nav title / page heading) | File | Reads | Writes |
|---|---|---|---|---|
| all | Sidebar | `dashboard/app.py` | `model_card.json`, `alerts.parquet`, `run_log.json` (lines 46-48) | nothing ("Reload data" only clears caches) |
| Monitor | Command Center / "Fleet Early-Warning Overview" | `dashboard/views/overview.py` | `alerts.parquet`, `model_card.json`, `triage.parquet` (line 10) | nothing |
| Monitor | Early-Warning Alerts | `dashboard/views/alerts.py` | `alerts.parquet` (line 8) | nothing on disk; CSV download in the browser (lines 95-97) |
| Monitor | Device 360 | `dashboard/views/device.py` | `alerts.parquet`, `population.json` (lines 15-16), `shap_alerts.parquet` (line 75), `telemetry.parquet`, `incidents.parquet`, `patterns.parquet` + `kg_cases.parquet` (look-alike cases, line 175), `feedback.jsonl` (line 211) | appends a verdict to `artifacts/feedback.jsonl` (line 208) |
| Investigate | Triage Queue | `dashboard/views/triage_queue.py` | `triage.parquet`, `model_card.json` (line 9), `fusion.joblib` (line 10), `outputs/tuning/7_root_cause_results.json` (line 102), `alerts.parquet` (line 119) | nothing |
| Investigate | Duplicate Groups | `dashboard/views/groups.py` | `triage.parquet`, `artifacts/eval/b5_threshold.json` (lines 9-11) | nothing |
| Investigate | Knowledge Graph | `dashboard/views/knowledge.py` | `patterns.parquet`, `kg_edges.parquet`, `knowledge_graph.pkl` (lines 12-13), `outputs/thesis/results/kg_replication.csv` (lines 17-18) | nothing |
| Govern | Model Performance | `dashboard/views/performance.py` | `model_card.json` (line 13); `outputs/thesis/results/rq1_core.json`, `capacity.csv` (lines 34-35; `rq1_tiers.csv` only checked to exist, lines 28-29), `lead_time.csv` (line 122), `rq1_model_vs_baselines.csv` (line 207), `backtest_summary.csv` (line 222); newest `artifacts/eval/w*_predictions.parquet` (lines 187-193) | nothing |
| Govern | Monitoring | `dashboard/views/monitoring.py` | `outputs/monitoring/summary.json`, `daily_alerts.csv`, `feature_psi.csv`, `score_drift.csv`, `freshness.csv`, `calibration_reliability.csv` (lines 21-26) | nothing |
| Govern | Tuning & Selection | `dashboard/views/tuning.py` | `outputs/tuning/` `1_windows`, `2_predictor`, `3_text`, `4_kg`, `5_fusion`, `7_root_cause`, `8_calibration` `_results.json` (lines 17-18) | nothing |
| Govern | Feedback & Learning | `dashboard/views/feedback_loop.py` | `feedback.jsonl` (line 12), `model_card.json` (line 13) | "Retrain with feedback" runs `run_pipeline.py --from features` (line 58), which rewrites the artifacts from the training set onward |

Only two pages change files: Device 360 (feedback) and Feedback & Learning (retrain). Row clicks on Command Center,
Alerts and Triage Queue only set `st.session_state["device_host"]` and switch to Device 360 (`open_device`,
`dashboard/common.py` lines 409-411).

### Sections 11-12: source files and staleness

Reference: `artifacts/tuned_params.json` 2026-10-10 13:51; `artifacts/model.joblib` 2026-10-10 14:01.

| File | Modified | Status |
|---|---|---|
| `outputs/tuning/3_text_*`, `5_fusion_*`, `7_root_cause_*`; `artifacts/fusion.joblib` | 2026-10-10 13:38-13:51 | the tuning run that wrote the tuned params |
| `artifacts/text_model.joblib` | 2026-10-10 13:54 | after the tuned params (settings checked in the saved pipeline) |
| `artifacts/root_cause_memory.joblib` | 2026-10-10 14:01 | after the tuned params (settings checked in the saved object) |
| `artifacts/alerts.parquet`, `shap_alerts.parquet` | 2026-10-10 14:02 | after the model |
| `outputs/thesis/results/issue_type.md` | 2026-10-10 14:19 | newer |
| `outputs/thesis/results/root_cause.md`, `shap_agreement.md` | 2026-10-10 14:21 | newer |
| `outputs/thesis/results/feedback_sim.md` | 2026-10-10 14:27 | newer |
| `outputs/monitoring/*` | 2026-10-10 14:35 | newer |
| `outputs/thesis/results/text_eval.md` | 2026-10-11 18:06 | newer |
| `artifacts/triage.parquet` | 2026-10-11 18:49 | newer |
| `outputs/thesis/results/retrieval.md` / `.csv` / `retrieval_paired.csv` | 2026-10-09 15:00 | **older than the tuned params**; "deployed" method labels are out of date |
| `outputs/thesis/results/vectordb_retrieval.csv` | 2026-10-09 21:19 | older; does not depend on the tuned params |

**Could not verify.**

- Dashboard pages and the API were not started (read-only task); their behaviour is read from the code only. Qdrant
  `similar()` was not executed.
- Whether a ticket's description in the pull contains text added after the ticket was opened. If it does, the text
  model and mode B could see part of the fix.
- Whether the 116,494 tickets in the triage queue are all still open in ServiceNow, or carry stale states from the
  pull.
- Live field precision (no `feedback.jsonl` yet) - NOT FOUND.
- Precision of the misrouted flag (review sheet exists, not scored) - NOT FOUND.
- Strict-template macro-F1 of the text model - NOT FOUND.
- Reference quality under the production rule "same cause as the top answer" - NOT FOUND.
- Significance tests (CIs, McNemar) for the production mode-C setting; only its study 7 board numbers exist - NOT
  FOUND. Mode C is not shown on alerts, so this has no product effect today.


