"""NEXORA AI — Local AI Shopping Assistant Page."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.config import ENABLE_FLAN_T5
from src.ui.assistant_service import (
    CATALOG_DISCLAIMER,
    EXAMPLE_QUESTIONS,
    clear_chat_state,
    create_shopping_assistant,
    init_chat_state,
    process_assistant_query,
)
from src.ui.components import (
    APP_NAME,
    load_customers_data,
    render_error_display,
    render_info_banner,
    render_loading_skeleton,
    render_page_header,
    render_sidebar,
    render_status_badge,
)

st.set_page_config(page_title=f"{APP_NAME} | AI Assistant", layout="wide")


@st.cache_resource(show_spinner="Initializing catalog retriever and assistant...")
def _get_cached_assistant(use_semantic: bool, enable_llm: bool):
    return create_shopping_assistant(use_semantic=use_semantic, enable_llm=enable_llm)


def _render_source_badges(msg: dict) -> None:
    """Render compact source and retrieval attribution badges."""
    source = str(msg.get("response_source") or "")
    if not source:
        return
    retrieval = str(msg.get("retrieval_method") or "tfidf")
    source_tone = "success" if "flan" in source.lower() or "template" in source.lower() else "neutral"
    st.markdown(
        f"{render_status_badge(f'Source: {source}', source_tone)} &nbsp; "
        f"{render_status_badge(f'Retrieval: {retrieval}', 'neutral')}",
        unsafe_allow_html=True,
    )


def _render_product_tables(msg: dict) -> None:
    """Render visually separated Catalog Matches and Personalized/Fallback Recommendations."""
    retrieved = msg.get("retrieved_products") or []
    recommended = msg.get("recommended_products") or []
    rec_type = msg.get("recommendation_type", "none")

    if retrieved:
        with st.container(border=True):
            st.markdown(
                f"**Catalog Matches** &nbsp; {render_status_badge('Direct Query Match', 'neutral')}",
                unsafe_allow_html=True,
            )
            ret_df = pd.DataFrame(retrieved)
            cols = [
                c
                for c in ("StockCode", "Description", "avg_unit_price", "similarity_score")
                if c in ret_df.columns
            ]
            st.dataframe(
                ret_df[cols].rename(
                    columns={
                        "avg_unit_price": "Avg. Historical Price (£)",
                        "similarity_score": "Relevance Score",
                    }
                ),
                width="stretch",
                hide_index=True,
                column_config={
                    "Avg. Historical Price (£)": st.column_config.NumberColumn(
                        "Avg. Historical Price (£)", format="£%.2f"
                    ),
                    "Relevance Score": st.column_config.NumberColumn(
                        "Relevance Score", format="%.4f"
                    ),
                },
            )

    if recommended:
        if rec_type == "personalized":
            rec_heading = f"Personalized Recommendations (Customer {msg.get('customer_id')})"
            rec_badge = render_status_badge("Personalized", "success")
        elif rec_type == "cold_start_popularity":
            rec_heading = "Popularity Fallback Recommendations"
            rec_badge = render_status_badge("Cold-Start Fallback", "warning")
        elif rec_type == "cold_start_content":
            rec_heading = "Content-Similarity Fallback Recommendations"
            rec_badge = render_status_badge("Content Fallback", "warning")
        else:
            rec_heading = "Catalog Recommendations"
            rec_badge = render_status_badge("Catalog", "neutral")

        with st.container(border=True):
            st.markdown(
                f"**{rec_heading}** &nbsp; {rec_badge}",
                unsafe_allow_html=True,
            )
            rec_df = pd.DataFrame(recommended)
            cols = [
                c
                for c in (
                    "StockCode",
                    "Description",
                    "avg_unit_price",
                    "recommendation_score",
                    "recommendation_reason",
                )
                if c in rec_df.columns
            ]
            st.dataframe(
                rec_df[cols].rename(
                    columns={
                        "avg_unit_price": "Avg. Historical Price (£)",
                        "recommendation_score": "Model Score",
                        "recommendation_reason": "Strategy / Reason",
                    }
                ),
                width="stretch",
                hide_index=True,
                column_config={
                    "Avg. Historical Price (£)": st.column_config.NumberColumn(
                        "Avg. Historical Price (£)", format="£%.2f"
                    ),
                    "Model Score": st.column_config.NumberColumn("Model Score", format="%.4f"),
                },
            )


def main() -> None:
    render_sidebar()
    render_page_header(
        "AI Shopping Assistant",
        "Catalog-grounded product discovery powered by TF-IDF retrieval, optional semantic embeddings, and optional local FLAN-T5.",
        badge_text="Catalog-Grounded · Local Inference",
    )

    render_info_banner("Catalog Grounding", CATALOG_DISCLAIMER, tone="primary")

    try:
        customers_df = load_customers_data()
    except FileNotFoundError as exc:
        render_error_display(
            "Customer Catalog Missing",
            str(exc),
            hint="Run `python -m src.data.loader` to generate `data/processed/customers.csv`.",
        )
        return
    except Exception as exc:
        render_error_display("Failed to Load Customer Data", str(exc))
        return

    # Assistant Configuration Bar
    known_ids = customers_df["CustomerID"].astype(str).tolist()
    with st.container(border=True):
        cfg_col1, cfg_col2, cfg_col3, cfg_col4 = st.columns([2.2, 1, 1.2, 1.2], vertical_alignment="bottom")

        with cfg_col1:
            cust_mode = st.selectbox(
                "Personalization Mode",
                options=("Guest / Anonymous", "Select Catalog Customer", "Enter Custom Customer ID"),
                index=0,
            )
            selected_cid: str | None = None
            if cust_mode == "Select Catalog Customer":
                selected_cid = st.selectbox("Customer ID", options=known_ids, index=0)
            elif cust_mode == "Enter Custom Customer ID":
                selected_cid = st.text_input("Custom Customer ID", value="NEW_CUST_001")

        with cfg_col2:
            top_k = st.selectbox("Top-K Results", options=[3, 5, 10], index=1)

        with cfg_col3:
            use_semantic = st.checkbox(
                "Semantic Search",
                value=False,
                help="Optional lazy-loaded SentenceTransformer (all-MiniLM-L6-v2). Falls back to TF-IDF if unavailable.",
            )

        with cfg_col4:
            enable_llm = st.checkbox(
                "Local FLAN-T5",
                value=ENABLE_FLAN_T5,
                help="Optional lazy-loaded google/flan-t5-small. Falls back to grounded template if disabled or unavailable.",
            )
            if st.button("Clear Chat", use_container_width=True):
                clear_chat_state(st.session_state)
                st.rerun()

    try:
        assistant = _get_cached_assistant(use_semantic=use_semantic, enable_llm=enable_llm)
    except FileNotFoundError as exc:
        render_error_display(
            "Product Catalog Missing",
            str(exc),
            hint="Run `python -m src.data.loader` to generate `data/processed/products.csv`.",
        )
        return
    except Exception as exc:
        render_error_display("Failed to Initialize Shopping Assistant", str(exc))
        return

    messages = init_chat_state(st.session_state)

    def _queue_example(q: str) -> None:
        st.session_state["assistant_pending_example"] = q

    selected_example: str | None = st.session_state.pop("assistant_pending_example", None)

    # Compact example prompt chips before first user message
    if len(messages) == 1 and not selected_example:
        with st.container(border=True):
            st.caption("Suggested catalog queries")
            ex_cols = st.columns(len(EXAMPLE_QUESTIONS))
            for idx, example in enumerate(EXAMPLE_QUESTIONS):
                ex_cols[idx].button(
                    example,
                    key=f"ex_q_{idx}",
                    use_container_width=True,
                    on_click=_queue_example,
                    args=(example,),
                )

    # Render conversation history
    for msg in messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and msg.get("response_source"):
                _render_source_badges(msg)
                _render_product_tables(msg)

    user_prompt = st.chat_input("Ask about products in the catalog (e.g., 'white metal lantern')...")
    active_query = selected_example or user_prompt

    if active_query:
        clean_query = active_query.strip()
        if not clean_query:
            st.warning("Please enter a non-empty product question.")
            return

        messages.append({"role": "user", "content": clean_query})
        with st.chat_message("user"):
            st.markdown(clean_query)

        with st.chat_message("assistant"):
            skeleton_slot = st.empty()
            with skeleton_slot.container():
                render_loading_skeleton(64)
            with st.spinner("Searching catalog and preparing grounded response..."):
                try:
                    reply = process_assistant_query(
                        assistant=assistant,
                        question=clean_query,
                        customer_id=selected_cid,
                        top_k=int(top_k),
                    )
                except Exception as exc:
                    skeleton_slot.empty()
                    render_error_display("Assistant Error", str(exc))
                    return
            skeleton_slot.empty()

            st.markdown(reply["answer"])
            _render_source_badges(reply)
            _render_product_tables(reply)

        messages.append(
            {
                "role": "assistant",
                "content": reply["answer"],
                "retrieved_products": reply["retrieved_products"],
                "recommended_products": reply["recommended_products"],
                "retrieval_method": reply["retrieval_method"],
                "response_source": reply["response_source"],
                "recommendation_type": reply["recommendation_type"],
                "customer_id": reply["customer_id"],
            }
        )


if __name__ == "__main__":
    main()
