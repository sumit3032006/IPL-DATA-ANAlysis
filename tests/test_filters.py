from __future__ import annotations

import pandas as pd

from dashboard.filters import (
    ALL_SEASONS_LABEL,
    batter_options,
    bowler_options,
    default_index,
    filter_season,
    season_label,
    season_options,
    season_short_label,
)


def test_season_options_sorted_desc(real_bundle):
    seasons = season_options(real_bundle.matches)
    assert seasons == sorted(seasons, reverse=True)
    assert seasons[0] == 2025
    assert seasons[-1] == 2008
    assert len(seasons) == 18


def test_filter_all_returns_original_frame(mini_matches):
    assert filter_season(mini_matches, None) is mini_matches
    assert filter_season(mini_matches, ALL_SEASONS_LABEL) is mini_matches


def test_filter_season_returns_expected_rows(mini_matches):
    filtered = filter_season(mini_matches, 2024)
    assert len(filtered) == 4
    assert set(filtered["season"]) == {2024}
    assert len(mini_matches) == 6  # source untouched


def test_filter_missing_season_returns_empty(mini_matches):
    filtered = filter_season(mini_matches, 1999)
    assert filtered.empty
    assert list(filtered.columns) == list(mini_matches.columns)


def test_filter_without_season_column_raises():
    frame = pd.DataFrame({"x": [1]})
    try:
        filter_season(frame, 2024)
    except KeyError as exc:
        assert "season" in str(exc)
    else:
        raise AssertionError("Expected KeyError")


def test_batter_and_bowler_options_are_sorted(mini_deliveries):
    batters = batter_options(mini_deliveries)
    bowlers = bowler_options(mini_deliveries)
    assert batters == ["Batter One", "Batter Three", "Batter Two"]
    assert bowlers == ["Bowler One", "Bowler Three", "Bowler Two"]


def test_season_specific_options(mini_deliveries):
    season_2025 = mini_deliveries[mini_deliveries["match_id"].isin([5, 6])]
    assert batter_options(season_2025) == ["Batter One", "Batter Two"]
    assert bowler_options(season_2025) == ["Bowler Two"]


def test_empty_options():
    empty = pd.DataFrame(columns=["batter", "bowler"])
    assert batter_options(empty) == []
    assert bowler_options(empty) == []


def test_default_index_handles_missing_preferred():
    options = ["A", "B", "C"]
    assert default_index(options, "C") == 2
    assert default_index(options, "Z") == 0
    assert default_index(options, None) == 0
    assert default_index([], "A") == 0


def test_season_labels():
    assert season_label(None) == ALL_SEASONS_LABEL
    assert season_label(2024) == "2024 season"
    assert season_short_label(None) == ALL_SEASONS_LABEL
    assert season_short_label(2024) == "2024"
