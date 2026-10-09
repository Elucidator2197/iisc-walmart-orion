# Orion Local Download — macOS Guide

Download Walmart Orion BigQuery data locally without GCS buckets or browser CSV exports.

## Prerequisites

- macOS with Python 3.10+
- Google Cloud CLI (`gcloud`)
- Walmart VPN (if required for GCP access)
- Walmart Google identity with access to Orion BigQuery views

---

## Phase A — Open the project folder

```bash
cd ~/Desktop/walmart/atlas/orion
```

---

## Phase B — Check prerequisites

```bash
python3 --version
gcloud --version
```

If `gcloud` is missing, install from https://cloud.google.com/sdk/docs/install (macOS), reopen Terminal, then rerun `gcloud --version`.

---

## Phase C — Authenticate with Walmart Google account

Connect to Walmart VPN first if normally required for GCP access.

```bash
gcloud init
```

During the browser flow:
- Sign in with your Walmart Google account (the one that opens Orion BigQuery views)
- Select project `wmt-ebs-ade-sandbox` when listed

Then:

```bash
gcloud config set project wmt-ebs-ade-sandbox
gcloud auth application-default login
```

Use the same Walmart identity again.

Verify (no tokens printed):

```bash
gcloud auth list
gcloud config get-value project
```

Expected output for project: `wmt-ebs-ade-sandbox`

> **Do not** download a service-account key. Do not place credentials in this folder.

---

## Phase D — Create the Python environment

```bash
cd ~/Desktop/walmart/atlas/orion
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

To reactivate in a new terminal:

```bash
cd ~/Desktop/walmart/atlas/orion
source .venv/bin/activate
```

---

## Phase E — Test BigQuery access

```bash
python test_orion_access.py
```

**Do not continue until this prints SUCCESS.**

---

## Phase F — Plan the download (no data transferred)

```bash
python download_orion_local.py \
  --all-tables \
  --start-date 2026-01-01 \
  --end-date 2026-08-01 \
  --batch-days 7 \
  --output-dir orion_downloads_2026_01_to_07 \
  --format auto \
  --plan-only
```

Review the number of batches and estimated bytes. Check disk space:

```bash
df -h .
```

Do not begin the full run if disk space is clearly insufficient.

---

## Phase G — Download one test batch

```bash
python download_orion_local.py \
  --tables device_daily_detail \
  --start-date 2026-07-01 \
  --end-date 2026-07-08 \
  --batch-days 7 \
  --output-dir orion_downloads_2026_01_to_07 \
  --format auto \
  --resume
```

Verify it:

```bash
python verify_downloads.py \
  --output-dir orion_downloads_2026_01_to_07 \
  --tables device_daily_detail \
  --start-date 2026-07-01 \
  --end-date 2026-07-08
```

**Do not continue unless verification succeeds.**

---

## Phase H — Run the complete download

```bash
python download_orion_local.py \
  --all-tables \
  --start-date 2026-01-01 \
  --end-date 2026-08-01 \
  --batch-days 7 \
  --output-dir orion_downloads_2026_01_to_07 \
  --format auto \
  --resume \
  --max-retries 3
```

The script prefers Parquet via Storage Read API. If `bigquery.readsessions.create` is denied, it automatically falls back to paginated CSV.GZ.

To stop safely: press `Ctrl+C`. Completed files remain usable.

To resume: rerun the same command. Completed files are skipped.

---

## Phase I — Check progress and failures

In another terminal:

```bash
cd ~/Desktop/walmart/atlas/orion
find orion_downloads_2026_01_to_07 -type f | wc -l
du -sh orion_downloads_2026_01_to_07
find orion_downloads_2026_01_to_07 -name '*.partial'
```

After the run completes:

```bash
cat orion_downloads_2026_01_to_07/failed_batches.txt 2>/dev/null || true
```

---

## Phase J — Verify all downloads

```bash
python verify_downloads.py \
  --output-dir orion_downloads_2026_01_to_07 \
  --all-tables \
  --start-date 2026-01-01 \
  --end-date 2026-08-01
