"""IPL Analytics Dashboard — Streamlit entry point.

Run with:
    python -m streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from dashboard import calculations as calc
from dashboard import charts
from dashboard import components
from dashboard import filters
from dashboard import styles
from dashboard.data_loader import DATA_DIR, DataLoadError, load_datasets
from dashboard.data_validation import validate_datasets


st.set_page_config(
    page_title="IPL Analytics Dashboard",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_data(show_spinner="Loading IPL datasets…", ttl=3600)
def load_dashboard_data():
    """Load, enrich and validate the canonical data once per cache lifetime."""
    bundle = load_datasets()
    prepared = calc.prepare_datasets(bundle)
    report = validate_datasets(bundle)
    return bundle, prepared, report


def _fmt_int(value: int | None) -> str:
    return "—" if value is None else f"{int(value):,}"


def _fmt_float(value: float | None, digits: int = 2) -> str:
    if value is None:
        return "—"
    try:
        if value != value:  # NaN
            return "—"
    except TypeError:
        return "—"
    return f"{float(value):.{digits}f}"


def _season_key(season: int | None) -> str:
    return "all" if season is None else str(int(season))


def _scope_text(season: int | None) -> str:
    return "all seasons" if season is None else f"{int(season)} season"


def _render_quality_panel(report) -> None:
    with st.expander(
        f"Data quality & methodology  ·  {len(report.warnings)} warning(s)",
        expanded=False,
    ):
        _render_quality_content(report)


def _render_quality_content(report) -> None:
    pass_count = sum(1 for check in report.checks if check.status == "PASS")

    metric_cols = st.columns(3, gap="medium")
    metric_cols[0].metric("Matches in matches.csv", f"{report.total_matches:,}")
    metric_cols[1].metric(
        "Ball-by-ball coverage", f"{report.coverage_pct:.1f}%",
        help=f"{report.covered_matches:,} matches have delivery records",
    )
    metric_cols[2].metric(
        "Validation checks",
        f"{pass_count} pass · {len(report.warnings)} warn",
    )

    st.markdown("#### Validation checks")
    checks = report.checks_frame()
    st.dataframe(checks, hide_index=True, width="stretch", height=300)

    st.markdown("#### Delivery coverage by season")
    coverage = report.coverage.copy()
    coverage["coverage_pct"] = coverage["coverage_pct"].map(lambda value: f"{value:.1f}%")
    coverage = coverage.rename(
        columns={
            "season": "Season",
            "matches": "Matches",
            "covered": "With deliveries",
            "coverage_pct": "Coverage",
        }
    )
    st.dataframe(coverage, hide_index=True, width="stretch", height=280)

    st.markdown("#### Reconciliation with player_season_stats.csv")
    if report.reconciliation.empty:
        st.info("No overlapping player-seasons were available for comparison.")
    else:
        reconciliation = report.reconciliation.rename(
            columns={
                "metric": "Metric",
                "compared_player_seasons": "Player-seasons compared",
                "exact_matches": "Exact matches",
                "exact_pct": "Exact %",
                "aggregate_file_total": "Season-stats total",
                "deliveries_total": "Deliveries total",
            }
        )
        st.dataframe(reconciliation, hide_index=True, width="stretch")

    st.markdown("#### Table summary")
    schema = report.schema.rename(
        columns={
            "table": "Table",
            "rows": "Rows",
            "columns": "Columns",
            "duplicate_rows": "Duplicate rows",
            "memory_mb": "Memory (MB)",
        }
    )
    st.dataframe(schema, hide_index=True, width="stretch")

    st.markdown(
        """
        <div class="methodology">
            <h4>Canonical source and match coverage</h4>
            <p>
                The dashboard reads only from <code>data/</code>. The project-root
                duplicate CSVs are compared by SHA-256 but never loaded or combined.
                Match-level charts use all matches in <code>matches.csv</code>.
                Player-level cards and the batting/bowling panels use the
                ball-by-ball deliveries that are actually present.
            </p>

            <h4>Batting formulas</h4>
            <ul>
                <li><strong>Runs</strong> = sum of <code>batsman_runs</code>.</li>
                <li><strong>Sixes</strong> = count of deliveries where
                    <code>batsman_runs = 6</code>; fours use
                    <code>batsman_runs = 4</code>. <code>total_runs</code> is never
                    used for boundary counts.</li>
                <li><strong>Balls faced</strong> = deliveries with
                    <code>extra_runs = 0</code>.</li>
                <li><strong>Strike rate</strong> = runs ÷ balls faced × 100.
                    A zero-ball player shows an em dash rather than a fabricated value.</li>
            </ul>

            <h4>Bowling formulas</h4>
            <ul>
                <li><strong>Wickets</strong> = wicket deliveries excluding run outs,
                    retired hurt/out and obstructing the field.</li>
                <li><strong>Legal balls</strong> = deliveries with
                    <code>extra_runs = 0</code>.</li>
                <li><strong>Economy</strong> = runs conceded ÷ legal overs, where
                    legal overs = legal balls ÷ 6.</li>
                <li><strong>Average</strong> = runs conceded ÷ wickets.</li>
                <li><strong>Strike rate</strong> = legal balls ÷ wickets.</li>
                <li>If wickets are zero, average and strike rate are shown as an
                    em dash. If legal balls are zero, economy is shown as an em dash.</li>
            </ul>

            <h4>Documented schema limitations</h4>
            <p>
                <code>deliveries.csv</code> has no <code>extras_type</code> column.
                Consequently every extra delivery is treated as illegal and charged
                to the bowler. Wides/no-balls cannot be separated from byes/leg-byes;
                balls faced and economy are therefore conservative proxies for the
                supplied schema. <code>matches.csv</code> has no explicit
                <code>super_over</code> or final/playoff marker: ties with a recorded
                winner are labelled <em>Super Over</em>, and the last recorded match of
                each season is treated as the season decider.
            </p>

            <h4>Why player_season_stats is not used for KPIs</h4>
            <p>
                Its season totals do not reconcile with the available ball-by-ball
                sample (only a small percentage of overlapping batter-season run
                totals match exactly). Mixing the two sources would produce
                inconsistent cards and panels, so the dashboard uses deliveries as
                the single player-level source and shows this reconciliation here.
                The file is preserved and validated, not discarded.
            </p>

            <h4>All Seasons behaviour</h4>
            <p>
                With <em>All Seasons</em>, batting/bowling cards aggregate across all
                available deliveries, boundary cards show all-time totals, and the
                winner card shows the team with the most final-match wins (titles).
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

