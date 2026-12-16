"""Reusable Streamlit UI components and cached data loaders for NEXORA AI."""

from __future__ import annotations

from html import escape
import json
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import PROCESSED_DATA_DIR
from src.ui.styles import CHART_COLORS, PALETTE, inject_global_styles
from src.utils.io import load_csv_file, load_json_artifact, load_json_file

APP_NAME = "NEXORA AI"
APP_TAGLINE = "Enterprise Commerce Intelligence Platform"
APP_VERSION = "v1.0.0"

_BRAND_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true">'
    '<path d="M12 2L2 7l10 5 10-5-10-5z"/>'
    '<path d="M2 17l10 5 10-5"/>'
    '<path d="M2 12l10 5 10-5"/>'
    "</svg>"
)


@st.cache_data(show_spinner=False)
def load_transactions_data(
    path: str | Path = PROCESSED_DATA_DIR / "transactions_clean.csv",
) -> pd.DataFrame:
    """Load the cleaned UCI transactions table."""
    df = load_csv_file(
        path,
        dtype={"StockCode": str, "InvoiceNo": str, "CustomerID": str},
    )
    if "InvoiceDate" in df.columns:
        df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    return df


@st.cache_data(show_spinner=False)
def load_products_data(
    path: str | Path = PROCESSED_DATA_DIR / "products.csv",
) -> pd.DataFrame:
    """Load the processed product catalog."""
    return load_csv_file(path, dtype={"StockCode": str})


@st.cache_data(show_spinner=False)
def load_customers_data(
    path: str | Path = PROCESSED_DATA_DIR / "customers.csv",
) -> pd.DataFrame:
    """Load the processed customer feature table."""
    return load_csv_file(path, dtype={"CustomerID": str})


@st.cache_data(show_spinner=False)
def load_recommendation_report(
    path: str | Path = PROCESSED_DATA_DIR / "recommendation_evaluation_report.json",
) -> dict[str, Any]:
    """Load the offline recommendation evaluation report JSON."""
    return load_json_file(path)


def render_sidebar() -> None:
    """Render shared enterprise branding, environment status, and data boundaries."""
    inject_global_styles()
    with st.sidebar:
        st.markdown(
            f"""
            <div class="nexora-sidebar-brand">
                <div class="nexora-brand-mark">{_BRAND_SVG}</div>
                <div>
                    <div class="nexora-brand-name">{escape(APP_NAME)}</div>
                    <div class="nexora-brand-sub">Commerce Intelligence</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()
        st.markdown(
            f"""
            <div class="nexora-sidebar-meta">
                <strong>Data Provenance</strong><br/>
                • Analytics &amp; Rankers: <strong>UCI Online Retail</strong><br/>
                • Session NBA &amp; Telemetry: <strong>Synthetic</strong>
                <div class="nexora-sidebar-env">
                    <span class="nexora-sidebar-env-dot"></span>
                    <span>{escape(APP_VERSION)} · Local SQLite</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_page_header(title: str, subtitle: str, badge_text: str | None = None) -> None:
    """Render a consistent enterprise page header block."""
    badge_html = (
        f'<span class="nexora-badge"><span class="nexora-badge-dot"></span>{escape(badge_text)}</span>'
        if badge_text
        else ""
    )
    st.markdown(
        f"""
        <div class="nexora-header">
            <div class="nexora-header-top">
                <h1 class="nexora-title">{escape(title)}</h1>
                {badge_html}
            </div>
            <p class="nexora-subtitle">{escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    help_text: str | None = None,
    accent: str = PALETTE["primary"],
) -> None:
    """Render a single styled KPI card with tabular numerals."""
    help_html = (
        f'<div class="nexora-kpi-help">{escape(help_text)}</div>' if help_text else ""
    )
    st.markdown(
        f"""
        <div class="nexora-kpi-card" style="--kpi-accent: {escape(accent)};">
            <div class="nexora-kpi-header">
                <div class="nexora-kpi-label">{escape(label)}</div>
                <span class="nexora-kpi-indicator" aria-hidden="true"></span>
            </div>
            <div class="nexora-kpi-value">{escape(value)}</div>
            {help_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_badge(label: str, tone: str = "neutral") -> str:
    """Return HTML for a compact semantic status pill (neutral/success/warning/danger)."""
    tone_class = {
        "neutral": "nexora-status-neutral",
        "success": "nexora-status-success",
        "warning": "nexora-status-warning",
        "danger": "nexora-status-danger",
    }.get(tone, "nexora-status-neutral")
    return f'<span class="nexora-status {tone_class}">{escape(label)}</span>'


def render_info_banner(title: str, body: str, tone: str = "primary") -> None:
    """Render a restrained left-accented disclosure or guidance banner."""
    accent_map = {
        "primary": PALETTE["primary"],
        "success": PALETTE["success"],
        "warning": PALETTE["warning"],
        "danger": PALETTE["danger"],
    }
    accent = accent_map.get(tone, PALETTE["primary"])
    st.markdown(
        f"""
        <div class="nexora-banner" style="--banner-accent: {accent};">
            <div><strong style="color: {PALETTE['text']};">{escape(title)}:</strong> {escape(body)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_heading(title: str, caption: str | None = None) -> None:
    """Render a consistent section heading with an optional caption."""
    st.markdown(
        f'<div class="nexora-section-heading">{escape(title)}</div>',
        unsafe_allow_html=True,
    )
    if caption:
        st.markdown(
            f'<div class="nexora-section-caption">{escape(caption)}</div>',
            unsafe_allow_html=True,
        )


def render_empty_state(title: str, message: str) -> None:
    """Render a helpful empty-state container when artifacts or records are absent."""
    st.markdown(
        f"""
        <div class="nexora-empty">
            <div class="nexora-empty-title">{escape(title)}</div>
            <div>{escape(message)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_loading_skeleton(height_px: int = 120) -> None:
    """Render a subtle loading placeholder block."""
    st.markdown(
        f'<div class="nexora-skeleton" style="height: {int(height_px)}px;" aria-hidden="true"></div>',
        unsafe_allow_html=True,
    )


def render_error_display(title: str, error_message: str, hint: str | None = None) -> None:
    """Render a structured error alert with an optional recovery hint."""
    st.error(f"**{title}:** {error_message}")
    if hint:
        st.caption(hint)


def apply_plotly_theme(fig: go.Figure, height: int = 360) -> go.Figure:
    """Apply consistent enterprise light-surface Plotly styling across all pages."""
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            color=PALETTE["text"],
            family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif",
            size=12,
        ),
        title_font=dict(color=PALETTE["text"], size=14),
        colorway=CHART_COLORS,
        height=height,
        margin=dict(l=16, r=16, t=44, b=24),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor="#E5E7EB",
            font=dict(color=PALETTE["text"], size=12),
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            borderwidth=0,
            font=dict(color=PALETTE["muted"], size=11),
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
    )
    fig.update_xaxes(
        gridcolor="#F3F4F6",
        linecolor="#E5E7EB",
        zerolinecolor="#E5E7EB",
        tickfont=dict(color=PALETTE["muted"], size=11),
        title_font=dict(color=PALETTE["muted"], size=11),
    )
    fig.update_yaxes(
        gridcolor="#F3F4F6",
        linecolor="#E5E7EB",
        zerolinecolor="#E5E7EB",
        tickfont=dict(color=PALETTE["muted"], size=11),
        title_font=dict(color=PALETTE["muted"], size=11),
    )
    return fig
