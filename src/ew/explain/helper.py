"""The ticket helper (PLAN 8.6): for one ticket, everything the desk can use.

  similar_tickets    the 3 most similar past tickets (cosine of the embeddings; only tickets fixed before this one was opened, with a known fix)
  duplicate_group    the open tickets that the duplicate-group method puts with it (leader clustering inside the window, same assignment group and CI
                     class if switched on, templated tickets left out)
  likely_issue/fix   the vote of the nearest past tickets with a known fix (weighted by similarity), top-3 with shares; when the alerted PC's window row is
                     given and a knowledge-graph context exists, the graph's answer too (nearest cases by shared factors and symptoms, best matched pattern)
  suggested_action   the text for the likely fix (configs/explain.yaml helper.actions)
Port of the ticket-side logic of _archive/old_src/orion_ew/ticketside/triage.py and explain/memory.py, rebuilt on the new modules. The helper never changes a
risk score. Settings: the `helper` block of configs/explain.yaml.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.classifiers import tickets as T
from ew.explain import duplicates as DU


class TicketHelper:
    def __init__(self, memory: pd.DataFrame, store, cfg: Dict[str, Any], kg=None):
        """memory: past tickets with number, ticket_key, opened_at, fixed_at, resolution, issue_type, short_description, description.
        store: an object with get(numbers, texts_fn) -> embeddings (ew.explain.embed.EmbeddingStore). kg: optional dict(ctx=KGData, cfg=kg config,
        names_dir=..., history=..., registry=...)."""
        self.cfg, self.store, self.kg = cfg, store, kg
        known = T.known_fix(memory["resolution"], cfg["unknown_fix"])
        self.memory = memory[known & memory["fixed_at"].notna()].reset_index(drop=True)
        self._emb: Optional[np.ndarray] = None

    # ---------------------------------------------------------------------------------------- embeddings
    def _embed(self, table: pd.DataFrame) -> np.ndarray:
        text = T.embedding_text(table)
        by = dict(zip(table["number"], text))
        return self.store.get(table["number"].tolist(), lambda miss: [by[n] for n in miss]).astype("float32")

    def memory_embeddings(self) -> np.ndarray:
        if self._emb is None:
            self._emb = self._embed(self.memory)
        return self._emb

    # ---------------------------------------------------------------------------------------- the pieces
    def similar(self, ticket: pd.Series, n: Optional[int] = None) -> List[Dict[str, Any]]:
        n = int(n or self.cfg["similar_tickets"])
        eligible = (self.memory["fixed_at"] < ticket["opened_at"]).to_numpy() & (self.memory["number"] != ticket["number"]).to_numpy()
        if not eligible.any():
            return []
        q = self._embed(ticket.to_frame().T.reset_index(drop=True))[0]
        sim = np.where(eligible, self.memory_embeddings() @ q, -np.inf)
        top = np.argsort(-sim, kind="stable")[:n]
        return [{"rank": r + 1, "ticket_key": self.memory["ticket_key"].iloc[i], "similarity": float(sim[i]), "fix": str(self.memory["resolution"].iloc[i]),
                 "issue_type": str(self.memory["issue_type"].iloc[i]), "title": str(self.memory["short_description"].iloc[i])[:140]}
                for r, i in enumerate(top) if np.isfinite(sim[i])]

    def vote(self, ticket: pd.Series) -> Dict[str, Any]:
        k = int(self.cfg["vote_k"])
        eligible = (self.memory["fixed_at"] < ticket["opened_at"]).to_numpy() & (self.memory["number"] != ticket["number"]).to_numpy()
        if not eligible.any():
            return {"issue": [], "fix": []}
        q = self._embed(ticket.to_frame().T.reset_index(drop=True))[0]
        sim = np.where(eligible, self.memory_embeddings() @ q, -np.inf)
        top = np.argsort(-sim, kind="stable")[:k]
        top = [i for i in top if np.isfinite(sim[i])]
        out = {}
        for key, col in (("issue", "issue_type"), ("fix", "resolution")):
            w: Dict[str, float] = {}
            for i in top:
                w[str(self.memory[col].iloc[i])] = w.get(str(self.memory[col].iloc[i]), 0.0) + max(float(sim[i]), 1e-6)
            tot = sum(w.values()) or 1.0
            out[key] = [{"class": c, "share": v / tot} for c, v in sorted(w.items(), key=lambda kv: -kv[1])[:3]]
        return out

    def duplicate_group(self, ticket: pd.Series, open_tickets: pd.DataFrame) -> Dict[str, Any]:
        d = self.cfg["duplicates"]
        pool = open_tickets.copy()
        if ticket["number"] not in set(pool["number"]):
            pool = pd.concat([pool, ticket.to_frame().T], ignore_index=True)
        pool["opened_at"] = pd.to_datetime(pool["opened_at"])
        keep = ~DU.templated(pool, int(d["template_cut"]))
        keep |= (pool["number"] == ticket["number"]).to_numpy()
        pool = pool[keep].sort_values("opened_at").reset_index(drop=True)
        emb = self._embed(pool)
        parts = []
        if d.get("same_group"):
            parts.append(pool["assignment_group"].fillna("").astype(str))
        if d.get("same_ci"):
            parts.append(pool["u_ci_class_name"].fillna("").astype(str))
        partition = None if not parts else (parts[0] if len(parts) == 1 else parts[0] + "|" + parts[1]).to_numpy()
        gid = DU.grouped(emb, pool["opened_at"].to_numpy(), partition, "leader", d, 256, 2000)
        me = int(np.flatnonzero((pool["number"] == ticket["number"]).to_numpy())[0])
        members = np.flatnonzero(gid == gid[me])
        return {"group_size": int(len(members)), "leader_ticket_key": pool["ticket_key"].iloc[int(gid[me])], "members": [pool["ticket_key"].iloc[i] for i in members],
                "threshold": float(d["threshold"]), "window_days": int(d["window_days"])}

    def kg_explanation(self, row: pd.DataFrame) -> Optional[Dict[str, Any]]:
        """The graph's answer for the PC's window row (one-row frame with pc_key, end_day and the 135 inputs); None without a graph context."""
        if not self.kg:
            return None
        from ew.explain.kg import factors as FX
        from ew.explain.kg import nearest_cases as NC
        from ew.explain.kg import pattern_fix as PF
        from ew.explain.kg import patterns as PT
        ctx, kcfg = self.kg["ctx"], self.kg["cfg"]
        pct = int(kcfg["symptom_percentile"])
        row = row.reset_index(drop=True)
        fac = FX.factor_sets(row, int(kcfg["window_span"]), self.kg["names_dir"], self.kg.get("history"), self.kg.get("registry"))
        one = replace(ctx, valid=ctx.valid.iloc[0:0].reindex(range(1)), factors_valid=fac, valid_rows=row, _sym_valid={})
        proba, order, labels = NC.scores(one, 15, "none", pct)
        pats = ctx.patterns(pct, int(kcfg["min_class_cases"]))
        on = one.sym_valid(pct)[0]
        m = PT.matched(pats[pats["cases"] > 0], on)
        best = m.sort_values("lift", ascending=False).head(1)
        cls = np.asarray(ctx.classes)
        top = np.argsort(-proba[0])[:3]
        return {"symptoms_on": sorted(on), "nearest_cases_fix": [{"class": cls[j], "share": float(proba[0, j])} for j in top if proba[0, j] > 0],
                "best_pattern": None if best.empty else {"pattern": best["pattern"].iloc[0], "lift": float(best["lift"].iloc[0]), "support": int(best["support"].iloc[0]),
                                                           "wilson": float(best["wilson"].iloc[0]), "usual_issue": best["usual_issue"].iloc[0], "usual_fix": best["usual_fix"].iloc[0]}}

    # ---------------------------------------------------------------------------------------- everything
    def help(self, ticket: pd.Series, open_tickets: Optional[pd.DataFrame] = None, pc_row: Optional[pd.DataFrame] = None) -> Dict[str, Any]:
        sims = self.similar(ticket)
        v = self.vote(ticket)
        fix = v["fix"][0]["class"] if v["fix"] else None
        out = {"ticket_key": ticket.get("ticket_key"), "similar_tickets": sims, "likely_issue": v["issue"], "likely_fix": v["fix"],
               "duplicate_group": self.duplicate_group(ticket, open_tickets) if open_tickets is not None else None,
               "knowledge_graph": self.kg_explanation(pc_row) if pc_row is not None else None,
               "suggested_action": self.cfg["actions"].get(fix, "") if fix else ""}
        return out
