"""Plotly chart builders for the IPL dashboard.

Functions accept the small count tables produced by ``calculations.py``.
Keeping charts independent of the raw frames makes them deterministic and
straightforward to test.
"""

from __future__ import annotations

import textwrap

import pandas as pd
import plotly.graph_objects as go

from .styles import (
    OUTCOME_COLORS,
    PALETTE,
    PLOTLY_FONT,
    RESULT_COLORS,
    TEAM_WIN_COLORS,
    TOSS_COLORS,
)


def _base_layout(height: int, margin: dict | None = None) -> dict:
    return {
        "height": height,
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": {"family": PLOTLY_FONT, "color": "#D9EAF7", "size": 12},
        "margin": margin or {"l": 10, "r": 10, "t": 10, "b": 10},
        "showlegend": False,
        "hoverlabel": {
            "bgcolor": "#0A2038",
            "bordercolor": "rgba(112,190,255,0.28)",
            "font": {"family": PLOTLY_FONT, "color": "#F2F8FF", "size": 12},
        },
    }


def _empty_figure(message: str, height: int) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font={"family": PLOTLY_FONT, "color": "#7FA6C6", "size": 12},
    )
    fig.update_layout(**_base_layout(height))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


def wrap_label(label: str, width: int = 25) -> str:
    """Wrap a long category label for a compact axis tick."""

    text = str(label)
    if len(text) <= width:
        return text
    return "<br>".join(textwrap.wrap(text, width=width, break_long_words=False))


def venue_outcome_figure(
    table: pd.DataFrame,
    height: int = 430,
    top_n_note: str | None = None,
) -> go.Figure:
    """Horizontal stacked bars: match outcomes by venue."""

    required = {"venue", "No Results", "Wins by Runs", "Wins by Wickets", "Super Over", "total"}
    if table is None or table.empty or not required.issubset(table.columns):
        return _empty_figure("No venue data for this filter", height)

    data = table.copy()
    max_total = int(data["total"].max()) if len(data) else 0
    if max_total <= 0:
        return _empty_figure("No venue data for this filter", height)

    fig = go.Figure()
    for outcome in ["No Results", "Wins by Runs", "Wins by Wickets", "Super Over"]:
        fig.add_trace(
            go.Bar(
                x=data[outcome],
                y=data["venue"].map(lambda value: wrap_label(value, 26)),
                name=outcome,
                orientation="h",
                marker={
                    "color": OUTCOME_COLORS[outcome],
                    "line": {"width": 0},
                },
                hovertemplate=f"{outcome}: %{{x}}<extra></extra>",
            )
        )

    fig.update_layout(
        **_base_layout(
            height,
            margin={"l": 158, "r": 34, "t": 42, "b": 24},
        ),
        barmode="stack",
        bargap=0.34,
        hovermode="y unified",
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "left",
            "x": 0,
            "font": {"family": PLOTLY_FONT, "color": "#A9C8E2", "size": 10.5},
            "itemsizing": "constant",
            "traceorder": "normal",
            "bgcolor": "rgba(0,0,0,0)",
        },
    )
    fig.update_xaxes(
        title=None,
        range=[0, max_total * 1.13],
        showgrid=True,
        gridcolor="rgba(163, 210, 245, 0.075)",
        zeroline=False,
        tickfont={"size": 10, "color": "#6F93B3"},
        linecolor="rgba(0,0,0,0)",
    )
    fig.update_yaxes(
        title=None,
        showgrid=False,
        tickfont={"size": 10, "color": "#BED8EC"},
        linecolor="rgba(0,0,0,0)",
        automargin=False,
    )

    for _, row in data.iterrows():
        fig.add_annotation(
            x=float(row["total"]) + max_total * 0.015,
            y=wrap_label(row["venue"], 26),
            text=f"<b>{int(row['total'])}</b>",
            showarrow=False,
            xanchor="left",
            yanchor="middle",
            font={"family": PLOTLY_FONT, "color": "#8FB0CF", "size": 9.5},
        )
    return fig


