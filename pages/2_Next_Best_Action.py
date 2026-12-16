"""NEXORA AI — Next-Best-Action Prediction Page."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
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
from src.ui.next_action_service import (
    SCENARIO_PRESETS,
    load_nba_evaluation_summary,
    load_nba_model,
    run_nba_prediction,
)
from src.ui.styles import CHART_COLORS, PALETTE

st.set_page_config(page_title=f"{APP_NAME} | Next-Best-Action", layout="wide")


@st.cache_resource(show_spinner="Loading Next-Best-Action Random Forest model...")
def _get_cached_nba_model():
    return load_nba_model()


@st.cache_data(show_spinner=False)
def _get_cached_nba_eval():
    return load_nba_evaluation_summary()


def main() -> None:
    render_sidebar()
    render_page_header(
        "Next-Best-Action Predictor",
        "Estimate likely next customer session actions using the RandomForestClassifier trained on synthetic sessions.",
        badge_text="Synthetic Session Model",
    )

    try:
        model_bundle = _get_cached_nba_model()
        eval_summary = _get_cached_nba_eval()
    except FileNotFoundError as exc:
        render_error_display(
            "Next-Best-Action Model Artifact Missing",
            str(exc),
            hint="Run `python -m src.models.next_action` to train and save `models/next_action_rf.joblib`.",
        )
        return
    except Exception as exc:
        render_error_display("Failed to Load Next-Best-Action Model", str(exc))
        return

    # Synthetic-data disclosure
    if eval_summary and eval_summary.get("metrics"):
        m = eval_summary["metrics"]
        maj = eval_summary.get("majority_baseline")
        maj_str = f"{maj:.4f}" if maj is not None else "N/A"
        render_info_banner(
            "Synthetic Training Disclosure",
            (
                "Trained exclusively on simulated sessions (synthetic_sessions.csv, is_synthetic=True), "
                f"not observed UCI browsing logs. Offline synthetic test metrics (300 sessions): "
                f"Accuracy = {m.get('accuracy', 0.0):.4f}, Macro F1 = {m.get('f1_macro', 0.0):.4f}, "
                f"Majority-class baseline = {maj_str}."
            ),
            tone="warning",
        )
    else:
        render_info_banner(
            "Synthetic Training Disclosure",
            "Trained exclusively on simulated sessions (is_synthetic=True), not real customer browsing behavior.",
            tone="warning",
        )

    # Scenario Preset Selector & Grouped Feature Inputs
    render_section_heading(
        "Session Context Inputs",
        caption="Select a scenario preset or adjust the grouped session features below.",
    )

    with st.container(border=True):
        top_left, top_right = st.columns([3, 1], vertical_alignment="bottom")
        with top_left:
            preset_name = st.selectbox(
                "Example Session Preset",
                options=list(SCENARIO_PRESETS.keys()),
                index=0,
                help="Populates all 8 model input fields below without bypassing model inference.",
            )
        defaults = SCENARIO_PRESETS[preset_name]
        if st.session_state.get("nba_last_preset") != preset_name:
            for feat_name, feat_val in defaults.items():
                st.session_state[f"nba_input_{feat_name}"] = feat_val
            st.session_state["nba_last_preset"] = preset_name

        with top_right:
            predict_clicked = st.button(
                "Predict Next Best Action",
                type="primary",
                use_container_width=True,
            )

        st.divider()

        g_col1, g_col2, g_col3 = st.columns(3)
        with g_col1:
            st.markdown("**Session Engagement**")
            step_index = st.number_input(
                "Current Session Step (`step_index`)",
                min_value=1,
                max_value=50,
                step=1,
                key="nba_input_step_index",
            )
            view_count = st.number_input(
                "Product Views (`view_count`)",
                min_value=0,
                max_value=100,
                step=1,
                key="nba_input_view_count",
            )
            dwell_seconds = st.number_input(
                "Dwell Time in Seconds (`dwell_seconds`)",
                min_value=0.0,
                max_value=3600.0,
                step=5.0,
                key="nba_input_dwell_seconds",
            )

        with g_col2:
            st.markdown("**Cart & Pricing Context**")
            cart_count = st.number_input(
                "Cart Interactions (`cart_count`)",
                min_value=0,
                max_value=50,
                step=1,
                key="nba_input_cart_count",
            )
            cart_size = st.number_input(
                "Current Cart Size (`cart_size`)",
                min_value=0,
                max_value=50,
                step=1,
                key="nba_input_cart_size",
            )
            price_ratio = st.number_input(
                "Price Ratio (`price_ratio`)",
                min_value=0.01,
                max_value=20.0,
                step=0.05,
                key="nba_input_price_ratio",
                help="Product average unit price divided by customer average order value.",
            )

        with g_col3:
            st.markdown("**Customer History & Duration**")
            previous_purchase_count = st.number_input(
                "Previous Purchases (`previous_purchase_count`)",
                min_value=0,
                max_value=500,
                step=1,
                key="nba_input_previous_purchase_count",
            )
            session_duration = st.number_input(
                "Session Duration in Seconds (`session_duration`)",
                min_value=0.0,
                max_value=14400.0,
                step=10.0,
                key="nba_input_session_duration",
            )

    features = {
        "step_index": int(step_index),
        "view_count": int(view_count),
        "cart_count": int(cart_count),
        "previous_purchase_count": int(previous_purchase_count),
        "dwell_seconds": float(dwell_seconds),
        "cart_size": int(cart_size),
        "price_ratio": float(price_ratio),
        "session_duration": float(session_duration),
    }

    if not predict_clicked:
        render_empty_state(
            "Ready for Inference",
            "Select a preset or adjust session context inputs above, then click Predict Next Best Action.",
        )
        return

    with st.spinner("Running Random Forest inference..."):
        try:
            prediction = run_nba_prediction(features, model_bundle=model_bundle)
        except Exception as exc:
            render_error_display("Prediction Failed", str(exc))
            return

    render_section_heading(
        "Prediction Results",
        caption=prediction.get("probabilistic_disclaimer", ""),
    )

    model_info = prediction.get("model_info", {})
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card(
            "Predicted Next Action",
            str(prediction["predicted_action"]),
            accent=PALETTE["primary"],
        )
    with k2:
        render_kpi_card(
            "Model Confidence",
            f"{prediction['confidence']:.1%}",
            help_text="Highest class probability from RandomForestClassifier",
            accent=CHART_COLORS[1],
        )
    with k3:
        render_kpi_card(
            "Model Type",
            str(model_info.get("model_type", "RandomForestClassifier")),
            help_text=f"Trees: {model_info.get('n_estimators', 'N/A')}",
            accent=PALETTE["success"],
        )
    with k4:
        render_kpi_card(
            "Training Scope",
            "Synthetic Sessions",
            help_text="Modest offline accuracy on simulated data",
            accent=PALETTE["warning"],
        )

    st.write("")
    chart_col, info_col = st.columns([3, 2])

    with chart_col:
        prob_df: pd.DataFrame = prediction["probabilities_df"]
        if prob_df.empty:
            render_empty_state("No Probabilities", "Class probabilities were not returned.")
        else:
            fig = px.bar(
                prob_df.sort_values("probability", ascending=True),
                x="probability",
                y="action",
                orientation="h",
                title="Predicted Action Probability Distribution",
                labels={"probability": "Probability", "action": ""},
                color_discrete_sequence=[PALETTE["primary"]],
                text="probability",
            )
            fig.update_traces(texttemplate="%{x:.1%}", textposition="outside")
            fig.update_layout(bargap=0.3, showlegend=False)
            fig.update_xaxes(range=[0, 1.12], tickformat=".0%")
            apply_plotly_theme(fig, height=340)
            st.plotly_chart(fig, width="stretch")

    with info_col:
        with st.container(border=True):
            st.markdown(
                f"{render_status_badge('Suggested Intervention', 'success')}",
                unsafe_allow_html=True,
            )
            st.markdown(f"**{prediction['recommended_intervention']}**")
            st.divider()
            st.markdown("**Model Interpretation**")
            st.write(
                f"Given the entered session context, the classifier estimates "
                f"**{prediction['predicted_action']}** as the most likely next step "
                f"({prediction['confidence']:.1%} estimated probability). This is a "
                "probabilistic estimate learned from simulated sessions, not a guaranteed outcome."
            )
            with st.expander("Session Context & Model Metadata"):
                st.json(
                    {
                        "input_features": prediction["input_features"],
                        "model_info": model_info,
                    }
                )


if __name__ == "__main__":
    main()
