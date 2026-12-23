# B03 - Code walkthrough: `dashboard/`

Every file was read in full before it was described. Line numbers refer to the files as of 2026-10-11.
Severity of review notes: **High** (wrong result or leak possible), **Medium** (fragile, misleading or silent
failure), **Low** (style, duplication, small inefficiency).

## Overview of the dashboard

The dashboard is a Streamlit multi-page app. `dashboard/app.py` builds a custom sidebar with three sections
(Monitor / Investigate / Govern) and runs one page script from `dashboard/views/`. All data access goes through
`dashboard/common.py`, which reads the paths defined in `orion_ew/config.py`.

**Path resolution.** `orion_ew/config.py` (lines 11-18): `HOME = ORION_HOME or ROOT`; `DATA = HOME/data`,
`ARTIFACTS = HOME/artifacts`, `OUTPUTS = HOME/outputs`. So setting the environment variable `ORION_HOME` (used by the
synthetic demo) moves every file below to another folder; code stays in the repository. Paths below are relative to
`HOME`.

| Constant (config.py line) | Relative path |
|---|---|
| `C.ALERTS` (33) | artifacts/alerts.parquet |
| `C.SHAP_ALERTS` (34) | artifacts/shap_alerts.parquet |
| `C.TRIAGE` (36) | artifacts/triage.parquet |
| `C.FEEDBACK` (37) | artifacts/feedback.jsonl |
| `C.RUN_LOG` (38) | artifacts/run_log.json |
| `C.POPULATION` (39) | artifacts/population.json |
| `C.FUSION` (41) | artifacts/fusion.joblib |
| `C.MODEL_CARD` (26) | artifacts/model_card.json |
| `C.PATTERNS` / `C.KG_CASES` / `C.KG_EDGES` (29-31) | artifacts/patterns.parquet, artifacts/kg_cases.parquet, artifacts/kg_edges.parquet |
| `C.GRAPH` (28) | artifacts/knowledge_graph.pkl |
| `C.TELEMETRY` / `C.INCIDENTS` (20, 23) | artifacts/telemetry.parquet, artifacts/incidents.parquet |
| `C.EVAL` (45) | artifacts/eval/ |
| `C.KG_REPLICATION` (35) | outputs/thesis/results/kg_replication.csv |
| `C.TUNING_OUT` (44) | outputs/tuning/ |
| `C.THESIS_OUT` (46) | outputs/thesis/ |
| `C.OUTPUTS / "monitoring"` (dashboard/views/monitoring.py line 10; same in orion_ew/monitoring.py line 26) | outputs/monitoring/ |

```mermaid
flowchart LR
  subgraph Monitor
    OV[Command Center<br/>views/overview.py]
    AL[Early-Warning Alerts<br/>views/alerts.py]
    DV[Device 360<br/>views/device.py]
  end
  subgraph Investigate
    TQ[Triage Queue<br/>views/triage_queue.py]
    GR[Duplicate Groups<br/>views/groups.py]
    KG[Knowledge Graph<br/>views/knowledge.py]
  end
  subgraph Govern
    PF[Model Performance<br/>views/performance.py]
    MO[Monitoring<br/>views/monitoring.py]
    TU[Tuning & Selection<br/>views/tuning.py]
    FB[Feedback & Learning<br/>views/feedback_loop.py]
  end
  A1[(artifacts/alerts.parquet)] --> OV & AL & DV & TQ
  A2[(artifacts/model_card.json)] --> OV & TQ & PF & FB
  A3[(artifacts/triage.parquet)] --> OV & TQ & GR
  A4[(population.json, shap_alerts.parquet,<br/>telemetry.parquet, incidents.parquet,<br/>patterns + kg_cases.parquet)] --> DV
  A5[(artifacts/feedback.jsonl)] --> DV & FB
  DV -- append verdict --> A5
  A6[(fusion.joblib,<br/>outputs/tuning/7_root_cause_results.json)] --> TQ
  A7[(artifacts/eval/b5_threshold.json)] --> GR
  A8[(patterns, kg_edges.parquet, knowledge_graph.pkl,<br/>outputs/thesis/results/kg_replication.csv)] --> KG
  A9[(outputs/thesis/results/*.csv/json,<br/>artifacts/eval/w*_predictions.parquet)] --> PF
  A10[(outputs/monitoring/*)] --> MO
  A11[(outputs/tuning/*_results.json)] --> TU
  FB -- subprocess run_pipeline.py --from features --> A1 & A2 & A3
```

| Page (sidebar section) | File | Artifacts and result files read | Writes anything? |
|---|---|---|---|
| Sidebar (all pages) | dashboard/app.py | artifacts/alerts.parquet, artifacts/model_card.json, artifacts/run_log.json | No |
| Command Center (Monitor) | dashboard/views/overview.py | artifacts/alerts.parquet, artifacts/model_card.json, artifacts/triage.parquet | No (sets `st.session_state["device_host"]` on row click) |
| Early-Warning Alerts (Monitor) | dashboard/views/alerts.py | artifacts/alerts.parquet | No server file; offers a CSV download to the browser |
| Device 360 (Monitor) | dashboard/views/device.py | artifacts/alerts.parquet, artifacts/population.json, artifacts/shap_alerts.parquet, artifacts/telemetry.parquet, artifacts/incidents.parquet, artifacts/patterns.parquet + artifacts/kg_cases.parquet (explainer), artifacts/feedback.jsonl | **Yes**: appends one JSON line to artifacts/feedback.jsonl per submitted verdict (orion_ew/feedback.py:record, lines 23-32) |
| Triage Queue (Investigate) | dashboard/views/triage_queue.py | artifacts/triage.parquet, artifacts/model_card.json, artifacts/fusion.joblib, outputs/tuning/7_root_cause_results.json, artifacts/alerts.parquet | No |
| Duplicate Groups (Investigate) | dashboard/views/groups.py | artifacts/triage.parquet, artifacts/eval/b5_threshold.json | No |
| Knowledge Graph (Investigate) | dashboard/views/knowledge.py | artifacts/patterns.parquet, artifacts/kg_edges.parquet, artifacts/knowledge_graph.pkl, outputs/thesis/results/kg_replication.csv | No |
| Model Performance (Govern) | dashboard/views/performance.py | artifacts/model_card.json, outputs/thesis/results/{rq1_core.json, capacity.csv, rq1_tiers.csv (existence only), lead_time.csv, rq1_model_vs_baselines.csv, backtest_summary.csv}, last of artifacts/eval/w*_predictions.parquet | No |
| Monitoring (Govern) | dashboard/views/monitoring.py | outputs/monitoring/{summary.json, daily_alerts.csv, feature_psi.csv, score_drift.csv, freshness.csv, calibration_reliability.csv} | No |
| Tuning & Selection (Govern) | dashboard/views/tuning.py | outputs/tuning/{1_windows, 2_predictor, 3_text, 4_kg, 5_fusion, 7_root_cause, 8_calibration}_results.json | No |
| Feedback & Learning (Govern) | dashboard/views/feedback_loop.py | artifacts/feedback.jsonl, artifacts/model_card.json | Not directly. Its button starts `run_pipeline.py --from features` as a subprocess, which rewrites most artifacts. It does **not** write artifacts/feedback.jsonl (only Device 360 does) |

