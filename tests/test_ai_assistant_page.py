"""Tests for Phase 6.2.3 Local AI Shopping Assistant page and service helpers."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest

from src.assistant.chatbot import ShoppingAssistant
from src.assistant.retrieval import ProductRetriever
from src.config import PROJECT_ROOT
from src.models.recommenders import HybridRecommender
from src.ui.assistant_service import (
    CATALOG_DISCLAIMER,
    WELCOME_MESSAGE,
    classify_recommendation_type,
    clear_chat_state,
    create_shopping_assistant,
    init_chat_state,
    process_assistant_query,
)


def _build_temp_catalog_and_hybrid(tmp_path: Path):
    products_df = pd.DataFrame(
        [
            {"StockCode": "85123A", "Description": "WHITE HANGING HEART T-LIGHT HOLDER", "avg_unit_price": 2.89, "order_count": 1978, "unique_customers": 856, "total_quantity_sold": 36763},
            {"StockCode": "71053", "Description": "WHITE METAL LANTERN", "avg_unit_price": 3.39, "order_count": 320, "unique_customers": 120, "total_quantity_sold": 1200},
            {"StockCode": "85099B", "Description": "JUMBO BAG RED RETROSPOT", "avg_unit_price": 2.02, "order_count": 1600, "unique_customers": 635, "total_quantity_sold": 46078},
            {"StockCode": "22423", "Description": "REGENCY CAKESTAND 3 TIER", "avg_unit_price": None, "order_count": 1703, "unique_customers": 881, "total_quantity_sold": 12374},
        ]
    )
    catalog_path = tmp_path / "products.csv"
    products_df.to_csv(catalog_path, index=False)

    interactions_df = pd.DataFrame(
        [
            {"CustomerID": "17850", "StockCode": "85123A", "purchase_frequency": 3},
            {"CustomerID": "17850", "StockCode": "71053", "purchase_frequency": 2},
            {"CustomerID": "13047", "StockCode": "85099B", "purchase_frequency": 2},
            {"CustomerID": "13047", "StockCode": "22423", "purchase_frequency": 1},
        ]
    )
    hybrid = HybridRecommender(n_svd_components=2, random_state=42).fit(products_df, interactions_df)
    hybrid_path = tmp_path / "hybrid_recommender.joblib"
    hybrid.save(hybrid_path)
    return catalog_path, hybrid_path


def test_ai_assistant_page_imports_cleanly() -> None:
    page_path = PROJECT_ROOT / "pages" / "3_AI_Assistant.py"
    assert page_path.exists()
    spec = importlib.util.spec_from_file_location("ai_assistant_page", str(page_path))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert hasattr(module, "main")


def test_chat_state_persistence_and_clear() -> None:
    state: dict = {}
    msgs = init_chat_state(state)
    assert len(msgs) == 1
    assert msgs[0]["role"] == "assistant"
    assert msgs[0]["content"] == WELCOME_MESSAGE

    msgs.append({"role": "user", "content": "white lantern"})
    assert len(init_chat_state(state)) == 2  # preserves history on rerun

    cleared = clear_chat_state(state)
    assert len(cleared) == 1
    assert cleared[0]["content"] == WELCOME_MESSAGE


def test_guest_personalized_and_unknown_customer_flows(tmp_path: Path) -> None:
    catalog_path, hybrid_path = _build_temp_catalog_and_hybrid(tmp_path)
    assistant = create_shopping_assistant(
        use_semantic=False,
        enable_llm=False,
        catalog_path=catalog_path,
        hybrid_model_path=hybrid_path,
    )

    # 1. Guest mode -> retrieval only, template fallback
    guest_res = process_assistant_query(assistant, "white lantern", customer_id=None, top_k=3)
    assert guest_res["llm_used"] is False
    assert guest_res["fallback_used"] is True
    assert guest_res["response_source"] == "Template Fallback (Catalog-Grounded)"
    assert guest_res["retrieval_method"] == "tfidf"
    assert guest_res["recommendation_type"] == "none"
    assert guest_res["recommended_products"] == []
    assert guest_res["retrieved_products"][0]["StockCode"] == "71053"
    assert "Avg. historical price: £3.39" in guest_res["answer"]

    # 2. Existing customer -> personalized recommendations excluding seen items (85123A, 71053)
    pers_res = process_assistant_query(assistant, "white lantern", customer_id="17850", top_k=2)
    assert pers_res["recommendation_type"] == "personalized"
    rec_codes = {r["StockCode"] for r in pers_res["recommended_products"]}
    assert {"85123A", "71053"}.isdisjoint(rec_codes)
    # Missing price on 22423 must not be fabricated
    for r in pers_res["recommended_products"]:
        if r["StockCode"] == "22423":
            assert "avg_unit_price" not in r

    # 3. Unknown customer -> cold-start fallback clearly classified
    unk_res = process_assistant_query(assistant, "quantum spaceship", customer_id="UNKNOWN_CUST", top_k=2)
    assert unk_res["retrieved_products"] == []
    assert unk_res["recommendation_type"] == "cold_start_popularity"
    assert "Personalized recommendations" not in unk_res["answer"]


def test_missing_model_and_grounding_safeguards(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(FileNotFoundError):
        create_shopping_assistant(catalog_path=tmp_path / "missing_products.csv")

    catalog_path, hybrid_path = _build_temp_catalog_and_hybrid(tmp_path)
    assistant = create_shopping_assistant(
        use_semantic=False,
        enable_llm=True,
        catalog_path=catalog_path,
        hybrid_model_path=tmp_path / "missing_hybrid.joblib",  # missing hybrid artifact handled gracefully
    )

    # Simulate offline LLM load failure -> falls back cleanly to template
    import transformers

    def _fail_load(*args, **kwargs):
        raise OSError("Offline mode")

    monkeypatch.setattr(transformers.AutoTokenizer, "from_pretrained", _fail_load)
    res = process_assistant_query(assistant, "jumbo bag", customer_id="17850", top_k=2)
    assert res["llm_used"] is False
    assert res["fallback_used"] is True
    assert res["recommended_products"] == []
    assert "85099B" in res["answer"]

    # Simulate hallucinated price/stock claim -> rejected by grounding guard
    assistant._llm_failed = False
    assistant._tokenizer = MagicMock()
    assistant._tokenizer.return_value = {"input_ids": MagicMock()}
    assistant._tokenizer.decode.return_value = "[85099B] JUMBO BAG RED RETROSPOT is in stock for £99.99!"
    assistant._model = MagicMock()
    assistant._model.generate.return_value = [MagicMock()]

    res_guarded = process_assistant_query(assistant, "jumbo bag", top_k=2)
    assert res_guarded["llm_used"] is False
    assert res_guarded["fallback_used"] is True
    assert "99.99" not in res_guarded["answer"]
    assert "in stock" not in res_guarded["answer"].lower()
    assert "Historical" in CATALOG_DISCLAIMER or "historical" in CATALOG_DISCLAIMER
    assert classify_recommendation_type([], "17850") == "none"

    page_src = (PROJECT_ROOT / "pages" / "3_AI_Assistant.py").read_text(encoding="utf-8")
    assert "assistant_pending_example" in page_src
    assert "on_click=_queue_example" in page_src
