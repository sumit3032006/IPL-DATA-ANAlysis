"""Season and player filter helpers."""

from __future__ import annotations

import pandas as pd


ALL_SEASONS_LABEL = "All Seasons"


def season_options(matches: pd.DataFrame) -> list[int]:
    """Return valid seasons in descending order (latest first)."""

    if matches.empty or "season" not in matches.columns:
        return []
    seasons = pd.to_numeric(matches["season"], errors="coerce").dropna().astype(int)
    return sorted(seasons.unique().tolist(), reverse=True)


def filter_season(df: pd.DataFrame, season: int | None) -> pd.DataFrame:
    """Filter a frame by season without mutating it.

    ``None`` means all seasons and returns the original frame.  A season that
    is absent returns an empty frame with the original columns.
    """

    if season is None or season == ALL_SEASONS_LABEL:
        return df
    if "season" not in df.columns:
        raise KeyError("Season filtering requires a 'season' column.")
    return df[df["season"].eq(season)]


def batter_options(deliveries: pd.DataFrame) -> list[str]:
    """Sorted batter names available in the supplied frame."""

    if deliveries.empty or "batter" not in deliveries.columns:
        return []
    names = deliveries["batter"].dropna().astype(str).str.strip()
    return sorted({name for name in names if name}, key=str.casefold)


def bowler_options(deliveries: pd.DataFrame) -> list[str]:
    """Sorted bowler names available in the supplied frame."""

    if deliveries.empty or "bowler" not in deliveries.columns:
        return []
    names = deliveries["bowler"].dropna().astype(str).str.strip()
    return sorted({name for name in names if name}, key=str.casefold)


def default_index(options: list[str], preferred: str | None) -> int:
    """Return a safe selectbox index for a preferred option."""

    if not options:
        return 0
    if preferred is not None:
        try:
            return options.index(preferred)
        except ValueError:
            pass
    return 0


def season_label(season: int | None) -> str:
    return ALL_SEASONS_LABEL if season is None else f"{int(season)} season"


def season_short_label(season: int | None) -> str:
    return ALL_SEASONS_LABEL if season is None else str(int(season))
