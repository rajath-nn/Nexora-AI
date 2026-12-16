"""NEXORA AI — Personalized Recommendations Page."""

from __future__ import annotations

import uuid

import pandas as pd
import streamlit as st

from src.ui.components import (
    APP_NAME,
    load_customers_data,
    load_products_data,
    render_empty_state,
    render_error_display,
    render_info_banner,
    render_kpi_card,
    render_page_header,
    render_section_heading,
    render_sidebar,
    render_status_badge,
)
from src.ui.recommendations_service import (
    MODEL_OPTIONS,
    generate_recommendations,
    get_customer_profile,
    load_hybrid_model,
    load_interactions_data,
    log_recommendation_impressions,
)
from src.ui.styles import CHART_COLORS, PALETTE

st.set_page_config(page_title=f"{APP_NAME} | Recommendations", layout="wide")


@st.cache_resource(show_spinner="Loading trained recommendation model...")
def _get_cached_hybrid_model():
    return load_hybrid_model()


@st.cache_data(show_spinner=False)
def _get_cached_interactions() -> pd.DataFrame:
    return load_interactions_data()


def main() -> None:
    render_sidebar()
    render_page_header(
        "Personalized Recommendations",
        "Generate product suggestions using Hybrid, Item-CF, TruncatedSVD, Content-Based, or Popularity models.",
        badge_text="Live Model Inference",
    )

    try:
        customers_df = load_customers_data()
        products_df = load_products_data()
        interactions_df = _get_cached_interactions()
        hybrid_model = _get_cached_hybrid_model()
    except FileNotFoundError as exc:
        render_error_display(
            "Required Data or Model Artifact Missing",
            str(exc),
            hint="Run `python -m src.data.loader` and `python -m src.models.evaluation` first.",
        )
        return
    except Exception as exc:
        render_error_display("Failed to Initialize Recommendations Engine", str(exc))
        return

    # Controls Card
    render_section_heading(
        "Customer & Model Configuration",
        caption="Select an existing UCI customer or test a custom ID to inspect cold-start fallback behavior.",
    )

    known_ids = customers_df["CustomerID"].astype(str).tolist()
    with st.container(border=True):
        ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([2, 2, 1.2])

        with ctrl_col1:
            lookup_mode = st.radio(
                "Customer Input Mode",
                options=("Select from Catalog", "Enter Custom / New ID"),
                horizontal=True,
            )
            if lookup_mode == "Select from Catalog":
                selected_customer = st.selectbox(
                    "Customer ID",
                    options=known_ids,
                    index=0,
                    help="Customers sorted by historical spend in customers.csv",
                )
            else:
                selected_customer = st.text_input(
                    "Custom / New Customer ID",
                    value="NEW_CUST_001",
                    help="Enter any ID (known or unknown) to test cold-start fallback handling.",
                )

        with ctrl_col2:
            selected_model = st.selectbox(
                "Recommendation Model",
                options=MODEL_OPTIONS,
                index=0,
            )
            seed_labels: dict[str, str] = {"None": "None"}
            for row in products_df[["StockCode", "Description"]].head(100).itertuples(index=False):
                code = str(row.StockCode)
                desc = (
                    str(row.Description).strip()
                    if pd.notna(row.Description) and str(row.Description).strip()
                    else "UNKNOWN PRODUCT"
                )
                seed_labels[code] = f"{code} — {desc}"
            seed_choice = st.selectbox(
                "Optional Seed Product (Cold-Start Content Fallback)",
                options=list(seed_labels.keys()),
                format_func=lambda k: seed_labels.get(k, k),
                index=0,
            )
            seed_stock_code = None if seed_choice == "None" else seed_choice

        with ctrl_col3:
            top_n = st.selectbox("Recommendations (N)", options=[5, 10, 15, 20], index=1)
            log_impressions = st.checkbox(
                "Log UI impressions",
                value=False,
                help="Logs interactive demo impressions to SQLite with is_synthetic=True.",
            )
            generate_clicked = st.button(
                "Generate Recommendations",
                type="primary",
                use_container_width=True,
            )

    clean_cid = (selected_customer or "").strip()
    if not clean_cid:
        render_empty_state(
            "Customer ID Required",
            "Enter a valid Customer ID above to view profile metrics and generate recommendations.",
        )
        return

    profile = get_customer_profile(clean_cid, customers_df, hybrid_model)

    # Customer Summary Row
    render_section_heading("Customer Profile Summary")
    p_col1, p_col2, p_col3, p_col4 = st.columns(4)
    cat_summary = profile["catalog_summary"]
    with p_col1:
        render_kpi_card("Customer Status", profile["status_label"], accent=PALETTE["primary"])
    with p_col2:
        orders = f"{int(cat_summary['purchase_count']):,}" if "purchase_count" in cat_summary else "0 (N/A)"
        render_kpi_card("Historical Orders", orders, accent=CHART_COLORS[1])
    with p_col3:
        spend = f"£{float(cat_summary['total_spend']):,.2f}" if "total_spend" in cat_summary else "N/A"
        render_kpi_card("Historical Spend", spend, accent=PALETTE["success"])
    with p_col4:
        country = str(cat_summary["country"]) if "country" in cat_summary else "Unknown"
        render_kpi_card("Country", country, accent=PALETTE["warning"])

    cust_interactions = interactions_df.loc[interactions_df["CustomerID"].astype(str) == clean_cid]
    if not cust_interactions.empty:
        with st.expander(
            f"View Historical Purchases for Customer {clean_cid} ({len(cust_interactions)} products)"
        ):
            merged_hist = cust_interactions.merge(
                products_df[["StockCode", "Description", "avg_unit_price"]],
                on="StockCode",
                how="left",
            ).sort_values("purchase_frequency", ascending=False)
            st.dataframe(
                merged_hist[
                    ["StockCode", "Description", "purchase_frequency", "total_quantity", "total_spend"]
                ].head(25),
                width="stretch",
                hide_index=True,
                column_config={
                    "purchase_frequency": st.column_config.NumberColumn("Orders", format="%d"),
                    "total_quantity": st.column_config.NumberColumn("Quantity", format="%d"),
                    "total_spend": st.column_config.NumberColumn("Total Spend (£)", format="£%.2f"),
                },
            )

    if not generate_clicked:
        render_empty_state(
            "Ready to Generate Recommendations",
            "Choose a customer, ranking model, and top-N count above, then click Generate Recommendations.",
        )
        return

    with st.spinner("Computing recommendations..."):
        try:
            result = generate_recommendations(
                hybrid_model=hybrid_model,
                customer_id=clean_cid,
                model_name=selected_model,
                top_n=int(top_n),
                seed_stock_code=seed_stock_code,
                products_df=products_df,
            )
        except Exception as exc:
            render_error_display("Recommendation Generation Failed", str(exc))
            return

    recs = result["recommendations"]
    if not recs:
        render_empty_state(
            "No Recommendations Available",
            "The selected model could not produce recommendations for this customer.",
        )
        return

    if log_impressions:
        if "rec_ui_session_id" not in st.session_state:
            st.session_state["rec_ui_session_id"] = f"UI_REC_{uuid.uuid4().hex[:12]}"
        try:
            count = log_recommendation_impressions(
                clean_cid,
                selected_model,
                recs,
                session_id=st.session_state["rec_ui_session_id"],
            )
            if count > 0:
                st.toast(f"Logged {count} UI demo impressions (is_synthetic=True).")
            else:
                st.toast("Impressions already logged for this session.")
        except Exception as exc:
            st.warning(f"Could not log impressions to SQLite: {exc}")

    render_section_heading(
        f"Top {len(recs)} Model-Generated Suggestions ({selected_model})",
        caption=(
            "Model-generated product suggestions. Prices and quantities reflect historical "
            "UCI catalog averages rather than live inventory."
        ),
    )

    if result["is_fallback"]:
        render_info_banner(
            "Cold-Start / Non-Personalized Fallback Active",
            str(recs[0]["recommendation_reason"]),
            tone="warning",
        )

    # Top-3 Featured Cards
    featured = recs[:3]
    card_cols = st.columns(len(featured))
    for col, item in zip(card_cols, featured):
        with col:
            with st.container(border=True):
                rank_badge = render_status_badge(f"Rank #{item.get('rank', '-')}", "neutral")
                stock_code = item.get("StockCode", "")
                st.markdown(
                    f"{rank_badge} &nbsp; <code>{stock_code}</code>",
                    unsafe_allow_html=True,
                )
                st.markdown(f"**{item.get('Description', 'Unknown Product')}**")
                st.caption(str(item.get("recommendation_reason", "")))
                m1, m2 = st.columns(2)
                m1.metric("Model Score", f"{float(item.get('recommendation_score', 0.0)):.4f}")
                m2.metric("Avg. Price", f"£{float(item.get('avg_unit_price', 0.0)):.2f}")

    # Full Ranked Table
    rec_df = pd.DataFrame(recs)
    display_cols = [
        col
        for col in (
            "rank",
            "StockCode",
            "Description",
            "recommendation_score",
            "avg_unit_price",
            "total_quantity_sold",
            "order_count",
            "recommendation_reason",
        )
        if col in rec_df.columns
    ]
    rename_map = {
        "rank": "Rank",
        "recommendation_score": "Model Score",
        "avg_unit_price": "Avg. Historical Price (£)",
        "total_quantity_sold": "Historical Qty Sold",
        "order_count": "Historical Orders",
        "recommendation_reason": "Reason / Strategy",
    }
    st.dataframe(
        rec_df[display_cols].rename(columns=rename_map),
        width="stretch",
        hide_index=True,
        column_config={
            "Model Score": st.column_config.NumberColumn("Model Score", format="%.4f"),
            "Avg. Historical Price (£)": st.column_config.NumberColumn(
                "Avg. Historical Price (£)", format="£%.2f"
            ),
            "Historical Qty Sold": st.column_config.NumberColumn("Historical Qty Sold", format="%d"),
            "Historical Orders": st.column_config.NumberColumn("Historical Orders", format="%d"),
        },
    )


if __name__ == "__main__":
    main()
