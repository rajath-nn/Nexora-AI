"""AI Shopping Assistant router."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, status

from src.api.dependencies import get_or_create_assistant, get_resources
from src.api.schemas import AssistantChatRequest
from src.ui.assistant_service import (
    CATALOG_DISCLAIMER,
    EXAMPLE_QUESTIONS,
    process_assistant_query,
)
from src.utils.io import sanitize_json_value
from src.utils.product_images import enrich_products_with_images

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/chat")
def assistant_chat(payload: AssistantChatRequest, request: Request) -> dict:
    """Answer a product question grounded in the historical UCI catalog."""
    resources = get_resources(request)
    try:
        assistant = get_or_create_assistant(
            resources,
            use_semantic=payload.use_semantic,
            enable_llm=payload.enable_llm,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initialize shopping assistant.",
        ) from exc

    try:
        reply = process_assistant_query(
            assistant=assistant,
            question=payload.question,
            customer_id=payload.customer_id,
            top_k=payload.top_k,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    mapping = resources.product_image_mapping
    enriched_reply = {
        **reply,
        "retrieved_products": enrich_products_with_images(
            list(reply.get("retrieved_products", [])),
            mapping=mapping,
        ),
        "recommended_products": enrich_products_with_images(
            list(reply.get("recommended_products", [])),
            mapping=mapping,
        ),
    }

    return sanitize_json_value(
        {
            **enriched_reply,
            "catalog_disclaimer": CATALOG_DISCLAIMER,
            "example_questions": list(EXAMPLE_QUESTIONS),
        }
    )
