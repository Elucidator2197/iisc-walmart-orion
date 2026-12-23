"""What the builders read, for one scale (gate G7): the stored rows with the reason each does or does not count, the winner files, the saved predictions and the CSV and JSON
files of results/. Nothing here writes anything, and nothing outside results/ is read.

A row counts when its status is ok and its code, config and frame hashes are the current ones (ew.contest.current.reasons); a failed, skipped or trimmed row, and a row of
other hashes, is never a result. `counted` keeps the rows that count; `stored` the rows of the current hashes whatever their status (the tables that count jobs use it);
`everything` every stored row of the scale. Locked-test rows count when their status is ok whatever the code is now (they are scored once and cannot be recomputed). The rows
come back parsed, with extra columns the builders use: `reason` ("" = counts), `m` (metrics), `p` (params), `setting`, `ref` (marked as the reference setting), `rank`
(simplicity rank), `sid` (the setting as canonical JSON) and `cite` (`<contest>:<key prefix>`, what a table cites).
`reasons_of(rows, contest)` can be replaced (tests give reasons by status only, without the hashes of a real frame).
Settings: the `report` block of configs/report.yaml.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict, Optional

import pandas as pd

from ew.contest import current as CU
from ew.contest import results
from ew.core import config, paths
from ew.core.hashing import canonical_json


def one_row_per_key(rows: pd.DataFrame) -> pd.DataFrame:
    """One stored row per job key: a job that was skipped or failed and later succeeded (a package was installed, a fix was made) is stored twice under the same key; the report
    keeps the ok row (the one that counts, AG8 decision 2c), else the latest. Nothing is deleted from results/."""
    if rows is None or len(rows) == 0:
        return rows
    base = rows["key"].astype(str).str.split(".").str[0]                  # a skipped or failed row is stored as <key>.skipped / <key>.failed[.n]
    if not base.duplicated().any():
        return rows
    order = rows.assign(_ok=(rows["status"].astype(str).str.lower() == "ok").astype(int), _base=base).sort_values(["_ok", "finished"], kind="mergesort")
    return order.drop_duplicates("_base", keep="last").drop(columns=["_ok", "_base"]).sort_index()


def parse_rows(rows: pd.DataFrame, contest: str, key_chars: int, reasons: pd.Series) -> pd.DataFrame:
    """The rows with the columns reason, m, p, setting, ref, rank, sid and cite added."""
    out = rows.copy().reset_index(drop=True)
    p = [json.loads(s) for s in out["params_json"]]
    out["reason"] = list(reasons.reindex(rows.index)) if len(out) else []
    out["m"] = [json.loads(s) for s in out["metrics_json"]]
    out["p"] = p
    out["setting"] = [x.get("setting", {}) for x in p]
    out["ref"] = [bool(x.get("reference", False)) for x in p]
    out["rank"] = [int(x.get("simplicity_rank", 1)) for x in p]
    out["sid"] = [canonical_json(s) for s in out["setting"]]
    out["cite"] = [f"{contest}:{str(k)[:key_chars]}" for k in out["key"]]
    return out


def _empty() -> pd.DataFrame:
    from ew.contest.store import REQUIRED_COLUMNS
    return pd.DataFrame(columns=REQUIRED_COLUMNS + ["reason", "m", "p", "setting", "ref", "rank", "sid", "cite"])


class Sources:
    """The rows, winner files and saved files of one scale."""

    def __init__(self, scale: str = "full", cfg: Optional[Dict[str, Any]] = None, reasons_of: Optional[Callable[[pd.DataFrame, str], pd.Series]] = None):
        self.scale = scale
        self.cfg = cfg or config.load_section("report")["report"]
        self.key_chars = int(self.cfg["key_chars"])
        self._reasons_of = reasons_of or self._reasons_default
        self._current: Dict[str, CU.Current] = {}
        self._cache: Dict[Any, Any] = {}

    # ------------------------------------------------------------------------------------------------ rows
    def _reasons_default(self, rows: pd.DataFrame, contest: str) -> pd.Series:
        if contest not in self._current:
            self._current[contest] = CU.for_contest(contest)
        return CU.reasons(rows, self._current[contest])

    def everything(self, contest: str, scale: Optional[str] = None) -> pd.DataFrame:
        """Every stored row of a contest at a scale (the report's by default), parsed, with the reason each does or does not count."""
        scale = scale or self.scale
        k = ("all", contest, scale)
        if k not in self._cache:
            raw = results.all_rows(contest)
            raw = raw[raw["scale"] == scale] if len(raw) else raw
            raw = one_row_per_key(raw)
            self._cache[k] = parse_rows(raw, contest, self.key_chars, self._reasons_of(raw, contest)) if len(raw) else _empty()
        return self._cache[k]

    def counted(self, contest: str, scale: Optional[str] = None) -> pd.DataFrame:
        """The rows that count: status ok and the current code, config and frame hash."""
        e = self.everything(contest, scale)
        return e[e["reason"] == ""].reset_index(drop=True) if len(e) else e

    def stored(self, contest: str, scale: Optional[str] = None) -> pd.DataFrame:
        """The stored rows of the current hashes, any status (the rows of other hashes are left out)."""
        e = self.everything(contest, scale)
        return e[~e["reason"].str.endswith("hash differs")].reset_index(drop=True) if len(e) else e

    def locked_store(self) -> str:
        """The name of the store of the locked-test rows at this scale (the prefix of their citations)."""
        return paths.get_locked_store_name(self.scale)

    def locked(self, only_ok: bool = True) -> pd.DataFrame:
        """The locked-test and live-check rows of this scale, parsed. Status ok counts; the hashes are not applied (they are scored once and cannot be recomputed).
        `only_ok=False` also returns the skipped and failed rows (a table lists them with their reason and never cites them)."""
        store = self.locked_store()
        k = ("locked", store, only_ok)
        if k not in self._cache:
            raw = results.all_rows(store)
            rows = parse_rows(raw, store, self.key_chars, CU.reasons(raw, None)) if len(raw) else _empty()
            self._cache[k] = rows[rows["reason"] == ""].reset_index(drop=True) if only_ok and len(rows) else rows
        return self._cache[k]

    # ------------------------------------------------------------------------------------------------ files
    def winner(self, contest: str) -> Optional[Dict[str, Any]]:
        """The winner file of a contest at this scale, or None."""
        k = ("winner", contest)
        if k not in self._cache:
            p = paths.get_winner_path(contest, self.scale)
            self._cache[k] = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None
        return self._cache[k]

    def winner_file(self, contest: str) -> str:
        """The winner file of a contest as a path under results/ (what a `file:` citation names)."""
        return f"{contest}/{paths.get_winner_path(contest, self.scale).name}"

    def results_path(self, relative: str) -> Path:
        return paths.get_results_dir() / relative

    def json_file(self, relative: str) -> Optional[Any]:
        p = self.results_path(relative)
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None

    def csv_file(self, relative: str) -> Optional[pd.DataFrame]:
        p = self.results_path(relative)
        return pd.read_csv(p) if p.is_file() else None

    def predictions(self, contest: str, key: str) -> pd.DataFrame:
        """The saved validation predictions of one stored row (its full key)."""
        k = ("pred", contest, key)
        if k not in self._cache:
            if sum(1 for a in self._cache if a[0] == "pred") > 400:
                self._cache = {a: b for a, b in self._cache.items() if a[0] != "pred"}
            self._cache[k] = pd.read_parquet(paths.get_prediction_path(contest, key))
        return self._cache[k]
