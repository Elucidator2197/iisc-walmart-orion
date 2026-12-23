"""Run monitor: progress, the audit, the plan and the last smoke run (files under results/)."""

import pandas as pd
import streamlit as st

import common as ui

ui.page_header("Govern", "Run monitor", "What the runner commands wrote: results/_progress.json, _audit.json, _plan.json, _smoke.json, _status.json.")
for title, path in (("Audit (make audit)", ui.paths.get_audit_path()), ("Plan (make plan)", ui.paths.get_plan_path()), ("Smoke run (make smoke)", ui.paths.get_smoke_path()),
                    ("Job in progress", ui.paths.get_status_path())):
    ui.section(title)
    body = ui.json_file(str(path))
    if body is None:
        ui.not_computed(path.name)
        continue
    if title.startswith("Audit"):
        st.write(f"audit {'OK' if body.get('ok') else 'FAILED'}; contests checked: {', '.join(body.get('checked', []))}")
    elif title.startswith("Smoke"):
        st.write(f"{body.get('seconds')} s (limit {body.get('limit_minutes')} minutes); failed: {body.get('failed') or 'none'}")
        st.dataframe(pd.DataFrame([{"contest": k, "state": v["state"], "seconds": v["seconds"]} for k, v in body.get("contests", {}).items()]), use_container_width=True, hide_index=True)
    elif title.startswith("Plan"):
        st.write(f"before trimming: {body['before']}; after: {body['after']}; fits: {body['fits']}")
    else:
        st.json(body)
