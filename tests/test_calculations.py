from __future__ import annotations

import pandas as pd
import pytest

from dashboard.calculations import (
    ball_by_ball_match_count,
    batter_stats,
    boundary_totals,
    bowling_stats,
    enrich_deliveries,
    enrich_matches,
    result_type_table,
    season_ball_coverage,
    season_finals,
    team_win_counts,
    top_run_scorer,
    top_wicket_taker,
    toss_decision_table,
    venue_outcome_table,
    winner_summary,
)


@pytest.fixture()
def mini_enriched(mini_deliveries, mini_matches):
    return enrich_deliveries(mini_deliveries, mini_matches)


@pytest.fixture()
def mini_2024(mini_enriched):
    return mini_enriched.query("season == 2024")


@pytest.fixture()
def mini_2025(mini_enriched):
    return mini_enriched.query("season == 2025")


@pytest.fixture()
def mini_all(mini_enriched):
    return mini_enriched


@pytest.fixture()
def matches(mini_matches):
    return enrich_matches(mini_matches)


def test_boundary_totals_use_batsman_runs(mini_2024, mini_2025, mini_all):
    # The extra-runs delivery must never be counted as a boundary.
    assert boundary_totals(mini_2024) == (4, 4)
    assert boundary_totals(mini_2025) == (2, 2)
    assert boundary_totals(mini_all) == (6, 6)


def test_orange_cap_by_season_and_all(mini_2024, mini_2025, mini_all):
    assert top_run_scorer(mini_2024).name == "Batter Two"
    assert top_run_scorer(mini_2024).value == 20
    assert top_run_scorer(mini_2025).name == "Batter One"
    assert top_run_scorer(mini_2025).value == 14
    assert top_run_scorer(mini_all).name == "Batter Two"
    assert top_run_scorer(mini_all).value == 26


def test_purple_cap_excludes_run_out_and_breaks_tie_on_runs(mini_2024, mini_all):
    assert top_wicket_taker(mini_2024).name == "Bowler One"
    assert top_wicket_taker(mini_2024).value == 2
    # Both have two wickets; Bowler Two conceded fewer runs and ranks first.
    assert top_wicket_taker(mini_all).name == "Bowler Two"


def test_batting_stats_known_values(mini_2024):
    stats = batter_stats(mini_2024, "Batter One")
    assert stats.has_data is True
    assert stats.runs == 11
    assert stats.sixes == 1
    assert stats.fours == 1
    # 4 legal balls in match 1 plus 1 legal ball in match 2; the 5-run
    # extra delivery is excluded from balls faced but is still a match.
    assert stats.balls_faced == 5
    assert stats.strike_rate == pytest.approx(220.0)
    assert stats.matches == 2


def test_batting_stats_zero_balls_is_safe(mini_deliveries):
    extra_only = mini_deliveries[
        (mini_deliveries["match_id"] == 2) & (mini_deliveries["extra_runs"] > 0)
    ]
    stats = batter_stats(extra_only, "Batter One")
    assert stats.has_data is True
    assert stats.runs == 0
    assert stats.balls_faced == 0
    assert stats.strike_rate is None


def test_missing_player_returns_empty_batting_stats(mini_2024):
    stats = batter_stats(mini_2024, "Nobody")
    assert stats.has_data is False
    assert stats.runs == 0
    assert stats.strike_rate is None


def test_bowling_stats_known_values(mini_2024):
    stats = bowling_stats(mini_2024, "Bowler One")
    assert stats.has_data is True
    assert stats.wickets == 2
    assert stats.legal_balls == 10
    assert stats.runs_conceded == 36
    assert stats.economy == pytest.approx(21.6)
    assert stats.average == pytest.approx(18.0)
    assert stats.strike_rate == pytest.approx(5.0)


def test_bowling_zero_wickets_uses_none_for_average_and_strike_rate(mini_2024):
    stats = bowling_stats(mini_2024, "Bowler Three")
    assert stats.wickets == 0
    assert stats.economy == pytest.approx(16.0)
    assert stats.average is None
    assert stats.strike_rate is None


def test_player_with_no_bowling_records(mini_2024):
    stats = bowling_stats(mini_2024, "Batter One")
    assert stats.has_data is False
    assert stats.wickets == 0
    assert stats.economy is None
    assert stats.average is None
    assert stats.strike_rate is None


def test_team_win_counts_excludes_no_result(matches):
    table = team_win_counts(matches)
    assert table.to_dict("records") == [
        {"team": "Alpha", "wins": 2},
        {"team": "Gamma", "wins": 2},
        {"team": "Beta", "wins": 1},
    ]


def test_venue_outcome_table(mini_matches):
    table = venue_outcome_table(enrich_matches(mini_matches), top_n=12)
    ground_a = table.set_index("venue").loc["Ground A"]
    ground_b = table.set_index("venue").loc["Ground B"]
    assert ground_a["No Results"] == 0
    assert ground_a["Wins by Runs"] == 1
    assert ground_a["Wins by Wickets"] == 2
    assert ground_a["Super Over"] == 1
    assert ground_a["total"] == 4
    assert ground_b["No Results"] == 1
    assert ground_b["total"] == 1


