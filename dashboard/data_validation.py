"""Data-quality and relationship validation for the IPL dashboard."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .calculations import season_ball_coverage
from .data_loader import (
    INTEGER_COLUMNS,
    REQUIRED_COLUMNS,
    DatasetBundle,
    dataset_copy_status,
)


PASS = "PASS"
WARN = "WARN"
FAIL = "FAIL"


@dataclass(frozen=True)
class QualityCheck:
    name: str
    status: str
    detail: str


@dataclass(frozen=True)
class DataQualityReport:
    checks: tuple[QualityCheck, ...]
    schema: pd.DataFrame
    coverage: pd.DataFrame
    reconciliation: pd.DataFrame
    copy_status: pd.DataFrame
    total_matches: int
    covered_matches: int

    @property
    def coverage_pct(self) -> float:
        if self.total_matches <= 0:
            return 0.0
        return self.covered_matches / self.total_matches * 100.0

    @property
    def failures(self) -> tuple[QualityCheck, ...]:
        return tuple(c for c in self.checks if c.status == FAIL)

    @property
    def warnings(self) -> tuple[QualityCheck, ...]:
        return tuple(c for c in self.checks if c.status == WARN)

    @property
    def has_failures(self) -> bool:
        return bool(self.failures)

    def checks_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            [{"Check": c.name, "Status": c.status, "Detail": c.detail} for c in self.checks]
        )


def _check(name: str, passed: bool, detail: str, warn_only: bool = False) -> QualityCheck:
    if passed:
        return QualityCheck(name, PASS, detail)
    return QualityCheck(name, WARN if warn_only else FAIL, detail)


def _table_schema(bundle: DatasetBundle) -> pd.DataFrame:
    rows = []
    for name in ["deliveries", "matches", "players", "season_stats", "teams"]:
        df = getattr(bundle, name)
        rows.append(
            {
                "table": name,
                "rows": len(df),
                "columns": len(df.columns),
                "duplicate_rows": int(df.duplicated().sum()),
                "memory_mb": round(float(df.memory_usage(deep=True).sum()) / 1024**2, 2),
            }
        )
    return pd.DataFrame(rows)


def _reconciliation(bundle: DatasetBundle) -> pd.DataFrame:
    """Compare season aggregate file with ball-by-ball aggregates.

    Only player-seasons present in both sources can be compared.  Season stats
    cover the whole season, while deliveries cover ~40% of matches, so exact
    agreement is not expected; the table quantifies the mismatch instead of
    silently mixing the two sources.
    """

    season_map = bundle.matches[["match_id", "season"]].drop_duplicates()
    d = bundle.deliveries.merge(
        season_map, on="match_id", how="left", validate="many_to_one", sort=False
    )
    agg = (
        d.groupby(["season", "batter"], as_index=False)
        .agg(
            delivery_runs=("batsman_runs", "sum"),
            delivery_fours=("batsman_runs", lambda s: int((s == 4).sum())),
            delivery_sixes=("batsman_runs", lambda s: int((s == 6).sum())),
        )
        .rename(columns={"batter": "player_name"})
    )
    stats = bundle.season_stats[
        ["season", "player_name", "runs", "fours", "sixes"]
    ].copy()
    merged = stats.merge(agg, on=["season", "player_name"], how="inner")
    if merged.empty:
        return pd.DataFrame(
            columns=[
                "metric", "compared_player_seasons", "exact_matches",
                "exact_pct", "aggregate_file_total", "deliveries_total",
            ]
        )

    rows = []
    for label, stat_col, del_col in [
        ("Runs", "runs", "delivery_runs"),
        ("Fours", "fours", "delivery_fours"),
        ("Sixes", "sixes", "delivery_sixes"),
    ]:
        diff = (merged[stat_col] - merged[del_col]).abs()
        rows.append(
            {
                "metric": label,
                "compared_player_seasons": int(len(merged)),
                "exact_matches": int((diff == 0).sum()),
                "exact_pct": round(float((diff == 0).mean() * 100.0), 2),
                "aggregate_file_total": int(merged[stat_col].sum()),
                "deliveries_total": int(merged[del_col].sum()),
            }
        )
    return pd.DataFrame(rows)


def validate_datasets(bundle: DatasetBundle) -> DataQualityReport:
    """Run structural, referential and reconciliation checks."""

    checks: list[QualityCheck] = []

    # ------------------------------------------------------------------ rows
    table_lengths = {
        "deliveries": len(bundle.deliveries),
        "matches": len(bundle.matches),
        "players": len(bundle.players),
        "season_stats": len(bundle.season_stats),
        "teams": len(bundle.teams),
    }
    empty_tables = [name for name, n in table_lengths.items() if n == 0]
    checks.append(
        _check(
            "Datasets are non-empty",
            not empty_tables,
            "All five datasets contain rows."
            if not empty_tables
            else f"Empty table(s): {', '.join(empty_tables)}.",
        )
    )

    # ------------------------------------------------------------- duplicates
    for name in table_lengths:
        df = getattr(bundle, name)
        duplicates = int(df.duplicated().sum())
        checks.append(
            _check(
                f"No duplicate rows: {name}",
                duplicates == 0,
                f"{duplicates} duplicate row(s)." if duplicates else "No duplicate rows.",
                warn_only=True,
            )
        )

    # -------------------------------------------------------------- primary keys
    pk_specs = [
        ("matches", bundle.matches, ["match_id"]),
        ("players", bundle.players, ["player_id"]),
        ("teams", bundle.teams, ["team_id"]),
        ("season_stats", bundle.season_stats, ["season", "player_name"]),
        (
            "deliveries",
            bundle.deliveries,
            ["match_id", "inning", "over", "ball"],
        ),
    ]
    for label, df, keys in pk_specs:
        duplicates = int(df.duplicated(subset=keys).sum())
        checks.append(
            _check(
                f"Primary key uniqueness: {label}",
                duplicates == 0,
                f"Key {tuple(keys)} has {duplicates} duplicate row(s)."
                if duplicates
                else f"Key {tuple(keys)} is unique ({len(df):,} rows).",
            )
        )

    # ----------------------------------------------------------- required values
    key_columns = {
        "deliveries": [
            "match_id", "inning", "batting_team", "bowling_team", "batter",
            "bowler", "batsman_runs", "extra_runs", "total_runs", "is_wicket",
            "dismissal_kind",
        ],
        "matches": [
            "match_id", "season", "date", "team1", "team2", "venue",
            "toss_winner", "toss_decision", "winner", "result", "result_margin",
        ],
        "players": ["player_id", "player_name"],
        "season_stats": ["season", "player_name", "team_name", "runs", "wickets"],
        "teams": ["team_id", "team_name", "team_short_name"],
    }
    for name, columns in key_columns.items():
        df = getattr(bundle, name)
        nulls = int(df[columns].isna().sum().sum())
        checks.append(
            _check(
                f"No nulls in required fields: {name}",
                nulls == 0,
                f"{nulls} null value(s) found in required fields."
                if nulls
                else "No nulls in required fields.",
            )
        )

    # ------------------------------------------------------------- dates / types
    bad_dates = int(bundle.matches["date"].isna().sum())
    checks.append(
        _check(
            "Match dates parse correctly",
            bad_dates == 0,
            f"{bad_dates} unparseable date(s)." if bad_dates else "All match dates parsed.",
        )
    )

    bad_integer_dtypes = []
    for name, columns in INTEGER_COLUMNS.items():
        df = getattr(bundle, name)
        for col in columns:
            if not pd.api.types.is_integer_dtype(df[col]):
                bad_integer_dtypes.append(f"{name}.{col}")
    checks.append(
        _check(
            "Numeric columns have expected types",
            not bad_integer_dtypes,
            f"Unexpected type(s): {', '.join(bad_integer_dtypes)}."
            if bad_integer_dtypes
            else "All declared numeric columns are numeric.",
        )
    )

    # ------------------------------------------------------------------- domains
    results = set(bundle.matches["result"].dropna().str.lower())
    expected_results = {"runs", "wickets", "tie", "no result"}
    checks.append(
        _check(
            "Match result values are known",
            results.issubset(expected_results),
            f"Unexpected result value(s): {sorted(results - expected_results)}."
            if not results.issubset(expected_results)
            else f"Result values: {', '.join(sorted(results))}.",
            warn_only=True,
        )
    )

    toss_values = set(bundle.matches["toss_decision"].dropna().str.lower())
    checks.append(
        _check(
            "Toss decision values are known",
            toss_values.issubset({"bat", "field"}),
            f"Unexpected toss decision(s): {sorted(toss_values - {'bat', 'field'})}."
            if not toss_values.issubset({"bat", "field"})
            else "Toss decisions are bat/field.",
            warn_only=True,
        )
    )

    invalid_innings = int((~bundle.deliveries["inning"].isin([1, 2])).sum())
    invalid_wicket_flags = int((~bundle.deliveries["is_wicket"].isin([0, 1])).sum())
    negative_runs = int(
        (bundle.deliveries[["batsman_runs", "extra_runs", "total_runs"]] < 0).any(axis=1).sum()
    )
    checks.append(
        _check(
            "Delivery values are valid",
            invalid_innings == 0 and invalid_wicket_flags == 0 and negative_runs == 0,
            (
                f"invalid innings={invalid_innings}, invalid wicket flags="
                f"{invalid_wicket_flags}, negative run rows={negative_runs}"
            ),
        )
    )

    # ----------------------------------------------------------- relationships
    delivery_orphans = int(
        (~bundle.deliveries["match_id"].isin(bundle.matches["match_id"])).sum()
    )
    checks.append(
        _check(
            "deliveries.match_id -> matches.match_id",
            delivery_orphans == 0,
            f"{delivery_orphans} orphan delivery row(s)."
            if delivery_orphans
            else "Every delivery resolves to a match.",
        )
    )

    team_names = set(bundle.teams["team_name"].dropna())
    involved = set(bundle.matches["team1"]) | set(bundle.matches["team2"])
    unknown_teams = sorted(involved - team_names)
    bad_toss = sorted(set(bundle.matches["toss_winner"]) - team_names)
    winners = set(bundle.matches.loc[bundle.matches["winner"] != "No Result", "winner"])
    bad_winners = sorted(winners - team_names)
    checks.append(
        _check(
            "Team identifiers are consistent",
            not unknown_teams and not bad_toss and not bad_winners,
            (
                f"Unknown teams={unknown_teams}, unknown toss winners={bad_toss}, "
                f"unknown match winners={bad_winners}"
            ),
        )
    )

    invalid_winner_side = int(
        (
            (bundle.matches["winner"] != "No Result")
            & (~bundle.matches["winner"].isin(bundle.matches["team1"]))
            & (~bundle.matches["winner"].isin(bundle.matches["team2"]))
        ).sum()
    )
    checks.append(
        _check(
            "Winner is one of the two teams",
            invalid_winner_side == 0,
            f"{invalid_winner_side} winner(s) not participating in the match."
            if invalid_winner_side
            else "Every winner is team1 or team2.",
        )
    )

    stats_player_orphans = sorted(
        set(bundle.season_stats["player_name"]) - set(bundle.players["player_name"])
    )
    checks.append(
        _check(
            "season_stats.player_name -> players.player_name",
            not stats_player_orphans,
            f"{len(stats_player_orphans)} player name(s) missing from players.csv."
            if stats_player_orphans
            else "Every season-stat player exists in players.csv.",
        )
    )

    stats_team_orphans = sorted(
        set(bundle.season_stats["team_name"]) - set(bundle.teams["team_name"])
    )
    checks.append(
        _check(
            "season_stats.team_name -> teams.team_name",
            not stats_team_orphans,
            f"{len(stats_team_orphans)} team name(s) missing from teams.csv."
            if stats_team_orphans
            else "Every season-stat team exists in teams.csv.",
        )
    )

    season_mismatch = sorted(
        set(bundle.season_stats["season"]) - set(bundle.matches["season"])
    )
    checks.append(
        _check(
            "Season values align",
            not season_mismatch,
            f"Seasons absent from matches.csv: {season_mismatch}"
            if season_mismatch
            else "Season stats use seasons present in matches.csv.",
        )
    )

    # --------------------------------------------------------------- coverage
    covered = int(bundle.deliveries["match_id"].nunique())
    total = int(bundle.matches["match_id"].nunique())
    coverage_pct = (covered / total * 100.0) if total else 0.0
    deliveries_with_season = bundle.deliveries.merge(
        bundle.matches[["match_id", "season"]].drop_duplicates(),
        on="match_id",
        how="left",
        validate="many_to_one",
        sort=False,
    )
    checks.append(
        _check(
            "Ball-by-ball match coverage",
            covered == total,
            (
                f"Deliveries cover {covered:,} of {total:,} matches "
                f"({coverage_pct:.1f}%). Player-level KPIs reflect only covered matches."
            ),
            warn_only=True,
        )
    )

    # --------------------------------------------------------- reconciliation
    reconciliation = _reconciliation(bundle)
    if reconciliation.empty:
        checks.append(
            QualityCheck(
                "season_stats reconciliation",
                WARN,
                "No overlapping player-seasons were available for reconciliation.",
            )
        )
    else:
        runs_row = reconciliation.loc[reconciliation["metric"].eq("Runs")].iloc[0]
        checks.append(
            QualityCheck(
                "season_stats reconciliation",
                WARN,
                (
                    f"Only {runs_row['exact_pct']:.1f}% of {int(runs_row['compared_player_seasons']):,} "
                    "overlapping batter-season run totals match exactly. The season "
                    "aggregate file cannot be reconciled with the available ball-by-ball "
                    "sample; player KPIs therefore use deliveries as the single source."
                ),
            )
        )

    # ------------------------------------------------------- schema limitations
    checks.append(
        QualityCheck(
            "Extras classification available",
            WARN,
            "deliveries.csv has no extras_type column. Legal balls exclude every "
            "delivery with extra_runs > 0; byes/leg-byes cannot be separated from "
            "wides/no-balls. See methodology for the documented formula.",
        )
    )
    checks.append(
        QualityCheck(
            "Super-over / final markers available",
            WARN,
            "matches.csv has no super_over or final/playoff marker. Ties with a "
            "recorded winner are labelled Super Over, and the last recorded match "
            "of each season is used as the season decider.",
        )
    )

    # ----------------------------------------------------------------- no result
    inconsistent_no_result = int(
        (
            (bundle.matches["result"].str.lower() == "no result")
            != (bundle.matches["winner"] == "No Result")
        ).sum()
    )
    checks.append(
        _check(
            "No-result records are consistent",
            inconsistent_no_result == 0,
            f"{inconsistent_no_result} row(s) disagree between result and winner."
            if inconsistent_no_result
            else "No-result results and winners agree.",
        )
    )

    ties_nonzero_margin = int(
        ((bundle.matches["result"].str.lower() == "tie") & (bundle.matches["result_margin"] != 0)).sum()
    )
    checks.append(
        _check(
            "Ties have zero margin",
            ties_nonzero_margin == 0,
            f"{ties_nonzero_margin} tie(s) have a non-zero margin."
            if ties_nonzero_margin
            else "All ties have a zero result margin.",
            warn_only=True,
        )
    )

    # ----------------------------------------------------------- copy integrity
    copies = dataset_copy_status(bundle.data_dir.parent)
    if copies.empty:
        copy_ok = False
        copy_detail = "Copy comparison was not available."
    elif not copies["root_copy_exists"].any():
        copy_ok = True
        copy_detail = "No project-root duplicates found; data/ is the only copy."
    elif copies["identical"].fillna(False).all():
        copy_ok = True
        copy_detail = "Project-root and data/ copies are byte-identical for all five files."
    else:
        different = copies.loc[~copies["identical"].fillna(False), "file"].tolist()
        copy_ok = False
        copy_detail = f"Copies differ for: {', '.join(different)}. data/ is canonical."
    checks.append(_check("Dataset copy integrity", copy_ok, copy_detail, warn_only=True))

    # ----------------------------------------------------------- name whitespace
    whitespace_issues = []
    for name, columns in {
        "players": ["player_name"],
        "teams": ["team_name", "team_short_name"],
        "matches": ["team1", "team2", "winner", "venue", "toss_winner"],
        "deliveries": ["batter", "bowler", "batting_team", "bowling_team"],
        "season_stats": ["player_name", "team_name"],
    }.items():
        df = getattr(bundle, name)
        for col in columns:
            stripped = df[col].astype("string").str.strip()
            mismatches = int((stripped != df[col].astype("string")).fillna(False).sum())
            if mismatches:
                whitespace_issues.append(f"{name}.{col} ({mismatches})")
    checks.append(
        _check(
            "Name fields have no surrounding whitespace",
            not whitespace_issues,
            f"Issues: {', '.join(whitespace_issues)}."
            if whitespace_issues
            else "Player, team and venue names are clean.",
            warn_only=True,
        )
    )

    return DataQualityReport(
        checks=tuple(checks),
        schema=_table_schema(bundle),
        coverage=season_ball_coverage(bundle.matches, deliveries_with_season),
        reconciliation=reconciliation,
        copy_status=copies,
        total_matches=total,
        covered_matches=covered,
    )
