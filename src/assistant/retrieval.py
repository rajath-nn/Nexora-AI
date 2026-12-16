"""Deterministic TF-IDF product retrieval with optional lazy SentenceTransformer support."""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.config import EMBEDDING_MODEL_NAME, PROCESSED_DATA_DIR


def _normalize_text(value: Any) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "unknown product"
    cleaned = re.sub(r"[^a-z0-9\s]+", " ", str(value).lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or "unknown product"


class ProductRetriever:
    """Retrieves real catalog products using TF-IDF (and optional Sentence Transformers)."""

    def __init__(
        self,
        catalog_path: Path | str = PROCESSED_DATA_DIR / "products.csv",
        use_semantic: bool = False,
        embedding_model_name: str = EMBEDDING_MODEL_NAME,
    ) -> None:
        self.catalog_path = Path(catalog_path)
        self.use_semantic = use_semantic
        self.embedding_model_name = embedding_model_name

        self.catalog_df: pd.DataFrame = self._load_catalog(self.catalog_path)
        self.vectorizer = TfidfVectorizer(stop_words="english", max_features=5000)
        self.tfidf_matrix: csr_matrix = self._fit_tfidf(self.catalog_df)

        # Lazy-loaded only if use_semantic=True and search() is called
        self._semantic_model: Any = None
        self._semantic_embeddings: np.ndarray | None = None
        self._semantic_failed: bool = False

    @staticmethod
    def _load_catalog(path: Path) -> pd.DataFrame:
        if not path.exists():
            raise FileNotFoundError(
                f"Product catalog not found at '{path}'. Run Phase 2 data pipeline first."
            )
        df = pd.read_csv(path, dtype={"StockCode": str})
        if df.empty:
            raise ValueError(f"Product catalog at '{path}' is empty.")

        required = {"StockCode", "Description"}
        missing = sorted(required - set(df.columns))
        if missing:
            raise ValueError(f"Product catalog missing required columns: {missing}")

        df = df.copy()
        df["StockCode"] = df["StockCode"].astype(str).str.strip()
        df["Description"] = (
            df["Description"]
            .fillna("UNKNOWN PRODUCT")
            .astype(str)
            .str.strip()
            .replace("", "UNKNOWN PRODUCT")
        )
        df = df.drop_duplicates(subset=["StockCode"]).reset_index(drop=True)
        return df

    def _fit_tfidf(self, df: pd.DataFrame) -> csr_matrix:
        corpus = [_normalize_text(desc) for desc in df["Description"]]
        try:
            return self.vectorizer.fit_transform(corpus)
        except ValueError:
            return csr_matrix((len(df), 0), dtype=np.float64)

    def _ensure_semantic_ready(self) -> bool:
        if not self.use_semantic or self._semantic_failed:
            return False
        if self._semantic_model is not None and self._semantic_embeddings is not None:
            return True

        try:
            from sentence_transformers import SentenceTransformer

            model = SentenceTransformer(self.embedding_model_name)
            descriptions = self.catalog_df["Description"].tolist()
            embeddings = model.encode(descriptions, normalize_embeddings=True, show_progress_bar=False)
            self._semantic_model = model
            self._semantic_embeddings = np.asarray(embeddings, dtype=np.float32)
            return True
        except Exception:
            self._semantic_failed = True
            return False

    def _row_to_product_dict(self, idx: int, score: float) -> dict[str, Any]:
        row = self.catalog_df.iloc[idx]
        item: dict[str, Any] = {
            "StockCode": str(row["StockCode"]),
            "Description": str(row["Description"]),
            "similarity_score": float(score),
        }
        if "avg_unit_price" in self.catalog_df.columns:
            price = row["avg_unit_price"]
            if pd.notna(price) and math.isfinite(float(price)):
                item["avg_unit_price"] = round(float(price), 2)
        if "order_count" in self.catalog_df.columns and pd.notna(row["order_count"]):
            item["order_count"] = int(row["order_count"])
        return item

    def search(self, query: str, top_k: int = 5) -> dict[str, Any]:
        """Search the real product catalog for a natural-language query."""
        if not isinstance(query, str):
            raise ValueError("query must be a string.")
        if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k <= 0:
            raise ValueError(f"top_k must be a positive integer, got {top_k!r}.")

        normalized_query = _normalize_text(query)
        if not query.strip() or self.tfidf_matrix.shape[1] == 0:
            return {"results": [], "retrieval_method": "tfidf"}

        query_vec = self.vectorizer.transform([normalized_query])
        tfidf_scores = cosine_similarity(query_vec, self.tfidf_matrix).ravel()
        method = "tfidf"
        final_scores = tfidf_scores

        if self._ensure_semantic_ready() and self._semantic_embeddings is not None:
            q_emb = self._semantic_model.encode(
                [query.strip()], normalize_embeddings=True, show_progress_bar=False
            )
            sem_scores = np.asarray(self._semantic_embeddings @ q_emb[0], dtype=float)
            sem_scores = np.clip(sem_scores, 0.0, 1.0)
            final_scores = 0.5 * tfidf_scores + 0.5 * sem_scores
            method = "hybrid_tfidf_semantic"

        # Deterministic ranking: primary descending score, secondary StockCode ascending
        candidates = [
            (idx, float(score))
            for idx, score in enumerate(final_scores)
            if score > 0.0
        ]
        candidates.sort(key=lambda pair: (-pair[1], str(self.catalog_df.iloc[pair[0]]["StockCode"])))

        results = [self._row_to_product_dict(idx, score) for idx, score in candidates[:top_k]]
        return {"results": results, "retrieval_method": method}
