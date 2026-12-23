"""Which function builds which table or figure (gate G7): the `builder` name of an entry of configs/report.yaml names a function here; `not_built` names none and the entry's
`reason` is what the manifest says. `problems` checks the whole list before anything is built: every builder is known, ids are unique, a not-built entry has a reason, and every
deferred item of the thesis plan (15 figures, 12 tables: `report.thesis` of the config) is an entry exactly once.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, List

from ew.report import figures_bars as FB
from ew.report import figures_curves as FC
from ew.report import figures_matrix as FM
from ew.report import tables_decisions as TD
from ew.report import tables_edges as TE
from ew.report import tables_layers as TL
from ew.report import tables_selection as TS
from ew.report import tables_studies as TST

NOT_BUILT = "not_built"

TABLES: Dict[str, Callable[..., Any]] = {
    "status_counts": TL.status_counts, "measures_per_layer": TL.measures, "nab": TL.measures, "false_alarms": TL.measures, "main_results": TL.main_results,
    "backtest": TL.backtest, "fleet_alerts": TL.fleet_alerts, "week_pair_stability": TL.week_pair_stability,
    "dev_to_full": TS.dev_to_full, "fusion_populations": TS.fusion_populations, "ablation": TS.ablation, "search_space": TS.search_space,
    "runtime_cost": TS.runtime_cost, "dataset_summary": TS.dataset_summary,
    "calibration": TST.calibration, "list_designs": TST.list_designs, "kg_methods": TST.kg_methods, "vector_database": TST.vector_database,
    "duplicate_groups": TST.duplicate_groups, "label_validation": TST.label_validation, "ticket_side": TST.ticket_side,
    "edge_winners": TE.edge_winners, "variants": TD.variants, "locked_test": TD.locked_test, "significance": TD.significance, "data_problems": TD.data_problems,
}

FIGURES: Dict[str, Callable[..., Any]] = {
    "roc_pr_curves": FC.roc_pr_curves, "reliability": FC.reliability, "capacity": FC.capacity,
    "lead_time": FB.lead_time, "tiers": FB.tiers, "fusion_methods": FB.fusion_methods, "learning_curve": FB.learning_curve,
    "ablation_bars": FB.ablation_bars, "backtest_lines": FB.backtest_lines,
    "confusion": FM.confusion, "kg_schema": FM.kg_schema,
}


def thesis_numbers(entries: List[Dict[str, Any]], prefix: str) -> List[int]:
    """The item numbers the entries claim for a thesis prefix (`T42 figure 3` gives 3)."""
    out = []
    for e in entries:
        m = re.fullmatch(re.escape(prefix) + r"\s+(\d+)", str(e.get("thesis", "")).strip())
        if m:
            out.append(int(m.group(1)))
    return out


def problems(cfg: Dict[str, Any]) -> List[str]:
    """What is wrong with the lists of tables and figures in configs/report.yaml (an empty list = nothing)."""
    out: List[str] = []
    th = cfg["report"]["thesis"]
    for kind, entries, known in (("table", cfg["tables"], TABLES), ("figure", cfg["figures"], FIGURES)):
        ids = [e["id"] for e in entries]
        out += [f"{kind} id {i!r} is listed twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
        for e in entries:
            name = e.get("builder")
            if name == NOT_BUILT:
                if not str(e.get("reason", "")).strip():
                    out.append(f"{kind} {e['id']!r} is not_built and gives no reason")
            elif name not in known:
                out.append(f"{kind} {e['id']!r} names the builder {name!r}, which does not exist")
    for kind, entries, count, prefix in (("figure", cfg["figures"], int(th["figures"]), th["figure_prefix"]), ("table", cfg["tables"], int(th["tables"]), th["table_prefix"])):
        have = thesis_numbers(entries, prefix)
        out += [f"thesis {kind} {n} has no entry" for n in range(1, count + 1) if n not in have]
        out += [f"thesis {kind} {n} has more than one entry" for n in sorted({n for n in have if have.count(n) > 1})]
        out += [f"thesis {kind} {n} is outside 1 to {count}" for n in sorted(set(have)) if not 1 <= n <= count]
    return out
