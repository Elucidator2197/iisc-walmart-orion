"""Step 21-N item 4: paired intervals for the direct_v1 contrasts behind "readings add 45 tickets named right" (A3r minus A1, top 3) and "ticket history adds ... at 5%" (A4 minus A3 and A4 minus A3r, fleet flag
at 5%, one issue per PC), on the validation world of frame_v3b (1,359 scorable tickets of 1,798), from the SAVED validation scores of the registered direct_v1 runs (their own isotonic calibration, as in
reports/direct_v1). No training, no scoring. Intervals: 95%, 1,000 resamples of PCs (Poisson(1), seed 7), paired.

Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/READ_ONLY_21N_scripts/n4_paired_direct_v1.py
Writes reports/read_only_21n/item4_paired_direct_v1.csv
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from ew.core import paths
from ew.direct import measures as DM
from ew.direct import registry as RG
from ew.frame_v3b import measures as MS
from ew.frame_v3b import settings as ST

t0 = time.time()
K = len(ST.targets())
OUT = paths.get_reports_dir() / "read_only_21n"
OUT.mkdir(parents=True, exist_ok=True)
w = DM.world(1)
ctx = w.ctx
print(f"[{time.time() - t0:.0f} s] world built: {int(ctx.has_row.sum())} scorable of {len(ctx.t)} tickets", flush=True)
idx = RG.read_index()
cal = {}
for a in ("A1", "A3", "A3r", "A4"):
    x = idx[(idx["status"] == "ok") & (idx["kind"] == "experiment") & (idx["experiment"] == f"direct_v1_{a}")].sort_values("date").iloc[-1]
    sv = pd.read_parquet(RG.runs_root() / x["run_id"] / "scores_validation.parquet")
    assert (sv["pc_key"].to_numpy() == w.rows_v["pc_key"].to_numpy()).all()
    cal[a] = sv[[f"cal_{i}" for i in range(K)]].to_numpy(float)


def top3(a):
    return DM.hits_of(w, cal[a])[0].astype(float)


def caught(a, share):
    key, named = MS.flag_choice(ctx, cal[a], None)
    f = MS.flagged_fraction(ctx, key, share)
    r = np.where(ctx.has_row, ctx.row_of, 0)
    return ctx.has_row * f[r] * ctx.flags[np.arange(len(ctx.t)), named[r]]


def row(measure, a, b, va, vb):
    d = va - vb
    B = MS.resample(ctx, d[:, None])[:, 0]
    Ba = MS.resample(ctx, va[:, None])[:, 0]
    Bb = MS.resample(ctx, vb[:, None])[:, 0]
    return {"measure": measure, "before": b, "after": a, "before_count": float(vb.sum()), "before_lo": float(np.percentile(Bb, 2.5)), "before_hi": float(np.percentile(Bb, 97.5)),
            "after_count": float(va.sum()), "after_lo": float(np.percentile(Ba, 2.5)), "after_hi": float(np.percentile(Ba, 97.5)), "after_minus_before": float(d.sum()),
            "diff_lo": float(np.percentile(B, 2.5)), "diff_hi": float(np.percentile(B, 97.5)), "of_scorable_tickets": int(ctx.has_row.sum())}


rows = [row("top 3 named right", "A3r", "A1", top3("A3r"), top3("A1")), row("top 3 named right", "A3", "A1", top3("A3"), top3("A1")),
        row("fleet flag 5%, caught", "A4", "A3", caught("A4", 5.0), caught("A3", 5.0)), row("fleet flag 5%, caught", "A4", "A3r", caught("A4", 5.0), caught("A3r", 5.0)),
        row("fleet flag 1%, caught", "A4", "A3", caught("A4", 1.0), caught("A3", 1.0))]
pd.DataFrame(rows).to_csv(OUT / "item4_paired_direct_v1.csv", index=False)
print(pd.DataFrame(rows).to_string(), flush=True)
