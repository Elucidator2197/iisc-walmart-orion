# AG1 Environment Check

Generated: 2026-10-25 by AG1 (Move and skeleton)

## System

| Item | Value |
|---|---|
| Python | 3.13.2 |
| Platform | macOS-26.7.1-arm64-arm-64bit-Mach-O |
| Interpreter | .venv/bin/python |

## Package Status

| Package | Import name | Status | Version |
|---|---|---|---|
| numpy | numpy | ok | 2.1.3 |
| pandas | pandas | ok | 2.3.0 |
| pyarrow | pyarrow | ok | 20.0.0 |
| scipy | scipy | ok | 1.15.3 |
| scikit-learn | sklearn | ok | 1.5.2 |
| lightgbm | lightgbm | ok | 4.7.0 |
| xgboost | xgboost | ok | 3.4.1 |
| torch | torch | ok | 2.7.1 |
| torch MPS device | torch.backends.mps | ok | available=True |
| qdrant-client | qdrant_client | ok | 1.12.1 |
| sentence-transformers | sentence_transformers | ok | 3.3.1 |
| drain3 | drain3 | ok | 0.9.11 |
| networkx | networkx | ok | 3.4.2 |
| pyyaml | yaml | ok | 6.0.2 |
| psutil | psutil | **MISSING** | not installed |
| joblib | joblib | ok | 1.5.3 |
| matplotlib | matplotlib | ok | 3.9.2 |
| shap | shap | **MISSING** | not installed |
| streamlit | streamlit | ok | 1.40.2 |
| tornado | tornado | ok | 6.5.5 |
| lifelines | lifelines | ok | 0.30.3 |
| tsfresh | tsfresh | ok | 0.21.2 |
| pytest | pytest | **MISSING** | not installed |

## Missing Packages from requirements.lock.txt That Do Not Import

- **psutil**: not in requirements.lock.txt at all; needed by the runner watchdog (disk check) and `make setup`. Added to docs/OPEN_QUESTIONS.md.
- **shap**: not in requirements.lock.txt; needed by `ew/explain/shapley.py` (AG6). Added to docs/OPEN_QUESTIONS.md.
- **pytest**: not in requirements.lock.txt; needed by `make setup` (AG1 tests). Added to docs/OPEN_QUESTIONS.md.

## Notes

- MPS (Apple Metal) is available; Tier 1 Mac runs and LSTM training can use it.
- `drain3.__version__` and `qdrant_client.__version__` attributes are absent; versions read via `importlib.metadata`.
- matplotlib cache note: `<home>/.matplotlib` is not writable; matplotlib creates a tmp cache. This does not affect the project.

