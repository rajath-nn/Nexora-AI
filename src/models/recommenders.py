"""Recommendation engines, chronological splitting, and cold-start fallbacks.

Interaction weighting strategy:
Customer-product interactions are weighted using `log1p(purchase_frequency)`,
where `purchase_frequency` is the count of distinct training-period invoices in
which the customer bought the product. Logarithmic dampening prevents wholesale
outliers from dominating cosine similarity and TruncatedSVD latent factors.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Collection

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.config import PROCESSED_DATA_DIR, RANDOM_SEED
from src.data.feature_engineering import (
    build_customer_product_interactions,
    build_product_features,
)
from src.models.metrics import mae, rmse

DEFAULT_HYBRID_WEIGHTS: dict[str, float] = {
    "cf": 0.50,
    "svd": 0.30,
    "content": 0.20,
}


def load_clean_transactions(
    file_path: Path | str = PROCESSED_DATA_DIR / "transactions_clean.csv",
) -> pd.DataFrame:
    """Load cleaned transactions CSV with strict identifier and datetime types."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Cleaned transactions file not found at '{path}'.")
    df = pd.read_csv(
        path,
        dtype={"CustomerID": str, "StockCode": str, "InvoiceNo": str},
        parse_dates=["InvoiceDate"],
    )
    return df


