"""Cricket calculations used by the IPL Analytics Dashboard.

All player-level metrics are derived from the ball-by-ball deliveries data.
Match-level metrics use the complete matches table.  Every formula that is
affected by a limitation of the supplied schema is documented in the README
and in the dashboard's methodology panel.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

if TYPE_CHECKING:  # pragma: no cover - typing only
    from .data_loader import DatasetBundle


# Dismissal kinds that are never credited to the bowler.
NON_BOWLER_DISMISSALS = frozenset(
    {
        "run out",
        "retired hurt",
        "retired not out",
        "retired out",
        "obstructing the field",
    }
)

OUTCOME_ORDER = ["No Results", "Wins by Runs", "Wins by Wickets", "Super Over"]
RESULT_TYPE_ORDER = ["Runs", "Wickets", "Super Over"]
TOSS_ORDER = ["Bat", "Field"]

NO_RESULT_TOKEN = "No Result"


@dataclass(frozen=True)
class PreparedData:
    """Enriched frames shared by all dashboard sections."""

    deliveries: pd.DataFrame
    matches: pd.DataFrame
    finals: pd.DataFrame
    players: pd.DataFrame
    season_stats: pd.DataFrame
    teams: pd.DataFrame


@dataclass(frozen=True)
class WinnerInfo:
    team: str | None
    season: int | None
    scope: str
    available: bool
    titles: int | None = None
    tied_with: tuple[str, ...] = ()
    note: str = ""
    final_match_id: int | None = None


@dataclass(frozen=True)
class Leader:
    name: str
    value: int
    matches: int = 0


@dataclass(frozen=True)
class BatterStats:
    player: str | None
    runs: int = 0
    sixes: int = 0
    fours: int = 0
    balls_faced: int = 0
    strike_rate: float | None = None
    matches: int = 0
    has_data: bool = False


@dataclass(frozen=True)
class BowlerStats:
    player: str | None
    wickets: int = 0
    runs_conceded: int = 0
    legal_balls: int = 0
    economy: float | None = None
    average: float | None = None
    strike_rate: float | None = None
    matches: int = 0
    has_data: bool = False


def _require_columns(df: pd.DataFrame, columns: list[str], label: str) -> None:
    missing = [col for col in columns if col not in df.columns]
    if missing:
        raise ValueError(f"{label} is missing required column(s): {', '.join(missing)}")


def _add_delivery_flags(deliveries: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with derived ball flags (no season merge required)."""

    _require_columns(
        deliveries,
        ["match_id", "batter", "bowler", "batsman_runs", "extra_runs", "total_runs",
         "is_wicket", "dismissal_kind"],
        "deliveries",
    )
    d = deliveries.copy()
    dismissal = d["dismissal_kind"].astype("string").str.strip().str.lower()
    d["is_legal_ball"] = d["extra_runs"].eq(0)
    d["is_bowler_wicket"] = d["is_wicket"].eq(1) & ~dismissal.isin(NON_BOWLER_DISMISSALS)
    d["is_six"] = d["batsman_runs"].eq(6)
    d["is_four"] = d["batsman_runs"].eq(4)
    # The schema has no extras_type.  Every extra is treated as bowler-charged
    # (wide/no-ball) and therefore no extra delivery is a legal ball.
    d["bowler_runs_conceded"] = d["total_runs"]
    return d


def _ensure_delivery_flags(deliveries: pd.DataFrame) -> pd.DataFrame:
    needed = {"is_legal_ball", "is_bowler_wicket", "is_six", "is_four"}
    if needed.issubset(deliveries.columns):
        return deliveries
    return _add_delivery_flags(deliveries)


