from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from dashboard import charts
from dashboard.calculations import (
    result_type_table,
    team_win_counts,
    toss_decision_table,
    venue_outcome_table,
)
from dashboard.filters import filter_season


def _season_frames(real_prepared):
    matches = filter_season(real_prepared.matches, 2025)
    return matches


def test_venue_outcome_figure(real_prepared):
    table = venue_outcome_table(_season_frames(real_prepared), top_n=12)
    fig = charts.venue_outcome_figure(table, height=400)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) == 4
    assert [trace.name for trace in fig.data] == [
        "No Results", "Wins by Runs", "Wins by Wickets", "Super Over",
    ]
    assert all(trace.orientation == "h" for trace in fig.data)
    assert fig.layout.barmode == "stack"
    assert fig.layout.paper_bgcolor == "rgba(0,0,0,0)"
    assert fig.layout.plot_bgcolor == "rgba(0,0,0,0)"
    assert len(fig.layout.annotations) == len(table)
    assert fig.layout.height == 400


def test_team_wins_figure(real_prepared):
    table = team_win_counts(filter_season(real_prepared.matches, 2025))
    fig = charts.team_wins_figure(table, height=400)
    assert len(fig.data) == 1
    assert fig.data[0].orientation == "h"
    assert fig.data[0].text is not None
    assert fig.layout.height == 400
    assert fig.layout.showlegend is False


def test_toss_donut_figure(real_prepared):
    table = toss_decision_table(filter_season(real_prepared.matches, 2025))
    fig = charts.toss_decision_figure(table, height=300)
    assert len(fig.data) == 1
    assert fig.data[0].type == "pie"
    assert fig.data[0].hole == 0.58
    assert list(fig.data[0].labels) == ["Bat", "Field"]
    assert fig.layout.showlegend is True
    assert fig.layout.paper_bgcolor == "rgba(0,0,0,0)"
    assert any("matches with winner" in (a.text or "") for a in fig.layout.annotations)


def test_result_donut_figure(real_prepared):
    table = result_type_table(filter_season(real_prepared.matches, 2025))
    fig = charts.result_type_figure(table, height=300)
    assert len(fig.data) == 1
    assert list(fig.data[0].labels) == ["Runs", "Wickets", "Super Over"]
    assert fig.data[0].textinfo == "percent"
    assert any("wins by result type" in (a.text or "") for a in fig.layout.annotations)


def test_empty_charts_have_placeholder():
    columns = ["match_id", "season", "team1", "team2", "winner", "result", "venue"]
    empty_matches = pd.DataFrame(columns=columns)
    empty_team = team_win_counts(empty_matches)
    fig = charts.team_wins_figure(empty_team)
    assert len(fig.data) == 0
    assert "No completed matches" in fig.layout.annotations[0].text

    empty_venue = venue_outcome_table(empty_matches)
    venue_fig = charts.venue_outcome_figure(empty_venue)
    assert len(venue_fig.data) == 0
    assert "No venue data" in venue_fig.layout.annotations[0].text


def test_wrap_label():
    assert charts.wrap_label("Short", 25) == "Short"
    long = "Rajiv Gandhi International Stadium"
    wrapped = charts.wrap_label(long, 16)
    assert "<br>" in wrapped
    assert wrapped.replace("<br>", " ") == long


def test_charts_do_not_mutate_tables(real_prepared):
    table = venue_outcome_table(_season_frames(real_prepared), top_n=12)
    before = table.copy(deep=True)
    charts.venue_outcome_figure(table)
    assert table.equals(before)
