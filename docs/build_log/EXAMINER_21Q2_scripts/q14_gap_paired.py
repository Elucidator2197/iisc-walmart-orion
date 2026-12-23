"""21-Q2 item 14: the 3-day gap minus the 1-day gap (both with kernel inputs), paired on the same tickets and the same PC resamples; also against BASE."""
import json
import numpy as np
from pathlib import Path
from ew.improve_v1 import core as C
V2 = Path("results/examiner_21q2/variants")
a, b = np.load(V2 / "gap3" / "vectors.npz"), np.load(V2 / "gap1_kernel" / "vectors.npz")
va, vb = {k: a[k] for k in a.files}, {k: b[k] for k in b.files}
C.base()
d = C.paired(va, vb)
out = {k: float(v) for k, v in d.items() if k.startswith(("h3_tickets", "h1_tickets", "c1_tickets", "c5_tickets"))}
Path("reports/examiner_21q2/q14_gap3_minus_gap1_kernel.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
