"""NEXORA AI — A/B Testing & Experimentation Dashboard Page."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.config import VALID_AB_OUTCOME_TYPES
from src.ui.ab_testing_service import (
    assign_variant_for_customer,
    create_new_experiment,
    get_experiment_metrics,
    get_overview_stats,
    list_experiments,
    log_demo_ab_event,
)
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
from src.ui.styles import CHART_COLORS, PALETTE

st.set_page_config(page_title=f"{APP_NAME} | A/B Testing", layout="wide")

_FLASH_CREATE_KEY = "ab_flash_create_msg"
_FLASH_ASSIGN_KEY = "ab_flash_assign_msg"
_FLASH_LOG_KEY = "ab_flash_log_msg"


def main() -> None:
    render_sidebar()
    render_page_header(
        "A/B Testing & Experimentation",
        "SQLite-persisted sticky variant assignments, funnel tracking, and two-proportion significance tests.",
        badge_text="Persistent SQLite Experiments",
    )

    render_info_banner(
        "Data Integrity Disclosure",
        (
            "Events logged through the demonstration controls below are marked is_synthetic=True by default "
            "and do not represent real customer behavior. Statistical significance requires at least 30 exposed "
            "customers per variant and measures logged events rather than proven real-world lift."
        ),
        tone="warning",
    )

    # A. Experiment Overview
    try:
        overview = get_overview_stats()
        experiments = list_experiments()
    except Exception as exc:
        render_error_display("Failed to Query A/B Testing Database", str(exc))
        return

    render_section_heading(
        "Experiment Overview",
        caption="Live counts queried directly from SQLite (`experiments`, `ab_assignments`, `events`).",
    )
    o1, o2, o3, o4 = st.columns(4)
    with o1:
        render_kpi_card("Total Experiments", f"{overview['total_experiments']:,}", accent=PALETTE["primary"])
    with o2:
        render_kpi_card("Active Experiments", f"{overview['active_experiments']:,}", accent=PALETTE["success"])
    with o3:
        render_kpi_card("Assigned Customers", f"{overview['total_assignments']:,}", accent=CHART_COLORS[1])
    with o4:
        render_kpi_card(
            "Recorded A/B Events",
            f"{overview['total_ab_events']:,}",
            help_text=f"Synthetic: {overview['synthetic_ab_events']:,} | Real: {overview['real_ab_events']:,}",
            accent=PALETTE["warning"],
        )

    # B. Create Experiment & C. Customer Assignment
    st.write("")
    col_create, col_assign = st.columns(2)

    with col_create:
        render_section_heading(
            "Create Experiment",
            caption="Uses deterministic 50/50 SHA-256 hash bucketing for Control vs. Treatment.",
        )
        with st.container(border=True):
            with st.form("create_exp_form", clear_on_submit=False):
                exp_name_input = st.text_input("Experiment Name", placeholder="e.g., hybrid_vs_popularity_v1")
                exp_desc_input = st.text_input(
                    "Description",
                    value="Control (Popularity Baseline) vs Treatment (Hybrid Recommender)",
                )
                v_col1, v_col2 = st.columns(2)
                control_label = v_col1.text_input("Control Variant", value="control")
                treatment_label = v_col2.text_input("Treatment Variant", value="treatment")
                submitted_create = st.form_submit_button(
                    "Create & Activate Experiment",
                    type="primary",
                    use_container_width=True,
                )

            if _FLASH_CREATE_KEY in st.session_state:
                st.success(st.session_state.pop(_FLASH_CREATE_KEY))

            if submitted_create:
                try:
                    created = create_new_experiment(
                        experiment_name=exp_name_input,
                        description=exp_desc_input,
                        variants=(control_label, treatment_label),
                    )
                    st.session_state[_FLASH_CREATE_KEY] = (
                        f"Experiment `{created['experiment_name']}` created ({created['variants']})."
                    )
                    st.rerun()
                except Exception as exc:
                    render_error_display("Could Not Create Experiment", str(exc))

    with col_assign:
        render_section_heading(
            "Customer Variant Assignment",
            caption="Sticky assignment: the same customer always receives the same variant per experiment.",
        )
        if not experiments:
            render_empty_state("No Experiments Yet", "Create an experiment on the left to assign customers.")
        else:
            exp_names = [e["experiment_name"] for e in experiments]
            with st.container(border=True):
                with st.form("assign_variant_form"):
                    assign_exp = st.selectbox("Experiment", options=exp_names, key="assign_exp_sel")
                    assign_cid = st.text_input("Customer ID", value="SYN_CUST_0001")
                    selected_exp_obj = next(e for e in experiments if e["experiment_name"] == assign_exp)
                    force_choice = st.selectbox(
                        "Assignment Mode",
                        options=["Deterministic Hash (Recommended)"] + selected_exp_obj["variants"],
                    )
                    submitted_assign = st.form_submit_button(
                        "Assign / Lookup Variant",
                        type="primary",
                        use_container_width=True,
                    )

                if _FLASH_ASSIGN_KEY in st.session_state:
                    st.success(st.session_state.pop(_FLASH_ASSIGN_KEY))

                if submitted_assign:
                    forced = None if force_choice.startswith("Deterministic") else force_choice
                    try:
                        res = assign_variant_for_customer(
                            experiment_name=assign_exp,
                            customer_id=assign_cid,
                            forced_variant=forced,
                        )
                        status_tag = "Existing Sticky Assignment" if res["was_existing"] else "New Assignment Created"
                        st.session_state[_FLASH_ASSIGN_KEY] = (
                            f"**{status_tag}** — Customer `{res['customer_id']}` -> "
                            f"Variant: `{res['variant']}` (at `{res['assigned_at']}`)"
                        )
                        st.rerun()
                    except Exception as exc:
                        render_error_display("Assignment Failed", str(exc))

    # D. Controlled Event Logging
    if not experiments:
        return

    exp_names = [e["experiment_name"] for e in experiments]
    render_section_heading(
        "Demonstration Funnel Event Logging",
        caption="Requires prior variant assignment and an impression before clicks, cart additions, or purchases.",
    )
    with st.container(border=True):
        with st.form("log_event_form"):
            e_col1, e_col2, e_col3, e_col4 = st.columns(4)
            with e_col1:
                log_exp = st.selectbox("Experiment", options=exp_names, key="log_exp_sel")
                log_cid = st.text_input("Assigned Customer ID", value="SYN_CUST_0001")
            with e_col2:
                log_etype = st.selectbox("Event Type", options=VALID_AB_OUTCOME_TYPES)
                log_revenue = st.number_input("Purchase Revenue (£)", min_value=0.0, value=0.0, step=1.0)
            with e_col3:
                log_session = st.text_input("Session ID (Optional)", value="SYNTH_DEMO_001")
                log_stock = st.text_input("StockCode (Optional)", value="85123A")
            with e_col4:
                log_is_synth = st.checkbox(
                    "Mark as Synthetic Demo Event",
                    value=True,
                    help="Keep checked for simulated/demonstration events so real telemetry stays separate.",
                )
                st.write("")
                submitted_log = st.form_submit_button(
                    "Log Event to SQLite",
                    type="primary",
                    use_container_width=True,
                )

        if _FLASH_LOG_KEY in st.session_state:
            st.success(st.session_state.pop(_FLASH_LOG_KEY))

        if submitted_log:
            try:
                logged = log_demo_ab_event(
                    experiment_name=log_exp,
                    customer_id=log_cid,
                    event_type=log_etype,
                    is_synthetic=log_is_synth,
                    session_id=log_session,
                    stock_code=log_stock,
                    revenue=float(log_revenue),
                )
                st.session_state[_FLASH_LOG_KEY] = (
                    f"Logged `{logged['event_type']}` for `{logged['customer_id']}` "
                    f"(variant `{logged['variant']}`, `is_synthetic={logged['is_synthetic']}`)."
                )
                st.rerun()
            except Exception as exc:
                render_error_display("Event Logging Rejected", str(exc))

    # E. Experiment Performance & F. Visualizations
    render_section_heading(
        "Experiment Performance & Statistical Analysis",
        caption="All funnel rates use unique exposed customers as the denominator.",
    )

    with st.container(border=True):
        f_col1, f_col2 = st.columns([2, 2.4])
        with f_col1:
            selected_eval_exp = st.selectbox("Inspect Experiment", options=exp_names, key="eval_exp_sel")
        with f_col2:
            scope_label = st.radio(
                "Event Scope Filter",
                options=(
                    "Synthetic Demo Events (is_synthetic=True)",
                    "Real Events (is_synthetic=False)",
                    "All Logged Events",
                ),
                horizontal=True,
            )

        scope_map = {
            "Synthetic Demo Events (is_synthetic=True)": True,
            "Real Events (is_synthetic=False)": False,
            "All Logged Events": None,
        }
        scope_flag = scope_map[scope_label]
        scope_badge = (
            render_status_badge("Synthetic Telemetry", "warning")
            if scope_flag is True
            else render_status_badge("Real Telemetry", "success")
            if scope_flag is False
            else render_status_badge("Combined Scope", "neutral")
        )
        st.markdown(f"Active Telemetry Scope: {scope_badge}", unsafe_allow_html=True)

    try:
        metrics_res = get_experiment_metrics(selected_eval_exp, is_synthetic=scope_flag)
    except Exception as exc:
        render_error_display("Failed to Compute Experiment Metrics", str(exc))
        return

    variants_df: pd.DataFrame = metrics_res["variants_df"]
    comparison: dict = metrics_res.get("comparison", {})

    if variants_df.empty or variants_df["impressions"].sum() == 0:
        render_empty_state(
            "No Logged Impressions in Selected Scope",
            f"No A/B impression events found for `{selected_eval_exp}` under `{scope_label}`.",
        )
        return

    for warn in comparison.get("warnings", []):
        st.warning(warn)

    # Comparison KPI Row
    if comparison:
        stat = comparison.get("statistical_test", {})
        p_val = stat.get("p_value")
        rel_uplift = comparison.get("relative_uplift")
        ci_low = stat.get("ci_95_low")
        ci_high = stat.get("ci_95_high")

        is_sig = (
            p_val is not None
            and p_val < 0.05
            and not comparison.get("sample_size_warning", True)
        )

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card(
                "Control Conv. Rate",
                f"{comparison['control_conversion_rate']:.2%}",
                help_text=f"Exposed: {comparison['control_exposed']:,}",
                accent=PALETTE["primary"],
            )
        with k2:
            render_kpi_card(
                "Treatment Conv. Rate",
                f"{comparison['treatment_conversion_rate']:.2%}",
                help_text=f"Exposed: {comparison['treatment_exposed']:,}",
                accent=CHART_COLORS[1],
            )
        with k3:
            uplift_str = f"{rel_uplift:+.2%}" if rel_uplift is not None else "N/A (0% ctrl)"
            render_kpi_card(
                "Relative Uplift",
                uplift_str,
                help_text=f"Abs. diff: {comparison['absolute_conversion_diff']:+.2%}",
                accent=PALETTE["success"],
            )
        with k4:
            p_str = f"{p_val:.4f}" if p_val is not None else "N/A"
            ci_str = (
                f"95% CI: [{ci_low:+.3f}, {ci_high:+.3f}]"
                if ci_low is not None and ci_high is not None
                else "Insufficient data"
            )
            render_kpi_card(
                f"p-value ({stat.get('test_used') or 'N/A'})",
                p_str,
                help_text=f"{'Significant (p<0.05)' if is_sig else 'Not significant / underpowered'} · {ci_str}",
                accent=PALETTE["warning"],
            )

    st.write("")
    st.dataframe(
        variants_df[
            [
                "variant",
                "exposed_customers",
                "impressions",
                "clicks",
                "ctr",
                "add_to_cart_rate",
                "purchase_conversion_rate",
                "total_revenue",
                "revenue_per_exposed_customer",
            ]
        ].rename(
            columns={
                "variant": "Variant",
                "exposed_customers": "Exposed Customers",
                "impressions": "Impressions",
                "clicks": "Clicks",
                "ctr": "CTR",
                "add_to_cart_rate": "Add-to-Cart Rate",
                "purchase_conversion_rate": "Purchase Conv. Rate",
                "total_revenue": "Total Revenue (£)",
                "revenue_per_exposed_customer": "Rev / Exposed (£)",
            }
        ),
        width="stretch",
        hide_index=True,
        column_config={
            "CTR": st.column_config.NumberColumn("CTR", format="%.2%"),
            "Add-to-Cart Rate": st.column_config.NumberColumn("Add-to-Cart Rate", format="%.2%"),
            "Purchase Conv. Rate": st.column_config.NumberColumn("Purchase Conv. Rate", format="%.2%"),
            "Total Revenue (£)": st.column_config.NumberColumn("Total Revenue (£)", format="£%.2f"),
            "Rev / Exposed (£)": st.column_config.NumberColumn("Rev / Exposed (£)", format="£%.2f"),
        },
    )

    # Visualizations
    c1, c2 = st.columns(2)
    with c1:
        funnel_df = metrics_res["funnel_df"]
        fig_funnel = px.bar(
            funnel_df,
            x="stage",
            y="unique_customers",
            color="variant",
            barmode="group",
            title="Conversion Funnel (Unique Customers)",
            labels={"stage": "", "unique_customers": "Unique Customers", "variant": "Variant"},
            color_discrete_sequence=CHART_COLORS,
        )
        fig_funnel.update_layout(bargap=0.26)
        apply_plotly_theme(fig_funnel, height=340)
        st.plotly_chart(fig_funnel, width="stretch")

    with c2:
        fig_rates = go.Figure()
        for idx, row in variants_df.iterrows():
            fig_rates.add_trace(
                go.Bar(
                    name=str(row["variant"]),
                    x=["CTR", "Add-to-Cart Rate", "Purchase Conv. Rate"],
                    y=[row["ctr"], row["add_to_cart_rate"], row["purchase_conversion_rate"]],
                    marker_color=CHART_COLORS[idx % len(CHART_COLORS)],
                )
            )
        fig_rates.update_layout(
            barmode="group",
            bargap=0.26,
            title="Funnel Rates Comparison",
            yaxis_title="Rate",
        )
        fig_rates.update_yaxes(tickformat=".1%")
        apply_plotly_theme(fig_rates, height=340)
        st.plotly_chart(fig_rates, width="stretch")

    c3, c4 = st.columns(2)
    with c3:
        if variants_df["total_revenue"].sum() > 0:
            fig_rev = px.bar(
                variants_df,
                x="variant",
                y="revenue_per_exposed_customer",
                color="variant",
                title="Revenue per Exposed Customer (£)",
                labels={"variant": "Variant", "revenue_per_exposed_customer": "£ / Exposed Customer"},
                color_discrete_sequence=CHART_COLORS,
            )
            fig_rev.update_layout(bargap=0.35, showlegend=False)
            apply_plotly_theme(fig_rev, height=320)
            st.plotly_chart(fig_rev, width="stretch")
        else:
            render_empty_state(
                "No Revenue Logged Yet",
                "Log purchase events with revenue > £0 to compare revenue per exposed customer.",
            )

    with c4:
        evt_rows = []
        for _, row in variants_df.iterrows():
            for etype in ("impressions", "clicks", "add_to_carts", "purchases"):
                evt_rows.append({"variant": row["variant"], "event_type": etype, "count": int(row[etype])})
        fig_evts = px.bar(
            pd.DataFrame(evt_rows),
            x="event_type",
            y="count",
            color="variant",
            barmode="group",
            title="Event Counts by Variant",
            labels={"event_type": "", "count": "Event Count", "variant": "Variant"},
            color_discrete_sequence=CHART_COLORS,
        )
        fig_evts.update_layout(bargap=0.26)
        apply_plotly_theme(fig_evts, height=320)
        st.plotly_chart(fig_evts, width="stretch")


if __name__ == "__main__":
    main()
