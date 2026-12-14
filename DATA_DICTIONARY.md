# Data Dictionary — IPL Analytics Dashboard

This document describes the five CSV files supplied for the dashboard, their keys and relationships, the derived fields used in memory, and every data-quality finding that affects the displayed statistics.

> **Provenance warning:** the data is a simulated / synthetic sample. It uses real player, team and venue names but is **not an official IPL record**. The existing `dashboard/ipl_dashboard_preview.html` calls it “Simulated data”, only 433 of 1,079 matches have ball-by-ball rows, and the aggregates do not match real-world IPL totals. Treat all outputs as demonstrations of the dashboard, not as historical facts.

---

## 1. File inventory

All five files exist twice: in the canonical **`data/`** folder and as project-root duplicates. The two copies of each file are **byte-identical** (verified by SHA-256). The application loads **only `data/`**; root copies are preserved and never read into the app.

| Dataset | File | Rows | Columns | Size (bytes) | Canonical copy |
|---|---|---:|---:|---:|---|
| Deliveries | `deliveries.csv` | 100,757 | 15 | 12,505,190 | `data/deliveries.csv` |
| Matches | `matches.csv` | 1,079 | 13 | 169,012 | `data/matches.csv` |
| Players | `players.csv` | 395 | 6 | 26,761 | `data/players.csv` |
| Player season stats | `player_season_stats.csv` | 2,457 | 12 | 174,431 | `data/player_season_stats.csv` |
| Teams | `teams.csv` | 15 | 4 | 547 | `data/teams.csv` |

Source files are never modified by the dashboard. Loading and enrichment operate on in-memory copies.

---

## 2. Entity relationships

```text
teams (15)
  ├── team_name 1 ─────── * matches.team1 / team2 / toss_winner / winner
  ├── team_name 1 ─────── * deliveries.batting_team / bowling_team
  └── team_name 1 ─────── * player_season_stats.team_name

players (395)
  ├── player_name 1 ───── * deliveries.batter / bowler / non_striker
  ├── player_name 1 ───── * deliveries.player_dismissed   (except sentinel)
  ├── player_name 1 ───── * matches.player_of_match       (except sentinel)
  └── player_name 1 ───── * player_season_stats.player_name

matches (1,079)
  ├── match_id 1 ──────── * deliveries.match_id           (433 matches covered)
  └── season 1 ────────── * player_season_stats.season

deliveries ── season is attached in memory from matches.match_id
player_season_stats ── compared with deliveries only by (season, player_name)
```

### Relationship cardinalities and verification

| Relationship | Cardinality | Verified result |
|---|---|---|
| `matches.match_id` → `deliveries.match_id` | 1 : many | 0 orphan delivery rows; 433 distinct covered matches |
| `players.player_name` → `deliveries.batter` | 1 : many | 0 missing names (390 distinct batters) |
| `players.player_name` → `deliveries.bowler` | 1 : many | 0 missing names (238 distinct bowlers) |
| `players.player_name` → `deliveries.non_striker` | 1 : many | 0 missing names (383 distinct non-strikers) |
| `players.player_name` → `deliveries.player_dismissed` | 1 : many | 0 meaningful missing names; 95,201 rows use the sentinel `No Dismissal` |
| `teams.team_name` → `deliveries.batting_team` / `bowling_team` | 1 : many | 0 missing names |
| `teams.team_name` → `matches.team1` / `team2` / `toss_winner` | 1 : many | 0 missing names |
| `teams.team_name` → `matches.winner` | 1 : many | 0 missing names apart from the sentinel `No Result` |
| `players.player_name` → `matches.player_of_match` | 1 : many | 0 missing names apart from the sentinel `No Award` |
| `players.player_name` → `player_season_stats.player_name` | 1 : many | 0 missing names |
| `teams.team_name` → `player_season_stats.team_name` | 1 : many | 0 missing names |
| `matches.season` → `player_season_stats.season` | 1 : many | All season values present in matches |

There is **no foreign key** from `deliveries` to `player_season_stats`. They can only be compared by `(season, player_name)` and their totals do not reconcile (see §8).

---

## 3. Table schemas

### 3.1 `deliveries.csv` — ball-by-ball records

One row per delivery. There are **100,757** rows covering **433** distinct matches (out of 1,079 in `matches.csv`). All columns are fully populated.

