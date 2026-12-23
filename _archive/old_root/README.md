# Orion Early Warning

**Start here.** Orion Early Warning predicts which Windows and Mac PCs are likely to get a **device-health
ServiceNow ticket** (disk, crash or freeze, slowness, boot or power, hardware fault) in the next days. Support
engineers get a short daily list of PCs to check before the user calls. It is built from Orion (Tanium) daily
telemetry and event logs, joined to ServiceNow tickets. An M.Tech thesis project with three research questions: log
anomaly detection (RQ1), log and metric fusion (RQ2) and a knowledge graph that explains alerts (RQ3), plus a ticket
side (text model, similar past tickets, duplicate groups).

- What the project does, from zero: [docs/PROJECT_EXPLAINED.md](docs/PROJECT_EXPLAINED.md)
- Every document and report: [docs/README.md](docs/README.md)
- How to run each stage: [docs/RUNBOOK.md](docs/RUNBOOK.md)
- Models in use: [docs/MODELS.md](docs/MODELS.md) · decisions: [docs/DECISIONS.md](docs/DECISIONS.md) · changes:
  [docs/CHANGELOG.md](docs/CHANGELOG.md) · privacy: [docs/PRIVACY.md](docs/PRIVACY.md)

## 1. Install

```bash
python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt -c requirements.lock.txt
echo "$PWD/src
$PWD" > "$(.venv/bin/python -c 'import site; print(site.getsitepackages()[0])')/orion.pth"
source .venv/bin/activate
python -m orion_ew.common.anonymise --init     # fresh install only: creates the salt for hashed IDs
```

The ticket-embedding model (`all-MiniLM-L6-v2`) is downloaded once by `sentence-transformers`; afterwards set
`HF_HUB_OFFLINE=1` to run without internet access.

## 2. Run it

One entry point runs the whole project in a fixed order and can resume after a crash:

```bash
python run_all.py --dry-run                 # print the plan (17 stages), run nothing
python run_all.py                           # run every stage not finished yet
python run_all.py --from examples --to train_freeze
python run_all.py --only input_groups       # one stage
python run_all.py --only pull --pull        # include the data pull: dry run only (bytes and cost)
```

Stages, in order: setup · pull (only when asked) · file incoming data · weekly store · link · label · roles and
splits · examples · input groups · choose settings · train and freeze · locked test and live check · ticket side ·
research studies · daily scoring · monitoring · reports. Every stage writes a new `runs/<date>_<stage>/` folder (log
and status), records the `data/` files it wrote in `data/MANIFEST.csv`, ends with its check and stops the run on
failure. Details per stage: [docs/RUNBOOK.md](docs/RUNBOOK.md).

**Cost and safety rules.** BigQuery costs money: every query is dry-run first, with a cost estimate, and runs only
after approval (`--pull-approved`). Raw pulled files are never edited; the frozen v4 model, the tuning archive and the
hand labels are never overwritten; new outputs go to new dated folders. The runner stops if less than 15 GB is free.

### Try it without company data

```bash
python3 scripts/make_demo_data.py                       # demo/ : 300 PCs, 60 days, 2,000 synthetic tickets
ORION_HOME=demo ORION_DATA_LAYOUT=legacy HF_HUB_OFFLINE=1 python3 run_pipeline.py --refresh
ORION_HOME=demo streamlit run app/dashboard/app.py      # engineer dashboard
ORION_HOME=demo python3 -m orion_ew.serving.api         # read-only API on http://127.0.0.1:8765
```

Every demo value is random; the demo shows how the parts fit together and its numbers mean nothing.

## 3. Where things go

| Path | Contents |
|---|---|
| `data/raw/<source>/<table>/<week>/` | pulled files, never edited (sha256 in `data/MANIFEST.csv`) |
| `data/daily/`, `data/tickets/` | the weekly store: telemetry and extra tables per PC and day; tickets with links and both label versions (`data/tickets/labels/`) |
| `data/examples/`, `data/features/<group>/` | examples of the weekly splits; extra model input groups |
| `data/MANIFEST.csv`, `data/_build/` | every data file with size and sha256; build counts and checks |
| `artifacts/` | trained models, indexes and scores used by the product; `artifacts/frozen/` = frozen models |
| `models/v4/`, `reports/v4/` | frozen v4 model, settings, card and reports (with checksums) |
| `outputs/thesis/results/` | thesis reports (Markdown + CSV); `outputs/RESULTS_CHANGELOG.md` logs every headline change |
| `outputs/tuning/`, `outputs/tuning_v5/` | tuning studies (v4 archive; v5 forward folds) |
| `runs/<date>_<name>/` | one folder per run or check, never reused; `runs/run_all/state.json` = finished stages |
| `docs/` | documentation (index: [docs/README.md](docs/README.md)) |
| `src/orion_ew/` | the package: common, data, labels, features, models, selection, evaluation, explain, ticketside, serving, monitoring |
| `research/` | RQ1 log anomaly, RQ2 fusion, RQ3 knowledge graph |
| `configs/` | every setting (`*.yaml`): `splits.yaml` (weekly splits), `labels.yaml` (label rules, `LABEL_VERSION`), `privacy.yaml` |
| `scripts/` | data pulls, store, labels, splits, examples, input groups, checks, reports, exports |
| `app/dashboard/` | Streamlit dashboard |

## 4. The protocol in one paragraph

Weeks W35-W39 (24 Aug - 27 Sep 2026) are for development: every setting is chosen on four forward folds (train on the
weeks before, validate on the next). Nothing opened, labelled or measured after 27 Sep reaches training or tuning
(a leak check stops the run otherwise). W40-W41 are the locked test, scored once after the model is frozen, for every
PC as the product would score it and separately for PCs never seen in training; a fresh-PC test uses 10,000 PCs that
were never pulled or ticketed. Details: [docs/SPLITS.md](docs/SPLITS.md). Labels: v4 is in use; v5 (v4 minus
self-checkout, card-reader and other non-PC device tickets; physical damage as its own flag) was decided by a blind
label check on 22 Oct and is applied in Prompt 8 ([docs/LABELS.md](docs/LABELS.md), [docs/DECISIONS.md](docs/DECISIONS.md)).

## 5. API (read-only)

| Endpoint | Returns |
|---|---|
| `GET /health` | status and data date |
| `GET /alerts?date=YYYY-MM-DD&tier=High` | the day's ranked alert list (High = top 10 a day, Elevated = top 50, Known problem) |
| `GET /device/{device_key}` | one device: risk, symptoms, readings behind the alert, likely issue and fix, recent tickets |
| `GET /ticket/{number}/similar?k=5` | most similar past tickets fixed before this one was opened |
| `GET /groups/open` | groups of open near-duplicate tickets |

Devices are identified only by a salted hash; hostnames and serial numbers are never returned. The API listens on
`127.0.0.1` by default.

## 6. Rules the code follows

- Every number in a report has a 95% confidence interval and a baseline (`src/orion_ew/evaluation/evaluation.py`).
- Settings are chosen on the development weeks only; the locked test is opened once (`splits.open_locked_test`).
- Work notes and close notes may decide labels but are never model inputs (`labels.model_text`).
- Shared files show device and ticket IDs only as salted hashes; the salt lives in `.secrets/` and is never committed
  ([docs/PRIVACY.md](docs/PRIVACY.md)).
