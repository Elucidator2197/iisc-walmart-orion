"""Step K0 (PLAN 9.3): how many R1 cases have a known fix, per fold.

For each forward fold: the label-1 rows (and the distinct tickets behind them) of the training weeks (after the purge) and of the validation week,
how many of them have a known fix (the ticket's resolution class is not one of `tickets.unknown_fix`), and the fix classes with their case counts
(classes under `tickets.min_class_cases` training cases are merged). Saved as CSV files in docs/build_log/AG6_counts/ and written to
docs/build_log/K0.md; every result table of the knowledge graph prints the same n. Settings: the `tickets` block of fix_classifier.yaml.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from ew.cases import folds as FO
from ew.classifiers import tickets as T
from ew.core import config, paths


def counts(frame: pd.DataFrame, tickets: pd.DataFrame, cfg: Dict[str, Any], folds: Optional[List[str]] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """(per-fold counts, per-fold per-class counts). `tickets` needs ticket_key and resolution."""
    folds = folds or FO.validation_weeks()
    res = tickets.drop_duplicates("ticket_key").set_index("ticket_key")["resolution"]
    unknown = set(cfg["unknown_fix"])
    cases = frame[frame["label"] == 1].copy()
    cases["resolution"] = cases["ticket_key"].map(res)
    cases["known"] = cases["resolution"].notna() & ~cases["resolution"].isin(unknown)
    rows, classes = [], []
    for fold in folds:
        tr_mask, va_mask = FO.fold_masks(frame, fold)
        tr_idx, va_idx = set(frame.index[tr_mask]), set(frame.index[va_mask])
        part = {"train": cases[cases.index.isin(tr_idx)], "valid": cases[cases.index.isin(va_idx)]}
        r: Dict[str, Any] = {"fold": fold}
        for role, c in part.items():
            k = c[c["known"]]
            r.update({f"{role}_case_rows": len(c), f"{role}_case_tickets": c["ticket_key"].nunique(),
                      f"{role}_known_fix_rows": len(k), f"{role}_known_fix_tickets": k["ticket_key"].nunique(),
                      f"{role}_share_known_fix_tickets": k["ticket_key"].nunique() / max(1, c["ticket_key"].nunique())})
        ctr = part["train"][part["train"]["known"]].drop_duplicates("ticket_key")["resolution"].value_counts()
        cva = part["valid"][part["valid"]["known"]].drop_duplicates("ticket_key")["resolution"].value_counts()
        keep = ctr[ctr >= int(cfg["min_class_cases"])].index
        r["train_classes"], r["train_classes_kept"] = int(len(ctr)), int(len(keep))
        r["valid_known_fix_tickets_in_kept_classes"] = int(cva[cva.index.isin(keep)].sum())
        rows.append(r)
        for cls in sorted(set(ctr.index) | set(cva.index)):
            classes.append({"fold": fold, "fix_class": cls, "train_tickets": int(ctr.get(cls, 0)), "valid_tickets": int(cva.get(cls, 0)),
                            "kept": cls in set(keep)})
    return pd.DataFrame(rows), pd.DataFrame(classes)


def _md(df: pd.DataFrame, fmt: Dict[str, str]) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join((fmt.get(c, "{}").format(v)) for c, v in zip(cols, r)) + " |")
    return "\n".join(out)


def write_report(by_fold: pd.DataFrame, by_class: pd.DataFrame, out_dir=None) -> str:
    out = paths.get_build_log_dir()
    cdir = out / "AG6_counts"
    cdir.mkdir(parents=True, exist_ok=True)
    by_fold.to_csv(cdir / "k0_cases_with_fix_by_fold.csv", index=False)
    by_class.to_csv(cdir / "k0_fix_classes_by_fold.csv", index=False)
    show = by_fold[["fold", "train_case_tickets", "train_known_fix_tickets", "train_known_fix_rows", "valid_case_tickets", "valid_known_fix_tickets",
                    "valid_known_fix_rows", "train_classes", "train_classes_kept"]]
    fmt = {c: "{:,}" for c in show.columns if c != "fold"}
    text = ["# K0: R1 cases with a known fix, per fold", "",
            "A case is a label-1 row of frame R1; a ticket can sit behind several rows (the Saturday design references one ticket on several days). "
            "A fix is known when the ticket's resolution class is not an unknown class (`tickets.unknown_fix` of fix_classifier.yaml). Training = the "
            "rows of the weeks before the validation week after the purge. Counts are from `docs/build_log/AG6_counts/k0_cases_with_fix_by_fold.csv`; "
            "the classes are in `k0_fix_classes_by_fold.csv`.", "", _md(show, fmt), "",
            "Share of the case tickets that have a known fix: " + ", ".join(
                f"{r.fold} train {r.train_share_known_fix_tickets:.1%}, validation {r.valid_share_known_fix_tickets:.1%}" for r in by_fold.itertuples()) + ".", "",
            "Classes kept = classes with at least the minimum number of training tickets; the validation tickets of the other classes are scored as `Other fix`. "
            "Every knowledge-graph result table prints its n."]
    (out / "K0.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    return "\n".join(text)


def run(scale: str = "full", log=print) -> pd.DataFrame:
    from ew.cases import frame as FR, provider as P
    cfg = config.load_contest_config("fix_classifier")["tickets"]
    frame = pd.read_parquet(P.frame_location(FR.FrameSettings(), scale), columns=["pc_key", "week", "label", "ref_day", "ticket_key", "purge_2026-W36", "purge_2026-W37", "purge_2026-W38", "purge_2026-W39"])
    tickets = T.load_ticket_table(5, 39, ["resolution"])
    by_fold, by_class = counts(frame, tickets, cfg)
    write_report(by_fold, by_class)
    log(by_fold.round(3).to_string())
    return by_fold
