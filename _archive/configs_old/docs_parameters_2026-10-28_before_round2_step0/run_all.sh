#!/bin/sh
# Rebuilds every file of docs/parameters/ and docs/PARAMETERS.md from the configs and the code (read only: trains nothing). Run from the project root.
set -e
cd "$(dirname "$0")"
PYTHONPATH=../../src ../../.venv/bin/python -c "import build_inventory as b, build_fixed as f; print(b.main_settings()); print(f.main_fixed())"
PYTHONPATH=../../src ../../.venv/bin/python build_documents.py
PYTHONPATH=../../src ../../.venv/bin/python rules_check.py
PYTHONPATH=../../src ../../.venv/bin/python review_fixed.py
PYTHONPATH=../../src ../../.venv/bin/python build_documents.py
PYTHONPATH=../../src ../../.venv/bin/python update_plan.py
