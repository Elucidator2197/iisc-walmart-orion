"""The knowledge graph of one fold (PLAN 9.1 to 9.3): a networkx graph built from the R1 case tickets of the fold's training weeks only.

Nodes: pc, hardware_model, operating_system, driver, app, ticket (opened day, issue type, fix class, title cut to `title_chars`), issue_type, fix, symptom.
Relations: IS_MODEL, RUNS, HAS_DRIVER, HAS_APP (only if seen on the PC inside the window), HAD (PC -> ticket), IS_TYPE, RESOLVED_BY (tickets with no known fix
get none), PRECEDED_BY (ticket -> symptoms ON in the window of the last label-1 row before the ticket), INDICATES (single-symptom pattern with lift above
`indicates_min_lift` -> its usual issue type, lift, support and Wilson bound on the edge), SHOWED (PC -> symptoms ON in its case window). LOGGED and the
log-template nodes are NOT built (AG6 decision 2). Export: GraphML and JSON. A leak test asserts that no ticket opened after the training weeks is in the
graph. Settings: the `kg` block of configs/contests/kg.yaml.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import networkx as nx
import numpy as np
import pandas as pd


def node_id(kind: str, value: str) -> str:
    return f"{kind}:{value}"


def build_graph(cases: pd.DataFrame, factors: List[frozenset], symptoms: List[frozenset], patterns: pd.DataFrame, cfg: Dict[str, Any]) -> nx.MultiDiGraph:
    """cases: one row per case ticket (pc_key, ticket_key, opened_at, issue_type, fix, title); factors / symptoms: per row, in the same order.
    fix is None / '' where the fix is unknown."""
    g = nx.MultiDiGraph()
    tchars = int(cfg["title_chars"])
    for row, fac, sym in zip(cases.itertuples(index=False), factors, symptoms):
        pc, tk = node_id("pc", row.pc_key), node_id("ticket", row.ticket_key)
        g.add_node(pc, kind="pc")
        g.add_node(tk, kind="ticket", opened=str(pd.Timestamp(row.opened_at).date()), issue_type=str(row.issue_type), fix=str(row.fix or ""),
                   title=str(row.title)[:tchars])
        g.add_edge(pc, tk, relation="HAD")
        for f in fac:
            kind, value = f.split(":", 1)
            node_kind = {"model": "hardware_model", "os": "operating_system", "drv": "driver", "app": "app"}[kind]
            rel = {"model": "IS_MODEL", "os": "RUNS", "drv": "HAS_DRIVER", "app": "HAS_APP"}[kind]
            g.add_node(node_id(kind, value), kind=node_kind)
            g.add_edge(pc, node_id(kind, value), relation=rel)
        g.add_node(node_id("issue", str(row.issue_type)), kind="issue_type")
        g.add_edge(tk, node_id("issue", str(row.issue_type)), relation="IS_TYPE")
        if row.fix:
            g.add_node(node_id("fix", str(row.fix)), kind="fix")
            g.add_edge(tk, node_id("fix", str(row.fix)), relation="RESOLVED_BY")
        for s in sym:
            g.add_node(node_id("sym", s), kind="symptom")
            g.add_edge(tk, node_id("sym", s), relation="PRECEDED_BY")
            g.add_edge(pc, node_id("sym", s), relation="SHOWED")
    if len(patterns):
        single = patterns[(patterns["n_symptoms"] == 1) & (patterns["lift"] > float(cfg["indicates_min_lift"])) & (patterns["usual_issue"] != "")]
        for p in single.itertuples():
            if node_id("sym", p.pattern) in g and node_id("issue", p.usual_issue) in g:
                g.add_edge(node_id("sym", p.pattern), node_id("issue", p.usual_issue), relation="INDICATES", lift=float(p.lift), support=int(p.support),
                           wilson=float(p.wilson))
    return g


def relation_counts(g: nx.MultiDiGraph) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for _, _, d in g.edges(data=True):
        out[d["relation"]] = out.get(d["relation"], 0) + 1
    return out


def node_counts(g: nx.MultiDiGraph) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for _, d in g.nodes(data=True):
        out[d["kind"]] = out.get(d["kind"], 0) + 1
    return out


def ticket_dates(g: nx.MultiDiGraph) -> List[str]:
    return [d["opened"] for _, d in g.nodes(data=True) if d.get("kind") == "ticket"]


def export(g: nx.MultiDiGraph, directory: Path, name: str, cfg: Dict[str, Any]) -> Dict[str, str]:
    """GraphML and JSON files of the graph (atomic writes)."""
    directory.mkdir(parents=True, exist_ok=True)
    out = {}
    if cfg["export"].get("graphml", True):
        p = directory / f"{name}.graphml"
        tmp = p.with_name(p.name + ".tmp")
        nx.write_graphml(g, tmp)
        tmp.replace(p)
        out["graphml"] = str(p)
    if cfg["export"].get("json", True):
        p = directory / f"{name}.json"
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text(json.dumps(nx.node_link_data(g, edges="edges"), default=str), encoding="utf-8")
        tmp.replace(p)
        out["json"] = str(p)
    return out
