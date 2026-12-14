"""Visual theme for the IPL Analytics Dashboard.

Colour tokens are shared by the custom CSS and the Plotly chart builders.
"""

from __future__ import annotations

PALETTE = {
    "bg": "#061322",
    "bg_deep": "#040E1B",
    "panel": "#0C2540",
    "panel_alt": "#103253",
    "text": "#F2F8FF",
    "muted": "#8FB0CF",
    "muted_soft": "#6F93B3",
    "border": "rgba(112, 190, 255, 0.16)",
    "blue": "#257DE0",
    "blue_bright": "#3B9CFF",
    "cyan": "#22D3EE",
    "orange": "#F47230",
    "yellow": "#F2A600",
    "gold": "#FFC857",
    "green": "#00B894",
    "purple": "#A78BFA",
    "grey": "#64748B",
    "red": "#F87171",
}

OUTCOME_COLORS = {
    "No Results": "#64748B",
    "Wins by Runs": "#22D3EE",
    "Wins by Wickets": "#257DE0",
    "Super Over": "#F2A600",
}

TOSS_COLORS = {"Bat": "#F47230", "Field": "#22D3EE"}

RESULT_COLORS = {
    "Runs": "#257DE0",
    "Wickets": "#22D3EE",
    "Super Over": "#F2A600",
}

TEAM_WIN_COLORS = [
    "#8BE9FF",
    "#75DFFB",
    "#60D5F7",
    "#4BCBF3",
    "#36C0EF",
    "#22B4EA",
    "#259DE0",
    "#2B8CD4",
    "#2F7BC7",
    "#336BBA",
    "#355CAC",
    "#37509E",
    "#37468F",
    "#363D80",
    "#343470",
]

PLOTLY_FONT = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"

