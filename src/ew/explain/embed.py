"""Ticket embeddings: all-MiniLM-L6-v2, 384 numbers, CPU, normalised, stored as float16 (PLAN 8.4).

EmbeddingStore looks embeddings up by ticket number: first in the saved file (669,597 tickets of 26 Aug to 10 Oct, row i of the saved file
is row i of the saved metadata), then in the shards computed here (data/features/ticket_embeddings/), and embeds only what is missing
(then writes a new shard; nothing is overwritten). The model is loaded from the local Hugging Face cache and never downloaded. The text
of a ticket is built by ew.classifiers.tickets.embedding_text. time_embedding() measures the speed on a sample of tickets and, for tickets
that have a saved embedding, how closely a fresh embedding agrees with it. Settings: the `embeddings` block of configs/contests/vectordb.yaml.
"""

from __future__ import annotations

import os
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from ew.core import config, paths


def embedding_config() -> Dict[str, Any]:
    return config.load_contest_config("vectordb")["embeddings"]


def encode(texts: Sequence[str], cfg: Optional[Dict[str, Any]] = None) -> np.ndarray:
    """Normalised embeddings (float16) of the texts, from the local model files."""
    cfg = cfg or embedding_config()
    if cfg.get("offline", True):
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
    from sentence_transformers import SentenceTransformer
    model = _model(cfg["model"])
    out = model.encode(list(texts), batch_size=int(cfg["batch_size"]), normalize_embeddings=True, show_progress_bar=False)
    return out.astype(cfg.get("dtype", "float16"))


_MODELS: Dict[str, Any] = {}


def _model(name: str):
    if name not in _MODELS:
        from sentence_transformers import SentenceTransformer
        _MODELS[name] = SentenceTransformer(name, device="cpu")
    return _MODELS[name]


class EmbeddingStore:
    """Look up by ticket number; embed what is missing; keep what was embedded."""

    def __init__(self, cfg: Optional[Dict[str, Any]] = None, cache_dir: Optional[Path] = None, saved_file: Optional[Path] = None,
                 saved_meta: Optional[Path] = None):
        self.cfg = cfg or embedding_config()
        root = paths.get_root()
        self.cache_dir = cache_dir or paths.get_ticket_embeddings_dir()
        self.saved_file = saved_file or (root / self.cfg["saved_file"])
        self.saved_meta = saved_meta or (root / self.cfg["saved_meta"])
        self._index: Optional[Dict[str, int]] = None
        self._saved: Optional[np.ndarray] = None
        self._shards: Optional[Tuple[Dict[str, Tuple[int, int]], List[np.ndarray]]] = None

    # ---------------------------------------------------------------- the saved file
    def _saved_index(self) -> Dict[str, int]:
        if self._index is None:
            if self.saved_file.is_file() and self.saved_meta.is_file():
                numbers = pd.read_parquet(self.saved_meta, columns=["number"])["number"].astype(str).to_numpy()
                emb = np.load(self.saved_file, mmap_mode="r")
                if len(emb) != len(numbers):
                    raise RuntimeError(f"{self.saved_file.name} has {len(emb):,} rows but {self.saved_meta.name} has {len(numbers):,}")
                self._saved = emb
                self._index = {n: i for i, n in enumerate(numbers)}
            else:
                self._index, self._saved = {}, None
        return self._index

    def _shard_index(self) -> Tuple[Dict[str, Tuple[int, int]], List[np.ndarray]]:
        if self._shards is None:
            idx: Dict[str, Tuple[int, int]] = {}
            arrays: List[np.ndarray] = []
            for f in sorted(self.cache_dir.glob("shard_*.parquet")) if self.cache_dir.is_dir() else []:
                arr = np.load(f.with_suffix(".npy"))
                nums = pd.read_parquet(f, columns=["number"])["number"].astype(str).to_numpy()
                for j, n in enumerate(nums):
                    idx[n] = (len(arrays), j)
                arrays.append(arr)
            self._shards = (idx, arrays)
        return self._shards

    def has(self, numbers: Sequence[str]) -> np.ndarray:
        s, (sh, _) = self._saved_index(), self._shard_index()
        return np.array([(str(n) in s) or (str(n) in sh) for n in numbers], dtype=bool)

    def lookup(self, numbers: Sequence[str]) -> Tuple[np.ndarray, np.ndarray]:
        """(embeddings [n, d] float16 with zeros where missing, found [n])."""
        s = self._saved_index()
        sh, arrays = self._shard_index()
        d = int(self._saved.shape[1]) if self._saved is not None else (arrays[0].shape[1] if arrays else 384)
        out = np.zeros((len(numbers), d), dtype=self.cfg.get("dtype", "float16"))
        found = np.zeros(len(numbers), dtype=bool)
        for i, n in enumerate(numbers):
            n = str(n)
            if n in s:
                out[i], found[i] = self._saved[s[n]], True
            elif n in sh:
                a, j = sh[n]
                out[i], found[i] = arrays[a][j], True
        return out, found

    # ---------------------------------------------------------------- embedding what is missing
    def get(self, numbers: Sequence[str], texts_for_missing: Callable[[List[str]], Sequence[str]]) -> np.ndarray:
        """Embeddings of the tickets in the order given; tickets without one are embedded (texts from the callback) and saved."""
        numbers = [str(n) for n in numbers]
        out, found = self.lookup(numbers)
        if not found.all():
            miss = [n for n, f in zip(numbers, found) if not f]
            miss = list(dict.fromkeys(miss))
            new = encode(list(texts_for_missing(miss)), self.cfg)
            self._write_shard(miss, new)
            out, found = self.lookup(numbers)
        return out

    def _write_shard(self, numbers: List[str], emb: np.ndarray) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        name = f"shard_{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        np.save(self.cache_dir / f"{name}.npy", emb)
        tmp = self.cache_dir / f"{name}.parquet.tmp"
        pd.DataFrame({"number": numbers}).to_parquet(tmp, index=False)
        tmp.replace(self.cache_dir / f"{name}.parquet")
        self._shards = None