| # | Column | Type | Nulls | Distinct | Description / values |
|---:|---|---|---:|---:|---|
| 1 | `match_id` | int64 | 0 | 433 | Match identifier; joins to `matches.match_id`. |
| 2 | `inning` | int64 | 0 | 2 | Innings number: `1` or `2`. |
| 3 | `batting_team` | string | 0 | 15 | Team batting; joins to `teams.team_name`. |
| 4 | `bowling_team` | string | 0 | 15 | Team bowling; joins to `teams.team_name`. |
| 5 | `over` | int64 | 0 | 20 | Over number, 1–20. |
| 6 | `ball` | int64 | 0 | 10 | Ball number within the over, 1–10. The supplied data includes values above 6. |
| 7 | `batter` | string | 0 | 390 | Striker's name; joins to `players.player_name`. |
| 8 | `bowler` | string | 0 | 238 | Bowler's name; joins to `players.player_name`. |
| 9 | `non_striker` | string | 0 | 383 | Non-striker's name; joins to `players.player_name`. |
| 10 | `batsman_runs` | int64 | 0 | 6 | Runs credited to the batter: `0, 1, 2, 3, 4, 6`. |
| 11 | `extra_runs` | int64 | 0 | 5 | Extras on the delivery: `0, 1, 2, 4, 5`. No `extras_type` column exists. |
| 12 | `total_runs` | int64 | 0 | 8 | Total runs on the delivery: `0–7`. Always equals `batsman_runs + extra_runs` in this file. |
| 13 | `is_wicket` | int64 | 0 | 2 | `1` if a wicket fell on the delivery, else `0`. |
| 14 | `dismissal_kind` | string | 0 | 7 | `No Dismissal`, `caught`, `bowled`, `lbw`, `run out`, `caught and bowled`, `stumped`. |
| 15 | `player_dismissed` | string | 0 | 385 | Dismissed player, or the sentinel `No Dismissal` when `is_wicket = 0`. |

**Observed domain counts**

| `extra_runs` | Rows |
|---:|---:|
| 0 | 95,436 |
| 1 | 4,444 |
| 2 | 473 |
| 4 | 255 |
| 5 | 149 |

| `dismissal_kind` | Rows |
|---|---:|
| No Dismissal | 95,201 |
| caught | 3,456 |
| bowled | 926 |
| lbw | 458 |
| run out | 353 |
| caught and bowled | 210 |
| stumped | 153 |

Total wicket deliveries: **5,556**. Bowler-credited wickets after excluding run outs: **5,203**. There are no retired or obstructing-the-field dismissals in this file.

### 3.2 `matches.csv` — match-level records

One row per match, **1,079** rows across 18 seasons (2008–2025). All columns are fully populated.

| # | Column | Type | Nulls | Distinct | Description / values |
|---:|---|---|---:|---:|---|
| 1 | `match_id` | int64 | 0 | 1,079 | Primary key. Note: the column is `match_id`, not `id`. |
| 2 | `season` | int64 | 0 | 18 | Season year, 2008–2025. |
| 3 | `date` | datetime64[us] | 0 | 879 | Match date; 2008-04-18 to 2025-05-16. Multiple matches share a date (double-headers). |
| 4 | `city` | string | 0 | 27 | Host city. |
| 5 | `venue` | string | 0 | 29 | Host venue. |
| 6 | `team1` | string | 0 | 15 | First team; joins to `teams.team_name`. |
| 7 | `team2` | string | 0 | 15 | Second team; joins to `teams.team_name`. |
| 8 | `toss_winner` | string | 0 | 15 | Team that won the toss. |
| 9 | `toss_decision` | string | 0 | 2 | `bat` (377) or `field` (702). |
| 10 | `winner` | string | 0 | 16 | Winning team, or the sentinel `No Result` (8 rows). All 15 ties carry a real winner. |
| 11 | `result` | string | 0 | 4 | `runs` (549), `wickets` (507), `tie` (15), `no result` (8). |
| 12 | `result_margin` | int64 | 0 | 114 | Margin in runs or wickets. `0` for ties and no-results; not used for KPI formulas. |
| 13 | `player_of_match` | string | 0 | 253 | Player name, or the sentinel `No Award` (8 no-result matches). |

**Integrity notes**

- Primary key `match_id` is unique (1,079 rows).
- Every `winner` (excluding `No Result`) is either `team1` or `team2`.
- `result = "no result"` and `winner = "No Result"` agree in all 8 records.
- All 15 `result = "tie"` records have a recorded winner and `result_margin = 0`; the dashboard labels them **Super Over** because there is no `super_over` column.
- There is **no final / playoff marker**. The dashboard uses the match with the highest `match_id` in each season as the season decider.

