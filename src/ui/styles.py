"""Shared enterprise design system tokens and global CSS for NEXORA AI."""

from __future__ import annotations

import streamlit as st

PALETTE = {
    "bg": "#F7F8FA",
    "surface": "#FFFFFF",
    "surface_alt": "#F9FAFB",
    "sidebar": "#111827",
    "border": "#E5E7EB",
    "primary": "#4F46E5",
    "primary_hover": "#4338CA",
    "accent": "#4F46E5",
    "success": "#16A34A",
    "warning": "#D97706",
    "danger": "#DC2626",
    "text": "#111827",
    "muted": "#6B7280",
}

CHART_COLORS = [
    "#4F46E5",
    "#0EA5E9",
    "#16A34A",
    "#D97706",
    "#6B7280",
]

GLOBAL_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {{
    --nx-bg: {PALETTE["bg"]};
    --nx-surface: {PALETTE["surface"]};
    --nx-surface-alt: {PALETTE["surface_alt"]};
    --nx-sidebar: {PALETTE["sidebar"]};
    --nx-border: {PALETTE["border"]};
    --nx-border-strong: #D1D5DB;
    --nx-primary: {PALETTE["primary"]};
    --nx-primary-hover: {PALETTE["primary_hover"]};
    --nx-text: {PALETTE["text"]};
    --nx-muted: {PALETTE["muted"]};
    --nx-success: {PALETTE["success"]};
    --nx-warning: {PALETTE["warning"]};
    --nx-danger: {PALETTE["danger"]};
    --nx-shadow-sm: 0 1px 2px rgba(17, 24, 39, 0.04);
    --nx-shadow-md: 0 4px 12px rgba(17, 24, 39, 0.06);
    --nx-radius: 10px;
    --nx-ease: cubic-bezier(0.16, 1, 0.3, 1);
}}

@keyframes nxFadeUp {{
    from {{
        opacity: 0;
        transform: translateY(5px);
    }}
    to {{
        opacity: 1;
        transform: translateY(0);
    }}
}}

@keyframes nxShimmer {{
    0% {{
        background-position: 200% 0;
    }}
    100% {{
        background-position: -200% 0;
    }}
}}

html, body, [class*="css"] {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
    color: var(--nx-text);
}}

.stApp {{
    background-color: var(--nx-bg);
    color: var(--nx-text);
    overflow-x: hidden;
}}

.block-container {{
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    max-width: 1340px;
    overflow-x: hidden;
}}

/* Keyboard accessibility */
a:focus-visible,
button:focus-visible,
input:focus-visible,
select:focus-visible,
textarea:focus-visible,
[tabindex]:focus-visible {{
    outline: 2px solid var(--nx-primary) !important;
    outline-offset: 2px !important;
}}

/* ============================================================================
   Enterprise Dark Sidebar Navigation (#111827)
   ============================================================================ */
section[data-testid="stSidebar"] {{
    background-color: var(--nx-sidebar);
    border-right: 1px solid #1F2937;
    color: #F9FAFB;
}}

section[data-testid="stSidebar"] * {{
    color: #D1D5DB;
}}

section[data-testid="stSidebar"] hr {{
    border-color: rgba(255, 255, 255, 0.08);
    margin: 0.85rem 0;
}}

section[data-testid="stSidebar"] [data-testid="stSidebarNav"] {{
    padding-top: 0.25rem;
    padding-bottom: 0.25rem;
}}

section[data-testid="stSidebar"] [data-testid="stSidebarNav"] ul {{
    gap: 2px;
}}

section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a {{
    border-radius: 8px;
    margin: 2px 10px;
    padding: 0.5rem 0.75rem;
    font-size: 0.875rem;
    font-weight: 500;
    color: #9CA3AF !important;
    border-left: 3px solid transparent;
    transition: background-color 0.16s var(--nx-ease), color 0.16s var(--nx-ease), border-color 0.16s var(--nx-ease);
}}