def test_toss_decision_distribution_excludes_no_result(matches):
    table = toss_decision_table(matches).set_index("decision")
    assert table.loc["Bat", "count"] == 2
    assert table.loc["Field", "count"] == 3
    assert table.loc["Bat", "share"] == pytest.approx(40.0)
    assert table.loc["Field", "share"] == pytest.approx(60.0)


def test_result_type_distribution(mini_matches):
    table = result_type_table(enrich_matches(mini_matches)).set_index("result_type")
    assert table.loc["Runs", "count"] == 2
    assert table.loc["Wickets", "count"] == 2
    assert table.loc["Super Over", "count"] == 1
    assert table["share"].sum() == pytest.approx(100.0)


def test_season_finals_and_winner_summary(mini_matches):
    finals = season_finals(mini_matches)
    assert finals.set_index("season").loc[2024, "match_id"] == 4
    assert finals.set_index("season").loc[2025, "match_id"] == 6

    w2024 = winner_summary(finals, 2024)
    assert w2024.available is True
    assert w2024.team == "Alpha"
    assert w2024.final_match_id == 4

    w2025 = winner_summary(finals, 2025)
    assert w2025.team == "Beta"

    wall = winner_summary(finals, None)
    assert wall.team == "Alpha"
    assert wall.titles == 1
    assert wall.tied_with == ("Beta",)

    missing = winner_summary(finals, 1999)
    assert missing.available is False
    assert missing.team is None


def test_winner_unavailable_when_final_has_no_winner(mini_matches):
    matches = mini_matches.copy()
    matches.loc[matches["match_id"] == 4, "winner"] = "No Result"
    matches.loc[matches["match_id"] == 4, "result"] = "no result"
    finals = season_finals(matches)
    info = winner_summary(finals, 2024)
    assert info.available is False
    assert info.team is None


def test_empty_inputs_are_safe():
    empty_deliveries = pd.DataFrame(
        columns=[
            "match_id", "inning", "batting_team", "bowling_team", "over", "ball",
            "batter", "bowler", "non_striker", "batsman_runs", "extra_runs",
            "total_runs", "is_wicket", "dismissal_kind", "player_dismissed",
        ]
    )
    empty_matches = pd.DataFrame(
        columns=[
            "match_id", "season", "team1", "team2", "winner", "result", "venue",
        ]
    )
    assert boundary_totals(empty_deliveries) == (0, 0)
    assert top_run_scorer(empty_deliveries) is None
    assert top_wicket_taker(empty_deliveries) is None
    assert batter_stats(empty_deliveries, "Nobody").has_data is False
    assert bowling_stats(empty_deliveries, "Nobody").has_data is False
    assert team_win_counts(empty_matches).empty
    assert venue_outcome_table(empty_matches).empty
    assert toss_decision_table(empty_matches).empty
    assert result_type_table(empty_matches).empty
    assert season_finals(empty_matches).empty
    assert winner_summary(empty_matches, None).available is False
    assert ball_by_ball_match_count(empty_deliveries) == 0
    assert season_ball_coverage(empty_matches, empty_deliveries).empty


def test_season_ball_coverage(real_bundle, real_prepared):
    coverage = season_ball_coverage(real_prepared.matches, real_prepared.deliveries)
    assert len(coverage) == 18
    assert coverage["matches"].sum() == 1079
    assert coverage["covered"].sum() == 433
    assert coverage["coverage_pct"].between(0, 100).all()


def test_real_2025_regression(real_prepared):
    season = 2025
    d = real_prepared.deliveries.query("season == @season")
    m = real_prepared.matches.query("season == @season")
    info = winner_summary(real_prepared.finals, season)
    assert info.team == "Mumbai Indians"
    assert top_run_scorer(d).name == "Rohit Sharma"
    assert top_run_scorer(d).value == 404
    assert top_wicket_taker(d).name == "Hardik Pandya"
    assert top_wicket_taker(d).value == 11
    assert boundary_totals(d) == (445, 726)
    assert ball_by_ball_match_count(d) == 26
    assert len(m) == 64


def test_real_all_time_regression(real_prepared):
    assert top_run_scorer(real_prepared.deliveries).name == "Virat Kohli"
    assert top_run_scorer(real_prepared.deliveries).value == 2777
    assert top_wicket_taker(real_prepared.deliveries).name == "Harbhajan Singh"
    assert top_wicket_taker(real_prepared.deliveries).value == 101
    assert boundary_totals(real_prepared.deliveries) == (5804, 11120)


def test_enrichment_does_not_duplicate_deliveries(real_bundle, real_prepared):
    assert len(real_prepared.deliveries) == len(real_bundle.deliveries)
    assert real_prepared.deliveries["season"].notna().all()
    assert real_prepared.deliveries["match_id"].nunique() == 433