### 3.3 `players.csv` — player reference

**395** rows, one per player. All columns fully populated.

| # | Column | Type | Nulls | Distinct | Description / values |
|---:|---|---|---:|---:|---|
| 1 | `player_id` | int64 | 0 | 395 | Primary key. |
| 2 | `player_name` | string | 0 | 395 | Unique display name; joins to delivery and season-stat names. |
| 3 | `country` | string | 0 | 9 | Player nationality. |
| 4 | `role` | string | 0 | 4 | `Batter`, `Wicketkeeper-Batter`, `All-rounder`, `Bowler`. |
| 5 | `batting_style` | string | 0 | 2 | `Right-hand bat`, `Left-hand bat`. |
| 6 | `bowling_style` | string | 0 | 10 | Includes `Does not bowl` for non-bowlers. |

### 3.4 `player_season_stats.csv` — season aggregates

**2,457** player-season rows covering all 395 players, 15 teams and all 18 seasons. All columns fully populated. This file is validated and reconciled but **not used for player KPIs**.

| # | Column | Type | Nulls | Distinct | Description |
|---:|---|---|---:|---:|---|
| 1 | `season` | int64 | 0 | 18 | Season year. |
| 2 | `player_name` | string | 0 | 395 | Player; joins to `players.player_name`. |
| 3 | `team_name` | string | 0 | 15 | Team; joins to `teams.team_name`. |
| 4 | `matches_played` | int64 | 0 | 17 | Matches played in the season. |
| 5 | `runs` | int64 | 0 | 453 | Season batting runs. |
| 6 | `balls_faced` | int64 | 0 | 338 | Season balls faced. |
| 7 | `batting_average` | float64 | 0 | 988 | Season batting average. |
| 8 | `strike_rate` | float64 | 0 | 1,527 | Season batting strike rate. |
| 9 | `fours` | int64 | 0 | 59 | Season fours. |
| 10 | `sixes` | int64 | 0 | 39 | Season sixes. |
| 11 | `wickets` | int64 | 0 | 27 | Season wickets. |
| 12 | `economy_rate` | float64 | 0 | 502 | Season bowling economy. |

Composite key `(season, player_name)` is unique. Total runs in the whole file: **319,382**; total fours **27,878**; total sixes **14,325**.

### 3.5 `teams.csv` — team reference

**15** rows, one per franchise. All columns fully populated. Historical and current franchises are kept separate.

| # | Column | Type | Nulls | Distinct | Description |
|---:|---|---|---:|---:|---|
| 1 | `team_id` | int64 | 0 | 15 | Primary key. |
| 2 | `team_name` | string | 0 | 15 | Full name; joins to matches, deliveries and season stats. |
| 3 | `team_short_name` | string | 0 | 15 | Abbreviation used on the dashboard. |
| 4 | `home_city` | string | 0 | 13 | Home city; Pune and Hyderabad are shared by multiple franchises. |

| ID | Team | Short | Home city |
|---:|---|---|---|
| 1 | Chennai Super Kings | CSK | Chennai |
| 2 | Mumbai Indians | MI | Mumbai |
| 3 | Royal Challengers Bengaluru | RCB | Bengaluru |
| 4 | Kolkata Knight Riders | KKR | Kolkata |
| 5 | Delhi Capitals | DC | Delhi |
| 6 | Punjab Kings | PBKS | Mohali |
| 7 | Rajasthan Royals | RR | Jaipur |
| 8 | Sunrisers Hyderabad | SRH | Hyderabad |
| 9 | Deccan Chargers | DCH | Hyderabad |
| 10 | Kochi Tuskers Kerala | KTK | Kochi |
| 11 | Pune Warriors India | PWI | Pune |
| 12 | Rising Pune Supergiants | RPS | Pune |
| 13 | Gujarat Lions | GL | Rajkot |
| 14 | Gujarat Titans | GT | Ahmedabad |
| 15 | Lucknow Super Giants | LSG | Lucknow |

> The file applies modern labels (e.g. “Royal Challengers Bengaluru”, “Delhi Capitals”, “Punjab Kings”) across historical seasons. The dashboard displays the labels exactly as supplied and performs **no historical renaming or franchise merging**.

---

## 4. Derived fields (in memory only)