section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a span {{
    color: inherit !important;
}}

section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a:hover {{
    background-color: rgba(255, 255, 255, 0.06);
    color: #F9FAFB !important;
}}

section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"] {{
    background-color: rgba(79, 70, 229, 0.18);
    color: #FFFFFF !important;
    font-weight: 600;
    border-left-color: #6366F1;
}}

section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a:focus-visible {{
    outline: 2px solid #818CF8 !important;
    outline-offset: -2px !important;
}}

.nexora-sidebar-brand {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 0.75rem 0.85rem;
    border-radius: 10px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.08);
    margin-bottom: 0.5rem;
}}

.nexora-brand-mark {{
    width: 30px;
    height: 30px;
    border-radius: 8px;
    background: var(--nx-primary);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    color: #FFFFFF;
}}

.nexora-brand-name {{
    font-size: 0.94rem;
    font-weight: 600;
    color: #F9FAFB !important;
    letter-spacing: -0.015em;
    line-height: 1.2;
}}

.nexora-brand-sub {{
    font-size: 0.72rem;
    color: #9CA3AF !important;
    line-height: 1.25;
}}

.nexora-sidebar-meta {{
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 8px;
    padding: 0.7rem 0.85rem;
    font-size: 0.76rem;
    line-height: 1.45;
    color: #9CA3AF !important;
}}

.nexora-sidebar-meta strong {{
    color: #E5E7EB !important;
    font-weight: 600;
}}

.nexora-sidebar-env {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 0.72rem;
    color: #9CA3AF !important;
    margin-top: 0.4rem;
}}

.nexora-sidebar-env-dot {{
    width: 6px;
    height: 6px;
    border-radius: 999px;
    background: #22C55E;
    display: inline-block;
}}

/* ============================================================================
   Top Header & Badges
   ============================================================================ */
.nexora-header {{
    background: var(--nx-surface);
    border: 1px solid var(--nx-border);
    border-radius: var(--nx-radius);
    padding: 1.25rem 1.5rem;
    margin-bottom: 1.25rem;
    box-shadow: var(--nx-shadow-sm);
    animation: nxFadeUp 0.22s var(--nx-ease) both;
}}

.nexora-header-top {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
}}

.nexora-badge,
.nexora-status {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 0.22rem 0.6rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 500;
    line-height: 1.2;
    white-space: nowrap;
}}

.nexora-badge {{
    color: var(--nx-primary);
    background: #EEF2FF;
    border: 1px solid #C7D2FE;
}}

.nexora-badge-dot {{
    width: 6px;
    height: 6px;
    border-radius: 999px;
    background: var(--nx-primary);
}}

.nexora-status-neutral {{
    color: #374151;
    background: #F3F4F6;
    border: 1px solid #E5E7EB;
}}

.nexora-status-success {{
    color: #15803D;
    background: #F0FDF4;
    border: 1px solid #BBF7D0;
}}

.nexora-status-warning {{
    color: #B45309;
    background: #FFFBEB;
    border: 1px solid #FDE68A;
}}

.nexora-status-danger {{
    color: #B91C1C;
    background: #FEF2F2;
    border: 1px solid #FECACA;
}}

.nexora-title {{
    font-size: 1.5rem;
    font-weight: 600;
    color: var(--nx-text);
    margin: 0;
    letter-spacing: -0.025em;
    line-height: 1.25;
}}

.nexora-subtitle {{
    font-size: 0.9rem;
    color: var(--nx-muted);
    margin: 0.3rem 0 0 0;
    line-height: 1.5;
    max-width: 74ch;
}}

/* ============================================================================
   KPI Cards
   ============================================================================ */
.nexora-kpi-card {{
    background: var(--nx-surface);
    border: 1px solid var(--nx-border);
    border-radius: var(--nx-radius);
    padding: 1rem 1.15rem;
    height: 100%;
    box-shadow: var(--nx-shadow-sm);
    transition: transform 0.18s var(--nx-ease), box-shadow 0.18s var(--nx-ease), border-color 0.18s var(--nx-ease);
    animation: nxFadeUp 0.24s var(--nx-ease) both;
}}

