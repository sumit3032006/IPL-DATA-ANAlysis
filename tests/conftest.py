"""Shared test fixtures for the IPL dashboard."""

from __future__ import annotations

import pandas as pd
import pytest


@pytest.fixture(scope="session")
def mini_matches() -> pd.DataFrame:
    """Six-match fixture with known winners, venues, tosses and result types."""

    return pd.DataFrame(
        [
            {
                "match_id": 1, "season": 2024, "date": pd.Timestamp("2024-04-01"),
                "city": "City A", "venue": "Ground A",
                "team1": "Alpha", "team2": "Beta",
                "toss_winner": "Alpha", "toss_decision": "bat",
                "winner": "Alpha", "result": "runs", "result_margin": 10,
                "player_of_match": "Batter Two",
            },
            {
                "match_id": 2, "season": 2024, "date": pd.Timestamp("2024-04-02"),
                "city": "City A", "venue": "Ground A",
                "team1": "Beta", "team2": "Gamma",
                "toss_winner": "Beta", "toss_decision": "field",
                "winner": "Gamma", "result": "wickets", "result_margin": 3,
                "player_of_match": "Batter Three",
            },
            {
                "match_id": 3, "season": 2024, "date": pd.Timestamp("2024-04-03"),
                "city": "City B", "venue": "Ground B",
                "team1": "Alpha", "team2": "Gamma",
                "toss_winner": "Gamma", "toss_decision": "field",
                "winner": "No Result", "result": "no result", "result_margin": 0,
                "player_of_match": "No Award",
            },
            {
                "match_id": 4, "season": 2024, "date": pd.Timestamp("2024-04-04"),
                "city": "City A", "venue": "Ground A",
                "team1": "Alpha", "team2": "Beta",
                "toss_winner": "Alpha", "toss_decision": "field",
                "winner": "Alpha", "result": "tie", "result_margin": 0,
                "player_of_match": "Batter One",
            },
            {
                "match_id": 5, "season": 2025, "date": pd.Timestamp("2025-04-01"),
                "city": "City C", "venue": "Ground C",
                "team1": "Alpha", "team2": "Gamma",
                "toss_winner": "Gamma", "toss_decision": "bat",
                "winner": "Gamma", "result": "runs", "result_margin": 20,
                "player_of_match": "Batter One",
            },
            {
                "match_id": 6, "season": 2025, "date": pd.Timestamp("2025-04-02"),
                "city": "City A", "venue": "Ground A",
                "team1": "Beta", "team2": "Gamma",
                "toss_winner": "Beta", "toss_decision": "field",
                "winner": "Beta", "result": "wickets", "result_margin": 5,
                "player_of_match": "Batter Two",
            },
        ]
    )