The dashboard never writes these columns back to the CSVs. They are created on copies in `dashboard/calculations.py`.

### 4.1 Delivery-level flags

| Derived field | Formula | Purpose |
|---|---|---|
| `is_legal_ball` | `extra_runs == 0` | Balls faced and legal-ball counts. Every extra delivery is treated as illegal because no `extras_type` exists. |
| `is_bowler_wicket` | `is_wicket == 1` AND `dismissal_kind` not in `{run out, retired hurt, retired not out, retired out, obstructing the field}` | Purple Cap, wickets, average, strike rate. |
| `is_six` | `batsman_runs == 6` | Total Sixes and batter sixes. |
| `is_four` | `batsman_runs == 4` | Total Fours and batter fours. |
| `bowler_runs_conceded` | `total_runs` | Economy and bowling average; all extras are charged to the bowler. |
| `season` | Merge from `matches.match_id` | Season filtering of deliveries; merge validated as many-to-one. |

### 4.2 Match-level flags

| Derived field | Values | Purpose |
|---|---|---|
| `has_winner` | Boolean: winner present and not `No Result`, and result not `no result` | Excludes no-results from winner-based charts. |
| `outcome_type` | `No Results`, `Wins by Runs`, `Wins by Wickets`, `Super Over`, `Other` | Venue stacked bars. |
| `result_type` | `Runs`, `Wickets`, `Super Over`, `Other` | Result-type donut. |
| Season final | Last row per season by `match_id` | Winner card and All Seasons title counts. |

### 4.3 Leader tie-breaks

- **Orange Cap:** runs descending → sixes descending → balls faced ascending → name ascending.
- **Purple Cap:** wickets descending → runs conceded ascending → name ascending.
- Empty inputs and players with no records return safe “no data” states.

---

## 5. Season coverage

`deliveries.csv` covers only 433 of 1,079 matches (40.13%). Coverage is roughly 39–42% in every season; there is no season with complete ball-by-ball data.

| Season | Matches | With deliveries | Coverage |
|---:|---:|---:|---:|
| 2008 | 59 | 24 | 40.68% |
| 2009 | 59 | 23 | 38.98% |
| 2010 | 59 | 25 | 42.37% |
| 2011 | 54 | 22 | 40.74% |
| 2012 | 56 | 22 | 39.29% |
| 2013 | 56 | 22 | 39.29% |
| 2014 | 60 | 24 | 40.00% |
| 2015 | 60 | 24 | 40.00% |
| 2016 | 60 | 25 | 41.67% |
| 2017 | 60 | 24 | 40.00% |
| 2018 | 60 | 24 | 40.00% |
| 2019 | 60 | 24 | 40.00% |
| 2020 | 60 | 25 | 41.67% |
| 2021 | 60 | 24 | 40.00% |
| 2022 | 64 | 25 | 39.06% |
| 2023 | 64 | 25 | 39.06% |
| 2024 | 64 | 25 | 39.06% |
| 2025 | 64 | 26 | 40.63% |
| **Total** | **1,079** | **433** | **40.13%** |

Consequences:

- Player-level KPIs (Orange/Purple Cap, batting/bowling panels, sixes/fours) reflect only the covered matches.
- Match-level charts (team wins, venue outcomes, toss decisions, result types) use all 1,079 matches.
- The KPI subtitle and the data strip show the visible coverage for the selected season.

---

## 6. Data cleaning and transformation log

| Step | Action | Result |
|---|---|---|
| 1 | Read CSVs with `pandas.read_csv(..., low_memory=False)` | All five parse cleanly as UTF-8. |
| 2 | Check existence, file type and non-zero size | All present. |
| 3 | Enforce required columns | All required columns present. |
| 4 | Coerce declared integer columns | 0 non-integer values. |
| 5 | Coerce season-stat floats | 0 non-numeric values. |
| 6 | Parse `matches.date` | 0 unparseable dates. |
| 7 | Check duplicate rows | 0 duplicates in all five tables. |
| 8 | Check primary keys | All unique. |
| 9 | Check required-field nulls | 0 nulls. |
| 10 | Check referential integrity | 0 orphans (excluding documented sentinels). |
| 11 | Check surrounding whitespace | Names are clean; no trimming needed. |
| 12 | Merge season into deliveries | Many-to-one validation; 0 unmatched deliveries. |
| 13 | Compare root duplicates by SHA-256 | All five pairs byte-identical. |
| 14 | Imputation / row deletion | **None.** No values are invented, filled or removed. |
| 15 | Source-file writes | **None.** All transformations are in memory. |