.nexora-kpi-card:hover {{
    transform: translateY(-2px);
    box-shadow: var(--nx-shadow-md);
    border-color: var(--nx-border-strong);
}}

.nexora-kpi-header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 0.4rem;
}}

.nexora-kpi-label {{
    font-size: 0.78rem;
    font-weight: 500;
    color: var(--nx-muted);
}}

.nexora-kpi-indicator {{
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: var(--kpi-accent, var(--nx-primary));
    flex-shrink: 0;
}}

.nexora-kpi-value {{
    font-size: 1.55rem;
    font-weight: 600;
    color: var(--nx-text);
    line-height: 1.2;
    letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;
}}

.nexora-kpi-help {{
    font-size: 0.76rem;
    color: var(--nx-muted);
    margin-top: 0.35rem;
    line-height: 1.35;
}}

/* ============================================================================
   Section Headings, Banners, Empty & Loading States
   ============================================================================ */
.nexora-section-heading {{
    font-size: 1.02rem;
    font-weight: 600;
    color: var(--nx-text);
    margin: 1.25rem 0 0.2rem 0;
    letter-spacing: -0.015em;
}}

.nexora-section-caption {{
    font-size: 0.84rem;
    color: var(--nx-muted);
    margin-bottom: 0.8rem;
    line-height: 1.45;
}}

.nexora-empty {{
    background: var(--nx-surface);
    border: 1px dashed var(--nx-border-strong);
    border-radius: var(--nx-radius);
    padding: 1.35rem 1.5rem;
    color: var(--nx-muted);
    font-size: 0.88rem;
    line-height: 1.5;
    animation: nxFadeUp 0.22s var(--nx-ease) both;
}}

.nexora-empty-title {{
    color: var(--nx-text);
    font-weight: 600;
    margin-bottom: 0.25rem;
}}

.nexora-banner {{
    display: flex;
    align-items: flex-start;
    gap: 10px;
    background: var(--nx-surface);
    border: 1px solid var(--nx-border);
    border-left: 3px solid var(--banner-accent, var(--nx-primary));
    border-radius: 8px;
    padding: 0.8rem 1rem;
    margin-bottom: 1rem;
    font-size: 0.85rem;
    line-height: 1.5;
    color: #374151;
    box-shadow: var(--nx-shadow-sm);
}}

.nexora-skeleton {{
    border-radius: var(--nx-radius);
    background: linear-gradient(90deg, #F3F4F6 25%, #E5E7EB 50%, #F3F4F6 75%);
    background-size: 200% 100%;
    animation: nxShimmer 1.4s ease-in-out infinite;
    border: 1px solid var(--nx-border);
}}

/* ============================================================================
   Streamlit Widgets, Tables, Tabs & Charts
   ============================================================================ */
.stButton > button,
.stFormSubmitButton > button,
.stDownloadButton > button {{
    border-radius: 8px !important;
    font-weight: 500 !important;
    font-size: 0.875rem !important;
    transition: background-color 0.16s var(--nx-ease), border-color 0.16s var(--nx-ease), transform 0.16s var(--nx-ease), box-shadow 0.16s var(--nx-ease) !important;
}}

.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {{
    background-color: var(--nx-primary) !important;
    border-color: var(--nx-primary) !important;
    color: #FFFFFF !important;
}}

.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primary"]:hover {{
    background-color: var(--nx-primary-hover) !important;
    border-color: var(--nx-primary-hover) !important;
    transform: translateY(-1px);
    box-shadow: 0 2px 6px rgba(79, 70, 229, 0.24) !important;
}}

.stButton > button[kind="secondary"]:hover,
.stDownloadButton > button:hover {{
    border-color: var(--nx-border-strong) !important;
    background-color: #F9FAFB !important;
    transform: translateY(-1px);
}}