def chronological_train_test_split(
    transactions_df: pd.DataFrame,
    train_ratio: float = 0.80,
    cutoff_date: str | pd.Timestamp | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Split transactions chronologically while keeping entire invoices intact.

    No invoice is ever split across train and test. Earlier invoices form `train_df`
    and later invoices form `test_df`.
    """
    if transactions_df.empty:
        raise ValueError("transactions_df must be non-empty for temporal splitting.")
    if not (0.0 < train_ratio < 1.0):
        raise ValueError("train_ratio must be strictly between 0 and 1.")

    df = transactions_df.copy()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df = df.sort_values(["InvoiceDate", "InvoiceNo"]).reset_index(drop=True)

    invoice_times = (
        df.groupby("InvoiceNo", as_index=False)["InvoiceDate"]
        .min()
        .sort_values(["InvoiceDate", "InvoiceNo"])
        .reset_index(drop=True)
    )
    if len(invoice_times) < 2:
        raise ValueError("At least 2 distinct invoices are required for a train/test split.")

    if cutoff_date is not None:
        cutoff_ts = pd.to_datetime(cutoff_date)
        train_invoices = set(
            invoice_times.loc[invoice_times["InvoiceDate"] < cutoff_ts, "InvoiceNo"]
        )
        test_invoices = set(
            invoice_times.loc[invoice_times["InvoiceDate"] >= cutoff_ts, "InvoiceNo"]
        )
        effective_cutoff = cutoff_ts
    else:
        split_idx = max(1, min(len(invoice_times) - 1, int(len(invoice_times) * train_ratio)))
        train_invoices = set(invoice_times.iloc[:split_idx]["InvoiceNo"])
        test_invoices = set(invoice_times.iloc[split_idx:]["InvoiceNo"])
        effective_cutoff = pd.to_datetime(invoice_times.iloc[split_idx]["InvoiceDate"])

    if not train_invoices or not test_invoices:
        raise ValueError(
            "Chronological split produced an empty train or test set; adjust cutoff_date or train_ratio."
        )

    train_df = df.loc[df["InvoiceNo"].isin(train_invoices)].copy().reset_index(drop=True)
    test_df = df.loc[df["InvoiceNo"].isin(test_invoices)].copy().reset_index(drop=True)

    split_info: dict[str, Any] = {
        "split_strategy": "chronological_invoice_split",
        "cutoff_date": str(effective_cutoff),
        "train_ratio_requested": train_ratio if cutoff_date is None else None,
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "train_invoices": int(train_df["InvoiceNo"].nunique()),
        "test_invoices": int(test_df["InvoiceNo"].nunique()),
        "train_customers": int(train_df["CustomerID"].nunique()),
        "test_customers": int(test_df["CustomerID"].nunique()),
        "train_date_min": str(train_df["InvoiceDate"].min()),
        "train_date_max": str(train_df["InvoiceDate"].max()),
        "test_date_min": str(test_df["InvoiceDate"].min()),
        "test_date_max": str(test_df["InvoiceDate"].max()),
    }
    return train_df, test_df, split_info


def build_interaction_matrix(
    interactions_df: pd.DataFrame,
) -> tuple[csr_matrix, dict[str, int], list[str], dict[str, int], list[str]]:
    """Build a sparse CSR customer-product matrix weighted by log1p(purchase_frequency)."""
    if interactions_df.empty:
        return csr_matrix((0, 0), dtype=np.float64), {}, [], {}, []

    users = sorted(interactions_df["CustomerID"].astype(str).unique().tolist())
    items = sorted(interactions_df["StockCode"].astype(str).unique().tolist())
    user_to_idx = {u: i for i, u in enumerate(users)}
    item_to_idx = {it: j for j, it in enumerate(items)}

    row_idx = interactions_df["CustomerID"].astype(str).map(user_to_idx).to_numpy()
    col_idx = interactions_df["StockCode"].astype(str).map(item_to_idx).to_numpy()
    weights = np.log1p(interactions_df["purchase_frequency"].astype(float).to_numpy())

    matrix = csr_matrix(
        (weights, (row_idx, col_idx)),
        shape=(len(users), len(items)),
        dtype=np.float64,
    )
    return matrix, user_to_idx, users, item_to_idx, items


def _normalize_description_text(text: Any) -> str:
    if text is None or (isinstance(text, float) and np.isnan(text)):
        return "unknown product"
    cleaned = re.sub(r"[^a-z0-9\s]+", " ", str(text).lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or "unknown product"


def _minmax_normalize_scores(score_map: dict[str, float]) -> dict[str, float]:
    """Normalize component scores into [0.0, 1.0] without altering rank order."""
    if not score_map:
        return {}
    values = np.fromiter(score_map.values(), dtype=float)
    min_val = float(np.min(values))
    max_val = float(np.max(values))
    if max_val - min_val <= 1e-12:
        return {k: 1.0 if v > 0 else 0.0 for k, v in score_map.items()}
    return {k: float((v - min_val) / (max_val - min_val)) for k, v in score_map.items()}


class PopularityRecommender:
    """Training-period popularity baseline ranked by order_count and unique_customers."""

    def __init__(self) -> None:
        self.ranked_products: pd.DataFrame = pd.DataFrame()
        self.product_descriptions: dict[str, str] = {}

    def fit(self, products_df: pd.DataFrame) -> "PopularityRecommender":
        if products_df.empty:
            self.ranked_products = pd.DataFrame(
                columns=["StockCode", "Description", "popularity_score"]
            )
            self.product_descriptions = {}
            return self

        df = products_df.copy()
        df["StockCode"] = df["StockCode"].astype(str)
        df["Description"] = df["Description"].fillna("UNKNOWN PRODUCT").astype(str)
        df = df.sort_values(
            ["order_count", "unique_customers", "total_quantity_sold"],
            ascending=[False, False, False],
        ).reset_index(drop=True)

        max_orders = float(df["order_count"].max()) or 1.0
        df["popularity_score"] = df["order_count"].astype(float) / max_orders

        self.ranked_products = df[["StockCode", "Description", "popularity_score"]].copy()
        self.product_descriptions = dict(zip(df["StockCode"], df["Description"]))
        return self

    def recommend(
        self,
        n: int = 10,
        exclude_items: Collection[str] | None = None,
    ) -> list[dict[str, Any]]:
        if self.ranked_products.empty or n <= 0:
            return []
        excluded = set(exclude_items or ())
        filtered = self.ranked_products.loc[~self.ranked_products["StockCode"].isin(excluded)]
        top = filtered.head(n)
        return [
            {
                "StockCode": row.StockCode,
                "Description": row.Description,
                "recommendation_score": float(row.popularity_score),
                "recommendation_reason": "Popular in training catalog",
            }
            for row in top.itertuples(index=False)
        ]


class ItemCFRecommender:
    """Sparse item-based collaborative filtering using cosine similarity."""

    def __init__(self) -> None:
        self.interaction_matrix: csr_matrix = csr_matrix((0, 0), dtype=np.float64)
        self.item_similarity: csr_matrix = csr_matrix((0, 0), dtype=np.float64)
        self.user_to_idx: dict[str, int] = {}
        self.idx_to_user: list[str] = []
        self.item_to_idx: dict[str, int] = {}
        self.idx_to_item: list[str] = []
        self.is_fitted: bool = False

    def fit(self, interactions_df: pd.DataFrame) -> "ItemCFRecommender":
        matrix, u2i, users, it2i, items = build_interaction_matrix(interactions_df)
        self.interaction_matrix = matrix
        self.user_to_idx = u2i
        self.idx_to_user = users
        self.item_to_idx = it2i
        self.idx_to_item = items

        if matrix.shape[0] == 0 or matrix.shape[1] == 0:
            self.item_similarity = csr_matrix((0, 0), dtype=np.float64)
            self.is_fitted = False
            return self

        sim = cosine_similarity(matrix.T, dense_output=False)
        sim.setdiag(0.0)
        sim.eliminate_zeros()
        self.item_similarity = sim.tocsr()
        self.is_fitted = True
        return self

    def score_items_for_customer(
        self,
        customer_id: str,
        exclude_items: Collection[str] | None = None,
    ) -> dict[str, float]:
        if not self.is_fitted or customer_id not in self.user_to_idx:
            return {}
        uidx = self.user_to_idx[customer_id]
        user_vec = self.interaction_matrix.getrow(uidx)
        if user_vec.nnz == 0:
            return {}

        scores = (user_vec @ self.item_similarity).toarray().ravel()
        excluded = set(exclude_items or ())
        for seen_idx in user_vec.indices:
            excluded.add(self.idx_to_item[seen_idx])

        result: dict[str, float] = {}
        for idx, score in enumerate(scores):
            if score > 0.0:
                code = self.idx_to_item[idx]
                if code not in excluded:
                    result[code] = float(score)
        return result

    def recommend(
        self,
        customer_id: str,
        n: int = 10,
        exclude_items: Collection[str] | None = None,
        product_descriptions: dict[str, str] | None = None,
    ) -> list[dict[str, Any]]:
        if n <= 0:
            return []
        scores = self.score_items_for_customer(customer_id, exclude_items=exclude_items)
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:n]
        desc_map = product_descriptions or {}
        return [
            {
                "StockCode": code,
                "Description": desc_map.get(code, "UNKNOWN PRODUCT"),
                "recommendation_score": float(score),
                "recommendation_reason": "Item-based collaborative filtering",
            }
            for code, score in ranked
        ]


class SVDRecommender:
    """Matrix factorization recommender using TruncatedSVD on sparse interactions."""

    def __init__(self, n_components: int = 50, random_state: int = RANDOM_SEED) -> None:
        if n_components <= 0:
            raise ValueError("n_components must be positive.")
        self.n_components = n_components
        self.random_state = random_state
        self.svd: TruncatedSVD | None = None
        self.user_factors: np.ndarray = np.empty((0, 0))
        self.item_factors: np.ndarray = np.empty((0, 0))
        self.interaction_matrix: csr_matrix = csr_matrix((0, 0), dtype=np.float64)
        self.user_to_idx: dict[str, int] = {}
        self.item_to_idx: dict[str, int] = {}
        self.idx_to_item: list[str] = []
        self.is_fitted: bool = False

    def fit(self, interactions_df: pd.DataFrame) -> "SVDRecommender":
        matrix, u2i, _, it2i, items = build_interaction_matrix(interactions_df)
        self.interaction_matrix = matrix
        self.user_to_idx = u2i
        self.item_to_idx = it2i
        self.idx_to_item = items

        min_dim = min(matrix.shape)
        if min_dim < 2:
            self.is_fitted = False
            self.svd = None
            return self

        effective_components = min(self.n_components, min_dim - 1)
        self.svd = TruncatedSVD(
            n_components=effective_components,
            random_state=self.random_state,
        )
        self.user_factors = self.svd.fit_transform(matrix)
        self.item_factors = self.svd.components_
        self.is_fitted = True
        return self

    def reconstruction_error(self) -> dict[str, float] | None:
        """Compute MAE and RMSE of SVD reconstruction on observed training interactions."""
        if not self.is_fitted or self.interaction_matrix.nnz == 0:
            return None
        rows, cols = self.interaction_matrix.nonzero()
        y_true = np.asarray(self.interaction_matrix[rows, cols]).ravel()
        y_pred = np.sum(self.user_factors[rows] * self.item_factors[:, cols].T, axis=1)
        return {
            "svd_reconstruction_mae": mae(y_true, y_pred),
            "svd_reconstruction_rmse": rmse(y_true, y_pred),
        }

    def score_items_for_customer(
        self,
        customer_id: str,
        exclude_items: Collection[str] | None = None,
    ) -> dict[str, float]:
        if not self.is_fitted or customer_id not in self.user_to_idx:
            return {}
        uidx = self.user_to_idx[customer_id]
        scores = self.user_factors[uidx] @ self.item_factors
        excluded = set(exclude_items or ())
        for seen_idx in self.interaction_matrix.getrow(uidx).indices:
            excluded.add(self.idx_to_item[seen_idx])

        result: dict[str, float] = {}
        for idx, score in enumerate(scores):
            if score > 0.0:
                code = self.idx_to_item[idx]
                if code not in excluded:
                    result[code] = float(score)
        return result

    def recommend(
        self,
        customer_id: str,
        n: int = 10,
        exclude_items: Collection[str] | None = None,
        product_descriptions: dict[str, str] | None = None,
    ) -> list[dict[str, Any]]:
        if n <= 0:
            return []
        scores = self.score_items_for_customer(customer_id, exclude_items=exclude_items)
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:n]
        desc_map = product_descriptions or {}
        return [
            {
                "StockCode": code,
                "Description": desc_map.get(code, "UNKNOWN PRODUCT"),
                "recommendation_score": float(score),
                "recommendation_reason": "TruncatedSVD matrix factorization",
            }
            for code, score in ranked
        ]

    def save(self, path: Path | str) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, target)
        return target

    @classmethod
    def load(cls, path: Path | str) -> "SVDRecommender":
        return joblib.load(Path(path))


class ContentBasedRecommender:
    """TF-IDF cosine-similarity recommender on product descriptions."""

    def __init__(self, max_features: int = 5000) -> None:
        self.max_features = max_features
        self.vectorizer = TfidfVectorizer(stop_words="english", max_features=max_features)
        self.tfidf_matrix: csr_matrix = csr_matrix((0, 0), dtype=np.float64)
        self.item_to_idx: dict[str, int] = {}
        self.idx_to_item: list[str] = []
        self.product_descriptions: dict[str, str] = {}
        self.is_fitted: bool = False

    def fit(self, products_df: pd.DataFrame) -> "ContentBasedRecommender":
        if products_df.empty:
            self.is_fitted = False
            return self

        df = products_df.copy()
        df["StockCode"] = df["StockCode"].astype(str)
        df["Description"] = df["Description"].fillna("UNKNOWN PRODUCT").astype(str)
        df = df.drop_duplicates(subset=["StockCode"]).reset_index(drop=True)

        corpus = [_normalize_description_text(d) for d in df["Description"]]
        self.idx_to_item = df["StockCode"].tolist()
        self.item_to_idx = {code: idx for idx, code in enumerate(self.idx_to_item)}
        self.product_descriptions = dict(zip(df["StockCode"], df["Description"]))

        try:
            self.tfidf_matrix = self.vectorizer.fit_transform(corpus)
            self.is_fitted = self.tfidf_matrix.shape[0] > 0
        except ValueError:
            self.tfidf_matrix = csr_matrix((0, 0), dtype=np.float64)
            self.is_fitted = False
        return self

    def recommend_similar_items(
        self,
        stock_code: str,
        n: int = 10,
        exclude_items: Collection[str] | None = None,
    ) -> list[dict[str, Any]]:
        if not self.is_fitted or n <= 0 or stock_code not in self.item_to_idx:
            return []
        idx = self.item_to_idx[stock_code]
        sims = cosine_similarity(self.tfidf_matrix[idx], self.tfidf_matrix).ravel()
        excluded = set(exclude_items or ())
        excluded.add(stock_code)

        candidates = [
            (self.idx_to_item[i], float(s))
            for i, s in enumerate(sims)
            if self.idx_to_item[i] not in excluded and s > 0.0
        ]
        candidates.sort(key=lambda x: x[1], reverse=True)
        return [
            {
                "StockCode": code,
                "Description": self.product_descriptions.get(code, "UNKNOWN PRODUCT"),
                "recommendation_score": score,
                "recommendation_reason": f"Similar content to {stock_code}",
            }
            for code, score in candidates[:n]
        ]

    def score_items_for_history(
        self,
        purchased_items: Collection[str],
        exclude_items: Collection[str] | None = None,
    ) -> dict[str, float]:
        if not self.is_fitted or not purchased_items:
            return {}
        valid_indices = [self.item_to_idx[c] for c in purchased_items if c in self.item_to_idx]
        if not valid_indices:
            return {}

        user_profile = np.asarray(self.tfidf_matrix[valid_indices].mean(axis=0))
        sims = cosine_similarity(user_profile, self.tfidf_matrix).ravel()

        excluded = set(exclude_items or ()) | set(purchased_items)
        return {
            self.idx_to_item[i]: float(s)
            for i, s in enumerate(sims)
            if s > 0.0 and self.idx_to_item[i] not in excluded
        }

    def recommend_for_customer(
        self,
        purchased_items: Collection[str],
        n: int = 10,
        exclude_items: Collection[str] | None = None,
    ) -> list[dict[str, Any]]:
        if n <= 0:
            return []
        scores = self.score_items_for_history(purchased_items, exclude_items=exclude_items)
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:n]
        return [
            {
                "StockCode": code,
                "Description": self.product_descriptions.get(code, "UNKNOWN PRODUCT"),
                "recommendation_score": float(score),
                "recommendation_reason": "TF-IDF content similarity to purchase history",
            }
            for code, score in ranked
        ]


def validate_and_normalize_weights(weights: dict[str, float] | None) -> dict[str, float]:
    """Validate hybrid component weights and normalize them to sum to 1.0."""
    raw = dict(DEFAULT_HYBRID_WEIGHTS if weights is None else weights)
    expected_keys = ("cf", "svd", "content")
    for key in expected_keys:
        if key not in raw:
            raise ValueError(f"Missing hybrid weight key: {key!r}")
        val = raw[key]
        if not isinstance(val, (int, float)) or not np.isfinite(val) or val < 0:
            raise ValueError(f"Weight for {key!r} must be a non-negative finite number, got {val!r}.")
    total = sum(float(raw[k]) for k in expected_keys)
    if total <= 0.0:
        raise ValueError("At least one hybrid weight must be greater than 0.")
    return {k: float(raw[k]) / total for k in expected_keys}


class HybridRecommender:
    """Weighted hybrid recommender with cold-start popularity and content fallbacks."""

    def __init__(
        self,
        weights: dict[str, float] | None = None,
        n_svd_components: int = 50,
        random_state: int = RANDOM_SEED,
    ) -> None:
        self.weights = validate_and_normalize_weights(weights)
        self.popularity = PopularityRecommender()
        self.item_cf = ItemCFRecommender()
        self.svd = SVDRecommender(n_components=n_svd_components, random_state=random_state)
        self.content = ContentBasedRecommender()
        self.customer_history: dict[str, set[str]] = {}
        self.product_descriptions: dict[str, str] = {}
        self.is_fitted: bool = False

    def fit_from_transactions(self, train_df: pd.DataFrame) -> "HybridRecommender":
        """Fit all recommender components strictly from training-period transactions."""
        if train_df.empty:
            raise ValueError("train_df must be non-empty to fit HybridRecommender.")
        products_df = build_product_features(train_df)
        interactions_df = build_customer_product_interactions(train_df)
        return self.fit(products_df, interactions_df)

    def fit(
        self,
        products_df: pd.DataFrame,
        interactions_df: pd.DataFrame,
    ) -> "HybridRecommender":
        """Fit all recommender components from pre-built training tables."""
        self.popularity.fit(products_df)
        self.item_cf.fit(interactions_df)
        self.svd.fit(interactions_df)
        self.content.fit(products_df)

        self.product_descriptions = dict(self.popularity.product_descriptions)
        self.customer_history = {}
        if not interactions_df.empty:
            grouped = interactions_df.groupby(interactions_df["CustomerID"].astype(str))[
                "StockCode"
            ].apply(lambda s: set(s.astype(str)))
            self.customer_history = grouped.to_dict()

        self.is_fitted = True
        return self

    def recommend(
        self,
        customer_id: str | None,
        n: int = 10,
        exclude_items: Collection[str] | None = None,
        seed_stock_code: str | None = None,
    ) -> list[dict[str, Any]]:
        """Generate top-N recommendations with cold-start fallbacks."""
        if not self.is_fitted or n <= 0:
            return []

        cid = str(customer_id).strip() if customer_id is not None else ""
        purchased = self.customer_history.get(cid, set())
        excluded = set(exclude_items or ()) | purchased

        # Cold-start: unknown customer or no purchase history
        if not cid or not purchased:
            if seed_stock_code and seed_stock_code in self.content.item_to_idx:
                similar = self.content.recommend_similar_items(
                    seed_stock_code, n=n, exclude_items=excluded
                )
                if similar:
                    for item in similar:
                        item["recommendation_reason"] = (
                            f"Cold-start fallback: Content similarity to {seed_stock_code}"
                        )
                        item["cf_score"] = 0.0
                        item["svd_score"] = 0.0
                        item["content_score"] = item["recommendation_score"]
                        item["popularity_score"] = 0.0
                    return similar
            pop = self.popularity.recommend(n=n, exclude_items=excluded)
            for item in pop:
                item["recommendation_reason"] = "Cold-start fallback: Popularity"
                item["cf_score"] = 0.0
                item["svd_score"] = 0.0
                item["content_score"] = 0.0
                item["popularity_score"] = item["recommendation_score"]
            return pop

        cf_raw = self.item_cf.score_items_for_customer(cid, exclude_items=excluded)
        svd_raw = self.svd.score_items_for_customer(cid, exclude_items=excluded)
        content_raw = self.content.score_items_for_history(purchased, exclude_items=excluded)

        cf_norm = _minmax_normalize_scores(cf_raw)
        svd_norm = _minmax_normalize_scores(svd_raw)
        content_norm = _minmax_normalize_scores(content_raw)

        candidate_codes = set(cf_norm) | set(svd_norm) | set(content_norm)
        if not candidate_codes:
            pop = self.popularity.recommend(n=n, exclude_items=excluded)
            for item in pop:
                item["recommendation_reason"] = "Fallback: Popularity (no model candidates)"
                item["cf_score"] = 0.0
                item["svd_score"] = 0.0
                item["content_score"] = 0.0
                item["popularity_score"] = item["recommendation_score"]
            return pop

        results: list[dict[str, Any]] = []
        for code in candidate_codes:
            if code in excluded:
                continue
            c_cf = cf_norm.get(code, 0.0)
            c_svd = svd_norm.get(code, 0.0)
            c_cont = content_norm.get(code, 0.0)
            combined = (
                self.weights["cf"] * c_cf
                + self.weights["svd"] * c_svd
                + self.weights["content"] * c_cont
            )
            active_parts = [
                name
                for name, val in (("CF", c_cf), ("SVD", c_svd), ("Content", c_cont))
                if val > 0.0
            ]
            reason = f"Hybrid ({' + '.join(active_parts)})" if active_parts else "Hybrid"
            results.append(
                {
                    "StockCode": code,
                    "Description": self.product_descriptions.get(code, "UNKNOWN PRODUCT"),
                    "recommendation_score": float(combined),
                    "recommendation_reason": reason,
                    "cf_score": float(c_cf),
                    "svd_score": float(c_svd),
                    "content_score": float(c_cont),
                    "popularity_score": 0.0,
                }
            )

        results.sort(key=lambda r: r["recommendation_score"], reverse=True)
        top_results = results[:n]

        # Backfill with popularity if fewer than N candidates
        if len(top_results) < n:
            already = excluded | {r["StockCode"] for r in top_results}
            for pop_item in self.popularity.recommend(n=n - len(top_results), exclude_items=already):
                top_results.append(
                    {
                        "StockCode": pop_item["StockCode"],
                        "Description": pop_item["Description"],
                        "recommendation_score": 0.0,
                        "recommendation_reason": "Backfill: Popularity",
                        "cf_score": 0.0,
                        "svd_score": 0.0,
                        "content_score": 0.0,
                        "popularity_score": pop_item["recommendation_score"],
                    }
                )
        return top_results

    def save(self, path: Path | str) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, target)
        return target

    @classmethod
    def load(cls, path: Path | str) -> "HybridRecommender":
        return joblib.load(Path(path))
