# IPL Analytics Dashboard

A dark, broadcast-style IPL analytics dashboard built with **Streamlit**, **Pandas** and **Plotly**. It reads the five CSV files supplied in `data/`, computes every card and chart locally, and runs without API keys, paid services or AI calls.

> **Data note:** the supplied files appear to be a simulated / synthetic IPL dataset. The existing design preview labels it “Simulated data”, the ball-by-ball file covers only **433 of 1,079 matches**, and its aggregates do not match official IPL records. Every number in the dashboard is correct **for the supplied files only** and must not be presented as an official IPL statistic.

---

## 1. Quick start

```powershell
cd "F:\project dec\IPL Data Analysis"
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open **http://localhost:8501** in a browser. Python 3.11+ is recommended (developed and tested on Python 3.11.9).

Optional checks:

```powershell
python -m pytest -q
```

---

## 2. Dashboard layout

| Area | Content |
|---|---|
| Header | IPL brand block, season range, match count and ball-by-ball coverage |
| Top-right filter | **Season**: `All Seasons`, 2025 … 2008 (default **2025**) |
| KPI row | IPL Winner · Orange Cap · Purple Cap · Total Sixes · Total Fours |
| Middle row | IPL Batting Stats · IPL Bowling Stats · Winner by Toss Decision |
| Bottom row | Matches Won by Venues · Total Wins by Teams · Winner Based on Types |
| Footer | Data-quality & methodology expander plus disclaimer |

Behaviour:

- The season filter updates every KPI, dropdown, metric and chart.
- The batter and bowler dropdowns are searchable and rebuild from the deliveries available in the selected season. Their default selection is that season’s Orange/Purple Cap leader.
- The layout is responsive at 1920×1080 and 1366×768 and scrolls vertically on shorter viewports.

---

## 3. Data source rules

- **`data/` is the single canonical source.** Only these five files are loaded.
- The five CSV files in the **project root are preserved duplicates**. They are **never loaded, concatenated or modified**; the dashboard only compares them with `data/` using SHA-256 (`dataset_copy_status()`), and all five pairs are byte-identical.
- No source CSV is ever written to. Loading, cleaning and enrichment all happen in memory on copies.
- `player_season_stats.csv` is preserved, schema-validated and reconciled, but is **not mixed into player KPIs** (see §7).

Required files:

```text
data/deliveries.csv
data/matches.csv
data/players.csv
data/player_season_stats.csv
data/teams.csv
```

---

## 4. Metric definitions

All formulas operate only on the supplied data. “Legal ball” means a delivery with `extra_runs == 0`, because the schema has no `extras_type` column (see §8).

### 4.1 KPI cards

| Card | Definition |
|---|---|
| **IPL Winner** (season) | Winner of the **last recorded match** of the season, i.e. the row with the highest `match_id` for that season. The supplied data has no final/playoff flag, so this is explicitly labelled “final recorded match”. |
| **IPL Winner** (All Seasons) | Team with the most season-final wins across all 18 seasons. Ties are reported in the subtitle. |
| **Orange Cap** | Batter with the highest `sum(batsman_runs)` in the selected deliveries. All Seasons = all-time aggregate over every delivery. |
| **Purple Cap** | Bowler with the highest bowler-credited wickets. Run outs, retired hurt/out and obstructing the field are excluded. Ties break on fewer runs conceded, then name. |
| **Total Sixes** | Count of deliveries where `batsman_runs == 6`. |
| **Total Fours** | Count of deliveries where `batsman_runs == 4`. |

`total_runs` is **never** used to count boundaries; it includes extras.

### 4.2 Batting Stats panel

| Metric | Formula |
|---|---|
| Total Runs | `sum(batsman_runs)` |
| Total Sixes / Fours | Count of `batsman_runs == 6` / `== 4` |
| Balls Faced | Count of deliveries by the batter with `extra_runs == 0` |
| Strike Rate | `runs ÷ balls faced × 100` |
| Matches | Distinct `match_id` values in which the batter appears |

Zero balls faced → strike rate shown as **“—”** rather than a fabricated value.

### 4.3 Bowling Stats panel

| Metric | Formula |
|---|---|
| Wickets | `is_wicket == 1` **and** dismissal kind not in `{run out, retired hurt, retired not out, retired out, obstructing the field}` |
| Runs Conceded | `sum(total_runs)` — every extra is charged to the bowler because `extras_type` is unavailable |
| Legal Balls | Count of deliveries by the bowler with `extra_runs == 0` |
| Economy | `runs conceded × 6 ÷ legal balls` |
| Average | `runs conceded ÷ wickets` |
| Strike Rate | `legal balls ÷ wickets` |

Zero wickets → average and strike rate **“—”**. Zero legal balls → economy **“—”**.

### 4.4 Match charts

| Chart | Definition |
|---|---|
| **Matches Won by Venues** | Horizontal stacked bars for the top 12 venues by match count. Categories: `No Results`, `Wins by Runs`, `Wins by Wickets`, `Super Over`. Ties with a recorded winner are labelled Super Over because there is no `super_over` column. |
| **Total Wins by Teams** | Count of matches won by each team (`winner`), excluding `No Result`. Historical franchises (Deccan Chargers, Kochi Tuskers Kerala, Pune Warriors India, Rising Pune Supergiants, Gujarat Lions) remain separate and are never merged. |
| **Winner by Toss Decision** | Distribution of toss decisions (`Bat` / `Field`) among matches that produced a winner. This is **not** the toss winner’s match-win rate. |
| **Winner Based on Types** | Winning result types: `Runs`, `Wickets`, `Super Over`. No-result matches are excluded. |

### 4.5 All Seasons behaviour

- Orange Cap / Purple Cap: all-time aggregates over all available deliveries.
- Total Sixes / Fours: all-time totals.
- IPL Winner: team with the most final-match wins (titles); ties reported.
- Batting / bowling panels: aggregate every available delivery; dropdowns list every player with a record.
- Venue / team / toss / result charts: every match in `matches.csv`.

---

## 5. Project structure

```text
IPL Data Analysis/
├── app.py                          Streamlit entry point and layout
├── requirements.txt                Python dependencies
├── README.md                       This file
├── DATA_DICTIONARY.md              Schemas, keys, relationships and data-quality detail
├── .streamlit/
│   └── config.toml                 Dark Streamlit base theme
├── dashboard/
│   ├── __init__.py
│   ├── styles.py                   Palette, Plotly colours and custom CSS
│   ├── data_loader.py              Canonical loading, schema enforcement, copy integrity
│   ├── calculations.py             Enrichment, winners, leaders, panels, charts tables
│   ├── data_validation.py          35 validation checks and quality report
│   ├── filters.py                  Season filter and searchable player options
│   ├── charts.py                   Plotly figure builders and empty states
│   ├── components.py               KPI cards, panel headers, metric grids, footer
│   ├── dax_measures.txt            PRESERVED reference (existing Power BI measures)
│   ├── ipl_dashboard_preview.html  PRESERVED reference (existing design preview)
│   └── ipl_theme.json              PRESERVED reference (existing theme tokens)
├── data/                           CANONICAL five CSV files (read-only)
├── scripts/
│   └── export_static_data.py       Builds site/data.js from the Python modules
├── site/                           PUBLIC static edition (deployed to Embarko)
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   ├── data.js                     Generated export; do not hand-edit
│   └── embarko.json                Deployment metadata (app id)
├── tests/                          pytest suite (53 tests)
│   ├── conftest.py
│   ├── test_data_loader.py
│   ├── test_calculations.py
│   ├── test_filters.py
│   ├── test_charts.py
│   └── test_app_smoke.py
└── *.csv                           PRESERVED root duplicates (never loaded)
```

---

## 6. Data validation

`validate_datasets()` runs **35 checks**: **31 PASS, 4 WARN, 0 FAIL** on the supplied files.

Highlights:

- All five tables non-empty; no duplicate rows.
- Primary keys unique: `matches.match_id`, `players.player_id`, `teams.team_id`, `(season, player_name)` in `player_season_stats`, `(match_id, inning, over, ball)` in `deliveries`.
- No nulls in required fields; all dates parse; numeric columns are numeric.
- `deliveries.match_id → matches.match_id` is complete (no orphans).
- Every team in matches/deliveries exists in `teams.csv`; every winner is `team1` or `team2`.
- Every season-stat player/team exists in the reference tables; seasons align.
- No-result and winner fields agree; all ties have a zero margin.
- Root and `data/` copies are byte-identical for all five files.
- **Warnings (documented limitations):** 40.1% ball-by-ball coverage; `player_season_stats` reconciliation of only 4.75% for runs; no `extras_type`; no `super_over` or final marker.

The expander at the bottom of the dashboard shows the full check table, per-season coverage, reconciliation numbers and table summaries.

---

## 7. Why `player_season_stats.csv` is not used for KPIs

Of **2,209** overlapping batter-seasons, only **105 (4.75%)** have exact run totals matching the deliveries, 334 (15.12%) for fours and 584 (26.44%) for sixes. The aggregate file describes complete seasons, while the ball-by-ball file covers roughly 40% of matches. Mixing them would make cards and panels disagree, so:

- **Deliveries are the single source for every player-level KPI.**
- `player_season_stats.csv` is loaded, schema-checked and reconciled for transparency.
- Nothing is overwritten, imputed or silently combined.

---

## 8. Documented limitations

1. **Partial ball-by-ball coverage.** Deliveries exist for 433 of 1,079 matches (40.13%). Player-level cards and panels reflect only those matches; match-level charts use all matches.
2. **No `extras_type`.** Every delivery with `extra_runs > 0` is treated as an illegal ball charged to the bowler. Byes and leg-byes cannot be separated from wides/no-balls, so balls faced and economy are conservative proxies. Extras are charged in full to the bowler because there is no finer allocation available.
3. **No final / playoff marker.** The last recorded match (`max(match_id)`) of each season is used as the season decider, matching the existing `dax_measures.txt` logic. It may not be the actual final.
4. **No `super_over` flag.** Ties with a recorded winner are labelled “Super Over”.
5. **No-result handling.** `No Result` / `no result` rows are excluded from win, toss and result-type charts; they remain visible as `No Results` in the venue chart.
6. **Simulated data.** The file is a synthetic sample; values do not represent official IPL records. Historical franchise names remain separate and are not merged into successor teams.
7. **All Seasons title ties.** If two teams have the same number of final-match wins, one is displayed and the joint status is stated in the subtitle.
8. **Awards / venue metadata.** `player_of_match` and `city` are loaded and validated but are not used for the required KPIs. Sentinel values `No Award` and `No Dismissal` are not real players.

---

## 9. Tests and verification

Run:

```powershell
python -m pytest -q
```

Current result on the delivered code and data:

```text
53 passed
```

Coverage:

- Dataset shapes, required columns, canonical path, duplicate-copy integrity, malformed-file errors.
- All calculations: boundaries, Orange/Purple Cap, batting/bowling formulas, zero denominators, empty inputs, ties, no-result exclusion, venue/toss/result tables, winner logic.
- Filters: season options/filtering, dropdown options, safe default index.
- Charts: trace structure, category order, transparent layout, empty states, no mutation of input tables.
- Real-data regressions: 2025 and all-time reference values.
- End-to-end Streamlit smoke tests (`streamlit.testing.v1.AppTest`) for initial render and selecting **All Seasons**.

Reference values asserted by the tests:

| Metric | 2025 season | All Seasons |
|---|---:|---:|
| IPL Winner (last recorded match / most titles) | Mumbai Indians | Kolkata Knight Riders (5 final wins) |
| Orange Cap | Rohit Sharma — 404 runs | Virat Kohli — 2,777 runs |
| Purple Cap | Hardik Pandya — 11 wickets | Harbhajan Singh — 101 wickets |
| Total Sixes | 445 | 5,804 |
| Total Fours | 726 | 11,120 |
| Ball-by-ball coverage | 26 / 64 matches | 433 / 1,079 matches |

The application was also started with `python -m streamlit run app.py`; the health endpoint returned HTTP 200 and the rendered UI was checked at 1920×1080 and 1366×768 with Playwright driving the installed Chrome.

---

## 10. Public static edition (Embarko)

Streamlit apps need a long-lived WebSocket server, which the Embarko hosting platform does not support. The public deployment therefore uses the self-contained static edition in `site/`. It mirrors the Streamlit layout, dark theme, season filter, searchable batter/bowler pickers, KPI cards, SVG charts and the full data-quality panel. It makes no network calls and loads no external fonts or chart libraries.

**How it stays consistent with the local dashboard**

`scripts/export_static_data.py` imports the same `dashboard` modules used by `app.py`:

- `load_datasets()` reads the canonical five files in `data/`.
- `prepare_datasets()`, `winner_summary()`, `batter_stats()`, `bowling_stats()`, `venue_outcome_table()` and the other calculation helpers produce the values.
- `validate_datasets()` supplies the checks, coverage and reconciliation tables.

The script writes the computed views for **All Seasons plus all 18 seasons** to `site/data.js`. No raw CSV row is shipped to the browser, and no value is recalculated from a second source. The root CSV duplicates remain untouched and are still never loaded.

**Rebuild and preview**

```powershell
python scripts/export_static_data.py
python -m http.server 8765 --directory site
```

Open **http://localhost:8765**. `site/index.html` works on any static host; `data.js`, `styles.css` and `app.js` must stay in the same folder. Season deep links use `?season=2025` or `?season=all`.

The public URL is recorded with the completed deployment:

- **Live app:** https://ipl-analytics-dashboard.embarko.app
- **Status:** deployed anonymously; Embarko keeps temporary apps for 24 hours unless claimed with an Embarko key. The claim flow is documented at https://embarko.ai/docs/claim.

---

## 11. Dependency versions

Developed and tested with:

| Package | Version |
|---|---|
| Python | 3.11.9 |
| streamlit | 1.67.0 |
| pandas | 3.0.6 |
| numpy | 2.4.6 |
| plotly | 7.1.0 |
| pytest | 9.2.0 |

`requirements.txt` uses compatible minimum ranges rather than exact pins.

---

## 12. Troubleshooting

- **Port already in use:** `python -m streamlit run app.py --server.port 8502`
- **After editing a `dashboard/*.py` module:** restart Streamlit. Streamlit re-executes `app.py` on change, but imported Python modules are not hot-reloaded reliably.
- **Data-load error:** confirm the five filenames are exactly as listed in `data/` and are UTF-8 CSVs with the required columns.
- **Stale cached data:** use Streamlit’s “Clear cache” command or restart the server; data is cached for one hour by `load_dashboard_data()`.

---

## 13. Preservation and disclaimer

Preserved without modification:

- `dashboard/dax_measures.txt`
- `dashboard/ipl_dashboard_preview.html`
- `dashboard/ipl_theme.json`
- All five files in `data/`
- All five root-level CSV duplicates

The original theme and preview were used as design references; the live theme is implemented in `dashboard/styles.py` and `.streamlit/config.toml`.

This project is an independent analytics exercise. It is **not affiliated with, endorsed by, or connected to** the BCCI, the Indian Premier League, any franchise, or any player.