@pytest.fixture(scope="session")
def mini_deliveries() -> pd.DataFrame:
    """Hand-built deliveries with known boundaries, wickets and extras."""

    rows = [
        # Match 1, Alpha innings vs Beta.  Bowler One takes two wickets.
        (1, 1, "Alpha", "Beta", 1, 1, "Batter One", "Bowler One", "Batter Two", 6, 0, 6, 0, "No Dismissal", "No Dismissal"),
        (1, 1, "Alpha", "Beta", 1, 2, "Batter One", "Bowler One", "Batter Two", 4, 0, 4, 0, "No Dismissal", "No Dismissal"),
        (1, 1, "Alpha", "Beta", 1, 3, "Batter One", "Bowler One", "Batter Two", 1, 0, 1, 0, "No Dismissal", "No Dismissal"),
        (1, 1, "Alpha", "Beta", 1, 4, "Batter One", "Bowler One", "Batter Two", 0, 0, 0, 1, "caught", "Batter One"),
        (1, 1, "Alpha", "Beta", 1, 5, "Batter Two", "Bowler One", "Batter One", 6, 0, 6, 0, "No Dismissal", "No Dismissal"),
        (1, 1, "Alpha", "Beta", 1, 6, "Batter Two", "Bowler One", "Batter One", 6, 0, 6, 0, "No Dismissal", "No Dismissal"),
        (1, 1, "Alpha", "Beta", 2, 1, "Batter Two", "Bowler One", "Batter One", 0, 1, 1, 0, "No Dismissal", "No Dismissal"),
        (1, 1, "Alpha", "Beta", 2, 2, "Batter Two", "Bowler One", "Batter One", 2, 0, 2, 0, "No Dismissal", "No Dismissal"),
        (1, 1, "Alpha", "Beta", 2, 3, "Batter Three", "Bowler One", "Batter Two", 0, 0, 0, 1, "bowled", "Batter Three"),
        (1, 1, "Alpha", "Beta", 2, 4, "Batter Three", "Bowler One", "Batter Two", 4, 0, 4, 0, "No Dismissal", "No Dismissal"),
        # Match 2, Gamma innings vs Alpha.  Run out excluded; wide-themed extra charged.
        (2, 1, "Gamma", "Alpha", 1, 1, "Batter Three", "Bowler Three", "Batter One", 4, 0, 4, 0, "No Dismissal", "No Dismissal"),
        (2, 1, "Gamma", "Alpha", 1, 2, "Batter Three", "Bowler Three", "Batter One", 4, 0, 4, 0, "No Dismissal", "No Dismissal"),
        (2, 1, "Gamma", "Alpha", 1, 3, "Batter Three", "Bowler Three", "Batter One", 0, 0, 0, 1, "run out", "Batter Three"),
        (2, 1, "Gamma", "Alpha", 1, 4, "Batter One", "Bowler Two", "Batter Three", 0, 0, 0, 1, "caught", "Batter One"),
        (2, 1, "Gamma", "Alpha", 1, 5, "Batter One", "Bowler Two", "Batter Three", 0, 5, 5, 0, "No Dismissal", "No Dismissal"),
        # Match 4, a tie with a recorded winner (tie-break).
        (4, 1, "Alpha", "Beta", 1, 1, "Batter Two", "Bowler One", "Batter One", 6, 0, 6, 0, "No Dismissal", "No Dismissal"),
        # Match 5, 2025.
        (5, 1, "Alpha", "Gamma", 1, 1, "Batter One", "Bowler Two", "Batter Two", 6, 0, 6, 0, "No Dismissal", "No Dismissal"),
        (5, 1, "Alpha", "Gamma", 1, 2, "Batter One", "Bowler Two", "Batter Two", 4, 0, 4, 0, "No Dismissal", "No Dismissal"),
        (5, 1, "Alpha", "Gamma", 1, 3, "Batter One", "Bowler Two", "Batter Two", 4, 0, 4, 0, "No Dismissal", "No Dismissal"),
        # Match 6, 2025.
        (6, 1, "Beta", "Gamma", 1, 1, "Batter Two", "Bowler Two", "Batter One", 6, 0, 6, 0, "No Dismissal", "No Dismissal"),
        (6, 1, "Beta", "Gamma", 1, 2, "Batter Two", "Bowler Two", "Batter One", 0, 0, 0, 1, "bowled", "Batter Two"),
    ]
    return pd.DataFrame(
        rows,
        columns=[
            "match_id", "inning", "batting_team", "bowling_team", "over", "ball",
            "batter", "bowler", "non_striker", "batsman_runs", "extra_runs",
            "total_runs", "is_wicket", "dismissal_kind", "player_dismissed",
        ],
    )


@pytest.fixture(scope="session")
def real_bundle():
    from dashboard.data_loader import load_datasets

    return load_datasets()


@pytest.fixture(scope="session")
def real_prepared(real_bundle):
    from dashboard.calculations import prepare_datasets

    return prepare_datasets(real_bundle)


@pytest.fixture(scope="session")
def real_report(real_bundle):
    from dashboard.data_validation import validate_datasets

    return validate_datasets(real_bundle)