def time_embedding(texts: Sequence[str], numbers: Optional[Sequence[str]] = None, store: Optional[EmbeddingStore] = None) -> Dict[str, Any]:
    """Speed on the given texts, and the agreement with the saved embeddings of the same tickets where they exist."""
    cfg = embedding_config()
    _model(cfg["model"])                                   # model load is timed apart
    t0 = time.perf_counter()
    emb = encode(texts, cfg)
    sec = time.perf_counter() - t0
    res: Dict[str, Any] = {"tickets": len(texts), "seconds": sec, "tickets_per_second": len(texts) / sec if sec else float("nan"),
                           "dimension": int(emb.shape[1]), "dtype": str(emb.dtype), "batch_size": int(cfg["batch_size"]), "device": "cpu"}
    try:
        import torch
        res["torch_threads"] = int(torch.get_num_threads())
    except Exception:
        pass
    if numbers is not None:
        store = store or EmbeddingStore(cfg)
        saved, found = store.lookup(list(numbers))
        if found.any():
            cos = (emb[found].astype("float32") * saved[found].astype("float32")).sum(axis=1)
            res["saved_found"] = int(found.sum())
            res["cosine_with_saved_min"], res["cosine_with_saved_mean"] = float(cos.min()), float(cos.mean())
    return res


def write_speed_report(json_path: Optional[Path] = None, out_path: Optional[Path] = None) -> Path:
    """docs/build_log/embedding_speed.md from the saved timing (every number comes from the JSON file)."""
    import json
    json_path = json_path or (paths.get_build_log_dir() / "AG6_counts" / "embedding_speed.json")
    out_path = out_path or (paths.get_build_log_dir() / "embedding_speed.md")
    r = json.loads(json_path.read_text())
    rate = r["tickets_per_second"]
    import pyarrow.parquet as pq
    week_rows = [pq.ParquetFile(paths.get_ticket_store() / f"2026-W{w:02d}.parquet").metadata.num_rows for w in range(35, 40)]
    saved = len(pd.read_parquet(EmbeddingStore().saved_meta, columns=["number"])) if EmbeddingStore().saved_meta.is_file() else 0
    rows = [("this sample", r["tickets"]), ("one week of tickets (mean of W35 to W39)", int(sum(week_rows) / len(week_rows))),
            ("the saved embeddings", saved)]
    lines = ["# Embedding speed", "",
             f"Measured by `ew.explain.embed.time_embedding` on {r['tickets']:,} tickets of {r.get('week', '')}, model all-MiniLM-L6-v2, "
             f"{r['device']}, batch size {r['batch_size']}, {r.get('torch_threads', '?')} torch threads; model load not included. "
             f"Raw numbers: `docs/build_log/AG6_counts/embedding_speed.json`.", "",
             "| measure | value |", "|---|---|",
             f"| tickets embedded | {r['tickets']:,} |", f"| seconds | {r['seconds']:.2f} |", f"| tickets per second | {rate:.1f} |",
             f"| vector size, type | {r['dimension']}, {r['dtype']} |"]
    if "saved_found" in r:
        lines += [f"| of these, tickets with a saved embedding | {r['saved_found']:,} |",
                  f"| cosine between the fresh and the saved embedding, mean / minimum | {r['cosine_with_saved_mean']:.6f} / {r['cosine_with_saved_min']:.6f} |"]
    lines += ["", "## Time to embed more tickets at this speed", "", "| tickets | hours |", "|---|---|"]
    lines += [f"| {label}: {n:,} | {n / rate / 3600:.2f} |" for label, n in rows]
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path
