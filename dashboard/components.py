"""Reusable HTML/Streamlit UI components."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from typing import Sequence

import streamlit as st


_ICONS = {
    "trophy": (
        '<svg viewBox="0 0 24 24"><path d="M8 4h8v5a4 4 0 0 1-8 0V4Z"/>'
        '<path d="M8 6H5v2a3 3 0 0 0 3 3"/><path d="M16 6h3v2a3 3 0 0 1-3 3"/>'
        '<path d="M12 13v5"/><path d="M9 21h6"/><path d="M10 18h4"/></svg>'
    ),
    "bat": (
        '<svg viewBox="0 0 24 24"><path d="m14.5 3.5 6 6-8.7 8.7-6.3 1.1 1.1-6.3 7.9-9.5Z"/>'
        '<path d="m5.5 18.5 3-3"/></svg>'
    ),
    "ball": (
        '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/>'
        '<path d="M7.5 5.5c2.8 2.4 2.8 10.6 0 13"/><path d="M16.5 5.5c-2.8 2.4-2.8 10.6 0 13"/></svg>'
    ),
    "toss": (
        '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/>'
        '<path d="M9 9.5c0-1 .9-1.8 2-1.8s2 .8 2 1.8c0 1.5-2 1.8-2 3"/>'
        '<path d="M11 16h.01"/></svg>'
    ),
    "venue": (
        '<svg viewBox="0 0 24 24"><path d="M4 20V9l8-5 8 5v11"/>'
        '<path d="M7 20v-7h10v7"/><path d="M4 20h16"/><path d="M9 9h6"/></svg>'
    ),
    "teams": (
        '<svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="3"/>'
        '<path d="M3.5 19a5.5 5.5 0 0 1 11 0"/><circle cx="17" cy="9" r="2.3"/>'
        '<path d="M16 14.5c2.7 0 4.5 1.8 4.5 4.5"/></svg>'
    ),
    "result": (
        '<svg viewBox="0 0 24 24"><path d="M12 3a9 9 0 1 0 9 9h-9V3Z"/>'
        '<path d="M16 3.8A9 9 0 0 1 20.2 8H16V3.8Z"/></svg>'
    ),
}


@dataclass(frozen=True)
class KpiCard:
    label: str
    value: str
    subtitle: str
    accent: str
    icon: str
    value_is_name: bool = False


@dataclass(frozen=True)
class DataPill:
    text: str
    dot: str = ""  # "", "gold"


def _icon_markup(key: str) -> str:
    if key in _ICONS:
        return _ICONS[key]
    return escape(key)


def brand_header_html(
    total_matches: int,
    first_season: int | None,
    last_season: int | None,
    coverage_pct: float,
) -> str:
    season_text = (
        f"{first_season}–{last_season}"
        if first_season is not None and last_season is not None
        else "seasons unavailable"
    )
    return f"""
    <div class="app-header">
        <div class="brand-mark"><span>IPL</span></div>
        <div class="brand-copy">
            <div class="brand-eyebrow">Indian Premier League · Analytics</div>
            <h1 class="brand-title">IPL <span class="accent">Dashboard</span></h1>
            <div class="brand-sub">
                {int(total_matches):,} matches · {escape(season_text)} · ball-by-ball
                coverage {coverage_pct:.1f}%
            </div>
        </div>
    </div>
    """


def render_brand_header(
    total_matches: int,
    first_season: int | None,
    last_season: int | None,
    coverage_pct: float,
) -> None:
    st.markdown(
        brand_header_html(total_matches, first_season, last_season, coverage_pct),
        unsafe_allow_html=True,
    )


def kpi_card_html(card: KpiCard) -> str:
    value_class = "kpi-value is-name" if card.value_is_name else "kpi-value"
    return f"""
    <div class="kpi-card {escape(card.accent)}">
        <div class="kpi-head">
            <div class="kpi-label">{escape(card.label)}</div>
            <div class="kpi-icon">{_icon_markup(card.icon)}</div>
        </div>
        <div class="{value_class}">{escape(str(card.value))}</div>
        <div class="kpi-sub">{escape(card.subtitle)}</div>
    </div>
    """


def render_kpi_row(cards: Sequence[KpiCard]) -> None:
    if not cards:
        return
    columns = st.columns(len(cards), gap="medium")
    for column, card in zip(columns, cards):
        with column:
            st.markdown(kpi_card_html(card), unsafe_allow_html=True)


def panel_header_html(title: str, subtitle: str = "", icon: str = "ball") -> str:
    subtitle_markup = f'<div class="panel-sub">{escape(subtitle)}</div>' if subtitle else ""
    return f"""
    <div class="panel-head">
        <div class="panel-icon">{_icon_markup(icon)}</div>
        <div class="panel-head-text">
            <div class="panel-title">{escape(title)}</div>
            {subtitle_markup}
        </div>
    </div>
    """


def render_panel_header(title: str, subtitle: str = "", icon: str = "ball") -> None:
    st.markdown(panel_header_html(title, subtitle, icon), unsafe_allow_html=True)


def metric_grid_html(metrics: Sequence[tuple[str, str, str]]) -> str:
    cells = []
    for label, value, tone in metrics:
        cells.append(
            f'<div class="mini-metric">'
            f'<div class="mini-label">{escape(label)}</div>'
            f'<div class="mini-value {escape(tone)}">{escape(str(value))}</div>'
            f"</div>"
        )
    return '<div class="mini-grid">' + "".join(cells) + "</div>"


def render_metric_grid(metrics: Sequence[tuple[str, str, str]]) -> None:
    st.markdown(metric_grid_html(metrics), unsafe_allow_html=True)


def player_meta_html(parts: Sequence[str]) -> str:
    tags = "".join(
        f'<span class="meta-tag">{escape(part)}</span>'
        for part in parts
        if part and str(part).strip()
    )
    return f'<div class="player-meta">{tags}</div>'


def render_player_meta(parts: Sequence[str]) -> None:
    if any(part for part in parts):
        st.markdown(player_meta_html(parts), unsafe_allow_html=True)


def data_strip_html(pills: Sequence[DataPill]) -> str:
    items = []
    for pill in pills:
        dot_class = "data-dot gold" if pill.dot == "gold" else "data-dot"
        items.append(
            f'<span class="data-pill"><span class="{dot_class}"></span>{escape(pill.text)}</span>'
        )
    return '<div class="data-strip">' + "".join(items) + "</div>"


def render_data_strip(pills: Sequence[DataPill]) -> None:
    st.markdown(data_strip_html(pills), unsafe_allow_html=True)


def footer_html() -> str:
    return """
    <div class="app-footer">
        <span>IPL Analytics Dashboard · built with Streamlit &amp; Plotly</span>
        <span>Computed locally from the provided CSV datasets · not affiliated with BCCI or the IPL</span>
    </div>
    """


def render_footer() -> None:
    st.markdown(footer_html(), unsafe_allow_html=True)


def error_card_html(title: str, detail: str, expected_path: str | None = None) -> str:
    path_markup = (
        f"<p>Expected data path: <code>{escape(expected_path)}</code></p>"
        if expected_path
        else ""
    )
    return f"""
    <div class="error-card">
        <h3>{escape(title)}</h3>
        <p>{escape(detail)}</p>
        {path_markup}
        <p>Place the five original CSV files in the canonical <code>data/</code>
        folder and reload the page. The dashboard never edits the source files.</p>
    </div>
    """
