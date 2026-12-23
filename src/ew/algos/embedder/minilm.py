"""all-MiniLM-L6-v2 sentence embeddings (sentence-transformers), local files only: the model comes from the local Hugging Face cache and nothing is downloaded or sent anywhere (kg_v1)."""

from __future__ import annotations

import os
from typing import Any, Dict, Sequence

import numpy as np

from ew.algos import register
from ew.algos.base import Embedder


@register("embedder", "minilm")
class MiniLM(Embedder):
    def fit(self, texts: Sequence[str] = ()) -> "MiniLM":
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        from sentence_transformers import SentenceTransformer
        import torch
        torch.manual_seed(self.seed)
        self.model = SentenceTransformer(self.params["model"], device="cpu")
        self.model.max_seq_length = int(self.params["max_seq_length"])
        return self

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        if self.model is None:
            self.fit()
        v = self.model.encode(list(texts), batch_size=int(self.params["batch_size"]), normalize_embeddings=True, show_progress_bar=False, convert_to_numpy=True)
        return np.ascontiguousarray(v, dtype=np.float32)

    def resolved_params(self) -> Dict[str, Any]:
        out = dict(self.params)
        if self.model is not None:
            out["embedding_size"] = int(self.model.get_sentence_embedding_dimension())
        return out

    def library_versions(self) -> Dict[str, str]:
        import sentence_transformers, torch, transformers
        return {"sentence_transformers": sentence_transformers.__version__, "torch": torch.__version__, "transformers": transformers.__version__}