def team_wins_figure(table: pd.DataFrame, height: int = 430) -> go.Figure:
    """Horizontal bars of total wins by team, sorted descending."""

    if table is None or table.empty or not {"team", "wins"}.issubset(table.columns):
        return _empty_figure("No completed matches for this filter", height)

    data = table.sort_values(["wins", "team"], ascending=[False, True]).reset_index(drop=True)
    if int(data["wins"].max()) <= 0:
        return _empty_figure("No completed matches for this filter", height)

    desc = data.copy()
    color_map = {
        str(row["team"]): TEAM_WIN_COLORS[i % len(TEAM_WIN_COLORS)]
        for i, (_, row) in enumerate(desc.iterrows())
    }
    plot_data = data.iloc[::-1].copy()
    colors = [color_map[str(team)] for team in plot_data["team"]]
    max_wins = int(data["wins"].max())

    fig = go.Figure(
        go.Bar(
            x=plot_data["wins"],
            y=plot_data["team"].map(lambda value: wrap_label(value, 24)),
            orientation="h",
            marker={"color": colors, "line": {"width": 0}},
            text=[f"{int(value):,}" for value in plot_data["wins"]],
            textposition="outside",
            textfont={"family": PLOTLY_FONT, "size": 10, "color": "#A9C8E2"},
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>%{x} wins<extra></extra>",
        )
    )
    fig.update_layout(
        **_base_layout(height, margin={"l": 160, "r": 42, "t": 16, "b": 24}),
        bargap=0.32,
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor="rgba(163, 210, 245, 0.075)",
        zeroline=False,
        range=[0, max_wins * 1.16],
        tickfont={"size": 10, "color": "#6F93B3"},
        linecolor="rgba(0,0,0,0)",
    )
    fig.update_yaxes(
        showgrid=False,
        tickfont={"size": 10, "color": "#BED8EC"},
        linecolor="rgba(0,0,0,0)",
    )
    return fig


def _donut_figure(
    table: pd.DataFrame,
    label_col: str,
    colors: dict[str, str],
    height: int,
    center_caption: str,
    empty_message: str,
) -> go.Figure:
    if table is None or table.empty or not {label_col, "count"}.issubset(table.columns):
        return _empty_figure(empty_message, height)

    data = table[table["count"] > 0].copy()
    if data.empty:
        return _empty_figure(empty_message, height)

    labels = data[label_col].astype(str)
    values = data["count"].astype(int)
    total = int(values.sum())
    marker_colors = [colors.get(label, PALETTE["grey"]) for label in labels]

    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=values,
            hole=0.58,
            sort=False,
            direction="clockwise",
            marker={"colors": marker_colors, "line": {"color": "#0A2038", "width": 2}},
            textinfo="percent",
            textposition="inside",
            insidetextorientation="horizontal",
            textfont={"family": PLOTLY_FONT, "size": 12, "color": "#FFFFFF"},
            hovertemplate=(
                "<b>%{label}</b><br>%{value:,} matches (%{percent})<extra></extra>"
            ),
            pull=[0.012] * len(data),
        )
    )
    fig.add_annotation(
        text=(
            f"<span style='font-size:20px;font-weight:800;color:#F7FBFF'>{total:,}</span>"
            f"<br><span style='font-size:10px;color:#7FA6C6'>{center_caption}</span>"
        ),
        x=0.5,
        y=0.5,
        showarrow=False,
        font={"family": PLOTLY_FONT},
        align="center",
    )
    layout = _base_layout(height, margin={"l": 8, "r": 8, "t": 8, "b": 20})
    layout.update(
        showlegend=True,
        legend={
            "orientation": "h",
            "yanchor": "top",
            "y": -0.02,
            "xanchor": "center",
            "x": 0.5,
            "font": {"family": PLOTLY_FONT, "color": "#A9C8E2", "size": 10.5},
            "bgcolor": "rgba(0,0,0,0)",
            "itemsizing": "constant",
        },
    )
    fig.update_layout(**layout)
    return fig


def toss_decision_figure(table: pd.DataFrame, height: int = 330) -> go.Figure:
    """Donut of toss decisions in matches with a winner."""

    return _donut_figure(
        table,
        label_col="decision",
        colors=TOSS_COLORS,
        height=height,
        center_caption="matches with winner",
        empty_message="No completed matches for this filter",
    )


def result_type_figure(table: pd.DataFrame, height: int = 330) -> go.Figure:
    """Donut of winner result types (runs, wickets, tie-break)."""

    return _donut_figure(
        table,
        label_col="result_type",
        colors=RESULT_COLORS,
        height=height,
        center_caption="wins by result type",
        empty_message="No completed matches for this filter",
    )
