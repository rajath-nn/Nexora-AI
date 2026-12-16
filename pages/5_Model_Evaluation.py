"""NEXORA AI — Model Evaluation & Diagnostics Page."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.ui.components import (
    APP_NAME,
    apply_plotly_theme,
    render_empty_state,
    render_error_display,
    render_info_banner,
    render_kpi_card,
    render_page_header,
    render_section_heading,
    render_sidebar,
    render_status_badge,
)
from src.ui.model_evaluation_service import load_nba_evaluation, load_rec_evaluation
from src.ui.styles import CHART_COLORS, PALETTE

st.set_page_config(page_title=f"{APP_NAME} | Model Evaluation", layout="wide")


@st.cache_data(show_spinner=False)
def _get_cached_rec_eval():
    return load_rec_evaluation()


@st.cache_data(show_spinner=False)
def _get_cached_nba_eval():
    return load_nba_evaluation()


def main() -> None:
    render_sidebar()
    render_page_header(
        "Model Evaluation & Diagnostics",
        "Offline chronological ranking evaluation (Real UCI) and simulated-session classification diagnostics (Synthetic).",
        badge_text="Strict Real vs. Synthetic Separation",
    )

    # =========================================================================
    # A. Recommendation Model Comparison (Real UCI Transactions)
    # =========================================================================
    st.markdown(
        render_status_badge("Real UCI Transactions", "success"),
        unsafe_allow_html=True,
    )
    render_section_heading(
        "Recommendation Model Comparison (Real UCI Transactions)",
        caption="Evaluated strictly on held-out chronological UCI purchases. Never combined with synthetic session scores.",
    )

    try:
        rec_eval = _get_cached_rec_eval()
    except FileNotFoundError as exc:
        render_error_display(
            "Recommendation Evaluation Report Missing",
            str(exc),
            hint="Run `python -m src.models.evaluation` to generate the evaluation report.",
        )
        rec_eval = None
    except Exception as exc:
        render_error_display("Failed to Load Recommendation Evaluation", str(exc))
        rec_eval = None

    if rec_eval is not None:
        results_df: pd.DataFrame = rec_eval["results_df"]
        best = rec_eval["best_by_metric"]
        eval_cfg = rec_eval["evaluation_config"]
        split_info = rec_eval["split_info"]
        svd_recon = rec_eval.get("svd_reconstruction_metrics")

        k_val = best["ndcg_at_k"]["k"]
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card(
                f"Best Precision@{k_val}",
                f"{best['precision_at_k']['model']} ({best['precision_at_k']['value']:.4f})",
                accent=PALETTE["primary"],
            )
        with k2:
            render_kpi_card(
                f"Best Recall@{k_val}",
                f"{best['recall_at_k']['model']} ({best['recall_at_k']['value']:.4f})",
                accent=CHART_COLORS[1],
            )
        with k3:
            render_kpi_card(
                f"Best NDCG@{k_val}",
                f"{best['ndcg_at_k']['model']} ({best['ndcg_at_k']['value']:.4f})",
                accent=PALETTE["success"],
            )
        with k4:
            render_kpi_card(
                "Evaluated Customers",
                f"{int(eval_cfg.get('evaluated_customers', 0)):,}",
                help_text=f"Excluded (no novel test items): {int(eval_cfg.get('excluded_customers_no_new_items', 0)):,}",
                accent=PALETTE["warning"],
            )

        st.write("")
        chart_col, table_col = st.columns([3, 2])
        with chart_col:
            fig_rec = go.Figure()
            for col_name, label, color in (
                ("precision_at_k", f"Precision@{k_val}", CHART_COLORS[0]),
                ("recall_at_k", f"Recall@{k_val}", CHART_COLORS[1]),
                ("ndcg_at_k", f"NDCG@{k_val}", CHART_COLORS[2]),
            ):
                fig_rec.add_trace(
                    go.Bar(name=label, x=results_df["model"], y=results_df[col_name], marker_color=color)
                )
            fig_rec.update_layout(
                barmode="group",
                bargap=0.24,
                title=f"Offline Recommendation Ranking Metrics (K={k_val})",
                xaxis_title="Model",
                yaxis_title="Score",
            )
            apply_plotly_theme(fig_rec, height=360)
            st.plotly_chart(fig_rec, width="stretch")

        with table_col:
            st.dataframe(
                results_df[
                    ["model", "precision_at_k", "recall_at_k", "ndcg_at_k", "evaluated_customers"]
                ].rename(
                    columns={
                        "model": "Model",
                        "precision_at_k": f"Precision@{k_val}",
                        "recall_at_k": f"Recall@{k_val}",
                        "ndcg_at_k": f"NDCG@{k_val}",
                        "evaluated_customers": "Evaluated Customers",
                    }
                ),
                width="stretch",
                hide_index=True,
                column_config={
                    f"Precision@{k_val}": st.column_config.NumberColumn(
                        f"Precision@{k_val}", format="%.4f"
                    ),
                    f"Recall@{k_val}": st.column_config.NumberColumn(
                        f"Recall@{k_val}", format="%.4f"
                    ),
                    f"NDCG@{k_val}": st.column_config.NumberColumn(
                        f"NDCG@{k_val}", format="%.4f"
                    ),
                    "Evaluated Customers": st.column_config.NumberColumn(
                        "Evaluated Customers", format="%d"
                    ),
                },
            )
            if svd_recon:
                render_info_banner(
                    "TruncatedSVD Reconstruction (Training Only)",
                    (
                        f"MAE = {svd_recon['svd_reconstruction_mae']:.4f}, "
                        f"RMSE = {svd_recon['svd_reconstruction_rmse']:.4f}. "
                        "Measures reconstruction of observed log1p(purchase_frequency) entries, "
                        "not future purchase accuracy."
                    ),
                    tone="primary",
                )

        # B. Recommendation Evaluation Methodology
        render_section_heading("Recommendation Evaluation Methodology")
        with st.container(border=True):
            m_col1, m_col2 = st.columns(2)
            with m_col1:
                st.markdown(
                    f"""
                    - **Chronological Split**: Invoices sorted by `InvoiceDate` with cutoff at `{split_info.get('cutoff_date', 'N/A')}`.
                    - **Whole-Invoice Integrity**: Complete invoices stay in one split (`{split_info.get('train_invoices', 0):,}` train invoices / `{split_info.get('train_rows', 0):,}` rows; `{split_info.get('test_invoices', 0):,}` test invoices / `{split_info.get('test_rows', 0):,}` rows).
                    - **Training-Only Fitting**: Popularity, Item-CF, TruncatedSVD, and TF-IDF vocabularies are fitted strictly on training-period transactions.
                    """
                )
            with m_col2:
                st.markdown(
                    f"""
                    - **Novel-Item Evaluation**: Ground truth is held-out test products *not* previously bought in training (`{eval_cfg.get('excluded_customers_no_new_items', 0):,}` repeat-only test customers excluded).
                    - **Warm vs. Cold-Start**: Evaluates all `{eval_cfg.get('evaluated_customers', 0):,}` eligible test customers; unseen customers fall back to Popularity/Content.
                    - **Business Caveat**: Offline ranking metrics measure historical purchase prediction, not proven live conversion uplift.
                    """
                )

    st.divider()

    # =========================================================================
    # C. Next-Best-Action Evaluation (Synthetic Sessions Only)
    # =========================================================================
    st.markdown(
        render_status_badge("Synthetic Sessions Only", "warning"),
        unsafe_allow_html=True,
    )
    render_section_heading(
        "Next-Best-Action Classification (Synthetic Sessions Only)",
        caption="Evaluated exclusively on simulated sessions (`is_synthetic=True`). Not comparable to real UCI ranking metrics.",
    )

    try:
        nba_eval = _get_cached_nba_eval()
    except FileNotFoundError as exc:
        render_error_display(
            "Next-Best-Action Evaluation Report Missing",
            str(exc),
            hint="Run `python -m src.models.next_action` to generate the evaluation report.",
        )
        nba_eval = None
    except Exception as exc:
        render_error_display("Failed to Load Next-Best-Action Evaluation", str(exc))
        nba_eval = None

    if nba_eval is not None:
        render_info_banner(
            "Synthetic Data Disclosure",
            (
                "The UCI Online Retail dataset has no browsing or cart events. "
                "This RandomForestClassifier was trained and evaluated solely on simulated sessions "
                "(synthetic_sessions.csv, is_synthetic=True) using GroupShuffleSplit by session_id."
            ),
            tone="warning",
        )

        m = nba_eval["metrics"]
        maj = nba_eval.get("majority_baseline")
        nba_split = nba_eval["split_info"]

        n1, n2, n3, n4 = st.columns(4)
        with n1:
            render_kpi_card("Accuracy (Synthetic)", f"{m.get('accuracy', 0.0):.4f}", accent=PALETTE["primary"])
        with n2:
            render_kpi_card(
                "Macro F1",
                f"{m.get('f1_macro', 0.0):.4f}",
                help_text=f"P: {m.get('precision_macro', 0.0):.4f} | R: {m.get('recall_macro', 0.0):.4f}",
                accent=CHART_COLORS[1],
            )
        with n3:
            render_kpi_card(
                "Weighted F1",
                f"{m.get('f1_weighted', 0.0):.4f}",
                help_text=f"P: {m.get('precision_weighted', 0.0):.4f} | R: {m.get('recall_weighted', 0.0):.4f}",
                accent=PALETTE["success"],
            )
        with n4:
            render_kpi_card(
                "Majority-Class Baseline",
                f"{maj:.4f}" if maj is not None else "N/A",
                help_text=f"Train/Test sessions: {nba_split.get('train_sessions', 0):,} / {nba_split.get('test_sessions', 0):,}",
                accent=PALETTE["warning"],
            )

        st.write("")
        cm_col, cls_col = st.columns([3, 2])
        with cm_col:
            cm_df: pd.DataFrame = nba_eval["confusion_matrix_df"]
            if cm_df.empty:
                render_empty_state("No Confusion Matrix", "Confusion matrix data is empty.")
            else:
                fig_cm = px.imshow(
                    cm_df,
                    text_auto=True,
                    labels=dict(x="Predicted Action", y="Actual Action", color="Count"),
                    title=f"Next-Action Confusion Matrix ({nba_split.get('test_sessions', 0):,} Held-Out Synthetic Sessions)",
                    color_continuous_scale=[[0.0, "#F8FAFC"], [0.5, "#A5B4FC"], [1.0, "#4338CA"]],
                )
                apply_plotly_theme(fig_cm, height=380)
                st.plotly_chart(fig_cm, width="stretch")

        with cls_col:
            per_class_df: pd.DataFrame = nba_eval["per_class_df"]
            if not per_class_df.empty:
                st.markdown("**Per-Class Metrics (Simulated Test Split)**")
                st.dataframe(
                    per_class_df.rename(
                        columns={
                            "action": "Action",
                            "precision": "Precision",
                            "recall": "Recall",
                            "f1_score": "F1-Score",
                            "support": "Support",
                        }
                    ),
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "Precision": st.column_config.NumberColumn("Precision", format="%.4f"),
                        "Recall": st.column_config.NumberColumn("Recall", format="%.4f"),
                        "F1-Score": st.column_config.NumberColumn("F1-Score", format="%.4f"),
                        "Support": st.column_config.NumberColumn("Support", format="%d"),
                    },
                )

    # D. Model Limitations & Interpretation
    render_section_heading("Model Limitations & Interpretation")
    if nba_eval is not None and nba_eval.get("majority_baseline") is not None:
        acc_val = float(nba_eval["metrics"].get("accuracy", 0.0))
        maj_val = float(nba_eval["majority_baseline"])
        lift_summary = (
            f"On simulated sessions, the Random Forest achieves `{acc_val:.4f}` accuracy "
            f"vs. a `{maj_val:.4f}` majority-class baseline (`{acc_val - maj_val:+.4f}`), "
            "reflecting high stochasticity in the synthetic session transition policy."
        )
    else:
        lift_summary = (
            "On simulated sessions, the Random Forest reflects the stochasticity "
            "of the synthetic session transition policy."
        )

    with st.container(border=True):
        st.markdown(
            f"""
            - **Modest Next-Action Lift**: {lift_summary}
            - **Different Tasks, Separate Metrics**: Recommendation ranking (`Precision@K`, `Recall@K`, `NDCG@K` on real UCI purchases) and Next-Action multi-class classification (`Accuracy`, `F1`, confusion matrix on synthetic sessions) measure fundamentally different tasks and are never combined into a single score.
            - **Synthetic Browsing Limitations**: Simulated dwell time, cart counts, and transitions demonstrate the Next-Best-Action pipeline architecture without claiming real-world behavioral fidelity.
            - **Cold-Start & Offline vs. Live A/B**: Cold-start users receive popularity or TF-IDF content fallbacks; real-world business impact can only be measured via randomized live A/B experiments, not offline metrics.
            """
        )


if __name__ == "__main__":
    main()
