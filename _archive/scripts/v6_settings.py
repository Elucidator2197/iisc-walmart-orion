#!/usr/bin/env python3
"""Write the variant's tuned_params.json from the decisions of its latest tuning run (window, predictor, onset,
profile, calibration) - what run_tuning's final study does for v5, for the fleet variants (v6, v6r), whose tuning runs
only the predictor studies (scripts: runs/2026-10-23_v6_tuning/run_full.sh).

  ORION_VARIANT=v6r python3 scripts/v6_settings.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.selection import splits as SP  # noqa: E402

r = sorted((SP.outputs()["tuning"] / "runs").glob("*"))[-1]
rj = lambda n: json.loads((r / f"{n}_results.json").read_text())["decision"]      # noqa: E731
p2 = json.loads((r / "2_predictor_results.json").read_text())
t = {"generated_at": r.name, "window": rj("1_windows"), "predictor": rj("2_predictor"),
     "features": {**rj("10_profile"), **rj("9_onset")}, "calibration": rj("8_calibration"),
     "protocol": f"v5 forward folds on the uniform fleet (variant {SP.VARIANT})",
     "provenance": {"tuning_run": str(r.relative_to(ROOT)),
                    "fold_mean": max(f["cv_auc"] for f in p2["families"].values() if f["cv_auc"] == f["cv_auc"])}}
out = SP.outputs()["tuned_params"]
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(t, indent=1))
print(f"{out.relative_to(ROOT)}: {t['window']} {t['predictor']['algorithm']} {t['calibration']}")
