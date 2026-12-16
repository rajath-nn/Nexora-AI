"""Tests for Phase 5 ShoppingAssistant (template fallback, grounding, and error handling)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest

from src.assistant.chatbot import ShoppingAssistant
from src.assistant.retrieval import ProductRetriever


def _build_retriever(tmp_path: Path) -> ProductRetriever:
    df = pd.DataFrame(
        [
            {"StockCode": "85123A", "Description": "WHITE HANGING HEART T-LIGHT HOLDER", "avg_unit_price": 2.89, "order_count": 1978},
            {"StockCode": "71053", "Description": "WHITE METAL LANTERN", "avg_unit_price": 3.39, "order_count": 320},
            {"StockCode": "85099B", "Description": "JUMBO BAG RED RETROSPOT", "avg_unit_price": 2.02, "order_count": 1600},
        ]
    )
    path = tmp_path / "products.csv"
    df.to_csv(path, index=False)
    return ProductRetriever(catalog_path=path)


def test_template_fallback_and_structured_response(tmp_path: Path) -> None:
    retriever = _build_retriever(tmp_path)
    assistant = ShoppingAssistant(
        retriever=retriever,
        hybrid_model_path=tmp_path / "no_hybrid.joblib",
        enable_llm=False,
    )

    res = assistant.ask("I want a white lantern", top_k=2)
    expected_keys = {
        "answer",
        "retrieved_products",
        "recommended_products",
        "retrieval_method",
        "llm_used",
        "fallback_used",
    }
    assert expected_keys == set(res.keys())
    assert res["llm_used"] is False
    assert res["fallback_used"] is True
    assert res["retrieval_method"] == "tfidf"
    assert len(res["retrieved_products"]) >= 1
    assert "71053" in res["answer"]
    assert "WHITE METAL LANTERN" in res["answer"]

    # Unknown query clearly states no products found
    empty_res = assistant.ask("helicopter", top_k=2)
    assert empty_res["retrieved_products"] == []
    assert "No matching products were found" in empty_res["answer"]


def test_input_validation_and_customer_recommendations(tmp_path: Path) -> None:
    retriever = _build_retriever(tmp_path)

    mock_hybrid = MagicMock()
    mock_hybrid.recommend.return_value = [
        {
            "StockCode": "85099B",
            "Description": "JUMBO BAG RED RETROSPOT",
            "recommendation_score": 0.91,
            "recommendation_reason": "Hybrid (CF + SVD)",
        }
    ]

    assistant = ShoppingAssistant(
        retriever=retriever,
        hybrid_recommender=mock_hybrid,
        enable_llm=False,
    )

    res = assistant.ask("lantern", customer_id="17850", top_k=2)
    assert len(res["recommended_products"]) == 1
    assert res["recommended_products"][0]["StockCode"] == "85099B"
    assert "Personalized recommendations for customer 17850" in res["answer"]

    # Hybrid recommender failure falls back gracefully
    mock_hybrid.recommend.side_effect = RuntimeError("model error")
    res_fail = assistant.ask("lantern", customer_id="17850", top_k=2)
    assert res_fail["recommended_products"] == []
    assert "71053" in res_fail["answer"]

    with pytest.raises(ValueError):
        assistant.ask("   ")
    with pytest.raises(ValueError):
        assistant.ask("lantern", top_k=0)


def test_llm_load_failure_and_grounding_guard(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    retriever = _build_retriever(tmp_path)
    assistant = ShoppingAssistant(
        retriever=retriever,
        hybrid_model_path=tmp_path / "no_hybrid.joblib",
        enable_llm=True,
    )

    # 1. Simulate model loading failure (no internet / missing weights)
    import transformers

    def _fail_load(*args, **kwargs):
        raise OSError("Cannot download model offline")

    monkeypatch.setattr(transformers.AutoTokenizer, "from_pretrained", _fail_load)
    res = assistant.ask("white lantern", top_k=2)
    assert res["llm_used"] is False
    assert res["fallback_used"] is True
    assert "71053" in res["answer"]

    # 2. Simulate hallucinated StockCode from LLM -> grounding guard triggers template fallback
    assistant._llm_failed = False
    assistant._tokenizer = MagicMock()
    assistant._tokenizer.return_value = {"input_ids": MagicMock()}
    assistant._tokenizer.decode.return_value = "Try product 99999X which is great."
    assistant._model = MagicMock()
    assistant._model.generate.return_value = [MagicMock()]

    res_hallucinated = assistant.ask("white lantern", top_k=2)
    assert res_hallucinated["llm_used"] is False
    assert res_hallucinated["fallback_used"] is True
    assert "99999X" not in res_hallucinated["answer"]

    # 3. Simulate grounded LLM output -> llm_used=True
    assistant._tokenizer.decode.return_value = "We recommend [71053] WHITE METAL LANTERN."
    res_ok = assistant.ask("white lantern", top_k=2)
    assert res_ok["llm_used"] is True
    assert res_ok["fallback_used"] is False
    assert "71053" in res_ok["answer"]

    # 4. Hallucinated currency amount -> rejected and falls back to template
    assistant._tokenizer.decode.return_value = "We recommend [71053] WHITE METAL LANTERN for £99.99."
    res_price = assistant.ask("white lantern", top_k=2)
    assert res_price["llm_used"] is False
    assert res_price["fallback_used"] is True
    assert "99.99" not in res_price["answer"]

    # 5. Unsupported stock availability claim -> rejected and falls back to template
    assistant._tokenizer.decode.return_value = "We have [71053] WHITE METAL LANTERN in stock now."
    res_stock = assistant.ask("white lantern", top_k=2)
    assert res_stock["llm_used"] is False
    assert res_stock["fallback_used"] is True
    assert "in stock" not in res_stock["answer"].lower()

    # 6. Contradictory product description for a valid StockCode -> rejected
    assistant._tokenizer.decode.return_value = "Try [71053] BLUE PLASTIC BUCKET."
    res_contra = assistant.ask("white lantern", top_k=2)
    assert res_contra["llm_used"] is False
    assert res_contra["fallback_used"] is True
    assert "BLUE PLASTIC BUCKET" not in res_contra["answer"]


def test_cold_start_vs_personalized_labeling(tmp_path: Path) -> None:
    retriever = _build_retriever(tmp_path)
    mock_hybrid = MagicMock()

    # Cold-start popularity fallback for unknown customer
    mock_hybrid.recommend.return_value = [
        {
            "StockCode": "85099B",
            "Description": "JUMBO BAG RED RETROSPOT",
            "recommendation_score": 0.80,
            "recommendation_reason": "Cold-start fallback: Popularity",
        }
    ]
    assistant = ShoppingAssistant(
        retriever=retriever,
        hybrid_recommender=mock_hybrid,
        enable_llm=False,
    )
    res_pop = assistant.ask("lantern", customer_id="UNKNOWN_999", top_k=2)
    assert "Cold-start popularity recommendations" in res_pop["answer"]
    assert "Personalized recommendations" not in res_pop["answer"]

    # Cold-start content similarity fallback
    mock_hybrid.recommend.return_value = [
        {
            "StockCode": "85123A",
            "Description": "WHITE HANGING HEART T-LIGHT HOLDER",
            "recommendation_score": 0.75,
            "recommendation_reason": "Cold-start fallback: Content similarity to 71053",
        }
    ]
    res_content = assistant.ask("lantern", customer_id="UNKNOWN_999", top_k=2)
    assert "Cold-start content-similarity recommendations" in res_content["answer"]
    assert "Personalized recommendations" not in res_content["answer"]

    # Genuine personalized recommendations
    mock_hybrid.recommend.return_value = [
        {
            "StockCode": "85099B",
            "Description": "JUMBO BAG RED RETROSPOT",
            "recommendation_score": 0.91,
            "recommendation_reason": "Hybrid (CF + SVD + Content)",
        }
    ]
    res_pers = assistant.ask("lantern", customer_id="17850", top_k=2)
    assert "Personalized recommendations for customer 17850:" in res_pers["answer"]
