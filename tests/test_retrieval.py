"""Tests for Phase 5 TF-IDF and optional semantic ProductRetriever."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.assistant.retrieval import ProductRetriever


def _write_sample_catalog(path: Path) -> Path:
    df = pd.DataFrame(
        [
            {"StockCode": "85123A", "Description": "WHITE HANGING HEART T-LIGHT HOLDER", "avg_unit_price": 2.89, "order_count": 1978},
            {"StockCode": "71053", "Description": "WHITE METAL LANTERN", "avg_unit_price": 3.39, "order_count": 320},
            {"StockCode": "85099B", "Description": "JUMBO BAG RED RETROSPOT", "avg_unit_price": 2.02, "order_count": 1600},
            {"StockCode": "22423", "Description": "REGENCY CAKESTAND 3 TIER", "avg_unit_price": 12.48, "order_count": 1703},
            {"StockCode": "99999", "Description": None, "avg_unit_price": 1.50, "order_count": 5},
        ]
    )
    df.to_csv(path, index=False)
    return path


def test_catalog_loading_and_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        ProductRetriever(catalog_path=tmp_path / "missing_products.csv")

    bad_csv = tmp_path / "bad_products.csv"
    pd.DataFrame({"StockCode": ["A1"]}).to_csv(bad_csv, index=False)
    with pytest.raises(ValueError, match="missing required columns"):
        ProductRetriever(catalog_path=bad_csv)

    catalog = _write_sample_catalog(tmp_path / "products.csv")
    retriever = ProductRetriever(catalog_path=catalog)
    assert len(retriever.catalog_df) == 5
    assert "UNKNOWN PRODUCT" in set(retriever.catalog_df["Description"])


def test_tfidf_ranking_empty_and_unknown_queries(tmp_path: Path) -> None:
    catalog = _write_sample_catalog(tmp_path / "products.csv")
    retriever = ProductRetriever(catalog_path=catalog)

    res = retriever.search("white heart lantern", top_k=2)
    assert res["retrieval_method"] == "tfidf"
    assert len(res["results"]) == 2
    returned_codes = {item["StockCode"] for item in res["results"]}
    assert returned_codes == {"85123A", "71053"}
    assert res["results"][0]["similarity_score"] >= res["results"][1]["similarity_score"]

    # Empty query
    empty_res = retriever.search("   ", top_k=3)
    assert empty_res["results"] == []

    # Unknown query with zero vocabulary overlap
    unknown_res = retriever.search("quantum spaceship", top_k=3)
    assert unknown_res["results"] == []


def test_invalid_inputs_and_semantic_fallback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    catalog = _write_sample_catalog(tmp_path / "products.csv")
    retriever = ProductRetriever(catalog_path=catalog, use_semantic=True)

    with pytest.raises(ValueError, match="top_k"):
        retriever.search("bag", top_k=0)
    with pytest.raises(ValueError, match="top_k"):
        retriever.search("bag", top_k=-2)
    with pytest.raises(ValueError, match="query"):
        retriever.search(123, top_k=2)  # type: ignore[arg-type]

    # Force sentence_transformers import/load failure -> must fall back cleanly to TF-IDF
    import builtins

    real_import = builtins.__import__

    def _fail_st_import(name, *args, **kwargs):
        if name == "sentence_transformers":
            raise ImportError("sentence-transformers disabled in test")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _fail_st_import)
    res = retriever.search("jumbo bag", top_k=2)
    assert res["retrieval_method"] == "tfidf"
    assert res["results"][0]["StockCode"] == "85099B"