CSS = """
<style>
:root {
    --ipl-bg: #061322;
    --ipl-bg-deep: #040E1B;
    --ipl-panel: #0C2540;
    --ipl-panel-alt: #103253;
    --ipl-text: #F2F8FF;
    --ipl-muted: #8FB0CF;
    --ipl-muted-soft: #6F93B3;
    --ipl-border: rgba(112, 190, 255, 0.16);
    --ipl-blue: #257DE0;
    --ipl-cyan: #22D3EE;
    --ipl-orange: #F47230;
    --ipl-yellow: #F2A600;
    --ipl-gold: #FFC857;
    --ipl-purple: #A78BFA;
    --ipl-green: #00B894;
}

html, body, [class*="css"] {
    font-family: "Inter", "Segoe UI Variable", "Segoe UI", system-ui, -apple-system, sans-serif;
}

.stApp {
    background:
        radial-gradient(1100px 620px at 8% -12%, rgba(37, 125, 224, 0.20), transparent 62%),
        radial-gradient(900px 500px at 96% -4%, rgba(34, 211, 238, 0.10), transparent 58%),
        radial-gradient(800px 600px at 50% 110%, rgba(37, 125, 224, 0.08), transparent 60%),
        linear-gradient(180deg, #07172A 0%, #061322 46%, #040E1B 100%);
    background-attachment: fixed;
    color: var(--ipl-text);
}

[data-testid="stAppViewContainer"] {
    background: transparent;
}

[data-testid="stHeader"] {
    background: transparent;
    height: 0;
}

[data-testid="stToolbar"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
#MainMenu,
footer {
    visibility: hidden;
    height: 0;
}

.block-container {
    max-width: 1800px;
    padding: 1.35rem 2.2rem 2.4rem;
}

h1, h2, h3, h4, h5 {
    color: var(--ipl-text);
    letter-spacing: -0.015em;
}

p, span, label, div {
    color: inherit;
}

/* ---------------- Brand header ---------------- */
.app-header {
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 0.15rem 0 1.15rem;
}

.brand-mark {
    position: relative;
    width: 58px;
    height: 58px;
    border-radius: 18px;
    flex: 0 0 58px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(140deg, #257DE0 0%, #22D3EE 100%);
    box-shadow: 0 14px 34px -14px rgba(34, 211, 238, 0.65), inset 0 1px 0 rgba(255, 255, 255, 0.30);
}

.brand-mark::after {
    content: "";
    position: absolute;
    width: 10px;
    height: 10px;
    right: 8px;
    bottom: 8px;
    border-radius: 50%;
    background: #FFC857;
    box-shadow: 0 0 0 3px rgba(6, 19, 34, 0.45);
}

.brand-mark span {
    color: #03101C;
    font-size: 17px;
    font-weight: 850;
    letter-spacing: 0.4px;
}

.brand-copy {
    min-width: 0;
}

.brand-eyebrow {
    color: #69B6E8;
    font-size: 0.64rem;
    font-weight: 750;
    letter-spacing: 0.22em;
    text-transform: uppercase;
    margin-bottom: 2px;
}

.brand-title {
    margin: 0;
    font-size: clamp(1.55rem, 2vw, 2.05rem);
    font-weight: 800;
    line-height: 1.12;
    letter-spacing: -0.035em;
    color: #F7FBFF;
}

.brand-title .accent {
    background: linear-gradient(92deg, #FFC857 0%, #F47230 85%);
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
}

.brand-sub {
    color: var(--ipl-muted);
    font-size: 0.78rem;
    margin-top: 4px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

/* ---------------- Season filter ---------------- */
.season-caption {
    color: #6FA6CE;
    font-size: 0.64rem;
    font-weight: 750;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    text-align: right;
    margin: 0 2px 5px;
}

[data-testid="stSelectbox"] label p {
    color: #7FB3DD !important;
    font-size: 0.68rem !important;
    font-weight: 750 !important;
    letter-spacing: 0.14em !important;
    text-transform: uppercase !important;
}

[data-baseweb="select"] > div {
    background: linear-gradient(145deg, rgba(16, 50, 83, 0.98), rgba(9, 29, 51, 0.98)) !important;
    border: 1px solid rgba(105, 182, 232, 0.26) !important;
    border-radius: 12px !important;
    color: var(--ipl-text) !important;
    min-height: 46px;
    box-shadow: 0 10px 30px -22px #000;
    transition: border-color 140ms ease, box-shadow 140ms ease;
}

[data-baseweb="select"] > div:hover,
[data-baseweb="select"] > div:focus-within {
    border-color: rgba(34, 211, 238, 0.62) !important;
    box-shadow: 0 0 0 3px rgba(34, 211, 238, 0.09);
}

[data-baseweb="select"] svg {
    fill: #7FB3DD;
}

[data-baseweb="popover"] div[role="listbox"] {
    background: #0A2038 !important;
    border: 1px solid rgba(105, 182, 232, 0.22);
    border-radius: 12px;
}

[data-baseweb="popover"] li {
    color: #EAF6FF !important;
    background: transparent !important;
}

[data-baseweb="popover"] li:hover,
[data-baseweb="popover"] li[aria-selected="true"] {
    background: rgba(34, 211, 238, 0.12) !important;
    color: #FFFFFF !important;
}

/* ---------------- KPI cards ---------------- */
.kpi-card {
    --accent: #22D3EE;
    --accent-soft: rgba(34, 211, 238, 0.18);
    position: relative;
    overflow: hidden;
    min-height: 146px;
    padding: 16px 18px 14px;
    border-radius: 18px;
    background:
        linear-gradient(152deg, rgba(17, 53, 88, 0.98) 0%, rgba(9, 30, 53, 0.99) 72%);
    border: 1px solid rgba(112, 190, 255, 0.15);
    box-shadow: 0 22px 45px -34px #000000, inset 0 1px 0 rgba(255, 255, 255, 0.045);
}

.kpi-card::before {
    content: "";
    position: absolute;
    top: 0;
    left: 18px;
    right: 18px;
    height: 3px;
    border-radius: 0 0 5px 5px;
    background: linear-gradient(90deg, var(--accent) 0%, transparent 90%);
}

.kpi-card::after {
    content: "";
    position: absolute;
    right: -48px;
    bottom: -70px;
    width: 150px;
    height: 150px;
    border-radius: 50%;
    background: radial-gradient(circle, var(--accent-soft) 0%, transparent 68%);
    pointer-events: none;
}

.kpi-card.winner { --accent: #FFC857; --accent-soft: rgba(255, 200, 87, 0.20); }
.kpi-card.orange { --accent: #F47230; --accent-soft: rgba(244, 114, 48, 0.20); }
.kpi-card.purple { --accent: #A78BFA; --accent-soft: rgba(167, 139, 250, 0.20); }
.kpi-card.cyan   { --accent: #22D3EE; --accent-soft: rgba(34, 211, 238, 0.20); }
.kpi-card.blue   { --accent: #3B9CFF; --accent-soft: rgba(59, 156, 255, 0.20); }

.kpi-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
}

.kpi-label {
    color: #8FB6D8;
    font-size: 0.64rem;
    font-weight: 800;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    line-height: 1.25;
}

.kpi-icon {
    width: 32px;
    height: 32px;
    border-radius: 10px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: var(--accent);
    background: linear-gradient(145deg, rgba(255, 255, 255, 0.075), rgba(255, 255, 255, 0.015));
    border: 1px solid rgba(255, 255, 255, 0.08);
    font-size: 0.72rem;
    font-weight: 850;
    letter-spacing: 0.02em;
    flex: 0 0 32px;
}

.kpi-icon svg {
    width: 17px;
    height: 17px;
    stroke: var(--accent);
    fill: none;
    stroke-width: 1.7;
    stroke-linecap: round;
    stroke-linejoin: round;
}

.kpi-value {
    position: relative;
    z-index: 1;
    margin: 15px 0 5px;
    color: #FAFDFF;
    font-size: clamp(1.55rem, 1.65vw, 1.95rem);
    font-weight: 800;
    letter-spacing: -0.035em;
    line-height: 1.08;
    overflow-wrap: anywhere;
}

.kpi-value.is-name {
    font-size: clamp(1.02rem, 1.12vw, 1.22rem);
    line-height: 1.22;
    letter-spacing: -0.02em;
    min-height: 2.45em;
    display: flex;
    align-items: center;
}

.kpi-sub {
    position: relative;
    z-index: 1;
    color: #7FA6C6;
    font-size: 0.69rem;
    line-height: 1.4;
}

.kpi-sub .positive {
    color: #8BE9C0;
    font-weight: 650;
}

/* ---------------- Data strip ---------------- */
.data-strip {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin: 0.8rem 0 1.35rem;
    color: #7399B8;
    font-size: 0.68rem;
}

.data-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 5px 10px;
    border-radius: 999px;
    border: 1px solid rgba(112, 190, 255, 0.13);
    background: rgba(9, 30, 53, 0.58);
    white-space: nowrap;
}

.data-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--ipl-cyan);
    box-shadow: 0 0 8px rgba(34, 211, 238, 0.75);
}

.data-dot.gold {
    background: var(--ipl-gold);
    box-shadow: 0 0 8px rgba(255, 200, 87, 0.65);
}

/* ---------------- Panels ---------------- */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background:
        linear-gradient(158deg, rgba(15, 47, 79, 0.96) 0%, rgba(8, 27, 47, 0.98) 78%) !important;
    border: 1px solid rgba(112, 190, 255, 0.15) !important;
    border-radius: 20px !important;
    padding: 15px 16px 11px !important;
    box-shadow: 0 26px 55px -42px #000, inset 0 1px 0 rgba(255, 255, 255, 0.035) !important;
}

div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stVerticalBlockBorderWrapper"] {
    box-shadow: none !important;
}

.panel-head {
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 0 0 10px;
}

.panel-icon {
    width: 34px;
    height: 34px;
    flex: 0 0 34px;
    border-radius: 10px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: #8BE9FF;
    background: linear-gradient(145deg, rgba(34, 211, 238, 0.13), rgba(37, 125, 224, 0.06));
    border: 1px solid rgba(105, 182, 232, 0.16);
}

.panel-icon svg {
    width: 18px;
    height: 18px;
    fill: none;
    stroke: #8BE9FF;
    stroke-width: 1.65;
    stroke-linecap: round;
    stroke-linejoin: round;
}

.panel-title {
    color: #F4FAFF;
    font-size: 0.95rem;
    font-weight: 750;
    letter-spacing: -0.012em;
    line-height: 1.2;
}

.panel-sub {
    color: #769CBC;
    font-size: 0.67rem;
    line-height: 1.35;
    margin-top: 2px;
}

.panel-head-text {
    min-width: 0;
}

.panel-note {
    color: #6388A7;
    font-size: 0.63rem;
    line-height: 1.45;
    margin-top: 9px;
}

/* ---------------- Mini metrics ---------------- */
.mini-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 9px;
    margin-top: 11px;
}

.mini-metric {
    min-height: 84px;
    padding: 11px 12px 9px;
    border-radius: 13px;
    background: linear-gradient(148deg, rgba(18, 57, 94, 0.88), rgba(8, 28, 50, 0.92));
    border: 1px solid rgba(112, 190, 255, 0.11);
}

.player-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    margin: 0 0 2px;
}

.player-meta .meta-tag {
    display: inline-flex;
    align-items: center;
    padding: 3px 7px;
    border-radius: 6px;
    border: 1px solid rgba(112, 190, 255, 0.10);
    background: rgba(34, 211, 238, 0.045);
    color: #7FA6C6;
    font-size: 0.61rem;
    line-height: 1.3;
    white-space: nowrap;
}

.mini-label {
    color: #7197B6;
    font-size: 0.59rem;
    font-weight: 750;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

.mini-value {
    margin-top: 5px;
    color: #F5FAFF;
    font-size: 1.34rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    line-height: 1.1;
}

.mini-value.orange { color: #FF9B66; }
.mini-value.cyan { color: #6FE7F5; }
.mini-value.gold { color: #FFD37A; }
.mini-value.purple { color: #C4B0FF; }
.mini-value.blue { color: #7CC0FF; }

/* ---------------- Plotly ---------------- */
.js-plotly-plot,
.plot-container {
    border-radius: 12px;
}

.modebar {
    display: none !important;
}

[data-testid="stPlotlyChart"] {
    margin-top: -4px;
}

/* ---------------- Expander / tables ---------------- */
[data-testid="stExpander"] {
    border: 1px solid rgba(112, 190, 255, 0.13) !important;
    border-radius: 15px !important;
    background: rgba(8, 26, 46, 0.72) !important;
    overflow: hidden;
}

[data-testid="stExpander"] summary {
    padding: 0.7rem 0.95rem !important;
    color: #B9D5EC !important;
    font-size: 0.78rem !important;
    font-weight: 650 !important;
}

[data-testid="stExpander"] summary:hover {
    background: rgba(34, 211, 238, 0.045);
}

[data-testid="stExpanderDetails"] {
    padding: 0 0.95rem 0.85rem;
}

[data-testid="stDataFrame"] {
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid rgba(112, 190, 255, 0.10);
}

.methodology h4 {
    color: #CFE8FA;
    font-size: 0.84rem;
    margin: 0.8rem 0 0.35rem;
}

.methodology p,
.methodology li {
    color: #8FB0CF;
    font-size: 0.74rem;
    line-height: 1.65;
}

.methodology code {
    color: #8BE9FF;
    background: rgba(34, 211, 238, 0.08);
    border-radius: 5px;
    padding: 1px 5px;
    font-size: 0.7rem;
}

.methodology strong {
    color: #D9EDFB;
}

/* ---------------- Error state ---------------- */
.error-card {
    margin-top: 2rem;
    padding: 1.3rem 1.4rem;
    border-radius: 18px;
    border: 1px solid rgba(248, 113, 113, 0.30);
    background: linear-gradient(150deg, rgba(60, 22, 32, 0.82), rgba(18, 24, 40, 0.92));
}

.error-card h3 {
    color: #FCA5A5;
    margin: 0 0 0.4rem;
    font-size: 1.05rem;
}

.error-card p,
.error-card li {
    color: #C9A7AD;
    font-size: 0.8rem;
    line-height: 1.6;
}

.error-card code {
    color: #FDE68A;
    background: rgba(255, 255, 255, 0.06);
    border-radius: 5px;
    padding: 1px 5px;
}

/* ---------------- Footer ---------------- */
.app-footer {
    margin-top: 1.5rem;
    padding-top: 0.9rem;
    border-top: 1px solid rgba(112, 190, 255, 0.10);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    color: #5F86A6;
    font-size: 0.65rem;
}

.app-footer span {
    color: #5F86A6;
}

/* ---------------- Responsive ---------------- */
@media (max-width: 1300px) {
    .block-container {
        padding-left: 1.35rem;
        padding-right: 1.35rem;
    }
    .kpi-card {
        padding: 14px 14px 12px;
        min-height: 140px;
    }
    .kpi-value {
        font-size: 1.5rem;
    }
    .kpi-value.is-name {
        font-size: 0.98rem;
    }
    .mini-metric {
        padding: 10px;
    }
}

@media (max-width: 900px) {
    .brand-sub {
        white-space: normal;
    }
    .season-caption {
        text-align: left;
    }
    .kpi-value {
        font-size: 1.35rem;
    }
    .kpi-value.is-name {
        font-size: 0.95rem;
        min-height: 2.1em;
    }
    .data-strip {
        margin-bottom: 1rem;
    }
}

@media (max-width: 640px) {
    .block-container {
        padding: 0.85rem 0.8rem 1.6rem;
    }
    .brand-mark {
        width: 48px;
        height: 48px;
        flex-basis: 48px;
        border-radius: 14px;
    }
    .kpi-card {
        min-height: auto;
    }
    .kpi-value.is-name {
        min-height: auto;
    }
    .mini-grid {
        grid-template-columns: 1fr 1fr;
    }
}
</style>
"""


def inject_css() -> None:
    """Inject the dashboard stylesheet into the current Streamlit page."""
    import streamlit as st

    st.markdown(CSS, unsafe_allow_html=True)