**Which pipeline step makes each artifact** (`run_pipeline.py`, `STEPS` lines 23-24): `ingest` →
telemetry.parquet / incidents.parquet (orion_ew/ingest.py lines 188, 241; `labels` rewrites incidents at
orion_ew/labels.py line 197); `features` → population.json (orion_ew/features.py:population_stats, lines 239-252);
`model` → model_card.json (orion_ew/model.py line 267); `graph` → patterns / kg_cases / kg_edges /
knowledge_graph.pkl (orion_ew/graph.py lines 184-195); `predict` → alerts.parquet and shap_alerts.parquet
(orion_ew/predict.py lines 154, 162); `triage` → triage.parquet (orion_ew/triage.py line 116); `monitoring` →
outputs/monitoring/* (orion_ew/monitoring.py lines 130-138); `card` → model_card.json rewrite
(orion_ew/model_card.py line 175); the run itself → run_log.json (run_pipeline.py line 90). fusion.joblib comes
from the tuning run (orion_ew/tuning/fusion_study.py lines 151-152), not from `run_pipeline.py`.

**State of the files on 2026-10-11:** all files above exist except artifacts/feedback.jsonl (NOT FOUND, so no
engineer verdict has been recorded yet; model_card.json `data.feedback_rows` = 0).

### dashboard/app.py

**1. Header.** 61 lines. Last modified 2026-10-11. Purpose: entry point (`streamlit run dashboard/app.py`). Sets the
page config, registers the ten pages, draws the branded sidebar with navigation links and a small "data as of"
panel, then runs the selected page.

**2. Where it fits.** Not a page itself; it hosts all pages. Imports only `common` (as `ui`); it reaches
`orion_ew.config` through `common`. Data in the sidebar comes from the `predict` step (alerts.parquet), the
`model`/`card` steps (model_card.json) and the end of `run_pipeline.py` (run_log.json).

**3. Reads / writes.** Reads (only when `ui.artifacts_ready()` is true): artifacts/model_card.json,
artifacts/alerts.parquet, artifacts/run_log.json through the cached loaders in common.py (cache key = file mtime).
Writes nothing. The "Reload data" button clears all Streamlit caches.

**4. Constants.** `SECTIONS` (lines 10-27): 3 sections, 10 pages, `url_path` keys `overview, alerts, device, triage,
groups, knowledge, performance, monitoring, tuning, feedback`; `overview` is the default page. No numeric
thresholds.

**5. Script flow (in order).**

| Step | Lines | What it does |
|---|---|---|
| `st.set_page_config(...)` | 5-6 | Wide layout, expanded sidebar. Must run before any other Streamlit call, so `common` is imported after it (line 8, `# noqa: E402`). |
| `import common as ui` | 8 | Works because Streamlit puts the script folder (`dashboard/`) on `sys.path`. Page scripts in `views/` import `common` the same way. |
| `SECTIONS` | 10-27 | Dict section → list of `(key, path, title, icon, default)`. |
| Page registration | 29-31 | Builds `st.Page(...)` objects and stores them in `ui.PAGES[key]` so pages can call `ui.open_device()` → `st.switch_page(PAGES["device"])`. |
| `st.navigation(..., position="hidden")` | 33 | Uses Streamlit's router but hides its default menu; the sidebar is drawn by hand. |
| `ui.inject_css()` | 34 | Injects the design-system CSS (common.py `CSS`). |
| Sidebar brand + links | 36-44 | HTML brand block, one `nav-section` label per section, `st.page_link` per page. |
| Sidebar data panel | 46-55 | If artifacts are ready: "Data as of" = `alerts.scored_at` of the first row, "Devices scored" = number of rows in alerts.parquet, "Model AUC (unseen wk)" = `model_card.targets.hw.auc` (3 decimals), "Last pipeline run" = `run_log.finished_at` (first 16 chars). |
| Reload button | 56-59 | `ui.clear_caches()` then `st.rerun()`. |
| `nav.run()` | 61 | Executes the selected page script. |

Current values that the sidebar shows (from the files, not from a running app): `scored_at` 2026-10-09,
19,990 rows in alerts.parquet, hw AUC 0.7137 (artifacts/model_card.json), `finished_at` 2026-10-10T14:11:18
(artifacts/run_log.json).

**7. Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | dashboard/app.py:54 | "Last pipeline run" comes from run_log.json, which is only written when `run_pipeline.py` finishes (run_pipeline.py:90). Steps run on their own do not update it: run_log says 2026-10-10 14:11, but artifacts/model_card.json was modified 2026-10-10 15:08 and artifacts/triage.parquet on 2026-10-11. The sidebar can understate how fresh the data is. |
| 2 | Low | dashboard/app.py:51 | `a['scored_at'].iloc[0]` raises `IndexError` if alerts.parquet exists but is empty (`artifacts_ready()` checks only existence). |
| 3 | Low | dashboard/app.py:46 | Sidebar panel is hidden silently when any of the 7 required artifacts is missing; there is no hint which one. Pages then show the generic `require_data()` error. |
| 4 | Low | dashboard/app.py:53 | Label says "unseen wk" but does not name the week (W37 in the card); the Performance page does name it. |

### dashboard/common.py

**1. Header.** 411 lines. Last modified 2026-10-11. Purpose: the shared layer for every page: (a) cached data
access to artifacts, (b) the design system (CSS and small HTML components), (c) Altair chart styling, (d)
navigation helpers.

**2. Where it fits.** Imported by `dashboard/app.py` and all ten page scripts as `ui`. Imports `orion_ew.config as C`
(line 16) after adding the repository root to `sys.path` (lines 12-14). Lazily imports `orion_ew.graph` inside
`_explainer` and `_graph`. Data comes from the pipeline steps listed in the overview.

**3. Reads / writes.** Reads (only when a loader is called): artifacts/alerts.parquet, artifacts/triage.parquet,
artifacts/patterns.parquet, artifacts/model_card.json, artifacts/population.json, artifacts/run_log.json,
outputs/tuning/`<name>`_results.json, artifacts/kg_edges.parquet, artifacts/telemetry.parquet,
artifacts/incidents.parquet (12 columns), artifacts/patterns.parquet + artifacts/kg_cases.parquet (through
`graph.Explainer.load`), artifacts/knowledge_graph.pkl (through `graph.load_graph`). Writes no file. Writes session
state only in `open_device` (`st.session_state["device_host"]`).

Caching scheme: every public loader passes the file's modification time (`_mtime`) as an argument, which looks
like a cache-buster. But the parameter is named `_m`, and Streamlit leaves out of the cache key every parameter
whose name starts with `_`. So the mtime is **not** part of the key. See review note 1.

| Loader | Cache type | Key arguments actually hashed | File |
|---|---|---|---|
| `_alerts(_m)` | `st.cache_data` | none | artifacts/alerts.parquet |
| `_triage(_m)` | `st.cache_data` | none | artifacts/triage.parquet |
| `_patterns(_m)` | `st.cache_data` | none | artifacts/patterns.parquet |
| `_json(path_str, _m)` | `st.cache_data` | `path_str` | model_card.json, population.json, run_log.json, outputs/tuning/*_results.json |
| `_kg_edges(_m)` | `st.cache_data` | none | artifacts/kg_edges.parquet |
| `_telemetry(_m)` | `st.cache_resource` | none | artifacts/telemetry.parquet |
| `_incidents(_m)` | `st.cache_resource` | none | artifacts/incidents.parquet |
| `_explainer(_m)` | `st.cache_resource` | none | patterns.parquet + kg_cases.parquet |
| `_graph(_m)` | `st.cache_resource` | none | artifacts/knowledge_graph.pkl |

**4. Constants.**

| Name | Lines | Value / note |
|---|---|---|
| `ROOT` | 12 | repository root (parent of `dashboard/`); used by feedback_loop.py to locate `run_pipeline.py` |
| `PAGES` | 18 | filled by app.py with `st.Page` objects |
| `NAVY`, `BLUE`, `SLATE`, `INK`, `LINE` | 20-24 | colours; `NAVY` and `LINE` are not used anywhere |
| `TIER_COLORS` | 25-26 | High, Elevated, Known problem, Normal, plus "Critical" (comment: no longer a tier after decision D2, kept as alarm red) |
| `TIER_TINTS` | 27-28 | background tints for `badge` |
| `STATUS_COLORS` | 29-30 | "No ticket", "Open ticket", "Recent ticket", "Earlier ticket" — matches the four status values in alerts.parquet |
| `PALETTE` | 31-32 | 10 categorical colours |
| `CSS` | 34-155 | full design system; line 36 imports the Inter font from fonts.googleapis.com |

No model thresholds live here. `tier_scale()` takes its order from `C.TIER_ORDER` = High, Elevated, Known problem,
Normal (config.py line 130).

**5. Functions.**

*Data access*

| Function (lines) | What it does | Inputs → outputs | Side effects / callers |
|---|---|---|---|
| `_mtime(path)` (160-161) | Returns the file's modification time, or 0.0 if missing. | `Path` → float | Used by every public loader as cache-buster. |
| `artifacts_ready()` (164-166) | True if all of alerts, model_card, patterns, triage, kg_cases, kg_edges, population exist. | → bool | Called by app.py:46 and `require_data()`. Does not check knowledge_graph.pkl, telemetry, incidents, shap_alerts, fusion. |
| `_alerts(_m)` (169-176) | Reads alerts.parquet, converts `symptoms` and `symptom_ids` from arrays to Python lists, adds `risk_pct` and `risk_any_pct` (×100). | → DataFrame | cache_data. |
| `alerts()` (179-180) | Public wrapper. | → DataFrame | app.py, overview, alerts, device, triage_queue. |
| `_triage(_m)` (183-190) | Reads triage.parquet, adds `text_hw_pct`, `telemetry_risk_pct`, `fused_risk_pct`. If `dup_group_size` is missing (file older than step B5) it sets every ticket to its own group of size 1. | → DataFrame | cache_data. |
| `triage()` (193-194) | Public wrapper. | → DataFrame | overview, triage_queue, groups. |
| `_patterns(_m)` / `patterns()` (197-203) | Reads patterns.parquet. | → DataFrame | knowledge. |
| `_json(path_str, _m)` (206-209) | Loads a JSON file. | str → dict | cache_data keyed by path. |
| `model_card()` (212-213) | model_card.json. | → dict | app, overview, triage_queue, performance, feedback_loop. |
| `population()` (216-217) | population.json. | → dict | device. |
| `run_log()` (220-221) | run_log.json, or `{}` if missing. | → dict | app. |
| `tuning(name)` (224-226) | outputs/tuning/`{name}`_results.json, or `None` if missing. | str → dict or None | triage_queue (`7_root_cause`), tuning (7 studies). |
| `_kg_edges(_m)` / `kg_edges()` (229-235) | kg_edges.parquet. | → DataFrame | knowledge. |
| `_telemetry(_m)` (238-240) | Whole telemetry.parquet, kept once per server process. | → DataFrame | cache_resource. |
| `device_telemetry(host)` (243-245) | Filters telemetry to one host. | str → DataFrame | device (Telemetry trends tab). |
| `_incidents(_m)` (248-252) | incidents.parquet, 12 columns (number, host, opened_at, state, priority, category, subcategory, short_description, issue_type, resolution, close_code, assignment_group). All 12 exist in the current file. | → DataFrame | cache_resource. |
| `device_incidents(host)` (255-257) | One host's tickets, newest first. | str → DataFrame | device (Ticket history tab). |
| `_explainer(_m)` / `explainer()` (260-267) | `graph.Explainer.load()` with default `replicated_only=False` (all patterns; predict.py uses `replicated_only=True`). Cache argument is the mtime of patterns.parquet only. | → Explainer | device (`similar_cases`). |
| `_graph(_m)` / `knowledge_graph()` (270-277) | `graph.load_graph()` = `pickle.load` of knowledge_graph.pkl (graph.py lines 288-290). | → networkx graph | knowledge. |
| `clear_caches()` (280-282) | Clears all `cache_data` and `cache_resource` entries (for every user of the server). | — | app.py Reload button, feedback_loop.py after retrain. |

*Components (return HTML strings unless noted)*

| Function (lines) | What it does | Notes |
|---|---|---|
| `esc(x)` (286-287) | `html.escape`, `None` → "". | Used widely for data inserted into HTML. |
| `inject_css()` (290-291) | Writes `CSS` with `unsafe_allow_html`. | app.py only. |
| `page_header(eyebrow, title, subtitle, chips=())` (294-301) | Renders the page header. Escapes eyebrow/title/subtitle; **chips are inserted raw**. | Writes to page. All pages. |
| `live_chip(text)` (304-305) | Chip with a green dot, escaped text. | overview, alerts. |
| `kpi(label, value, sub="", accent=BLUE)` (308-310) | One KPI card; label and value escaped, `sub` raw HTML. | Used by `kpi_row`. |
| `kpi_row(items)` (313-316) | One `st.columns` per tuple and renders `kpi(*item)`. | Writes to page. 9 pages. |
| `section(title, sub="")` (319-322) | Section title (+ subtitle). The CSS (lines 97-103) turns any bordered container whose first element is a section title into a card. | Writes to page. |
| `badge(tier, text=None)` (325-328) | Coloured pill using `TIER_COLORS` / `TIER_TINTS`. | device. |
| `pills(items)` (331-332) | List of grey pills, or "None". | device (symptoms). |
| `callout(text)` (335-336) | Blue-bordered note, **raw HTML**. | Writes to page. 7 pages. |
| `gauge(value, tier, label, foot)` (339-345) | CSS conic-gradient ring; value clipped to 0-1 for the arc, shown as a whole %. | device. |
| `pct(x, digits=0)` (348-349) | Fraction → "12%"; `None`/NaN → "-". | 6 pages. |
| `num(x, digits=0)` (352-353) | Number with thousands separator. | **Not called anywhere** (dead code). |
| `causes_panel(top3_json, note)` (356-369) | Parses a JSON list of `[cause, prob]` pairs and draws up to 3 bars (colour list has exactly 3 entries); shows a "memory not built" message if empty. | Writes to page. triage_queue. |
| `references_panel(refs_json)` (372-381) | Parses a JSON list of past incidents (keys incident, date, device, similarity, title, fix, root_cause — matches triage.parquet) and draws one card each with "Fixed by". | Writes to page. Shows incident numbers and device names. triage_queue. |

*Charts and navigation*

| Function (lines) | What it does | Notes |
|---|---|---|
| `show(chart, height=None)` (385-396) | Applies one font/axis/legend/title theme and calls `st.altair_chart(..., theme=None)`. | All chart pages. |
| `tier_scale()` (399-400) | Altair colour scale in `C.TIER_ORDER` order. | overview donut. |
| `require_data()` (403-406) | Shows an error and `st.stop()` if `artifacts_ready()` is false. | 8 pages (not monitoring, not tuning). |
| `open_device(host)` (409-411) | Stores the host in `st.session_state["device_host"]` and switches to Device 360. | alerts, overview, triage_queue. |

**6. Excerpt** (the cache pattern used by every loader):

```python
@st.cache_data(show_spinner=False)
def _alerts(_m):
    df = pd.read_parquet(C.ALERTS)
    ...
def alerts():
    return _alerts(_mtime(C.ALERTS))
```

**7. Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | dashboard/common.py:169-271 | Every cached loader names its mtime argument `_m`. Streamlit does not hash parameters whose name starts with an underscore, so the mtime is **not** part of the cache key. A rebuilt artifact is therefore not picked up until someone presses "Reload data" (app.py:57-59), the retrain button runs `clear_caches()` (feedback_loop.py), or the server restarts. A pipeline run from the terminal leaves stale numbers on screen. Renaming `_m` to `m` would make the intended cache-busting work. |
| 2 | Medium | dashboard/common.py:164-166 | `artifacts_ready()` does not check knowledge_graph.pkl, telemetry.parquet, incidents.parquet. If one is missing, Knowledge Graph / Device 360 crash with a raw `FileNotFoundError` instead of the friendly message. |
| 3 | Medium | dashboard/common.py:248-252 | `_incidents` keeps incidents.parquet (213 MB on disk; 12 of its columns) in memory for the server life; `_telemetry` keeps telemetry.parquet (13 MB on disk). `_triage` uses `cache_data`, which returns a fresh copy of the 116,494-row triage frame (57 MB on disk) on every rerun of three pages. Slow pages are likely; not measured. |
| 4 | Low | dashboard/common.py:260-267 | Explainer cache argument is the mtime of patterns.parquet only, though it also reads kg_cases.parquet (graph.py lines 224-232). Both files are written together by `graph.run`, so low risk. Also uses all patterns, while alerts use only replicated ones (predict.py line 93) — affects only `similar_cases`, which does not use patterns. |
| 5 | Low | dashboard/common.py:294-301, 308-310, 335-336 | `page_header` chips, `kpi` `sub` and `callout` insert raw HTML. Callers must escape data; most do, but e.g. triage_queue.py:15 passes `fz['name']` unescaped. Data is internal, so low risk. |
| 6 | Low | dashboard/common.py:36 | CSS imports a web font from fonts.googleapis.com: an external request from every browser that opens the dashboard; falls back to system fonts offline. |
| 7 | Low | dashboard/common.py:352-353, 20, 24 | Dead code: `num()`, `NAVY`, `LINE` are never used. |
| 8 | Low | dashboard/common.py:372-381 | Privacy: `references_panel` puts past incident numbers and other devices' names on screen. Acceptable for an internal tool, but screenshots in the thesis must be anonymised. |
| 9 | Low | dashboard/common.py:280-282 | `clear_caches()` clears caches for all users of the server, not just the caller. |
| 10 | Low | dashboard/common.py:25-26 | "Critical" colour kept although the tier no longer exists; alerts.py:100 still describes a Critical tier (see alerts.py notes). |

**8. Could not verify:**
- Review note 1 is based on documented Streamlit behaviour (underscore parameters are not hashed); Streamlit was not
  started (read-only rule), so the stale-cache effect was not observed live.
- Memory use and page latency of the cached frames (note 3) were not measured.

### dashboard/views/overview.py

**1. Header.** 124 lines. Last modified 2026-10-10. Purpose: the landing page. One screen with fleet KPIs, where the
risk sits, what drives it, the top early warnings to act on, and hardware models that are over-represented.

**2. Where it fits.** Title "Command Center" (eyebrow) / "Fleet Early-Warning Overview"; sidebar section
**Monitor**; default page. Imports `orion_ew.config as C` only. Data: alerts.parquet from the `predict` step,
model_card.json from `model`/`card`, triage.parquet from `triage`.

**3. Reads / writes.** `ui.alerts()`, `ui.model_card()`, `ui.triage()` (line 10). Writes nothing; a row click sets
`st.session_state["device_host"]` and switches page (line 107). Widget key `ov_top`.

**4. Constants.**

| Constant | Line | Value | Matches config? |
|---|---|---|---|
| Early-warning tiers | 14 | names from `C.ALERT_CAPACITY` (High, Elevated) | yes |
| KPI label "High (top 10 a day)" | 28 | literal 10 | yes today (`ALERT_CAPACITY` High = 10, orion_ew/config.py line 122), but hard-coded |
| Precision@K key | 16 | `"25"` | key exists in model_card (`precision_at_k` 10/25/50/100/200) |
| "Act now" rows | 93 | `early.head(15)` | page constant |
| Minimum model fleet size | 114 | 30 devices | page constant, not in config |
| Models shown | 116 | top 12 | page constant |
| Drivers shown | 84 | top 8 | page constant |

**5. Script flow.**

| Block | Lines | What it does |
|---|---|---|
| Load + derive | 9-17 | `require_data()`; `hw` = `card.targets.hw`; `asof` = first `scored_at`; `at_risk` = tier ≠ Normal; `early` = tier in High/Elevated; `p25` = precision@25; `horizon` = `horizon_days` of the first alert. |
| Header | 19-23 | Chips: data date, "Model AUC x.xx on unseen week" (hw AUC, 2 decimals), "Warns up to N days ahead". |
| KPI row | 25-39 | Devices monitored (rows of alerts, "with ≥ `C.MIN_COVERAGE` days"); Early warnings (`len(early)`, "top `ALERT_CAPACITY[-1]` devices"); High count with sample and fleet precision from `budget_tiers.High`; Known problems count; Precision @ top 25 with lift; Open tickets triaged (`len(tri)`) with misrouted count. |
| "Where the risk sits" | 42-55 | Stacked horizontal bar: at-risk devices by tier × ticket status. |
| "At-risk mix" | 56-71 | Donut by tier with total in the centre; subtitle gives the at-risk share of all scored devices. |
| "What is likely to break" | 73-80 | Bar of `likely_issue` among at-risk devices, excluding "Unknown". |
| "What is driving the risk" | 81-89 | Parses the `drivers` JSON of each at-risk device and counts how often each signal label is a top-3 driver; top 8. |
| "Act now" table | 90-107 | Top 15 of `early` (already sorted by risk) with device, tier, risk bar, likely issue, pattern, action, disk, memory, model. Single-row select → `ui.open_device(host)`. |
| "Hardware models…" | 109-124 | Per model: fleet count and at-risk count; keep models with ≥ 30 devices; top 12 by at-risk count; bar = share at risk, dashed rule = fleet-wide at-risk share. |

Numbers the page would show with the current files (computed from the artifacts, not from a running app):

| KPI | Value | Source |
|---|---|---|
| Devices monitored | 19,990 (min coverage 14 days = `C.MIN_COVERAGE` from tuned_params) | artifacts/alerts.parquet |
| Early warnings | 50 (High 10 + Elevated 40) | artifacts/alerts.parquet |
| High precision sample / fleet | 60% / 12.6% | model_card.json `budget_tiers.High` (same as outputs/thesis/results/capacity.csv, 10/day rows) |
| Known problems | 20 | artifacts/alerts.parquet |
| Precision @ top 25 | 76%, lift 9.6× | model_card.json `precision_at_k["25"]` |
| Open tickets triaged / misrouted | 116,494 / 1 | artifacts/triage.parquet |
| At risk | 70 of 19,990 | artifacts/alerts.parquet |
| Horizon chip | 14 days | alerts.parquet `horizon_days`; set by predict.py:lead_time_hint (lines 80-83) = largest lead time with AUC ≥ 0.70; card lead_time AUC at 14 days = 0.701 |

**6. Excerpt** (what "early warning" means on this page):

```python
at_risk = a[a["tier"] != "Normal"]
budget = [n for n, _ in C.ALERT_CAPACITY]
early = a[a["tier"].isin(budget)]
```

**7. Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | dashboard/views/overview.py:74 | Subtitle says the likely issue comes "from Knowledge Graph patterns". It does not: `likely_issue` is set by the disk rule in orion_ew/predict.py:121-122 ("Disk / Storage" if `disk_pct_last` ≥ `C.DISK_FULL_PCT` = 90, else "Unknown"); the KG issue is stored separately as `pattern_issue`. With current data the chart can only show one bar ("Disk / Storage"; 614 of 19,990 devices fleet-wide carry it). |
| 2 | Low | dashboard/views/overview.py:28 | "top 10 a day" is hard-coded; should read `C.ALERT_CAPACITY[0][1]` like line 29 does for the Elevated budget. |
| 3 | Low | dashboard/views/overview.py:22 | The "Warns up to 14 days ahead" chip rests on an AUC of 0.701 at 14 days, just above the 0.70 rule (model_card lead_time). A small change in the card would move the chip to 7 days. |
| 4 | Low | dashboard/views/overview.py:12, 17 | `.iloc[0]` on alerts raises `IndexError` if the file is empty. |
| 5 | Low | dashboard/views/overview.py:93-107 | Privacy: the "Act now" table shows raw device names. Fine internally; anonymise in screenshots. |
| 6 | Low | dashboard/views/overview.py:114 | Model size floor of 30 devices is a page literal, not in config. |

### dashboard/views/alerts.py

**1. Header.** 103 lines. Last modified 2026-10-10. Purpose: the full alert queue. Every scored device, filterable,
with KPIs for the current selection, a CSV export and a click-through to Device 360.

**2. Where it fits.** Title "Early-Warning Alerts", eyebrow "Monitor"; sidebar section **Monitor**. Imports
`orion_ew.config as C`. Data: alerts.parquet from the `predict` step (orion_ew/predict.py:run, lines 86-154).

**3. Reads / writes.** `ui.alerts()` only (line 8). No server-side writes. The "Export CSV" button (lines 94-98)
sends `orion_early_warnings.csv` to the browser. A row click sets `st.session_state["device_host"]` (via
`ui.open_device`). Widget key `alerts_table`.

**4. Constants.**

| Constant | Line | Value | Matches config? |
|---|---|---|---|
| Default tier filter | 17 | High, Elevated (from `C.ALERT_CAPACITY`) | yes |
| Tier help text | 18-20 | "top 10 / 50 devices a day" from `C.ALERT_CAPACITY` | yes |
| Minimum risk slider | 32 | 0-100, default 0 | page constant |
| Table height | 70 | 560 px | page constant |
| Callout tier precisions | 100-103 | 80% Critical / 60% High / 40% Elevated | **no** — these are `C.TIER_PRECISION` (config.py line 118, "thesis studies only"); the product uses `C.ALERT_CAPACITY` budgets (line 122) |

**5. Script flow.**

| Block | Lines | What it does |
|---|---|---|
| Load + header | 7-13 | `require_data()`, alerts, header chips "Scored <date>" and device count. |
| Filters | 15-32 | Tier (multiselect, default the two budget tiers), ticket status, likely issue, device-name search, manufacturer, hardware model (list narrows to the chosen manufacturer), minimum risk slider. |
| Apply filters | 34-47 | Sequential boolean filters. Search lower-cases the query and does a plain substring match on `host`. |
| KPI row | 49-57 | Matching devices; High count; Known problems; median risk; most common non-"Unknown" likely issue. |
| Alert table | 60-93 | 16 columns (rank, device, tier, risk bar, status, likely issue, KG pattern, pattern lift, symptoms list, disk used, disk free, memory, crashes/day, uptime, model, "Usual fix"). Tier text coloured with a pandas `Styler`. Single-row select → Device 360. |
| Export | 94-98 | Same columns, `symptoms` joined with "; ". |
| Callout | 100-103 | "How to read this" text (see notes). |

With current files the default view (High + Elevated) lists 50 devices; "Known problem" (20 devices) is not in the
default filter. All 16 table columns exist in artifacts/alerts.parquet.

**6. Excerpt** (the stale explanation shown under the table):

```python
ui.callout("<b>How to read this.</b> Risk is the model's probability that the device files a device-health "
           "ticket (disk, crash, slowness, boot or hardware fault). Tiers are set where precision on an "
           "<b>unseen future week</b> reached 80% (Critical), 60% (High) and 40% (Elevated). The pattern and "
           "usual fix come from the Knowledge Graph: what happened to past devices with the same symptoms.")
```

**7. Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | dashboard/views/alerts.py:100-103 | Stale method text with wrong numbers. Tiers are no longer probability cut-offs with 80/60/40% precision; since decision D2 they are daily budgets (config.py lines 119-122). The result files give High = 60% sample / 12.6% fleet and Elevated = 25.1% sample / 5.7% fleet precision (model_card.json `budget_tiers`; outputs/thesis/results/capacity.csv). There is no Critical tier. The callout also contradicts the tier help text on the same page (lines 18-20). |
| 2 | Medium | dashboard/views/alerts.py:63, 90, 102 | Column "Usual fix" shows `likely_fix`, which is set by the disk rule ("Disk cleanup" or "Unknown", orion_ew/predict.py:121-122), not by the Knowledge Graph as the callout says. The KG fix is in `pattern_fix`, which the page does not show. Same for "Likely issue". |
| 3 | Low | dashboard/views/alerts.py:41-42 | Search lower-cases the query but not `host`. Works today (0 of 19,990 device names contain upper-case letters) but would silently miss upper-case names. |
| 4 | Low | dashboard/views/alerts.py:67-68 | `Styler` over the whole filtered frame; with filters cleared that is 19,990 rows and can be slow. |
| 5 | Low | dashboard/views/alerts.py:94-98 | Privacy: the CSV export contains raw device names. |
| 6 | Low | dashboard/views/alerts.py:49, 56 | "Most likely issue" KPI can only show "Disk / Storage" or "-", because `likely_issue` has only those two values plus "Unknown" (predict.py:122). |
| 7 | Low | dashboard/views/alerts.py:13 | `a['scored_at'].iloc[0]` fails on an empty alerts file. |

### dashboard/views/device.py

**1. Header.** 217 lines. Last modified 2026-10-10. Purpose: one-device investigation ("Device 360"): why it was
flagged (Shapley + unusual readings), KG context, telemetry trends against the healthy range, look-alike past
cases, ticket history, and the engineer feedback form. **This is the only page that writes a file**
(artifacts/feedback.jsonl).

**2. Where it fits.** Title "Device 360", eyebrow "Monitor"; sidebar section **Monitor**. Imports
`orion_ew.config as C`, `orion_ew.feedback as FB` (`VERDICTS`, `record`, `load`), `orion_ew.memory as MEM`
(`DEVICE_SCOPE`). Data: alerts.parquet and shap_alerts.parquet (`predict` step, predict.py lines 154, 162),
population.json (`features`), telemetry/incidents (`ingest`/`labels`), patterns + kg_cases (`graph`).

**3. Reads / writes.**

| What | Path | How |
|---|---|---|
| Alerts | artifacts/alerts.parquet | `ui.alerts()` (line 15), cached |
| Healthy ranges | artifacts/population.json | `ui.population()` (line 16), cached |
| Shapley values | artifacts/shap_alerts.parquet | `pd.read_parquet` (line 75), **not cached**, read on every rerun |
| Daily telemetry | artifacts/telemetry.parquet | `ui.device_telemetry(host)` (line 140), cache_resource |
| Look-alike cases | artifacts/patterns.parquet + artifacts/kg_cases.parquet | `ui.explainer().similar_cases(...)` (line 175) |
| Ticket history | artifacts/incidents.parquet | `ui.device_incidents(host)` (line 188) |
| Feedback (read) | artifacts/feedback.jsonl | `FB.load()` (line 211), not cached; file is currently NOT FOUND, so `load()` returns an empty frame |
| Feedback (write) | artifacts/feedback.jsonl | `FB.record(...)` (lines 208-209) appends one JSON line: ts, host, verdict, note (≤ 500 chars), user = "engineer", root_cause, risk, tier, likely_issue, pattern, window_end (orion_ew/feedback.py lines 23-32) |
| Session state | `st.session_state["device_host"]` | read at line 19, written at line 32 |

**4. Constants.**

| Constant | Line | Value | Matches config? |
|---|---|---|---|
| `MEM_CAUSES` | 12 | `MEM.DEVICE_SCOPE` (6 causes, memory.py lines 39-40) + 3 extra causes | defined in code |
| Shapley bars | 83 | top 5 positive contributions | page constant |
| Driver bar colours | 105 | > 66% of max = red, > 33% = orange, else amber | page constant |
| Default trend signals | 142 | top drivers, then disk_pct, mem_util, crash_count, perf_score; first 4 | page constant |
| Scoring-window shading | 145-146 | `window_end − (C.LOOKBACK − C.GAP)` days = 21 − 3 = 18 days | yes: predict.py:98 scores with `C.LOOKBACK - C.GAP`; `LOOKBACK` = 21 from tuned_params (config.py line 166) |
| Healthy band | 151 | `metric_daily_quantiles` = p10, p50, p90 of clean-control daily values | yes: features.py:population_stats (lines 239-252) |
| Look-alike cases | 175 | k = 8 | page constant |
| "Active symptoms … last 4 weeks" | 111 | text | **no**: window is 18 days (see notes) |

**5. Script flow.**

| Block | Lines | What it does |
|---|---|---|
| Setup | 12-21 | `require_data()`; host list from alerts (risk order); default host from session state or the top-ranked device; `lookup` indexed by host. |
| Header + selector | 23-34 | Page header; selectbox over **all** scored devices with label "name · tier · risk%"; stores the choice in session state; `r` = the device row. |
| Hero card | 36-56 | Device name, hardware string (make, model, OS, chassis), tier badge, fleet rank, ticket status (open ticket number or status), last ticket date, telemetry coverage days, likely issue, pattern, any-ticket risk, warning horizon. |
| Gauge | 58-60 | `ui.gauge(risk, tier)` with "as of" date. |
| Action + in-sample caption | 62-67 | Recommended action from alerts; if `in_training` and the device has a ticket, a caption says its score is in-sample. |
| Tabs | 70-72 | Six tabs. |
| "Why it was flagged" | 74-130 | Left: Shapley bars (only if the device has a row in shap_alerts — only non-Normal devices do), "Unusual readings" from the `drivers` JSON (value, healthy range, trend), active symptom pills. Right: KG context — matched pattern with support, ticket rate and lift, or "No replicating pattern"; likely-issue card with the caveat that telemetry recognises only disk problems. |
| "Root cause" | 132-137 | Static text: no telemetry root cause is shown for alerts (it matched a simple baseline); triage gives causes once a ticket exists. |
| "Telemetry trends" | 139-170 | Multiselect of the 15 `C.METRICS`; per metric a line chart with the healthy p10-p90 band, the p50 line and the scoring window shaded. |
| "Similar symptom cases" | 172-185 | Up to 8 past device-health incidents with the highest Jaccard overlap of symptoms (graph.py:similar_cases, lines 269-276). |
| "Ticket history" | 187-195 | All tickets of this device from incidents.parquet. |
| "Engineer feedback" | 197-217 | Form: verdict (4 options from `FB.VERDICTS`), confirmed root cause (`MEM_CAUSES` or "(not confirmed)"), notes. Submit → `FB.record`, toast. Below: this device's past verdicts. |

**6. Excerpt** (the only write path in the dashboard):

```python
with st.form(f"fb_{host}", clear_on_submit=True, border=False):
    verdict = st.radio("Verdict", FB.VERDICTS, horizontal=True)
    causes = ["(not confirmed)"] + sorted(MEM_CAUSES)
    confirmed = st.selectbox("Confirmed root cause (added to the root-cause memory)", causes, ...)
    note = st.text_area("Notes (optional)", ..., max_chars=500)
    if st.form_submit_button("Submit feedback", type="primary", icon=":material/send:"):
        FB.record(host, verdict, note, r.to_dict(),
                  root_cause=None if confirmed == "(not confirmed)" else confirmed)
```

What happens next (orion_ew/feedback.py): only "Confirmed issue" becomes a training positive (`TRAINED`, line 20;
`training_rows`, lines 45-60, latest verdict per device); "False alarm" is counted for field precision only;
confirmed verdicts with a root cause become memory cases (orion_ew/memory.py:feedback_cases, lines 514-531).

**7. Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | dashboard/views/device.py:111 | Says symptoms were detected "in the last 4 weeks". The scoring window is `C.LOOKBACK − C.GAP` = 21 − 3 = **18 days** (predict.py:98; model_card.json `window.lookback_days` = 21, `gap_days` = 3). Leftover from the old 30-day default (config.py line 49). |
| 2 | Medium | dashboard/views/device.py:28-31, 36-56, 176-185, 189-195 | Privacy: the page shows raw device names (selector, hero, toast), other devices' names and incident numbers in "Similar symptom cases", and incident numbers plus free-text ticket titles in "Ticket history" (titles may contain personal names; not checked). Fine for an internal tool; screenshots must be anonymised. |
| 3 | Low | dashboard/views/device.py:198-199 | "Your verdict is used to retrain the model and re-weight KG patterns": only "Confirmed issue" is learned; "False alarm", "Already fixed", "Needs follow-up" are not trained on (feedback.py lines 19-20). |
| 4 | Low | dashboard/views/device.py:208-209 | Every verdict is stored with `user = "engineer"` (feedback.py default), so the log cannot tell who gave it. Appends have no file lock; two users submitting at once could interleave lines (unlikely). |
| 5 | Low | dashboard/views/device.py:75 | shap_alerts.parquet is read without cache on every widget interaction (small file: 70 rows). |
| 6 | Low | dashboard/views/device.py:28-31 | Selector holds all 19,990 devices and formats each label through `lookup.at` on every rerun; slow but works. |
| 7 | Low | dashboard/views/device.py:19 | `hosts[0]` raises `IndexError` on an empty alerts file. |
| 8 | Low | dashboard/views/device.py:151 | `pop["metric_daily_quantiles"][m]` raises `KeyError` if population.json predates the key; current file has it for all 15 metrics. |
| 9 | Low | dashboard/views/device.py:134-137 | Root cause tab says telemetry-only causes were "no better than the most common cause". outputs/tuning/7_root_cause_results.json (scenario Cd, untouched week) only partly supports this: chosen top-1 0.34 vs baseline 0.264, top-3 0.772 vs baseline 0.789, macro-F1 0.219 vs 0.070. "Matched the baseline" fits top-3 only. |

### dashboard/views/triage_queue.py

**1. Header.** 132 lines. Last modified 2026-10-11. Purpose: rank open tickets by the chance that the real cause is
device health, flag likely misrouted tickets, and for a selected ticket show the likely root cause (top 3) and past
incidents to refer to.

**2. Where it fits.** Title "Triage Queue", eyebrow "Investigate"; sidebar section **Investigate**. Imports
`orion_ew.triage as T` (`load_fusion`). Data: triage.parquet from the `triage` step (orion_ew/triage.py:run,
lines 62-116); fusion.joblib from the tuning run (orion_ew/tuning/fusion_study.py lines 151-152); root-cause study
from outputs/tuning/7_root_cause_results.json (`run_tuning.py`).

**3. Reads / writes.** `ui.triage()`, `ui.model_card()` (line 9); `T.load_fusion(card)` (line 10) =
`joblib.load(artifacts/fusion.joblib)` or, if missing, an untuned AUC-proportional rule built from the card
(triage.py lines 52-59; not cached by the dashboard, so the joblib file is loaded on every rerun);
`ui.tuning("7_root_cause")` (line 102); `ui.alerts()` (line 119). Writes nothing; the "Open Device 360" button sets
session state. Widget key `triage_table`.

**4. Constants.**

| Constant | Line | Value | Matches config / code? |
|---|---|---|---|
| "High fused risk" cut | 20 | `fused_risk ≥ 0.7` | page literal; not in config |
| "Min fused risk" slider | 31 | 0-100, default **50** | page constant |
| Table row cap | 78 | `.head(2000)` | page constant |
| Category chart | 65 | top 10 categories by volume | page constant |
| Scatter guide lines | 60 | 0.5 on both axes | matches the telemetry half of the misrouting rule |
| Callout misrouting rule | 130-132 | text ≥ 60% and telemetry ≥ 50%, non-hardware category | yes: triage.py:99-100 (`HW_CATEGORIES`, line 24) |
| Callout "16 fusion methods by 25-fold" | 126 | literals | yes: 16 rows in 5_fusion_results.json `leaderboard`; 25 folds (`wins_vs_previous` = 24 of 25) |
| Duplicate window "within 3 days" | 112-113 | literal | yes: artifacts/eval/b5_threshold.json `window_days` = 3 |
| KPI subtitle "Assigned · In progress · Pending" | 18 | literal | partly: `C.ACTIVE_STATES` (config.py line 65) also has New and On Hold |

**5. Script flow.**

| Block | Lines | What it does |
|---|---|---|
| Load | 8-10 | `require_data()`, triage, card, fusion object. |
| Header | 12-15 | Chips "Fusion: <name>" and "Tuned" / "Untuned rule". |
| KPI row | 17-24 | Open tickets (`len(q)`), with device telemetry, fused risk ≥ 70%, likely misrouted. |
| Filters | 26-32 | Signals (all / text + telemetry / text only), filed category, assignment-group substring, min fused risk (default 50%), "only misrouted" toggle. |
| Apply filters | 34-43 | Sequential boolean filters on `q`. |
| "Text vs. telemetry" scatter | 45-61 | All tickets **with** telemetry (ignores filters): x = text P(hardware), y = telemetry risk, size = fused risk, red = misrouted. |
| "Fused risk by filed category" | 62-70 | Filtered tickets: top 10 categories by count, coloured by mean fused risk. |
| Queue table | 72-98 | Filtered tickets (already sorted by fused risk in triage.py:113), first 2,000 rows, 16 columns incl. root cause + confidence, text / telemetry / fused bars, misrouted, duplicate-group size, device. |
| Selected ticket | 100-124 | Note on signals; if the root-cause study exists, appends "right cause top-1 x% / top-3 y%" from `study["boards"]["B"][0]`; duplicate-group callout listing up to 10 other ticket numbers; `ui.causes_panel(root_cause_top3)`; "Open Device 360" button if the host is in alerts; `ui.references_panel(references)`. |
| Method callout | 126-132 | Explains the fusion and the misrouting rule; for a tuned fusion quotes `fz['cv_auc']` vs `fz['previous_cv_auc']`. |

Values with the current files:

| Item | Value | Source |
|---|---|---|
| Open tickets | 116,494 (Assigned 84,126; Work in Progress 18,985; Pending 13,382; New 1) | artifacts/triage.parquet |
| With device telemetry | 1,106 | artifacts/triage.parquet `has_telemetry` |
| Fused risk ≥ 0.7 | 68,735 | artifacts/triage.parquet |
| Likely misrouted | 1 | artifacts/triage.parquet |
| Chosen fusion | "Text only (Signal A)", CV AUC 0.9635 vs 0.9628 for the previous AUC-proportional rule | outputs/tuning/5_fusion_results.json |
| `fused_risk` equals `text_hw` | for all 116,494 tickets (max difference < 1e-9) | artifacts/triage.parquet |
| Root-cause note (scenario B) | top-1 0.637, top-3 0.897 (baseline 0.422 / 0.696) | outputs/tuning/7_root_cause_results.json |

**6. Excerpt** (KPI and the hard-coded high-risk cut):

```python
ui.kpi_row([
    ("Open tickets", f"{len(q):,}", "Assigned · In progress · Pending", ui.BLUE),
    ("With device telemetry", f"{int(q['has_telemetry'].sum()):,}", "both signals available", "#14B8A6"),
    ("High fused risk", f"{int((q['fused_risk'] >= 0.7).sum()):,}", "fused risk ≥ 70%", ui.TIER_COLORS["High"]),
    ("Likely misrouted", f"{int(q['misrouted'].sum()):,}", "filed as software, signals say hardware",
     ui.TIER_COLORS["Critical"]),
])
```

**7. Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | dashboard/views/triage_queue.py:12-14, 47, 130 | The page describes "fused risk" as text **combined with** telemetry. The tuned fusion is "Text only (Signal A)" (outputs/tuning/5_fusion_results.json `decision`), and `fused_risk` equals `text_hw` for every ticket. The telemetry axis of the scatter and the "Telemetry" column do not affect the ranking at all. The method callout names the method correctly, but the header and the KPI wording mislead. (Telemetry alone has AUC 0.512 on ticket root cause in the same study.) |
| 2 | Medium | dashboard/views/triage_queue.py:73, 78 | Silent truncation: the title shows the full filtered count ("Queue · N tickets", up to 116,494) but the table holds only the first 2,000 rows. Nothing on screen says so. |
| 3 | Low | dashboard/views/triage_queue.py:20 | 0.7 "high fused risk" cut is a page literal (not in config). It flags 68,735 of 116,494 open tickets (59%), so it is not selective. |
| 4 | Low | dashboard/views/triage_queue.py:105 | Root-cause accuracy note takes `boards["B"][0]` (first row), not the chosen configuration that tuning.py's `rc_chosen` uses. Today both are the same row (0.637 / 0.897), but they can diverge after a re-run. |
| 5 | Low | dashboard/views/triage_queue.py:18 | KPI subtitle lists three states; `C.ACTIVE_STATES` has five (New, On Hold too); the file has 1 "New" ticket. |
| 6 | Low | dashboard/views/triage_queue.py:10 | `T.load_fusion` is called on every rerun without caching (joblib load each time). |
| 7 | Low | dashboard/views/triage_queue.py:15 | Chip text `fz['name']` is inserted into HTML without `ui.esc` (internal value, low risk). |
| 8 | Low | dashboard/views/triage_queue.py:56-58, 79-97, 114, 121 | Privacy: ticket numbers, device names, assignment groups and free-text descriptions are on screen and in tooltips. |
| 9 | Low | dashboard/views/triage_queue.py:48 | The scatter ignores the filters (uses `q`, not `f`) while the bar chart next to it uses `f`; can confuse. |

artifacts/fusion.joblib was loaded read-only to check the callout: `name` = `description` = "Text only (Signal A)",
`tuned` = True, `cv_auc` = 0.96352, `previous_cv_auc` = 0.96284, so the callout shows "CV AUC 0.964 vs 0.963".

### dashboard/views/groups.py

**1. Header.** 65 lines. Last modified 2026-10-11. Purpose: show open tickets that look like the same problem
(near-duplicate groups), so an engineer can triage one ticket per group.

**2. Where it fits.** Title "Duplicate Groups", eyebrow "Investigate"; sidebar section **Investigate**. Imports
`orion_ew.config as C`. Data: `dup_group` / `dup_group_size` columns of triage.parquet (`triage` step,
orion_ew/triage.py lines 103-106, via `open_groups`); threshold file artifacts/eval/b5_threshold.json (path constant
`CHOICE` in orion_ew/duplicates.py line 27).

**3. Reads / writes.** `ui.triage()` (line 9); artifacts/eval/b5_threshold.json read directly with
`json.loads(read_text())` (lines 10-11), not cached. Writes nothing. Widget key `groups_table`.

**4. Constants.**

| Constant | Line | Value | Matches the threshold file? |
|---|---|---|---|
| Group definition in header | 14-15 | "same assignment group, same CI class, opened within 3 days" | yes: `window_days` = 3 |
| Callout "repeated more than 20 times a day" | 63-65 | literal | yes: `template_n` = 20 |
| Callout "threshold chosen on W35-W36" | 63 | literal | yes: `chosen_on` = 2026-W35, 2026-W36 |
| Threshold chip | 16 | read from file | `threshold` = 0.8 |
| Table height | 40 | 420 px | page constant |

**5. Script flow.**

| Block | Lines | What it does |
|---|---|---|
| Load | 8-11 | `require_data()`, triage frame, threshold (or `None`). |
| Header | 13-16 | Chips "Similarity threshold 0.8" (or "Default threshold") and "Templated tickets excluded". |
| Group table build | 18-23 | `g` = tickets with group size > 1; one row per group: ticket count, first team, first category, first / last opened, max fused risk, example title; sorted by size then max risk. |
| KPI row | 25-32 | Open tickets; tickets in a group (and share); number of groups; "Triage steps saved" = Σ(tickets − 1). |
| Groups table | 34-48 | Optional team filter; single-row select. |
| Members table | 50-60 | All open tickets of the chosen group, oldest first. |
| Callout | 62-65 | Method (MiniLM text embeddings, cosine ≥ threshold, same team + CI class, ≤ 3 days, templated titles excluded) and pointer to outputs/thesis/results/grouping_duplicates.md (file exists). |

Values computed from artifacts/triage.parquet: 116,494 open tickets; 57,060 in a group (49%); 8,948 groups;
triage steps saved = 57,060 − 8,948 = 48,112.

**7. Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Low | dashboard/views/groups.py:29-30 | "Triage steps saved" assumes every grouped ticket is a true duplicate. The grouping precision is reported only in grouping_duplicates.md, not on the page, so the KPI is an upper bound. |
| 2 | Low | dashboard/views/groups.py:54 | `members["assignment_group"].iloc[0] or ""`: a missing team is NaN, which is truthy, so the subtitle shows "nan". |
| 3 | Low | dashboard/views/groups.py:14-15 | "3 days" in the header is a literal; the file value (`window_days`) is read only for the threshold. Matches today. |
| 4 | Low | dashboard/views/groups.py:11 | A threshold of 0 would be falsy and show "Default threshold" (edge case only). |
| 5 | Low | dashboard/views/groups.py:42-48, 55-60 | Privacy: first-ticket numbers, device names and ticket titles are on screen. |

### dashboard/views/knowledge.py

**1. Header.** 196 lines. Last modified 2026-10-10. Purpose: explore the Knowledge Graph — mined symptom patterns,
a symptom → issue → fix flow map, a symptom × issue heatmap, and the graph schema.

**2. Where it fits.** Title "Knowledge Graph", eyebrow "Investigate"; sidebar section **Investigate**. Imports
`orion_ew.config as C` (and `numpy`, `collections.Counter`). Data from the `graph` step (orion_ew/graph.py lines
184-195) plus the replication report outputs/thesis/results/kg_replication.csv (written by kg_eval, per the comment
at config.py line 35).

**3. Reads / writes.** `ui.patterns()`, `ui.kg_edges()` (line 12); `ui.knowledge_graph()` (line 13, a `pickle.load` of
artifacts/knowledge_graph.pkl, cache_resource); `pd.read_csv(C.KG_REPLICATION)` (line 18, not cached). Writes nothing.

**4. Constants.**

| Constant | Line | Value | Matches config / data? |
|---|---|---|---|
| Replication rule | 19-20 | `test_support ≥ 30`, `dev_lift > 1`, `test_lift > 1` | same rule as graph.py:Explainer.load (lines 225-232), duplicated here |
| "Strong" patterns | 23 | replicated and `lift_hw > 1` | — |
| Min support slider | 46-47 | from `C.MIN_PATTERN_SUPPORT` (30) to min(500, max support) | yes (config / tuned `min_support` = 30) |
| Min lift slider | 48 | 0 to ceil(max lift) = 3, default 1.0 | data-driven |
| "Only held" toggle | 51 | default on | — |
| Toggle help "max lift ~1.6" | 52 | literal | **no**: max lift is 2.281 over all 455 patterns and 1.523 over the 170 replicated ones (artifacts/patterns.parquet + kg_replication.csv) |
| Ticket-rate bar max | 86 | 30% | data max `rate_hw` = 17% |
| Flow map | 98, 105 | 5-20 symptoms (default 10); top 8 fixes; "Unresolved / other" fix dropped (line 100) | page constants |
| Heatmap | 166 | top 16 symptoms | page constant |

**5. Script flow and local functions.**

| Block | Lines | What it does |
|---|---|---|
| Load + replication flag | 11-23 | Count node and relation types in the graph; mark each pattern `replicated` (or all `True` if the CSV is missing); `strong` = replicated with lift > 1. |
| Header | 25-28 | Chips: number of nodes and edges. |
| KPI row | 30-37 | Devices (+ hardware models); incidents linked (+ PRECEDED_BY links); symptom patterns (support ≥ 30); replicating patterns; top pattern lift with the first pattern's name (patterns are sorted by lift, graph.py:111). |
| Pattern explorer tab | 43-92 | Filters (support, lift, size single/pair, likely issue, "only held"); bubble chart support (log) × lift, size = tickets that followed, colour = likely issue, dashed line at lift 1; ranked pattern table with rate, lift, issue share, usual fix, fix share, example incidents. |
| Flow map tab | 94-157 | Builds a 3-column layered graph (symptoms → issue types → fixes) from kg_edges with line width = ticket count. |
| `column(names, x)` (108-110) | | Local helper: places `n` names evenly on a vertical axis at x; returns `{name: (x, y)}`. Called for the three columns. |
| `labels(kind, align, dx, dy=0)` (147-151) | | Local helper: text layer with the node names of one kind. Called three times for the final layer. |
| Heatmap tab | 159-173 | Share of each issue type's tickets that showed each symptom beforehand; 16 most frequent symptoms. |
| Graph schema tab | 175-196 | Node-type and relation tables with fixed descriptions; callout "How the graph is used". |

Values with the current files (computed from the artifacts):

| KPI | Value |
|---|---|
| Nodes / edges (chips) | 19,224 / 59,251 |
| Devices / hardware models | 12,719 / 213 |
| Incidents linked / PRECEDED_BY links | 6,240 / 27,783 |
| Symptom patterns | 455 |
| Replicating patterns (strong) | 163 (170 replicated, 163 with lift > 1) |
| Top pattern lift | 2.3× (a pattern that is **not** in the replicated set; replicated max 1.52×) |

**7. Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | dashboard/views/knowledge.py:36 | "Top pattern lift" (2.3×) is taken over all 455 patterns, while the page (toggle default, KPI "Replicating patterns", Device 360) says only replicated patterns are used. The best replicated lift is 1.52×. The headline number overstates what alerts actually use. |
| 2 | Medium | dashboard/views/knowledge.py:193-196 | Callout says every alert is matched to the strongest pattern "to suggest the usual fix". Alerts' "likely issue / usual fix" are set by the disk rule (predict.py:121-122), and the tuned KG method is `cases` (artifacts/tuned_params.json `kg.method`), so the pattern-based fix is not what engineers see in the alert table. |
| 3 | Low | dashboard/views/knowledge.py:52 | Help text "max lift ~1.6" matches neither data value (2.281 all / 1.523 replicated). |
| 4 | Low | dashboard/views/knowledge.py:17-22 | Replication rule duplicated from graph.py:Explainer.load; a change in one place would make the page and the alerts disagree. |
| 5 | Low | dashboard/views/knowledge.py:13 | Graph is loaded with `pickle` (graph.py:288-290). Safe for a trusted local file, but a replaced .pkl could run code. |
| 6 | Low | dashboard/views/knowledge.py:36 | `pat.iloc[0]` fails on an empty patterns file; `min_sup` slider fails if the largest support is below `C.MIN_PATTERN_SUPPORT`. Neither happens with current data (max support 3,721). |
| 7 | Low | dashboard/views/knowledge.py:195-196 | "Engineer feedback rows join the mined data on the next run": true only for "Confirmed issue" rows on devices that are not already positives (graph.py:177 reads training_set.parquet; features.py:208 keeps feedback rows through `FB.usable`). |

### dashboard/views/performance.py

**1. Header.** 268 lines. Last modified 2026-10-10. Purpose: governance view of model quality on the unseen week:
KPIs, ROC, precision at the top / at team capacity, lead time, level-vs-trend ablation, importance, calibration,
PR curve, baselines, backtest, alert-budget tiers, training data facts and known limitations. Can switch between
sample scale and fleet scale.

**2. Where it fits.** Title "Model Performance", eyebrow "Govern"; sidebar section **Govern**. Imports
`orion_ew.config as C` and `sklearn.metrics.precision_recall_curve`. Data: model_card.json (`model` + `card`
steps); outputs/thesis/results/* (the `card` step builds rq1_core.json and, if missing, capacity.csv —
run_pipeline.py lines 59-62; the others come from the thesis report scripts); artifacts/eval/w37_predictions.parquet
(written with the model card run; same minute as `generated_at` 2026-10-10 13:54).

**3. Reads / writes.** `ui.model_card()` (line 12, cached). Directly and **not cached**: rq1_core.json and
capacity.csv (lines 33-36), lead_time.csv (lines 122-124), the last `artifacts/eval/w*_predictions.parquet`
(lines 187, 193), rq1_model_vs_baselines.csv (line 207), backtest_summary.csv (line 222), all under
outputs/thesis/results/ except the predictions. rq1_tiers.csv is only checked for existence (line 29). Writes nothing.

**4. Constants.**

| Constant | Line | Value | Matches config / data? |
|---|---|---|---|
| Horizon rule | 25 | largest `days_ahead` with AUC ≥ 0.70, else `C.GAP` | same rule as predict.py:lead_time_hint (lines 80-83) |
| Capacity row for fleet KPI | 38 | 10 alerts/day | = `ALERT_CAPACITY` High (config.py line 122), hard-coded |
| Lead-time chart y-axis | 128 | 0.5-0.85 | data range 0.701-0.729 fits |
| Ablation x-axis | 147 | 0.5-0.8 | "Any ticket" All features = 0.822 exceeds it |
| "30 shuffles" in subtitle | 158 | literal | yes: orion_ew/importance.py `N_REPEATS = 30` (line 21), used by model.py:214 |
| PR-curve points | 195 | ≤ 400 | page constant |
| Baselines x-axis | 211 | 0.4-0.9 | page constant |
| Caption "~365k devices" | 251 | literal | partly: no-ticket fleet = 364,303 (config.py line 136; rq1_core.json `fleet_no_ticket`), but the fleet callout on the same page uses 307,834 eligible devices |

**5. Functions and script flow.**

`capacity_chart(cap)` (lines 83-99): takes capacity.csv, maps `scale` to "Sample"/"Fleet", draws grouped bars of
precision per alerts-per-day value, a 95% CI rule (`ci_low`-`ci_high`) and a % label. Returns an Altair layer.
Called once at line 104 when the fleet view is on. No side effects.

| Block | Lines | What it does |
|---|---|---|
| Header | 11-17 | `require_data()`; chips "Model card <date>" and the algorithm. |
| Target switch | 20-25 | Device-health (`hw`) or any ticket (`any`); `p25`; lead-time list (falls back to the hw list); horizon. |
| Scale switch + fleet callout | 27-45 | Fleet view only for the hw target and only if rq1_core.json, capacity.csv, rq1_tiers.csv exist. Callout: fleet size, eligible healthy devices, how many real devices one sampled healthy device stands for (1 / `neg_fraction`), ticket base rate (1 / `fleet_base_rate`). |
| KPI row | 47-67 | ROC-AUC with train → test weeks; average precision (sample or fleet, with × random); precision @ top 25 (sample) or @ 10 alerts/day (fleet, with CI); warning horizon; Signal A text-model AUC (`strict_template_auc`, falling back to `unseen_template_auc`, then `test_auc`). |
| ROC curve | 70-82 | From `t["roc"]` with diagonal and AUC label. |
| Precision panel | 102-116 | Fleet: `capacity_chart`. Sample: precision@K bars with base-rate line. |
| Lead time | 118-138 | hw target: lead_time.csv (14 rows, with CI band); else the card list. Dashed line at 0.70. |
| Ablation | 139-150 | AUC for All features / Levels only / Trends only. |
| Importance | 154-174 | Permutation importance per metric with 95% range if `importance_ci` exists, else share of importance. |
| Calibration | 175-185 | Card reliability bins vs diagonal. |
| PR curve + baselines | 187-214 | hw target only: PR curve from the predictions file; model vs simple baselines with CI; the first CSV row is highlighted as "the model". |
| Backtest | 216-233 | hw only: backtest_summary.csv, `group == "new"`, pivoted to ROC/PR-AUC by sample/fleet. |
| Budget tiers + data facts | 235-258 | Table from card `budget_tiers` (alerts/day, sample precision + CI, recall, fleet precision + CI); caption; training data counts, window and params from the card. |
| Known limitations | 259-263 | Card `limitations` (5 items), escaped. |
| Validation callout | 265-268 | Static text. |

Values the page shows with the current files (device-health target):

| Item | Value | Source |
|---|---|---|
| ROC-AUC | 0.714; train 2026-W35, 2026-W36 → test 2026-W37 | model_card.json |
| Average precision (sample) | 0.263, base rate 8.0% | model_card.json |
| Average precision (fleet) | 0.054, base rate 0.11%, ≈ 50× random | rq1_core.json `pr_auc` |
| Precision @ top 25 | 76%, lift 9.6× | model_card.json |
| Precision @ 10/day (fleet) | 12.6%, 95% CI 8.0%-21.3%, ≈ 117× random | capacity.csv (fleet, 10/day) |
| Warning horizon | 14 days (AUC 0.701) | model_card.json `lead_time` |
| Signal A text model | 0.975 (strict), 0.987 unseen templates | model_card.json `text_model` |
| Fleet callout | 367,084 Orion devices; about 307,834 eligible; 1 sampled healthy device ≈ 114 real; tickets ≈ 1 in 926 | rq1_core.json `fleet`, `pr_auc` |
| Ablation | All 0.714 / Levels 0.678 / Trends 0.633 | model_card.json |
| Budget tiers | High 10/day: sample 0.60 (CI 0.50-0.71), fleet 0.126 (0.080-0.213); Elevated 50/day: sample 0.25 (0.22-0.30), fleet 0.057 (0.037-0.116) | model_card.json `budget_tiers` |
| Data line | 12,719 training devices · 4,482 with a ticket · 949 device-health · 0 feedback rows; 21-day lookback, gap 3, ≥ 14 days | model_card.json `data`, `window` |
| Params | class_weight=balanced, max_depth=None, min_samples_leaf=5, n_estimators=2000 | model_card.json `params` |

**6. Excerpt** (horizon and fleet switch):

```python
lt = t.get("lead_time") or card["targets"]["hw"].get("lead_time", [])
horizon = max([r["days_ahead"] for r in lt if r["auc"] >= 0.70] or [C.GAP])

RES = C.THESIS_OUT / "results"
fleet_ok = target.startswith("Device") and all((RES / f).exists() for f in ("rq1_core.json", "capacity.csv",
                                                                              "rq1_tiers.csv"))
```

**7. Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Low | dashboard/views/performance.py:239-249 vs 92 | Two different 95% CIs for the same High-budget sample precision on one page: the tier table (model_card.json) shows 0.50-0.71, the capacity chart tooltip (capacity.csv) 48.3%-70.7%. Fleet CIs also differ slightly (card 0.0796-0.2132 vs CSV 0.0802-0.2130). Probably different bootstrap runs; the page does not say so. |
| 2 | Low | dashboard/views/performance.py:251 | Caption "~365k devices" while the callout on the same page (line 41) says about 307,834 healthy devices are scored each week. |
| 3 | Low | dashboard/views/performance.py:24-25 | For "Any ticket" the card has no `lead_time`, so the page silently shows the device-health lead time and horizon under the any-ticket target. |
| 4 | Low | dashboard/views/performance.py:147 | Ablation axis ends at 0.8; any-ticket "All features" = 0.822 runs past the plot edge. |
| 5 | Low | dashboard/views/performance.py:29 | rq1_tiers.csv is required for the fleet view but never read. |
| 6 | Low | dashboard/views/performance.py:212 | "Model" bar is identified as the first CSV row (`mb["model"].iat[0]`); correct today ("Model (Extra Trees)") but order-dependent. |
| 7 | Low | dashboard/views/performance.py:38 | `.iloc[0]` raises `IndexError` if capacity.csv lacks the fleet / 10-per-day row. |
| 8 | Low | dashboard/views/performance.py:33-36, 122-124, 193, 207, 222 | Result files are read on every rerun without caching. |
| 9 | Low | dashboard/views/performance.py:83 | `capacity_chart` is defined in the middle of the page script, directly after a chart call (no blank lines); style only. |

**8. Could not verify:**
- The static "Validation history" callout (lines 265-268): "time-split matched the random-split score", "a
  processing-fingerprint leak and a telemetry-density confound were found and removed" — no result file was
  checked for these claims here.
- The five `limitations` strings in model_card.json were not compared with the thesis text.

### dashboard/views/monitoring.py

**1. Header.** 96 lines. Last modified 2026-10-11. Purpose: operational monitoring — overall status, score and
feature drift week over week, alert-budget edge and new alerts per day, data freshness, and calibration on the
latest labelled week.

**2. Where it fits.** Title "Monitoring", eyebrow "Govern"; sidebar section **Govern**. Imports
`orion_ew.config as C`. Data: the `monitoring` pipeline step (orion_ew/monitoring.py:run; files written at lines
130-138). Does **not** call `ui.require_data()`, so it works without the main artifacts.

**3. Reads / writes.** All under outputs/monitoring/ (`OUT`, line 10), read directly and **not cached** on each
rerun: summary.json (line 21), daily_alerts.csv (22), feature_psi.csv (23), score_drift.csv (24), freshness.csv
(25), calibration_reliability.csv (26). If summary.json is missing the page shows an info box and stops
(lines 17-19). Writes nothing.

**4. Constants.**

| Constant | Line | Value | Matches the producer? |
|---|---|---|---|
| Status colours | 28 | OK / WATCH / ACT | yes: orion_ew/monitoring.py:status (line 145 on) produces these levels |
| "PSI < 0.1 stable" | 35 | literal | consistent with the colour scale (line 76) |
| "PSI > 0.25" shifted | 37, 69 | literal | yes: status "shifted" (monitoring.py lines 149-152) |
| "each signal's 9 statistics" | 68 | literal | yes today: `C.STATS` has 9 entries (config.py line 110) and onset is off (artifacts/tuned_params.json `features.onset` = false); 135 features = 15 × 9 |
| Device sources filter | 30 | `source.startswith("device")` | same filter as monitoring.py line 157 |
| Heatmap colour stops | 76 | 0 / 0.1 / 0.25 / 1 | — |

**5. Script flow.**

| Block | Lines | What it does |
|---|---|---|
| Header | 12-15 | Chip with the command that builds the report. |
| Guard | 17-19 | Info + `st.stop()` if no report. |
| Load | 21-30 | Six files; `cal`, `st_` from summary; status colour; last score-drift row; device-only freshness rows. |
| KPI row | 32-42 | Status; score PSI of the last week pair; features shifted (of all PSI features); data freshness (max days behind, lowest device count vs usual); calibration ECE with mean predicted vs observed. |
| Status callout | 44 | Overall level and notes, escaped. |
| Budget edge chart | 47-59 | Daily risk of the last device inside each budget (`edge_High`, `edge_Elevated`). |
| New alerts chart | 60-64 | Daily devices entering the budget. |
| Feature drift heatmap | 66-78 | Max PSI per metric and week pair, with values printed. |
| Calibration | 79-91 | Reliability points vs diagonal; footer with Brier, ECE, MCE, devices, positives. |
| Freshness table | 92-96 | Full freshness.csv. |

Values with the current files (outputs/monitoring/summary.json and CSVs, report day 2026-10-09):

| KPI | Value |
|---|---|
| Status | WATCH — "2 features shifted (PSI > 0.25) in 2026-W39 -> 2026-W40" (two network-outage event statistics) |
| Score PSI | 0.003 (2026-W39 → 2026-W40) |
| Features shifted | 2 of 135 |
| Data freshness | 0 days behind; lowest device count 100% of usual (0.996) |
| Calibration | 2026-W37: ECE 0.012, Brier 0.0666, MCE 0.0286, mean predicted 7.3% vs 8.0% observed, 4,197 devices, 334 positives |

**7. Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Low | dashboard/views/monitoring.py:28 | Dict lookup on `st_["overall"]` raises `KeyError` for any status other than OK / WATCH / ACT. |
| 2 | Low | dashboard/views/monitoring.py:38-39 | If freshness.csv has no `device*` source, `int(NaN)` raises `ValueError`. |
| 3 | Low | dashboard/views/monitoring.py:68 | "9 statistics" is a literal; it becomes wrong if onset features are switched on (config.py `ONSET` adds a 10th statistic). |
| 4 | Low | dashboard/views/monitoring.py:21-26 | Six files re-read on every rerun (small files, no cache). Also, unlike other pages, this page is not refreshed by "Reload data" logic — it simply always reads from disk, so it can be newer than the cached pages (see common.py note 1). |
| 5 | Low | dashboard/views/monitoring.py:79-91 | Calibration is on 2026-W37, which is also the model card's test week; the drift KPIs are on W39→W40. Labels say so, but the two halves of the page refer to different weeks. |

### dashboard/views/tuning.py

**1. Header.** 434 lines. Last modified 2026-10-05 (the oldest dashboard file). Purpose: the decision record for every
tuned component (window, predictor, text model, KG, fusion, root cause, calibration and tier cut-offs) with one tab
per study showing all compared combinations.

**2. Where it fits.** Title "Tuning & Selection", eyebrow "Govern"; sidebar section **Govern**. Imports only
`common`. Data: `run_tuning.py` studies, saved as outputs/tuning/`<study>`_results.json. Does not call
`require_data()`.

**3. Reads / writes.** Through `ui.tuning(name)` (cached JSON; line 17-18): 1_windows, 2_predictor, 3_text, 4_kg,
5_fusion, 7_root_cause, 8_calibration. Studies 9_onset, 10_profile and 11_significance exist in outputs/tuning/ but
are not shown. Writes nothing. Widget key `rc_mode`.

**4. Constants (literals next to computed values).**

| Literal | Line(s) | Current result files | Match? |
|---|---|---|---|
| "10 algorithms" | 58 | 2_predictor: 10 families, 297 combos | yes |
| "7 algorithms" | 63 | 3_text: 7 families, 264 combos | yes |
| "All 16 fusion methods" | 130 | 5_fusion: 16 leaderboard rows | yes |
| "25-fold" / "25 folds" | 36, 76, 130, 137, 171 | 5_fusion: wins_vs_previous 24 of 25 | yes |
| "3 scenarios" | 37 | 7_root_cause boards B, Cd, C | yes |
| "Do the 13 extra Orion tables help?" | 265 | 7_root_cause `feature_sets`: 11 sets (base, base + all, extras only, 8 single groups); config `EXTRA_GROUPS` has 8 groups / 28 metrics | **no source found for 13** (NOT FOUND) |
| "needs +0.02 and a win every week" | 92, 276 | — | rule text; not checked against the study code |
| "within 1% = tie" | 312 | — | not checked against the study code |
| KG chart rows | 398 | top 15 settings | page constant |

**5. Functions and script flow.**

| Function (lines) | What it does | Callers |
|---|---|---|
| `method_text(d)` (8-9) | Returns the method name, or "name: description" if they differ. | Decision record (line 75), fusion callout (183). |
| `rc_chosen(rc, mode)` (12-15) | Returns the board row whose label equals `rc["extra"][mode]["rules"]["chosen"]["label"]`; falls back to the first board row. | Decision record (80), Root-cause tab (197). |

| Block | Lines | What it does |
|---|---|---|
| Load | 17-18 | Seven study results (each `None` if missing). |
| Header + guard | 20-27 | Stops with an info box if none of window/predictor/text/KG/fusion exist. |
| KPI row | 29-40 | Counts: window settings, predictor combos, text combos, KG settings, fusion methods, root-cause configs, calibration × cut-off pairs. |
| Decision record tab | 48-111 | One row per component: chosen setting, how many compared, evidence (CV / unseen-week numbers vs baseline). Protocol callout. |
| Fusion tab | 113-185 | Signal KPIs; dot-and-error chart of 15 methods (Telemetry-only left off the scale and noted in a caption); weight curve; sensitivity; full leaderboard; decision callout incl. stress-test choice. |
| Root-cause tab | 187-276 | Scenario radio (B / Cd / C); KPIs vs class-prior baseline; best per family (dev dots, test rings); per-class table; all configurations; selection-rules table; extra-tables chart (Cd only). |
| Calibration & tiers tab | 278-340 | Calibration KPIs; reliability raw vs calibrated; all methods; tier cut-off rules with shortfall; per-tier thresholds; callout. |
| Predictor tab | 342-366 | Best per algorithm (CV vs untouched week) and every combination's CV AUC. |
| Text tab | 368-386 | Leaderboard and memorisation check (random split vs unseen templates). |
| KG tab | 388-419 | Useful accuracy of likely issue / usual fix for the top 15 settings vs naive baselines; full table. |
| Window tab | 421-434 | Heatmap lookback × min coverage of CV AUC. |

Values with the current files (outputs/tuning/*_results.json):

| Component | Chosen | Evidence shown |
|---|---|---|
| Window | 21-day lookback, ≥ 14 days | CV AUC 0.6401 (8 settings) |
| Predictor | Extra Trees | CV AUC 0.6537 · unseen week 0.6835 (dev 2026-W35, W36; test W37) |
| Text model | Logistic Regression | unseen-template AUC 0.9871 (random split 0.9888; 28,211 templates) |
| KG | cases, p80, support 30 (k = 30) | issue 51% / fix 39% vs baseline 55% / 20% (36 settings) |
| Fusion | Text only (Signal A) | CV AUC 0.9635, +0.0007 vs previous rule, 24/25 wins; text 0.964, telemetry 0.512, Spearman 0.08 on 5,176 tickets |
| Root cause B | Text Logistic Regression | top-1 64% / top-3 90% (baseline 42% / 70%); macro-F1 0.378 vs 0.054 |
| Root cause Cd | RF proximity (min leaf 1), k = 3 | top-1 34% / top-3 77% (baseline 26% / 79%); macro-F1 0.219 vs 0.070 |
| Extra tables | Adopted: System event log | +0.079 macro-F1 vs base |
| Calibration | Platt (sigmoid on score) | unseen Brier 0.0667 vs raw 0.0912; ECE 0.007 vs 0.148 |
| Tier cut-offs | Bootstrap median (200 resamples) | 40 calibration × cut-off pairs |

**7. Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | dashboard/views/tuning.py:102-104, 278-340 | The decision record and the "Calibration & tiers" tab present probability **tier cut-offs** (Critical / High / Elevated, "Bootstrap median") as the chosen tier rule. Since decision D2 the product tiers are daily alert budgets (config.py lines 119-122; predict.py:149 uses `M.capacity_tiers`). Nothing on the page says this study is superseded. |
| 2 | Medium | dashboard/views/tuning.py:58-60 | "Predictor … unseen week 0.6835" disagrees with the 0.714 unseen-week AUC on Model Performance and in the sidebar for the same algorithm and week. Likely cause: tuning studies run with `ORION_IGNORE_TUNED` (untuned defaults, no profile features, study tree counts; config.py lines 158-172), production uses tuned settings with 2,000 trees and profile features. The page does not explain the gap. |
| 3 | Low | dashboard/views/tuning.py:338-340 | Callout says a fleet-wide probability needs a prior-shift correction "once fleet size and weekly ticket rate are known". Fleet size is now known (config.py line 134; rq1_core.json `fleet`); stale wording. |
| 4 | Low | dashboard/views/tuning.py:265 | "13 extra Orion tables": no matching count in config (8 groups, 28 metrics) or in the result file (11 feature sets). |
| 5 | Low | dashboard/views/tuning.py:74, 81, 95-97, 198, 286 | `next(...)` without a default: if a result file lacks the expected row (e.g. "Baseline (class prior)", "none", or the decision method), the page crashes with `StopIteration`. |
| 6 | Low | dashboard/views/tuning.py:25 | Guard checks only five studies; with only root-cause / calibration results present the page stops anyway. |
| 7 | Low | dashboard/views/tuning.py:58, 63, 130, 36-37 | Literal counts ("10 algorithms", "7 algorithms", "16", "25", "3 scenarios") match today but should be computed like the neighbouring numbers. |
| 8 | Low | dashboard/views/tuning.py (whole file) | Last modified 2026-10-05, older than the 2026-10-10 model card and the D2 tier change; parts of the narrative predate them (notes 1 and 3). |

**8. Could not verify:**
- The rule texts "needs +0.02 and a win every week" (lines 92, 276), "within 1% = tie, simplest wins" (312) and the
  "one-standard-error rule" (183-185) were not checked against orion_ew/tuning/*.py.
- The cause of the 0.6835 vs 0.714 gap (note 2) was inferred from config.py comments, not re-computed.

### dashboard/views/feedback_loop.py

**1. Header.** 84 lines. Last modified 2026-10-10. Purpose: close the loop — show logged engineer verdicts, live
"field precision", how many verdicts wait for a retrain, and a button that retrains everything with the feedback.

**2. Where it fits.** Title "Feedback & Learning", eyebrow "Govern"; sidebar section **Govern**. Imports
`subprocess`, `sys`, `orion_ew.config as C`, `orion_ew.feedback as FB` (`load`, `LEARNABLE`, `VERDICTS`). Data:
artifacts/feedback.jsonl, written only by Device 360 (`FB.record`); model_card.json `data.feedback_rows` from
orion_ew/model.py line 258 (rows with `source == "feedback"` in the training set).

**3. Reads / writes.** `FB.load()` (line 12, not cached; returns an empty frame with the right columns when the file
is missing, feedback.py lines 35-38); `ui.model_card()` (line 13). The page itself writes **no** file and does not
write artifacts/feedback.jsonl. The "Retrain with feedback" button (lines 55-65) runs
`sys.executable run_pipeline.py --from features` in the repository root, which rewrites training set, model, model
card, graph, memory, alerts, triage, Shapley, monitoring outputs and run_log.json, then calls `ui.clear_caches()`
on success.

**4. Constants.**

| Constant | Line | Value | Note |
|---|---|---|---|
| Pipeline start step | 58 | `--from features` | raw data not re-ingested (stated in the UI, line 53-54) |
| Output tail | 60-61 | last 18 stdout lines without "Warning", else last 2,000 chars of stderr | page constant |
| Verdict colours | 44-46 | Confirmed = green, False alarm = red, Already fixed = grey, Needs follow-up = amber | order of `FB.VERDICTS` |

**5. Script flow.**

| Block | Lines | What it does |
|---|---|---|
| Load | 11-13 | `require_data()`, feedback frame, card. |
| Header | 15-19 | Chips "N verdicts logged" and "`feedback_rows` already in training". |
| Derived numbers | 21-25 | `learnable` = verdicts in `FB.LEARNABLE` (Confirmed issue, False alarm); confirmed count; false-alarm count; field precision = confirmed / (confirmed + false alarm); pending = unique learnable devices − card `feedback_rows`. |
| KPI row | 27-34 | Verdicts logged, confirmed, false alarms, field precision, pending for retrain (floored at 0). |
| Verdicts by tier | 36-50 | 100%-stacked bar per tier, or "No feedback yet". |
| Apply feedback | 51-70 | Button (disabled when no learnable verdict) → blocking `subprocess.run` inside `st.status`, shows output, marks success or failure; explanatory callout. |
| Feedback log | 72-84 | All verdicts, newest first: time, device, verdict, tier, risk, predicted issue, pattern, note, user. |

With current files artifacts/feedback.jsonl is NOT FOUND, so every KPI is 0 (field precision "-"), the chart shows
"No feedback yet", the button is disabled and the log says "Empty". model_card.json `data.feedback_rows` = 0.

**6. Excerpt** (pending count and the retrain call):

```python
learnable = fb[fb["verdict"].isin(FB.LEARNABLE)] if len(fb) else fb
...
pending = learnable["host"].nunique() - card["data"]["feedback_rows"] if len(learnable) else 0
...
proc = subprocess.run([sys.executable, str(ui.ROOT / "run_pipeline.py"), "--from", "features"],
                      cwd=str(ui.ROOT), capture_output=True, text=True)
```

**7. Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | dashboard/views/feedback_loop.py:21, 25 | "Pending for retrain" counts devices with **Confirmed or False alarm** verdicts, but only confirmed verdicts on devices that are not already positives become training rows (feedback.py lines 19-20; features.py:208 `FB.usable`). After a retrain the KPI stays above 0 whenever false alarms exist, so it never clears. |
| 2 | Medium | dashboard/views/feedback_loop.py:55-65 | Retrain runs the whole pipeline from `features` synchronously inside the web request, with no timeout and no lock. In the last full run these steps took about 1,035 s (artifacts/run_log.json: model 450.7 s, monitoring 471.5 s, others smaller), plus the `vectordb` step not in that log. Two users can start it at once and overwrite the same artifacts. |
| 3 | Low | dashboard/views/feedback_loop.py:56 | Button is enabled when only "False alarm" verdicts exist (they are in `LEARNABLE`), which triggers a long retrain with no new training row. |
| 4 | Low | dashboard/views/feedback_loop.py:60-61 | On failure the page shows the last stdout lines if there are any; the Python traceback (stderr) is then hidden. |
| 5 | Low | dashboard/views/feedback_loop.py:75-84 | Privacy: device names and free-text notes on screen; `user` is always "engineer" (no real identity, feedback.py line 23). |


