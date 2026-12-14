"""Export the dashboard's computed views for the static Embarko deployment.

The local Streamlit app is the source of truth.  This script reuses the same
loader/calculation modules so the public static edition cannot drift from the
local numbers.

Run from the project root:
    python scripts/export_static_data.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.calculations import (
    batter_stats,
    boundary_totals,
    bowling_stats,
    prepare_datasets,
    result_type_table,
    season_ball_coverage,
    team_win_counts,
    top_run_scorer,
    top_wicket_taker,
    toss_decision_table,
    venue_outcome_table,
    winner_summary,
)
from dashboard.data_loader import load_datasets
from dashboard.data_validation import validate_datasets
from dashboard.filters import (
    ALL_SEASONS_LABEL,
    batter_options,
    bowler_options,
    filter_season,
    season_options,
)

OUT = ROOT / "site" / "data.js"


def scope_key(season: int | None) -> str:
    return "all" if season is None else str(season)


def scope_label(season: int | None) -> str:
    return "all seasons" if season is None else f"{season} season"


def build_scope(season, prepared, bundle, player_meta, team_short):
    deliveries = filter_season(prepared.deliveries, season)
    matches = filter_season(prepared.matches, season)

    winner = winner_summary(prepared.finals, season)
    orange = top_run_scorer(deliveries)
    purple = top_wicket_taker(deliveries)
    sixes, fours = boundary_totals(deliveries)

    covered = int(deliveries["match_id"].nunique()) if not deliveries.empty else 0
    total = int(matches["match_id"].nunique()) if not matches.empty else 0
    coverage_pct = (covered / total * 100.0) if total else 0.0

    batters = []
    for name in batter_options(deliveries):
        stats = batter_stats(deliveries, name)
        meta = player_meta.get(name, {})
        batters.append(
            {
                "name": name,
                "runs": stats.runs,
                "sixes": stats.sixes,
                "fours": stats.fours,
                "balls": stats.balls_faced,
                "strikeRate": None if stats.strike_rate is None else round(stats.strike_rate, 2),
                "matches": stats.matches,
                "country": str(meta.get("country", "")),
                "role": str(meta.get("role", "")),
                "battingStyle": str(meta.get("batting_style", "")),
            }
        )

    bowlers = []
    for name in bowler_options(deliveries):
        stats = bowling_stats(deliveries, name)
        meta = player_meta.get(name, {})
        bowlers.append(
            {
                "name": name,
                "wickets": stats.wickets,
                "runsConceded": stats.runs_conceded,
                "legalBalls": stats.legal_balls,
                "economy": None if stats.economy is None else round(stats.economy, 2),
                "average": None if stats.average is None else round(stats.average, 2),
                "strikeRate": None if stats.strike_rate is None else round(stats.strike_rate, 2),
                "matches": stats.matches,
                "country": str(meta.get("country", "")),
                "role": str(meta.get("role", "")),
                "bowlingStyle": str(meta.get("bowling_style", "")),
            }
        )

    toss = toss_decision_table(matches)
    result = result_type_table(matches)
    venues = venue_outcome_table(matches, top_n=12)
    teams = team_win_counts(matches)

    venue_rows = [
        {
            "venue": str(row["venue"]),
            "noResults": int(row["No Results"]),
            "runs": int(row["Wins by Runs"]),
            "wickets": int(row["Wins by Wickets"]),
            "superOver": int(row["Super Over"]),
            "total": int(row["total"]),
        }
        for _, row in venues.iterrows()
    ]
    team_rows = [
        {
            "team": str(row["team"]),
            "short": str(team_short.get(row["team"], "")),
            "wins": int(row["wins"]),
        }
        for _, row in teams.iterrows()
    ]

    return {
        "key": scope_key(season),
        "label": scope_label(season),
        "season": season,
        "matches": total,
        "covered": covered,
        "coveragePct": round(coverage_pct, 2),
        "completed": int(matches["has_winner"].sum()) if not matches.empty else 0,
        "totalVenues": int(matches["venue"].nunique()) if not matches.empty else 0,
        "winner": {
            "team": winner.team,
            "available": winner.available,
            "titles": winner.titles,
            "tiedWith": list(winner.tied_with),
            "note": winner.note,
            "short": team_short.get(winner.team or "", ""),
        },
        "orange": {
            "name": orange.name if orange else None,
            "value": orange.value if orange else 0,
        },
        "purple": {
            "name": purple.name if purple else None,
            "value": purple.value if purple else 0,
        },
        "sixes": sixes,
        "fours": fours,
        "toss": [
            {"label": str(row["decision"]), "count": int(row["count"]), "share": round(float(row["share"]), 2)}
            for _, row in toss.iterrows()
        ],
        "result": [
            {
                "label": str(row["result_type"]),
                "count": int(row["count"]),
                "share": round(float(row["share"]), 2),
            }
            for _, row in result.iterrows()
        ],
        "venues": venue_rows,
        "teams": team_rows,
        "batters": batters,
        "bowlers": bowlers,
        "defaultBatter": orange.name if orange else None,
        "defaultBowler": purple.name if purple else None,
    }


def main() -> None:
    bundle = load_datasets()
    prepared = prepare_datasets(bundle)
    report = validate_datasets(bundle)

    player_meta = bundle.players.set_index("player_name")[
        ["country", "role", "batting_style", "bowling_style"]
    ].to_dict("index")
    team_short = bundle.teams.set_index("team_name")["team_short_name"].to_dict()

    seasons = season_options(prepared.matches)
    scopes = {}
    for season in [None, *seasons]:
        key = scope_key(season)
        scopes[key] = build_scope(season, prepared, bundle, player_meta, team_short)

    coverage = season_ball_coverage(prepared.matches, prepared.deliveries)
    coverage_rows = [
        {
            "season": int(row["season"]),
            "matches": int(row["matches"]),
            "covered": int(row["covered"]),
            "coveragePct": round(float(row["coverage_pct"]), 2),
        }
        for _, row in coverage.iterrows()
    ]
    reconciliation = [
        {
            "metric": str(row["metric"]),
            "compared": int(row["compared_player_seasons"]),
            "exact": int(row["exact_matches"]),
            "exactPct": round(float(row["exact_pct"]), 2),
            "seasonTotal": int(row["aggregate_file_total"]),
            "deliveriesTotal": int(row["deliveries_total"]),
        }
        for _, row in report.reconciliation.iterrows()
    ]

    data = {
        "generatedFrom": "data/ (canonical five CSV files)",
        "defaultSeason": seasons[0] if seasons else None,
        "seasons": seasons,
        "scopes": scopes,
        "quality": {
            "totalMatches": report.total_matches,
            "coveredMatches": report.covered_matches,
            "coveragePct": round(report.coverage_pct, 2),
            "checks": {
                "total": len(report.checks),
                "pass": sum(c.status == "PASS" for c in report.checks),
                "warn": sum(c.status == "WARN" for c in report.checks),
                "fail": sum(c.status == "FAIL" for c in report.checks),
            },
            "warnings": [{"name": c.name, "detail": c.detail} for c in report.warnings],
            "checks": [
                {"name": c.name, "status": c.status, "detail": c.detail}
                for c in report.checks
            ],
            "schema": [
                {
                    "table": str(row["table"]),
                    "rows": int(row["rows"]),
                    "columns": int(row["columns"]),
                    "duplicateRows": int(row["duplicate_rows"]),
                    "memoryMb": round(float(row["memory_mb"]), 2),
                }
                for _, row in report.schema.iterrows()
            ],
            "coverage": coverage_rows,
            "reconciliation": reconciliation,
        },
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    OUT.write_text("window.IPL_DATA=" + payload + ";\n", encoding="utf-8")
    size_kb = OUT.stat().st_size / 1024
    print(f"Wrote {OUT} ({size_kb:,.1f} KB)")
    print(
        f"{len(scopes)} scopes, {len(coverage_rows)} coverage rows, "
        f"{len(reconciliation)} reconciliation rows"
    )


if __name__ == "__main__":
    main()
