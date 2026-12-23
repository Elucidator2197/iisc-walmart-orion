"""24-M item 3a: the 12 reading families of the mixed design (configs/mixed_families.yaml) and the issue -> family links of the KG (SEEN_IN, built in src/ew/kg/graph.py line 69 from the same file). Config read only."""
import yaml, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
y = yaml.safe_load((ROOT / "configs/mixed_families.yaml").read_text())["families"]
LAB = {"telemetry": "fleet telemetry (13 readings)", "events": "D3 events", "system_events": "D3 system events", "battery": "battery health", "hygiene": "disk health / hygiene checks", "netadapter": "network adapter",
       "dhcp": "DHCP", "crash": "application crashes", "topproc": "top processes", "appperf": "application performance", "drverr": "driver errors", "gpu": "GPU", "perfevent": "performance events", "changes": "change series (names changed per PC per day)"}
ISS = ["Slow / unresponsive", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
rows, links = [], []
for k, v in y.items():
    cols = {t: c for t, c in v["columns"].items() if t != "changes"}
    n = sum(len(c) for c in cols.values()); ch = len(v["columns"].get("changes", []))
    rows.append({"family": k, "label": v["label"], "tables_scored": "; ".join(f"{LAB[t]} ({len(c)})" for t, c in v["columns"].items()), "source_columns": n, "change_series": ch})
    for i in v["issues"]:
        links.append({"issue_number": i, "issue": ISS[i], "reading_family": v["label"], "family_key": k})
F = pd.DataFrame(rows); L = pd.DataFrame(links).sort_values(["issue_number", "family_key"])
F.to_csv(ROOT / "reports/m_24m/item3a_families.csv", index=False); L.to_csv(ROOT / "reports/m_24m/item3a_issue_family_links.csv", index=False)
print(F[["family", "source_columns", "change_series"]].to_string()); print(F.source_columns.sum(), F.change_series.sum(), len(L)); print(L.to_string())