def main() -> None:
    styles.inject_css()

    try:
        bundle, prepared, report = load_dashboard_data()
    except DataLoadError as exc:
        st.markdown(
            components.error_card_html(
                "The IPL datasets could not be loaded",
                str(exc),
                str(DATA_DIR),
            ),
            unsafe_allow_html=True,
        )
        st.stop()
    except Exception as exc:  # pragma: no cover - defensive UI boundary
        st.markdown(
            components.error_card_html(
                "The dashboard encountered an unexpected data error",
                str(exc),
            ),
            unsafe_allow_html=True,
        )
        with st.expander("Technical details"):
            st.exception(exc)
        st.stop()

    if report.has_failures:
        st.error(
            "The dashboard stopped because critical data-validation checks failed. "
            "Fix the source data rather than hiding the problem."
        )
        st.dataframe(report.checks_frame(), hide_index=True, width="stretch")
        for failure in report.failures:
            st.error(f"{failure.name}: {failure.detail}")
        st.stop()

    seasons = filters.season_options(prepared.matches)
    first_season = min(seasons) if seasons else None
    last_season = max(seasons) if seasons else None

    header_col, filter_col = st.columns([3.55, 1.0], gap="large", vertical_alignment="center")
    with header_col:
        components.render_brand_header(
            total_matches=report.total_matches,
            first_season=first_season,
            last_season=last_season,
            coverage_pct=report.coverage_pct,
        )
    with filter_col:
        st.markdown('<div class="season-caption">Season filter</div>', unsafe_allow_html=True)
        option_seasons: list[int | None] = [None, *seasons]
        default_index = 1 if seasons else 0
        season = st.selectbox(
            "Season",
            options=option_seasons,
            index=default_index,
            format_func=lambda value: filters.ALL_SEASONS_LABEL
            if value is None
            else str(value),
            label_visibility="collapsed",
            key="season_filter",
            help=(
                "Choose a season or All Seasons. All Seasons aggregates available "
                "ball-by-ball data and shows the most-titled team."
            ),
        )

    d_season = filters.filter_season(prepared.deliveries, season)
    m_season = filters.filter_season(prepared.matches, season)

    d_matches = calc.ball_by_ball_match_count(d_season)
    m_matches = int(m_season["match_id"].nunique()) if not m_season.empty else 0
    visible_coverage = (d_matches / m_matches * 100.0) if m_matches else 0.0
    scope = _scope_text(season)

    winner = calc.winner_summary(prepared.finals, season)
    orange = calc.top_run_scorer(d_season)
    purple = calc.top_wicket_taker(d_season)
    sixes, fours = calc.boundary_totals(d_season)

    team_short = (
        bundle.teams.set_index("team_name")["team_short_name"].to_dict()
        if not bundle.teams.empty
        else {}
    )
    player_meta = (
        bundle.players.set_index("player_name")[
            ["country", "role", "batting_style", "bowling_style"]
        ].to_dict("index")
        if not bundle.players.empty
        else {}
    )

    winner_value = winner.team if winner.available and winner.team else "Champion unavailable"
    if winner.scope == "all" and winner.available:
        if winner.tied_with:
            winner_subtitle = (
                f"Joint-most titles · {winner.titles} final wins with "
                f"{', '.join(winner.tied_with)}"
            )
        else:
            winner_subtitle = f"Most titles · {winner.titles} final-match wins"
    elif winner.available:
        short = team_short.get(winner.team or "", "")
        short_suffix = f" · {short}" if short else ""
        winner_subtitle = f"{scope}{short_suffix} · final recorded match"
    else:
        winner_subtitle = winner.note

    if orange is None:
        orange_value, orange_subtitle = "—", f"No batting records · {scope}"
    else:
        orange_value = orange.name
        orange_subtitle = f"{orange.value:,} runs · {scope}"

    if purple is None:
        purple_value, purple_subtitle = "—", f"No bowling records · {scope}"
    else:
        purple_value = purple.name
        purple_subtitle = f"{purple.value:,} wickets · {scope}"

    components.render_kpi_row(
        [
            components.KpiCard(
                label="IPL Winner",
                value=winner_value,
                subtitle=winner_subtitle,
                accent="winner",
                icon="trophy",
                value_is_name=True,
            ),
            components.KpiCard(
                label="Orange Cap",
                value=orange_value,
                subtitle=orange_subtitle,
                accent="orange",
                icon="OC",
                value_is_name=True,
            ),
            components.KpiCard(
                label="Purple Cap",
                value=purple_value,
                subtitle=purple_subtitle,
                accent="purple",
                icon="PC",
                value_is_name=True,
            ),
            components.KpiCard(
                label="Total Sixes",
                value=f"{sixes:,}",
                subtitle=f"Batsman runs = 6 · {d_matches:,} of {m_matches:,} matches",
                accent="cyan",
                icon="6",
            ),
            components.KpiCard(
                label="Total Fours",
                value=f"{fours:,}",
                subtitle=f"Batsman runs = 4 · {d_matches:,} of {m_matches:,} matches",
                accent="blue",
                icon="4",
            ),
        ]
    )

    components.render_data_strip(
        [
            components.DataPill(
                f"Ball-by-ball coverage {d_matches:,}/{m_matches:,} matches "
                f"({visible_coverage:.1f}%)"
            ),
            components.DataPill("Canonical source: data/"),
            components.DataPill("Season decider: last recorded match", dot="gold"),
            components.DataPill("Rates calculated on legal balls"),
        ]
    )

    middle = st.columns([1.08, 1.08, 0.92], gap="medium")
    with middle[0]:
        with st.container(border=True, height=384):
            components.render_panel_header(
                "IPL Batting Stats",
                "Ball-by-ball batter profile",
                icon="bat",
            )
            batters = filters.batter_options(d_season)
            if batters:
                top_batter = calc.top_run_scorer(d_season)
                selected_batter = st.selectbox(
                    "Batter",
                    options=batters,
                    index=filters.default_index(
                        batters, top_batter.name if top_batter else None
                    ),
                    key=f"batter_select_{_season_key(season)}",
                    placeholder="Search batter…",
                    label_visibility="collapsed",
                )
                meta = player_meta.get(selected_batter, {})
                components.render_player_meta(
                    [
                        str(meta.get("country", "")),
                        str(meta.get("role", "")),
                        str(meta.get("batting_style", "")),
                    ]
                )
                batting = calc.batter_stats(d_season, selected_batter)
                components.render_metric_grid(
                    [
                        ("Total Runs", _fmt_int(batting.runs), "blue"),
                        ("Total Sixes", _fmt_int(batting.sixes), "orange"),
                        ("Total Fours", _fmt_int(batting.fours), "cyan"),
                        ("Strike Rate", _fmt_float(batting.strike_rate), "gold"),
                    ]
                )
                st.markdown(
                    f'<div class="panel-note">'
                    f'{batting.balls_faced:,} legal balls faced · '
                    f'{batting.matches:,} matches with ball-by-ball data · '
                    f'strike rate = runs ÷ balls × 100'
                    f"</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.info("No batters are available for this season.")

    with middle[1]:
        with st.container(border=True, height=384):
            components.render_panel_header(
                "IPL Bowling Stats",
                "Wickets, economy and pressure",
                icon="ball",
            )
            bowlers = filters.bowler_options(d_season)
            if bowlers:
                top_bowler = calc.top_wicket_taker(d_season)
                selected_bowler = st.selectbox(
                    "Bowler",
                    options=bowlers,
                    index=filters.default_index(
                        bowlers, top_bowler.name if top_bowler else None
                    ),
                    key=f"bowler_select_{_season_key(season)}",
                    placeholder="Search bowler…",
                    label_visibility="collapsed",
                )
                meta = player_meta.get(selected_bowler, {})
                components.render_player_meta(
                    [
                        str(meta.get("country", "")),
                        str(meta.get("role", "")),
                        str(meta.get("bowling_style", "")),
                    ]
                )
                bowling = calc.bowling_stats(d_season, selected_bowler)
                components.render_metric_grid(
                    [
                        ("Wickets", _fmt_int(bowling.wickets), "purple"),
                        ("Economy", _fmt_float(bowling.economy), "cyan"),
                        ("Average", _fmt_float(bowling.average), "blue"),
                        ("Strike Rate", _fmt_float(bowling.strike_rate), "gold"),
                    ]
                )
                st.markdown(
                    f'<div class="panel-note">'
                    f'{bowling.legal_balls:,} legal balls · {bowling.matches:,} matches · '
                    f'run outs excluded from wickets · zero denominators shown as —'
                    f"</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.info("No bowlers are available for this season.")

    with middle[2]:
        with st.container(border=True, height=384):
            components.render_panel_header(
                "Winner by Toss Decision",
                "Toss choices in matches with a winner",
                icon="toss",
            )
            toss_table = calc.toss_decision_table(m_season)
            toss_fig = charts.toss_decision_figure(toss_table, height=272)
            st.plotly_chart(
                toss_fig,
                width="stretch",
                theme=None,
                config={"displayModeBar": False, "responsive": True},
                key="toss_decision_chart",
            )
            st.markdown(
                '<div class="panel-note">'
                "Distribution of toss decisions, not the toss winner's match-win rate. "
                "No-result matches are excluded."
                "</div>",
                unsafe_allow_html=True,
            )

    bottom = st.columns([1.19, 1.06, 0.9], gap="medium")
    with bottom[0]:
        with st.container(border=True, height=520):
            components.render_panel_header(
                "Matches Won by Venues",
                "Outcome mix at each ground",
                icon="venue",
            )
            venue_table = calc.venue_outcome_table(m_season, top_n=12)
            venue_fig = charts.venue_outcome_figure(venue_table, height=400)
            st.plotly_chart(
                venue_fig,
                width="stretch",
                theme=None,
                config={"displayModeBar": False, "responsive": True},
                key="venue_outcome_chart",
            )
            venue_count = int(venue_table["venue"].nunique()) if not venue_table.empty else 0
            total_venues = int(m_season["venue"].nunique()) if not m_season.empty else 0
            shown_note = (
                f"Top {venue_count} of {total_venues} venues by matches."
                if venue_count < total_venues
                else f"All {venue_count} venues shown."
            )
            st.markdown(
                f'<div class="panel-note">{shown_note} '
                "Super Over includes ties with a recorded winner; the dataset has "
                "no explicit super-over flag.</div>",
                unsafe_allow_html=True,
            )

    with bottom[1]:
        with st.container(border=True, height=520):
            components.render_panel_header(
                "Total Wins by Teams",
                "Match winners across the selected scope",
                icon="teams",
            )
            team_table = calc.team_win_counts(m_season)
            team_fig = charts.team_wins_figure(team_table, height=400)
            st.plotly_chart(
                team_fig,
                width="stretch",
                theme=None,
                config={"displayModeBar": False, "responsive": True},
                key="team_wins_chart",
            )
            completed = int(m_season["has_winner"].sum()) if not m_season.empty else 0
            st.markdown(
                f'<div class="panel-note">{completed:,} completed matches; '
                "no-result and abandoned matches do not count as wins. Historical "
                "franchises are kept separate.</div>",
                unsafe_allow_html=True,
            )

    with bottom[2]:
        with st.container(border=True, height=520):
            components.render_panel_header(
                "Winner Based on Types",
                "How the winning side got the result",
                icon="result",
            )
            result_table = calc.result_type_table(m_season)
            result_fig = charts.result_type_figure(result_table, height=400)
            st.plotly_chart(
                result_fig,
                width="stretch",
                theme=None,
                config={"displayModeBar": False, "responsive": True},
                key="result_type_chart",
            )
            result_note = "No-result matches are excluded."
            if not result_table.empty:
                super_over = int(
                    result_table.loc[
                        result_table["result_type"].eq("Super Over"), "count"
                    ].sum()
                )
                if super_over:
                    result_note += (
                        f" {super_over} tie(s) with a winner are labelled Super Over; "
                        "the dataset has no super_over column."
                    )
            st.markdown(
                f'<div class="panel-note">{result_note}</div>',
                unsafe_allow_html=True,
            )

    _render_quality_panel(report)
    components.render_footer()


if __name__ == "__main__":
    main()
