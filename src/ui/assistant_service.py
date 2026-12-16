"""Backend integration helpers for the Local AI Shopping Assistant page (Phase 6.2.3)."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, MutableMapping

import pandas as pd

from src.assistant.chatbot import ShoppingAssistant
from src.assistant.retrieval import ProductRetriever
from src.config import ENABLE_FLAN_T5, MODELS_DIR, PROCESSED_DATA_DIR

CATALOG_DISCLAIMER = (
    "Product information is based on the historical catalog. "
    "Current stock, pricing and availability are not verified."
)

WELCOME_MESSAGE = (
    "Welcome to the NEXORA AI Shopping Assistant. Ask about products in the catalog "
    "(for example, 'white metal lantern' or 'jumbo red bag'), or select a Customer ID "
    "to include recommendation engine suggestions."
)

EXAMPLE_QUESTIONS: tuple[str, ...] = (
    "white metal lantern",
    "red retrospot jumbo bag",
    "heart t-light holder",
    "regency cakestand",
)


def create_shopping_assistant(
    use_semantic: bool = False,
    enable_llm: bool = ENABLE_FLAN_T5,
    catalog_path: Path | str = PROCESSED_DATA_DIR / "products.csv",
    hybrid_model_path: Path | str = MODELS_DIR / "hybrid_recommender.joblib",
) -> ShoppingAssistant:
    """Instantiate ProductRetriever and ShoppingAssistant without eager LLM downloads."""
    retriever = ProductRetriever(catalog_path=catalog_path, use_semantic=use_semantic)
    return ShoppingAssistant(
        retriever=retriever,
        hybrid_model_path=hybrid_model_path,
        enable_llm=enable_llm,
    )


def init_chat_state(state: MutableMapping[str, Any]) -> list[dict[str, Any]]:
    """Initialize session chat history with a welcome message if absent."""
    if "assistant_messages" not in state or not isinstance(state["assistant_messages"], list):
        state["assistant_messages"] = [
            {
                "role": "assistant",
                "content": WELCOME_MESSAGE,
                "retrieved_products": [],
                "recommended_products": [],
                "retrieval_method": None,
                "response_source": None,
                "recommendation_type": None,
            }
        ]
    return state["assistant_messages"]


def clear_chat_state(state: MutableMapping[str, Any]) -> list[dict[str, Any]]:
    """Reset session chat history back to the initial welcome message."""
    state.pop("assistant_messages", None)
    return init_chat_state(state)


def classify_recommendation_type(
    recommended_products: list[dict[str, Any]],
    customer_id: str | None,
) -> str:
    """Distinguish genuine personalized recommendations from cold-start fallbacks."""
    if not recommended_products:
        return "none"
    reasons = [str(item.get("recommendation_reason", "")) for item in recommended_products]
    if any("Cold-start fallback: Popularity" in r for r in reasons):
        return "cold_start_popularity"
    if any("Cold-start fallback: Content similarity" in r for r in reasons):
        return "cold_start_content"
    if customer_id:
        return "personalized"
    return "popularity"


def process_assistant_query(
    assistant: ShoppingAssistant,
    question: str,
    customer_id: str | None = None,
    top_k: int = 5,
) -> dict[str, Any]:
    """Run ShoppingAssistant.ask() and format grounded retrieval/recommendation outputs."""
    clean_cid = customer_id.strip() if isinstance(customer_id, str) and customer_id.strip() else None
    result = assistant.ask(question=question, customer_id=clean_cid, top_k=top_k)

    # Enrich recommended items with historical avg_unit_price from catalog if available
    catalog_df = assistant.retriever.catalog_df
    price_map: dict[str, float] = {}
    if "avg_unit_price" in catalog_df.columns:
        for row in catalog_df[["StockCode", "avg_unit_price"]].itertuples(index=False):
            if pd.notna(row.avg_unit_price) and math.isfinite(float(row.avg_unit_price)):
                price_map[str(row.StockCode)] = round(float(row.avg_unit_price), 2)

    recommended = []
    for item in result.get("recommended_products", []):
        enriched = dict(item)
        code = str(enriched.get("StockCode", ""))
        if "avg_unit_price" not in enriched and code in price_map:
            enriched["avg_unit_price"] = price_map[code]
        recommended.append(enriched)

    llm_used = bool(result.get("llm_used", False))
    response_source = (
        "Local FLAN-T5 (Catalog-Grounded)"
        if llm_used
        else "Template Fallback (Catalog-Grounded)"
    )

    return {
        "answer": result["answer"],
        "retrieved_products": result.get("retrieved_products", []),
        "recommended_products": recommended,
        "retrieval_method": result.get("retrieval_method", "tfidf"),
        "llm_used": llm_used,
        "fallback_used": bool(result.get("fallback_used", not llm_used)),
        "response_source": response_source,
        "recommendation_type": classify_recommendation_type(recommended, clean_cid),
        "customer_id": clean_cid,
    }