```

---

## Phase K — Run local EDA

```bash
python run_orion_eda.py \
  --input-dir orion_downloads_2026_01_to_07 \
  --output-dir orion_eda_outputs
```

Results:
- `orion_eda_outputs/llm_handoff.md` — summarized for use with an approved internal LLM
- `orion_eda_outputs/*.csv` — detailed aggregate data

---

## Troubleshooting

### `DefaultCredentialsError` or credentials not found

```bash
gcloud auth application-default login
```

Then rerun `python test_orion_access.py`.

### `bigquery.jobs.create` denied

You can see views in the BigQuery console but cannot run query jobs locally. Ask the `wmt-ebs-ade-sandbox` project owner to grant you **BigQuery Job User** (or equivalent) on the sandbox project.

### Source table/view access denied

Confirm you are using the Walmart account with Orion access group membership. Ensure VPN is connected.

### `bigquery.readsessions.create` denied

**Not fatal.** The downloader automatically switches to paginated CSV.GZ. For the faster Parquet route, request **BigQuery Read Session User** on the source project.

### `PERIMETER_VIOLATION`, VPC Service Controls, PAB, IAM deny, or organization policy block

**Stop.** Walmart policy blocks local extraction on this path. Do not attempt bypasses. Run inside an approved Walmart-managed GCP environment or request an approved data-extraction path from your security team.

### Network interruption

Completed files are safe. Delete only `.partial` files if needed, then rerun with `--resume`.

### Disk full

Stop the job, free disk space, rerun with `--resume`. Do not delete the manifest or completed files.

### A weekly batch is too large

Rerun that specific table/date range with `--batch-days 1`:

```bash
python download_orion_local.py \
  --tables <TABLE_NAME> \
  --start-date <START> \
  --end-date <END> \
  --batch-days 1 \
  --output-dir orion_downloads_2026_01_to_07 \
  --format auto \
  --resume
```

---

## Repository layout

```
orion/
  orion_config.py        Shared BigQuery config (project, dataset) — imported by scripts
  requirements.txt
  README.md
  run_pipeline.py        Orion Early Warning pipeline entry point

  orion_ew/              Product pipeline package (ingest → labels → features → model → graph → predict → triage)
  dashboard/             Streamlit engineer dashboard (app.py + views/)
  artifacts/             Pipeline outputs: Parquet tables, models, knowledge graph, alerts (not tracked)

  pipeline/              Data-pull, matching, correlation & EDA scripts (run from repo root)
  experiments/           Research: signal/temporal modeling, tuning and validation studies
  docs/                  Architecture plan and diagram
  logs/                  Run logs

  data/                  Inputs and intermediate datasets (large; not tracked)
    monthly_pull/        Month-long SNOW + Orion pulls by ISO week

  outputs/               Generated reports & artifacts, grouped by stage
    correlation/         Orion↔SNOW match & correlation reports
    snow/                SNOW EDA and deep-analysis reports
    eda/                 Orion + combined EDA reports
    signals/             Signal A/B/C tuning reports, JSON, device scores
    fusion/              Signal-fusion reports
    benchmark/           Algorithm & search-strategy benchmarks
    predict/             Early-warning watchlist + predict-stage tuning
```

All Python scripts use paths relative to the repo root, so run them from the
project root (e.g. `python experiments/predict_watchlist.py`), not from inside
their subfolder.

---

## Orion Early Warning — run the product

```bash
python run_pipeline.py              # full run (reuses ingested Parquet if present)
python run_pipeline.py --refresh    # re-ingest raw SNOW + Orion JSONL from data/monthly_pull
python run_pipeline.py --from model # resume from a step
streamlit run dashboard/app.py      # dashboard on http://localhost:8501 (localhost only)
```

Stages map to the architecture: **Ingest** (data sources) → **Labels + Features**
(analyze) → **Graph** (knowledge graph) → **Model + Predict** (early warning) →
**Triage + Dashboard** (output). Engineer verdicts recorded in Device 360 are
stored in `artifacts/feedback.jsonl` and join training on the next run.