def _normalise_token(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip()


def enrich_matches(matches: pd.DataFrame) -> pd.DataFrame:
    """Add winner/outcome flags without changing the source table."""

    _require_columns(
        matches,
        ["match_id", "season", "team1", "team2", "winner", "result", "venue"],
        "matches",
    )
    m = matches.copy()
    winner = _normalise_token(m["winner"])
    result = _normalise_token(m["result"]).str.lower()

    has_winner = (
        winner.notna()
        & winner.ne("")
        & winner.str.lower().ne(NO_RESULT_TOKEN.lower())
        & result.ne("no result")
    )
    m["has_winner"] = has_winner.fillna(False)

    outcome = pd.Series("Other", index=m.index, dtype="object")
    outcome.loc[result.eq("no result")] = "No Results"
    outcome.loc[result.eq("tie")] = "Super Over"
    outcome.loc[result.eq("runs")] = "Wins by Runs"
    outcome.loc[result.eq("wickets")] = "Wins by Wickets"
    m["outcome_type"] = outcome

    result_type = pd.Series("Other", index=m.index, dtype="object")
    result_type.loc[result.eq("runs")] = "Runs"
    result_type.loc[result.eq("wickets")] = "Wickets"
    result_type.loc[result.eq("tie")] = "Super Over"
    m["result_type"] = result_type
    return m


def _ensure_match_flags(matches: pd.DataFrame) -> pd.DataFrame:
    if {"has_winner", "outcome_type", "result_type"}.issubset(matches.columns):
        return matches
    return enrich_matches(matches)


def enrich_deliveries(deliveries: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    """Attach season to each delivery using a verified one-to-many relationship."""

    _require_columns(matches, ["match_id", "season"], "matches")
    season_map = matches[["match_id", "season"]].drop_duplicates()
    if season_map["match_id"].duplicated().any():
        raise ValueError("matches.match_id is not unique; cannot attach seasons safely.")

    d = _add_delivery_flags(deliveries)
    enriched = d.merge(
        season_map,
        on="match_id",
        how="left",
        validate="many_to_one",
        sort=False,
    )
    if enriched["season"].isna().any():
        orphan_count = int(enriched["season"].isna().sum())
        raise ValueError(
            f"{orphan_count} delivery row(s) reference a match_id that is not in "
            "matches.csv. Fix the referential integrity before using the dashboard."
        )
    enriched["season"] = enriched["season"].astype("int64")
    return enriched


def season_finals(matches: pd.DataFrame) -> pd.DataFrame:
    """Return the last recorded match of each season.

    The dataset has no explicit ``final``/``playoff`` marker.  The last match by
    match_id is used as the season decider, matching the existing DAX measure.
    """

    m = _ensure_match_flags(matches)
    finals = (
        m.sort_values(["season", "match_id"], kind="mergesort")
        .groupby("season", as_index=False)
        .tail(1)
        .sort_values("season")
        .reset_index(drop=True)
    )
    return finals


def prepare_datasets(bundle: "DatasetBundle") -> PreparedData:
    """Build the enriched data frames used by every dashboard section."""

    matches = enrich_matches(bundle.matches)
    deliveries = enrich_deliveries(bundle.deliveries, bundle.matches)
    return PreparedData(
        deliveries=deliveries,
        matches=matches,
        finals=season_finals(matches),
        players=bundle.players,
        season_stats=bundle.season_stats,
        teams=bundle.teams,
    )


def winner_summary(finals: pd.DataFrame, season: int | None) -> WinnerInfo:
    """Resolve the season winner (or the most-titled team for all seasons)."""

    if finals is None or finals.empty:
        return WinnerInfo(
            team=None,
            season=season,
            scope="all" if season is None else "season",
            available=False,
            note="No season-end match is available in the dataset.",
        )

    finals = _ensure_match_flags(finals)
    completed = finals[finals["has_winner"].fillna(False)].copy()
    if season is None:
        if completed.empty:
            return WinnerInfo(
                team=None, season=None, scope="all", available=False,
                note="No completed season-end match is available.",
            )
        counts = (
            completed.groupby("winner", as_index=False)
            .size()
            .sort_values(["size", "winner"], ascending=[False, True])
        )
        top_count = int(counts.iloc[0]["size"])
        leaders = counts.loc[counts["size"].eq(top_count), "winner"].tolist()
        leader = leaders[0]
        return WinnerInfo(
            team=str(leader),
            season=None,
            scope="all",
            available=True,
            titles=top_count,
            tied_with=tuple(str(x) for x in leaders[1:]),
            note=(
                "Team with the most final-match wins across all seasons; the "
                "dataset has no explicit final marker."
            ),
        )

    row = finals[finals["season"].eq(season)]
    if row.empty:
        return WinnerInfo(
            team=None,
            season=season,
            scope="season",
            available=False,
            note=f"Season {season} is not present in the dataset.",
        )
    record = row.iloc[0]
    if not bool(record.get("has_winner", False)):
        return WinnerInfo(
            team=None,
            season=season,
            scope="season",
            available=False,
            final_match_id=int(record["match_id"]),
            note=(
                "The last recorded match of this season has no winner, so a "
                "season champion cannot be established."
            ),
        )
    team = str(record["winner"])
    titles = int(completed["winner"].eq(team).sum()) if not completed.empty else None
    return WinnerInfo(
        team=team,
        season=int(season),
        scope="season",
        available=True,
        titles=titles,
        note=(
            "Winner of the last recorded match of the season. The dataset does "
            "not contain an explicit final/playoff flag."
        ),
        final_match_id=int(record["match_id"]),
    )


def boundary_totals(deliveries: pd.DataFrame) -> tuple[int, int]:
    """Return (sixes, fours) counted from bat runs, never from total_runs."""

    d = _ensure_delivery_flags(deliveries)
    if d.empty:
        return 0, 0
    return int(d["is_six"].sum()), int(d["is_four"].sum())


def top_run_scorer(deliveries: pd.DataFrame) -> Leader | None:
    """Orange Cap: highest aggregate bat runs in the supplied frame."""

    d = _ensure_delivery_flags(deliveries)
    if d.empty or d["batter"].dropna().empty:
        return None
    grouped = (
        d.groupby("batter", as_index=False)
        .agg(
            runs=("batsman_runs", "sum"),
            sixes=("is_six", "sum"),
            balls=("is_legal_ball", "sum"),
            matches=("match_id", "nunique"),
        )
        .sort_values(["runs", "sixes", "balls", "batter"], ascending=[False, False, True, True])
    )
    row = grouped.iloc[0]
    return Leader(name=str(row["batter"]), value=int(row["runs"]), matches=int(row["matches"]))


def top_wicket_taker(deliveries: pd.DataFrame) -> Leader | None:
    """Purple Cap: highest bowler-credited wicket count in the supplied frame."""

    d = _ensure_delivery_flags(deliveries)
    if d.empty or d["bowler"].dropna().empty:
        return None
    grouped = (
        d.groupby("bowler", as_index=False)
        .agg(
            wickets=("is_bowler_wicket", "sum"),
            runs=("total_runs", "sum"),
            balls=("is_legal_ball", "sum"),
            matches=("match_id", "nunique"),
        )
        .sort_values(["wickets", "runs", "bowler"], ascending=[False, True, True])
    )
    row = grouped.iloc[0]
    if int(row["wickets"]) == 0:
        return None
    return Leader(name=str(row["bowler"]), value=int(row["wickets"]), matches=int(row["matches"]))


def batter_stats(deliveries: pd.DataFrame, player: str | None) -> BatterStats:
    """Batting profile for one player using the supplied (season-filtered) frame."""

    if player is None or deliveries.empty or "batter" not in deliveries.columns:
        return BatterStats(player=player)
    d = _ensure_delivery_flags(deliveries)
    sub = d[d["batter"].eq(player)]
    if sub.empty:
        return BatterStats(player=player)

    runs = int(sub["batsman_runs"].sum())
    balls = int(sub["is_legal_ball"].sum())
    sixes = int(sub["is_six"].sum())
    fours = int(sub["is_four"].sum())
    strike_rate = (runs / balls * 100.0) if balls > 0 else None
    return BatterStats(
        player=player,
        runs=runs,
        sixes=sixes,
        fours=fours,
        balls_faced=balls,
        strike_rate=strike_rate,
        matches=int(sub["match_id"].nunique()),
        has_data=True,
    )


def bowling_stats(deliveries: pd.DataFrame, player: str | None) -> BowlerStats:
    """Bowling profile for one player using the supplied (season-filtered) frame."""

    if player is None or deliveries.empty or "bowler" not in deliveries.columns:
        return BowlerStats(player=player)
    d = _ensure_delivery_flags(deliveries)
    sub = d[d["bowler"].eq(player)]
    if sub.empty:
        return BowlerStats(player=player)

    wickets = int(sub["is_bowler_wicket"].sum())
    legal_balls = int(sub["is_legal_ball"].sum())
    runs = int(sub["total_runs"].sum())
    economy = (runs * 6.0 / legal_balls) if legal_balls > 0 else None
    average = (runs / wickets) if wickets > 0 else None
    strike_rate = (legal_balls / wickets) if wickets > 0 else None
    return BowlerStats(
        player=player,
        wickets=wickets,
        runs_conceded=runs,
        legal_balls=legal_balls,
        economy=economy,
        average=average,
        strike_rate=strike_rate,
        matches=int(sub["match_id"].nunique()),
        has_data=True,
    )


def team_win_counts(matches: pd.DataFrame) -> pd.DataFrame:
    """Count match wins by team, excluding no-result records."""

    m = _ensure_match_flags(matches)
    if m.empty or not m["has_winner"].any():
        return pd.DataFrame(columns=["team", "wins"])
    wins = (
        m.loc[m["has_winner"], "winner"]
        .astype("string")
        .value_counts()
        .rename_axis("team")
        .reset_index(name="wins")
    )
    wins["wins"] = wins["wins"].astype(int)
    wins = wins.sort_values(["wins", "team"], ascending=[False, True]).reset_index(drop=True)
    return wins


def venue_outcome_table(matches: pd.DataFrame, top_n: int | None = 12) -> pd.DataFrame:
    """Venue outcome counts in a fixed category order.

    ``No Results`` contains no-result matches.  ``Super Over`` contains ties
    with a recorded winner because the dataset has no separate super_over flag.
    """

    columns = ["venue", *OUTCOME_ORDER, "total"]
    m = _ensure_match_flags(matches)
    if m.empty:
        return pd.DataFrame(columns=columns)

    work = m.copy()
    work["venue"] = work["venue"].fillna("Unknown venue").astype(str)
    table = (
        work.groupby(["venue", "outcome_type"], dropna=False)
        .size()
        .unstack(fill_value=0)
        .reindex(columns=OUTCOME_ORDER, fill_value=0)
    )
    table["total"] = table[OUTCOME_ORDER].sum(axis=1)
    table = table.sort_values(["total", "venue"], ascending=[False, True])
    if top_n is not None:
        table = table.head(max(int(top_n), 1))
    table = table.sort_values(["total", "venue"], ascending=[True, True]).reset_index()
    for col in OUTCOME_ORDER + ["total"]:
        table[col] = table[col].astype(int)
    return table[columns]


def toss_decision_table(matches: pd.DataFrame) -> pd.DataFrame:
    """Toss decisions among matches that produced a winner (not toss-winner wins)."""

    columns = ["decision", "count", "share"]
    m = _ensure_match_flags(matches)
    completed = m[m["has_winner"]].copy()
    if completed.empty:
        return pd.DataFrame(columns=columns)

    decision = (
        completed["toss_decision"]
        .astype("string")
        .str.strip()
        .str.lower()
        .map({"bat": "Bat", "field": "Field"})
    )
    valid = decision.dropna()
    if valid.empty:
        return pd.DataFrame(columns=columns)
    counts = valid.value_counts().reindex(TOSS_ORDER, fill_value=0)
    total = int(counts.sum())
    return pd.DataFrame(
        {
            "decision": TOSS_ORDER,
            "count": [int(counts[c]) for c in TOSS_ORDER],
            "share": [float(counts[c]) / total * 100.0 for c in TOSS_ORDER],
        }
    )


def result_type_table(matches: pd.DataFrame) -> pd.DataFrame:
    """Winner result types, excluding no-result matches.

    Ties with a recorded winner are labelled ``Super Over`` because a tie must
    have been decided by a tie-break; no explicit super_over column exists.
    """

    columns = ["result_type", "count", "share"]
    m = _ensure_match_flags(matches)
    completed = m[m["has_winner"]].copy()
    if completed.empty:
        return pd.DataFrame(columns=columns)

    result = completed["result_type"].where(completed["result_type"].isin(RESULT_TYPE_ORDER))
    valid = result.dropna()
    if valid.empty:
        return pd.DataFrame(columns=columns)
    counts = valid.value_counts().reindex(RESULT_TYPE_ORDER, fill_value=0)
    total = int(counts.sum())
    return pd.DataFrame(
        {
            "result_type": RESULT_TYPE_ORDER,
            "count": [int(counts[c]) for c in RESULT_TYPE_ORDER],
            "share": [float(counts[c]) / total * 100.0 for c in RESULT_TYPE_ORDER],
        }
    )


def ball_by_ball_match_count(deliveries: pd.DataFrame) -> int:
    if deliveries.empty:
        return 0
    return int(deliveries["match_id"].nunique())


def season_ball_coverage(matches: pd.DataFrame, deliveries: pd.DataFrame) -> pd.DataFrame:
    """Per-season match counts and ball-by-ball coverage."""

    if matches.empty:
        return pd.DataFrame(columns=["season", "matches", "covered", "coverage_pct"])
    all_counts = matches.groupby("season")["match_id"].nunique().rename("matches")
    covered = (
        deliveries.drop_duplicates("match_id")
        .groupby("season")["match_id"].nunique()
        .rename("covered")
    )
    table = pd.concat([all_counts, covered], axis=1).fillna(0)
    table["matches"] = table["matches"].astype(int)
    table["covered"] = table["covered"].astype(int)
    table["coverage_pct"] = np.where(
        table["matches"] > 0, table["covered"] / table["matches"] * 100.0, 0.0
    )
    return table.reset_index()
