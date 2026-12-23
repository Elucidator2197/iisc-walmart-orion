#!/bin/zsh
# Fleet tuning (variant from ORION_VARIANT: v6 / v6r): window, predictor, onset, profile, calibration studies in one
# run folder, then the settings file. The text / knowledge-graph / fusion / root-cause studies tune the ticket side.
cd "$(dirname "$0")/.."
L=${1:-/dev/stdout}
.venv/bin/python run_tuning.py --no-apply --only windows > $L.windows.log 2>&1 || exit 1
RD=$(grep -o "Tuning run folder: .*" $L.windows.log | head -1 | sed 's/Tuning run folder: //')
for s in predictor onset profile calibration; do
  .venv/bin/python run_tuning.py --no-apply --only $s --resume "$RD" > $L.$s.log 2>&1 || exit 1
done
.venv/bin/python scripts/v6_settings.py
