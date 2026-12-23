#!/usr/bin/env python3
"""Prompt D3: run a literal-only query (no table, 0 bytes billed) to test the SQL helper functions on made-up strings."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d3_env import B, K  # noqa: E402
import d3_specs as S  # noqa: E402

lit = ["Fri, 23 Oct 2026 14:22:11 +0000", "Tue, 08 Sep 2026 03:00:00 -0500", "3/4/2019", "10/23/2026 14:22:11", "2026-10-23 14:22:11",
       "2026-10-23", "20190314000000.000000+000", "Not Available in Tanium", "None", "", "TSE-Error: Error"]
pv_lit = ["12", "less than 5", "3-5", "not available", "[no results]", "TSE-Error: x", "1234567", "0"]
sql = S.PV + S.PDATE + "SELECT " + ", ".join(f"CAST(pdate({S.sq(x)}) AS STRING)" for x in lit) + ", " + ", ".join(f"pv({S.sq(x)})" for x in pv_lit)
cl = B.client()
job = cl.query(sql)
row = list(job.result())[0]
print("billed bytes:", job.total_bytes_billed)
print("pdate:", [(x[:22], v) for x, v in zip(lit, list(row.values())[:len(lit)])])
print("pv:", list(zip(pv_lit, list(row.values())[len(lit):])))
