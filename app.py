"""NEXORA AI — Executive Overview Dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.ui.components import (
    APP_NAME,
    apply_plotly_theme,
    load_customers_data,
    load_products_data,
    load_recommendation_report,
    load_transactions_data,
    render_empty_state,
    render_error_display,
    render_kpi_card,
    render_page_header,
    render_section_heading,
    render_sidebar,
)
from src.ui.styles import CHART_COLORS, PALETTE

st.set_page_config(
    page_title=f"{APP_NAME} | Executive Overview",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    render_sidebar()
    render_page_header(
        title="Executive Overview",
        subtitle="Historical UCI Online Retail commerce metrics and offline recommendation model benchmarks.",
        badge_text="UCI Online Retail · Real Records",
    )

    try:
        transactions_df = load_transactions_data()
        products_df = load_products_data()
        customers_df = load_customers_data()
        eval_report = load_recommendation_report()
    except FileNotFoundError as exc:
        render_error_display(
            "Missing Processed Data or Evaluation Report",
            str(exc),
            hint=(
                "Run `python -m src.data.loader` and `python -m src.models.evaluation` "
                "to generate the processed datasets and evaluation report."
            ),
        )
        return
    except Exception as exc:
        render_error_display("Failed to Load Dashboard Data", str(exc))
        return

    eval_results = eval_report.get("results", [])
    eval_cfg = eval_report.get("evaluation_config", {})
    split_info = eval_report.get("split_info", {})
    best_model = (
        max(eval_results, key=lambda r: r.get("ndcg_at_k", 0.0))
        if eval_results
        else None
    )

    date_min = str(split_info.get("train_date_min", ""))[:10]
    date_max = str(split_info.get("test_date_max", ""))[:10]
    date_range_label = f"{date_min} to {date_max}" if date_min and date_max else "Historical window"

    # Row 1: Historical UCI Dataset Scale
    render_section_heading(
        "Dataset Scale & Transaction Volume",
        caption=f"Cleaned historical purchase records ({date_range_label}).",
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_kpi_card(
            "Total Unique Customers",
            f"{len(customers_df):,}",
            help_text="Distinct CustomerIDs in cleaned UCI dataset",
            accent=PALETTE["primary"],
        )
    with col2:
        render_kpi_card(
            "Total Products",
            f"{len(products_df):,}",
            help_text="Distinct StockCodes in product catalog",
            accent=CHART_COLORS[1],
        )
    with col3:
        render_kpi_card(
            "Clean Transactions",
            f"{len(transactions_df):,}",
            help_text="Valid non-cancelled line items",
            accent=PALETTE["success"],
        )
    with col4:
        render_kpi_card(
            "Total Invoices",
            f"{transactions_df['InvoiceNo'].nunique():,}",
            help_text="Unique completed purchase invoices",
            accent=PALETTE["warning"],
        )

    # Row 2: Recommendation Model Benchmark
    if best_model is not None:
        k_val = int(best_model.get("k", 10))
        eval_custs = int(eval_cfg.get("evaluated_customers", best_model.get("evaluated_customers", 0)))
        render_section_heading(
            "Recommendation Model Benchmark",
            caption=f"Chronological holdout evaluation across {eval_custs:,} test customers with novel purchases.",
        )
        m_col1, m_col2, m_col3, m_col4 = st.columns(4)
        with m_col1:
            render_kpi_card(
                "Top Recommendation Model",
                str(best_model["model"]),
                help_text=f"Highest NDCG@{k_val} on chronological split",
                accent=PALETTE["primary"],
            )
        with m_col2:
            render_kpi_card(
                f"Precision@{k_val}",
                f"{best_model['precision_at_k']:.4f}",
                help_text="Share of top-K items purchased in test window",
                accent=CHART_COLORS[1],
            )
        with m_col3:
            render_kpi_card(
                f"Recall@{k_val}",
                f"{best_model['recall_at_k']:.4f}",
                help_text="Share of novel test items retrieved in top-K",
                accent=PALETTE["success"],
            )
        with m_col4:
            render_kpi_card(
                f"NDCG@{k_val}",
                f"{best_model['ndcg_at_k']:.4f}",
                help_text="Rank-aware gain on held-out test purchases",
                accent=PALETTE["warning"],
            )

    # Row 3 & 4: Balanced 2x2 Analytics Grid
    render_section_heading(
        "Catalog, Geographic & Model Analytics",
        caption="Computed directly from cleaned UCI Online Retail records and offline evaluation outputs.",
    )
    chart_left, chart_right = st.columns(2)

    with chart_left:
        if transactions_df.empty:
            render_empty_state("No Transactions Available", "transactions_clean.csv contains no rows.")
        else:
            monthly = (
                transactions_df.assign(
                    Month=pd.to_datetime(transactions_df["InvoiceDate"]).dt.to_period("M").dt.to_timestamp()
                )
                .groupby("Month", as_index=False)
                .agg(Transactions=("InvoiceNo", "count"), Invoices=("InvoiceNo", "nunique"))
                .sort_values("Month")
            )
            fig_time = go.Figure(
                go.Scatter(
                    x=monthly["Month"],
                    y=monthly["Transactions"],
                    mode="lines+markers",
                    name="Transactions",
                    line=dict(color=PALETTE["primary"], width=2.4),
                    marker=dict(size=5, color=PALETTE["primary"]),
                    fill="tozeroy",
                    fillcolor="rgba(79, 70, 229, 0.09)",
                    hovertemplate="%{x|%b %Y}<br>Line items: %{y:,}<extra></extra>",
                )
            )
            fig_time.update_layout(
                title="Monthly Clean Transactions Over Time",
                xaxis_title="Month",
                yaxis_title="Transaction Line Items",
                hovermode="x unified",
                showlegend=False,
            )
            apply_plotly_theme(fig_time, height=380)
            st.plotly_chart(fig_time, width="stretch")

    with chart_right:
        if products_df.empty:
            render_empty_state("No Product Catalog Data", "products.csv contains no rows.")
        else:
            top_products = (
                products_df.nlargest(10, "total_quantity_sold")
                .sort_values("total_quantity_sold", ascending=True)
                .copy()
            )
            top_products["Label"] = (
                top_products["Description"].astype(str).str.slice(0, 30)
                + " ("
                + top_products["StockCode"].astype(str)
                + ")"
            )
            fig_top = px.bar(
                top_products,
                x="total_quantity_sold",
                y="Label",
                orientation="h",
                title="Top 10 Products by Historical Quantity Sold",
                labels={"total_quantity_sold": "Quantity Sold", "Label": ""},
                color_discrete_sequence=[PALETTE["primary"]],
            )
            fig_top.update_layout(bargap=0.28, showlegend=False)
            apply_plotly_theme(fig_top, height=380)
            st.plotly_chart(fig_top, width="stretch")

    chart_b_left, chart_b_right = st.columns(2)

    with chart_b_left:
        if customers_df.empty or "country" not in customers_df.columns:
            render_empty_state("No Geographic Data", "Customer country distribution is unavailable.")
        else:
            country_counts = (
                customers_df["country"]
                .value_counts()
                .head(10)
                .rename_axis("Country")
                .reset_index(name="Customers")
                .sort_values("Customers", ascending=True)
            )
            fig_country = px.bar(
                country_counts,
                x="Customers",
                y="Country",
                orientation="h",
                title="Top 10 Countries by Unique Customers",
                labels={"Customers": "Unique Customers", "Country": ""},
                color_discrete_sequence=[CHART_COLORS[1]],
            )
            fig_country.update_layout(bargap=0.28, showlegend=False)
            apply_plotly_theme(fig_country, height=380)
            st.plotly_chart(fig_country, width="stretch")

    with chart_b_right:
        if not eval_results:
            render_empty_state(
                "No Offline Evaluation Results",
                "Run `python -m src.models.evaluation` to populate recommendation model comparisons.",
            )
        else:
            eval_df = pd.DataFrame(eval_results)
            fig_eval = go.Figure()
            metric_specs = [
                ("precision_at_k", "Precision@10", CHART_COLORS[0]),
                ("recall_at_k", "Recall@10", CHART_COLORS[1]),
                ("ndcg_at_k", "NDCG@10", CHART_COLORS[2]),
            ]
            for col_name, label, color in metric_specs:
                fig_eval.add_trace(
                    go.Bar(
                        name=label,
                        x=eval_df["model"],
                        y=eval_df[col_name],
                        marker_color=color,
                    )
                )
            fig_eval.update_layout(
                barmode="group",
                bargap=0.24,
                title="Offline Recommendation Model Comparison",
                xaxis_title="Model",
                yaxis_title="Score",
            )
            apply_plotly_theme(fig_eval, height=380)
            st.plotly_chart(fig_eval, width="stretch")


if __name__ == "__main__":
    main()