Sentinel values that are **not** real entities:

| Table / column | Sentinel | Count | Meaning |
|---|---|---:|---|
| `matches.winner` | `No Result` | 8 | Match abandoned / no result |
| `matches.result` | `no result` | 8 | Same matches |
| `matches.player_of_match` | `No Award` | 8 | No player award for no-results |
| `deliveries.dismissal_kind` | `No Dismissal` | 95,201 | Delivery without a wicket |
| `deliveries.player_dismissed` | `No Dismissal` | 95,201 | No batter dismissed |

---

## 7. Validation summary

**35 checks → 31 PASS, 4 WARN, 0 FAIL.**

| Check group | Status |
|---|---|
| Non-empty tables | PASS |
| Duplicate rows (5 tables) | PASS |
| Primary-key uniqueness (5 tables) | PASS |
| Required-field nulls (5 tables) | PASS |
| Date parsing | PASS |
| Numeric dtypes | PASS |
| Result / toss domain values | PASS |
| Delivery innings, wicket flags, negative runs | PASS |
| `deliveries.match_id → matches.match_id` | PASS |
| Team identifiers and winner participation | PASS |
| `player_season_stats` player/team/season relationships | PASS |
| No-result consistency | PASS |
| Ties have zero margin | PASS |
| Root-copy SHA-256 integrity | PASS |
| Name whitespace | PASS |
| Ball-by-ball coverage | **WARN** — 433 / 1,079 (40.1%) |
| Season-stats reconciliation | **WARN** — 4.75% exact run totals |
| Extras classification | **WARN** — no `extras_type` column |
| Super-over / final markers | **WARN** — no `super_over` or final flag |

The in-app expander displays the full check table with details.

---

## 8. Reconciliation with `player_season_stats.csv`

The season-stat file is complete for all 18 seasons, whereas deliveries cover ~40% of matches. Comparing the two is therefore a **coverage** check, not an equality expectation. Of the 2,209 batter-seasons present in both sources:

| Metric | Player-seasons compared | Exact matches | Exact % | Season-stats total* | Deliveries total |
|---|---:|---:|---:|---:|---:|
| Runs | 2,209 | 105 | 4.75% | 312,371 | 128,842 |
| Fours | 2,209 | 334 | 15.12% | 27,268 | 11,120 |
| Sixes | 2,209 | 584 | 26.44% | 14,031 | 5,804 |

\* Totals in this table cover only the overlapping batter-seasons, not the entire file. The whole season-stat file contains 319,382 runs.

The mismatch is too large to treat the two files as interchangeable, even after allowing for 40% coverage. `player_season_stats.csv` is therefore **not merged into any KPI**. Player metrics use deliveries only; the season file is preserved, validated and reported for transparency.

---

## 9. Usage notes for analysts

- **Do not join deliveries to season stats** on `(season, player_name)` and sum both; the two describe different scopes and do not reconcile.
- **Do not count boundaries with `total_runs`**; use `batsman_runs` only.
- **Do not count run outs as bowler wickets.**
- **Do not infer extras types** from `extra_runs` values; the file does not identify wides, no-balls, byes or leg-byes.
- **Do not treat the last recorded match as an official final** without labelling the inference.
- **Do not merge franchise identities** without an authoritative mapping; this dataset supplies none.
- **Do not use player names as unique keys across files** without trimming/validation; the current file is clean, but the loader enforces exact names.

---

## 10. Reproducing the key facts

```python
from dashboard.data_loader import load_datasets
from dashboard.calculations import (
    boundary_totals,
    prepare_datasets,
    top_run_scorer,
    top_wicket_taker,
    winner_summary,
)
from dashboard.data_validation import validate_datasets

bundle = load_datasets()
prepared = prepare_datasets(bundle)
report = validate_datasets(bundle)

print(len(bundle.deliveries), len(bundle.matches))          # 100757 1079
print(report.covered_matches, report.total_matches)          # 433 1079
print(winner_summary(prepared.finals, 2025).team)            # Mumbai Indians
print(top_run_scorer(prepared.deliveries.query("season == 2025")))
print(top_wicket_taker(prepared.deliveries.query("season == 2025")))
print(boundary_totals(prepared.deliveries))                  # (5804, 11120)
```

The test suite (`tests/`) asserts these and the all-time leaders, formulas and edge cases.