div[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: var(--nx-surface);
    border-color: var(--nx-border) !important;
    border-radius: var(--nx-radius) !important;
    box-shadow: var(--nx-shadow-sm);
    transition: border-color 0.18s var(--nx-ease), box-shadow 0.18s var(--nx-ease);
}}

div[data-testid="stVerticalBlockBorderWrapper"]:hover {{
    border-color: var(--nx-border-strong) !important;
}}

div[data-baseweb="tab-list"] {{
    gap: 6px;
    border-bottom: 1px solid var(--nx-border);
}}

button[data-baseweb="tab"] {{
    font-weight: 500 !important;
    font-size: 0.875rem !important;
    color: var(--nx-muted) !important;
    padding: 0.5rem 0.9rem !important;
    transition: color 0.15s ease !important;
}}

button[data-baseweb="tab"][aria-selected="true"] {{
    color: var(--nx-primary) !important;
    font-weight: 600 !important;
}}

div[data-testid="stDataFrame"] {{
    background: var(--nx-surface);
    border: 1px solid var(--nx-border);
    border-radius: var(--nx-radius);
    box-shadow: var(--nx-shadow-sm);
    overflow: hidden;
    animation: nxFadeUp 0.24s var(--nx-ease) both;
}}

div[data-testid="stMetricValue"] {{
    font-variant-numeric: tabular-nums;
}}

div[data-testid="stPlotlyChart"] {{
    background: var(--nx-surface);
    border: 1px solid var(--nx-border);
    border-radius: var(--nx-radius);
    padding: 0.65rem 0.65rem 0.2rem 0.65rem;
    box-shadow: var(--nx-shadow-sm);
    animation: nxFadeUp 0.25s var(--nx-ease) both;
    transition: border-color 0.18s var(--nx-ease), box-shadow 0.18s var(--nx-ease);
}}

div[data-testid="stPlotlyChart"]:hover {{
    border-color: var(--nx-border-strong);
    box-shadow: var(--nx-shadow-md);
}}

/* Toast & expander polish */
div[data-testid="stToast"] {{
    background-color: var(--nx-surface) !important;
    color: var(--nx-text) !important;
    border: 1px solid var(--nx-border) !important;
    border-radius: var(--nx-radius) !important;
    box-shadow: var(--nx-shadow-md) !important;
}}

div[data-testid="stExpander"] {{
    background-color: var(--nx-surface);
    border: 1px solid var(--nx-border) !important;
    border-radius: var(--nx-radius) !important;
    transition: border-color 0.16s var(--nx-ease);
}}

div[data-testid="stExpander"]:hover {{
    border-color: var(--nx-border-strong) !important;
}}

code, pre {{
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace !important;
}}

@media (max-width: 1024px) {{
    .block-container {{
        padding-top: 1.25rem;
        padding-left: 1.25rem;
        padding-right: 1.25rem;
    }}
    div[data-testid="stHorizontalBlock"] {{
        flex-wrap: wrap !important;
        gap: 0.75rem !important;
    }}
    div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
        min-width: calc(50% - 0.5rem) !important;
    }}
}}

@media (max-width: 768px) {{
    .block-container {{
        padding-top: 1rem;
        padding-left: 0.9rem;
        padding-right: 0.9rem;
    }}
    div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
        min-width: 100% !important;
    }}
    div[data-testid="stDataFrame"] {{
        max-width: 100%;
        overflow-x: auto;
    }}
    .nexora-header {{
        padding: 1rem 1.1rem;
    }}
    .nexora-title {{
        font-size: 1.28rem;
    }}
    .nexora-kpi-value {{
        font-size: 1.35rem;
    }}
}}

@media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
        animation: none !important;
        transition: none !important;
    }}
}}
</style>
"""


def inject_global_styles() -> None:
    """Inject NEXORA AI global enterprise CSS once per render pass."""
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)
