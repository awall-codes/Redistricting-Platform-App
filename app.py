import pandas as pd
import numpy as np
import geopandas as gpd
import json
import os
from dash import Dash, dcc, html, Input, Output, callback_context, ALL
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio

pio.templates.default = "plotly_white" 

# ── Load data ─────────────────────────────────────────────────────────────────
CLUSTER_COMPARISON = None
try:
    CLUSTER_COMPARISON = pd.read_csv(
        "./results/NC_state_house/ensemble/NC_cluster_splits_comparison.csv"
    )
    print("Cluster comparison loaded:", CLUSTER_COMPARISON.shape)
except Exception as e:
    print("Cluster comparison not loaded:", e)
def load_map(path):
    if os.path.exists(path):
        with open(path, "r") as f:
            return f.read()
    return """<html><body style='background:#f5f4f0;color:#999;display:flex;
        align-items:center;justify-content:center;height:580px;
        font-family:"Spectral",serif;'>
        <div style='text-align:center'>
            <p style='font-size:2rem;margin-bottom:12px'>—</p>
            <p style='color:#aaa;font-size:0.9rem'>Map not yet available</p>
        </div></body></html>"""

# ── Reference values ──────────────────────────────────────────────────────────
# Ensemble ranges (from 20,000 step neutral ensemble, 100 saved assignments)
ENSEMBLE = {
    "bvap":     {"mean": 31.89, "min": 27.84, "max": 35.78},
    "poverty":  {"mean": 107.86, "min": 106.75, "max": 108.86},
    "urban":    {"mean": 66.33,  "min": 64.04,  "max": 68.55},
    "suburban": {"mean": 82.07,  "min": 78.62,  "max": 84.73},
    "rural":    {"mean": 58.74,  "min": 56.76,  "max": 61.10},
}
 
# Enacted map (HDIST — 2016 NC State House)
ENACTED = {
    "bvap":     34.208,
    "poverty":  106.073,
    "urban":    66.344,
    "suburban": 82.69,
    "rural":    59.13,
}

ENSEMBLE_DF = None
try:
    ENSEMBLE_DF = pd.read_csv("./results/NChouse/ensemble/NChouseensemble_NC_house_5.0%_20000.csv")
    print("Ensemble loaded:", ENSEMBLE_DF.shape)
except Exception as e:
    print("Ensemble not loaded:", e)

COI_SPLITS = None
try:
    COI_SPLITS = pd.read_csv("./results/NC_state_house/ensemble/NC_basic_splits.csv")
    print("COI splits loaded:", COI_SPLITS.shape)
except Exception as e:
    print("COI splits not loaded:", e)

CLUSTER_MAP_HTML = load_map("./Dash_App/NC_clusters_enacted.html")
ELECTIONS = ["PRES16", "SEN16", "GOV16", "SEN14"]

CLUSTER_INFO = {
    0: {"label": "Urban Black Low Income",    "color": "#8B0000"},
    1: {"label": "Rural White Working Class", "color": "#1B4F72"},
    2: {"label": "Wealthy Educated Suburban", "color": "#1E5631"},
    3: {"label": "Hispanic Immigrant",        "color": "#4A235A"},
    4: {"label": "Urban Diverse Renters",     "color": "#784212"},
}

NC_GDF_MERGED = None
try:
    geo  = gpd.read_file("./Dash_App/NC_gdf_geo.shp")
    data = pd.read_csv("./Dash_App/NC_gdf_merged.csv", index_col=0)
    NC_GDF_MERGED = geo.merge(data, on="VTD_Key")
    NC_GDF_MERGED = NC_GDF_MERGED.to_crs("EPSG:4326") 
    print("Merged GDF loaded:", NC_GDF_MERGED.shape)
except Exception as e:
    print("Merged GDF not loaded:", e)
    
SB_BVAP_SPLIT      = 25.674
NEUTRAL_BVAP_SPLIT = 32.403

# ── CSS ───────────────────────────────────────────────────────────────────────
CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Spectral:ital,wght@0,300;0,400;0,600;1,300;1,400&family=Inter:wght@300;400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap');

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

:root {
    --paper:   #f5f4f0;
    --white:   #ffffff;
    --ink:     #1c1c1c;
    --ink2:    #3d3d3d;
    --muted:   #7a7a7a;
    --rule:    #dddbd4;
    --red:     #8B0000;
    --blue:    #1B4F72;
    --mono:    'IBM Plex Mono', monospace;
    --serif:   'Spectral', Georgia, serif;
    --sans:    'Inter', system-ui, sans-serif;
}

body {
    background: var(--paper) !important;
    color: var(--ink) !important;
    font-family: var(--sans) !important;
    font-size: 14px;
    line-height: 1.6;
    -webkit-font-smoothing: antialiased;
}

/* ── sidebar ── */
.sidebar {
    background: var(--white);
    border-right: 1px solid var(--rule);
    height: 100vh;
    position: sticky;
    top: 0;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
}

.sidebar-header {
    padding: 28px 20px 20px;
    border-bottom: 1px solid var(--rule);
}

.sidebar-eyebrow {
    font-family: var(--mono);
    font-size: 9px;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 6px;
}

.sidebar-title {
    font-family: var(--serif);
    font-size: 1.35rem;
    font-weight: 300;
    color: var(--ink);
    line-height: 1.25;
    font-style: italic;
}

.nav-group {
    padding: 16px 12px 8px;
}

.nav-group-label {
    font-family: var(--mono);
    font-size: 8.5px;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--muted);
    padding: 0 8px;
    margin-bottom: 6px;
    display: block;
}

.nav-btn {
    display: flex;
    align-items: center;
    gap: 10px;
    width: 100%;
    padding: 8px 10px;
    margin: 1px 0;
    border: none;
    background: none;
    border-radius: 6px;
    color: var(--muted);
    font-family: var(--sans);
    font-size: 12.5px;
    font-weight: 400;
    text-align: left;
    cursor: pointer;
    transition: all 0.12s ease;
}

.nav-btn:hover { background: var(--paper); color: var(--ink); }

.nav-btn.active {
    background: var(--ink);
    color: white;
    font-weight: 500;
}

.nav-icon {
    font-family: var(--mono);
    font-size: 11px;
    width: 16px;
    text-align: center;
    opacity: 0.6;
    flex-shrink: 0;
}

.sidebar-footer {
    margin-top: auto;
    padding: 16px 20px;
    border-top: 1px solid var(--rule);
}

.sidebar-meta {
    font-family: var(--mono);
    font-size: 9px;
    color: var(--muted);
    letter-spacing: 0.06em;
    line-height: 1.8;
}

/* ── main ── */
.main-content {
    padding: 48px 56px;
    background: var(--paper);
    min-height: 100vh;
}

.eyebrow {
    font-family: var(--mono);
    font-size: 9.5px;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--red);
    margin-bottom: 10px;
}

.page-title {
    font-family: var(--serif);
    font-size: 2.6rem;
    font-weight: 300;
    color: var(--ink);
    line-height: 1.15;
    margin-bottom: 14px;
}

.page-lead {
    font-size: 0.95rem;
    font-weight: 300;
    color: var(--ink2);
    max-width: 620px;
    line-height: 1.75;
    margin-bottom: 40px;
}

.rule { border: none; border-top: 1px solid var(--rule); margin: 32px 0; }

/* ── cards ── */
.card {
    background: var(--white);
    border: 1px solid var(--rule);
    border-radius: 4px;
    padding: 28px 32px;
    margin-bottom: 20px;
}

.card-sm { padding: 20px 24px; }

.card-title {
    font-family: var(--serif);
    font-size: 0.9rem;
    font-weight: 600;
    color: var(--ink);
    margin-bottom: 3px;
}

.card-sub {
    font-size: 11.5px;
    color: var(--muted);
    margin-bottom: 16px;
    font-family: var(--mono);
}

/* ── stat cards ── */
.stat-card {
    background: var(--white);
    border: 1px solid var(--rule);
    border-radius: 4px;
    padding: 20px 24px;
    margin-bottom: 16px;
}

.stat-num {
    font-family: var(--mono);
    font-size: 1.9rem;
    color: var(--ink);
    line-height: 1;
    margin-bottom: 6px;
}

.stat-lbl {
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--muted);
    font-family: var(--mono);
}

/* ── finding cards ── */
.finding {
    background: var(--white);
    border: 1px solid var(--rule);
    border-left: 3px solid var(--ink);
    border-radius: 0 4px 4px 0;
    padding: 24px 28px;
    height: 100%;
}

.finding-n {
    font-family: var(--mono);
    font-size: 10px;
    letter-spacing: 0.14em;
    color: var(--muted);
    text-transform: uppercase;
    margin-bottom: 10px;
}

.finding-title {
    font-family: var(--serif);
    font-size: 1rem;
    font-weight: 600;
    color: var(--ink);
    margin-bottom: 10px;
}

.finding-text {
    font-size: 12.5px;
    color: var(--ink2);
    line-height: 1.7;
}

/* ── metric def grid ── */
.metric-def-title {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--ink);
    margin-bottom: 5px;
    font-family: var(--mono);
}

.metric-def-text {
    font-size: 12px;
    color: var(--ink2);
    line-height: 1.65;
}

/* ── cluster pill ── */
.cluster-row {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 6px 0;
}

.cluster-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
}

.cluster-name {
    font-size: 11.5px;
    font-weight: 600;
    color: var(--ink);
}

.cluster-desc {
    font-size: 11px;
    color: var(--muted);
}

/* ── dropdown ── */
.dash-dropdown .Select-control {
    border: 1px solid var(--rule) !important;
    border-radius: 4px !important;
    background: var(--white) !important;
    font-family: var(--sans) !important;
    font-size: 12.5px !important;
}

.label-sm {
    font-family: var(--mono);
    font-size: 9.5px;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--muted);
    display: block;
    margin-bottom: 6px;
}
"""

# ── App init ──────────────────────────────────────────────────────────────────
app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP], suppress_callback_exceptions=True)
app.index_string = f'''<!DOCTYPE html>
<html>
  <head>
    {{%metas%}}
    <title>Beyond Simple Metrics — Redistricting Research</title>
    {{%favicon%}}
    {{%css%}}
    <style>{CUSTOM_CSS}</style>
  </head>
  <body>
    {{%app_entry%}}
    <footer>{{%config%}}{{%scripts%}}{{%renderer%}}</footer>
  </body>
</html>'''

# ── Nav ───────────────────────────────────────────────────────────────────────
NAV_ITEMS = [
    {"id": "tab-overview",   "icon": "", "label": "Overview"},
    {"id": "tab-metrics",    "icon": "01", "label": "Metric Redundancy"},
    {"id": "tab-coi-splits", "icon": "02", "label": "COI Splitting"},
    {"id": "tab-coi-map",    "icon": "03", "label": "Community Map"},
    {"id": "tab-citations",  "icon": "04", "label": "Citations"},
]

def make_nav(active):
    return [
        html.Button(
            [
                html.Span(n["icon"], className="nav-icon") if n["icon"] else None,
                n["label"]
            ],
            id={"type": "nav-btn", "index": n["id"]},
            className=f"nav-btn {'active' if n['id'] == active else ''}",
            n_clicks=0
        )
        for n in NAV_ITEMS
    ]

sidebar = html.Div([
    html.Div([
        html.P("North Carolina · State House", className="sidebar-eyebrow"),
        html.Div("Beyond\nMetrics", className="sidebar-title"),
    ], className="sidebar-header"),
    html.Div([
        html.Span("Navigation", className="nav-group-label"),
        html.Div(id="nav-container", children=make_nav("tab-overview"))
    ], className="nav-group"),
    html.Div([
        html.P("120 districts", className="sidebar-meta"),
        html.P("20,000 ensemble maps", className="sidebar-meta"),
        html.P("4 election cycles", className="sidebar-meta"),
    ], className="sidebar-footer"),
], className="sidebar")

# ── Helpers ───────────────────────────────────────────────────────────────────
def empty_fig(msg="Data not yet available"):
    fig = go.Figure()
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#f5f4f0",
        font_color="#7a7a7a",
        annotations=[{"text": msg, "showarrow": False,
                      "font": {"size": 12, "color": "#bbb",
                               "family": "IBM Plex Mono"}}]
    )
    return fig

def cl(fig):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font_family="Inter", font_color="#1c1c1c",
        margin={"t": 16, "b": 16, "l": 16, "r": 16},
        legend=dict(bgcolor="rgba(0,0,0,0)", font_size=11),
    )
    fig.update_xaxes(gridcolor="#dddbd4", linecolor="#dddbd4",
                     tickfont_size=10, tickfont_family="IBM Plex Mono")
    fig.update_yaxes(gridcolor="#dddbd4", linecolor="#dddbd4",
                     tickfont_size=10, tickfont_family="IBM Plex Mono")
    return fig

# ── Pages ─────────────────────────────────────────────────────────────────────

page_overview = html.Div([
    html.P("Dashboard", className="eyebrow"),
    html.H1("Beyond Simple Metrics: Quantifying Communities of Interest in Electoral Redistricting",
            className="page-title"),
    html.Hr(className="rule"),

    dbc.Row([
                # left column — what you'll find
        dbc.Col([
            html.Div([
                html.P("What You'll Find",
                       style={"fontFamily": "IBM Plex Mono, monospace",
                              "fontSize": "0.7rem",
                              "letterSpacing": "0.14em",
                              "textTransform": "uppercase",
                              "color": "#7a7a7a",
                              "marginBottom": "24px"}),
                html.Ul([
                    html.Li([
                        html.Span("01) ", style={"fontFamily": "IBM Plex Mono",
                                                   "fontSize": "0.75rem",
                                                   "color": "#8B0000",
                                                   "marginRight": "6px"}),
                        "Relationships between anti-gerrymandering "
                        "metrics in North Carolina.",
                    ], style={"marginBottom": "20px",
                              "fontFamily": "Spectral, serif",
                              "fontSize": "1.05rem",
                              "lineHeight": "1.6",
                              "color": "#1c1c1c"}),

                    html.Li([
                        html.Span("02) ", style={"fontFamily": "IBM Plex Mono",
                                                   "fontSize": "0.75rem",
                                                   "color": "#8B0000",
                                                   "marginRight": "6px"}),
                        "Community of interest splitting "
                        "as a metric for analyzing redistricting maps.",
                    ], style={"marginBottom": "20px",
                              "fontFamily": "Spectral, serif",
                              "fontSize": "1.05rem",
                              "lineHeight": "1.6",
                              "color": "#1c1c1c"}),

                    html.Li([
                        html.Span("03) ", style={"fontFamily": "IBM Plex Mono",
                                                   "fontSize": "0.75rem",
                                                   "color": "#8B0000",
                                                   "marginRight": "6px"}),
                        "Establishing communities of interest "
                        "based on socioeconomic variables.",
                    ], style={"marginBottom": "0",
                              "fontFamily": "Spectral, serif",
                              "fontSize": "1.05rem",
                              "lineHeight": "1.6",
                              "color": "#1c1c1c"}),
                ], style={"listStyleType": "none",
                          "padding": "0",
                          "margin": "0"})
            ], className="card",
               style={"height": "100%", "padding": "36px 40px"}),
        ], width=8),
        # right column — two stacked boxes
        
        dbc.Col([
            html.Div([
                html.P("By: Anna Wallin",
                       style={"fontFamily": "Spectral, serif",
                              "fontSize": "1.25rem",
                              "fontWeight": "300",
                              "color": "#1c1c1c",
                              "lineHeight": "1.1",
                              "margin": "0"}),
                html.P("Applied Honors Thesis · 2026",
                       style={"fontFamily": "IBM Plex Mono, monospace",
                              "fontSize": "0.75rem",
                              "color": "#7a7a7a",
                              "margin": "0"})
            ], className="card",
               style={"marginBottom": "12px", "padding": "28px 32px"}),

        ], width=4),
    ], className="g-3"),
], className="main-content")

page_metrics = html.Div([
    html.P("Finding 01", className="eyebrow"),
    html.H1("Metric Redundancy", className="page-title"),
    html.P(
        "Across 20,000 baseline NC maps, standard gerrymandering metrics tend to move together, with the exception of "
        "Mean-Median and Polsby-Popper. ",
        className="page-lead", 
    ),
    # metric definitions
    html.Div([
        html.P("Metric Definitions", className="card-title",
               style={"marginBottom": "20px"}),
        dbc.Row([
            dbc.Col([
            html.A("Efficiency Gap", href="https://planscore.org/metrics/efficiencygap/", target="_blank", className="metric-def-title"),
                html.P(
                    " Difference between Dem/Rep wasted votes, divided by the total number of votes cast."
                    " Wasted votes are votes cast for the losing party & votes above 50 percent. ",
                    className="metric-def-text"
                ),
            ], width=4),
            dbc.Col([
                html.A("Mean-Median Difference", href="https://planscore.org/metrics/meanmedian/", target="_blank", className="metric-def-title"),
                html.P(
                    "Mean party vote share minus median party vote share across all districts. "
                    " Captures how lopsided the data are. ",
                    className="metric-def-text"
                )
            ], width=4),
            dbc.Col([
                html.A("Declination", href="https://planscore.org/metrics/declination/", target="_blank", className="metric-def-title"),
                html.P(
                    " Measures asymmetry in voting results around the win loss threshold. ",
                    className="metric-def-text"
                ),
            ], width=4),
        ], className="mb-4 g-3"),
        dbc.Row([
            dbc.Col([
                html.A("Geography & Election Outcome (GEO) Score", href="https://journals.sagepub.com/doi/10.1089/elj.2021.0054", target="_blank", className="metric-def-title"),
                html.P("Number of additional districts that can be made competitive"
                       " for a party through a vote swapping process.",
                       className="metric-def-text")
            ], width=4),
            dbc.Col([
                html.A("Polsby Popper", href="https://en.wikipedia.org/wiki/Polsby%E2%80%93Popper_test", target="_blank", className="metric-def-title"),
                html.P("Mathematical compactness measure "
                       " where 0 indicates lack of compactness and 1 indicates"
                       " maximum compactness. ", ## wikipedia page 
                       className="metric-def-text")
            ], width=4),
            dbc.Col([
                html.P("Seats Won", className="metric-def-title"),
                html.P("The baseline goal of gerrymandering is maximizing number of seats won by a certain party. "
                       " This metric is Dem Seats won, since Democrat and Republican seats are mathematically complementary. ", 
                       className="metric-def-text")
            ], width=4),
        ], className="g-3"),
    ], className="card", style={"marginBottom": "20px"}),

    # election selector
    dbc.Row([
        dbc.Col([
            html.Span("Election cycle", className="label-sm"),
            dcc.Dropdown(
                id="election-selector",
                options=[{"label": e, "value": e} for e in ELECTIONS],
                value="PRES16", clearable=False,
                style={"width": "160px"}
            ),
        ], width="auto")
    ], className="mb-3"),

    dbc.Row([
        dbc.Col(html.Div([
            html.P("Metric Correlation Matrix", className="card-title"),
            html.P("Values near 1.0 indicate redundant metrics.",
                   className="card-sub"),
            dcc.Graph(id="graph-corr-heatmap", style={"height": "360px"},
                      config={"displayModeBar": False})
        ], className="card"), width=6),
        dbc.Col(html.Div([
            html.P("Efficiency Gap vs Democratic Seats Won", className="card-title"),
            html.P("Near-perfect linear relationship confirms redundancy.",
                   className="card-sub"),
            dcc.Graph(id="graph-eg-seats", style={"height": "360px"},
                      config={"displayModeBar": False})
        ], className="card"), width=6),
    ], className="mb-3 g-3"),

    html.Div([
        html.P("Metric Correlations Across Election Cycles", className="card-title"),
        html.P(
            "Correlations with Democratic seats won vary across elections, "
            "undermining universal metric thresholds.",
            className="card-sub"
        ),
        dcc.Graph(id="graph-cross-election", style={"height": "300px"},
                  config={"displayModeBar": False})
    ], className="card"),
], className="main-content")


# ── COI Splitting page ────────────────────────────────────────────────────────
page_coi_splits = html.Div([
    html.P("Finding 02", className="eyebrow"),
    html.H1("Do Maps Preserve Communities?", className="page-title"),
    html.P(
        "Using the Effective Splits Index (Chen et al. 2022), we measure how much "
        "certain communities get fragmented across district boundaries. "
        "The grey band shows the normal range across 100 baseline maps. "
        "The red line shows the enacted 2016 NC state house map.",
        className="page-lead"
    ),
 
    # ── how to read this ──────────────────────────────────────────────────────
    html.Div([
        html.P("How to read these charts", className="card-title",
               style={"marginBottom": "12px"}),
        dbc.Row([
            dbc.Col(html.P(
                "The grey band shows the range of splits across 100 randomly drawn maps — "
                "providing a baseline. A map that falls above this band "
                "splits communities more than random drawing would. "
                "A map below the band preserves communities better than random drawing.",
                style={"fontSize": "0.85rem", "color": "#3d3d3d", "lineHeight": "1.7"}
            ), width=6),
            dbc.Col([
                html.Div([
                    html.Span("━━━", style={"color": "#8B0000", "fontWeight": "bold",
                                           "marginRight": "8px"}),
                    html.Span("Enacted map (2016 NC State House)",
                              style={"fontSize": "0.82rem", "color": "#3d3d3d"})
                ], style={"marginBottom": "8px"}),
                html.Div([
                    html.Span("▓▓▓", style={"color": "#dddbd4", "marginRight": "8px"}),
                    html.Span("Baseline ensemble range",
                              style={"fontSize": "0.82rem", "color": "#3d3d3d"})
                ]),
            ], width=6),
        ]),
    ], className="card card-sm", style={"marginBottom": "20px"}),
 
    # ── community selector ────────────────────────────────────────────────────
    dbc.Row([dbc.Col([
        html.Span("Community type", className="label-sm"),
        dcc.Dropdown(
            id="coi-type-selector",
            options=[
                {"label": "Black Community (Majority BVAP Precincts)", "value": "bvap"},
                {"label": "Economic Community (High Poverty Precincts)", "value": "poverty"},
                {"label": "Urban Community",    "value": "urban"},
                {"label": "Suburban Community", "value": "suburban"},
                {"label": "Rural Community",    "value": "rural"},
            ],
            value="bvap", clearable=False,
            style={"width": "380px"}
        ),
    ], width="auto")], className="mb-4"),
 
    # ── main chart row ────────────────────────────────────────────────────────
    dbc.Row([
        # histogram with ensemble range + enacted line
        dbc.Col(html.Div([
            html.P("Distribution of Effective Splits — Baseline Ensemble",
                   className="card-title"),
            html.P("Where does the enacted map fall relative to random drawing?",
                   className="card-sub"),
            dcc.Graph(id="graph-coi-hist-main", style={"height": "350px"},
                      config={"displayModeBar": False})
        ], className="card"), width=7),
 
        # summary stats card
        dbc.Col(html.Div([
            html.P("Summary", className="card-title",
                   style={"marginBottom": "16px"}),
            html.Div(id="coi-summary-stats"),
        ], className="card", style={"minHeight": "350px"}), width=5),
    ], className="mb-3 g-3"),
 
    # ── all communities side by side ──────────────────────────────────────────
    html.Div([
        html.P("Enacted Map vs Ensemble Range for All Communities",
               className="card-title"),
        html.P("Compares the enacted map's effective splits to the ensemble "
               "range for each community type.",
               className="card-sub"),
        dcc.Graph(id="graph-coi-comparison", style={"height": "350px"},
                  config={"displayModeBar": False})
    ], className="card", style={"marginBottom": "20px"}),
 
    # ── stakeholder tool placeholder ──────────────────────────────────────────
    html.Div([
        html.P("Stakeholder Tool", className="card-title"),
        html.P(
            "In a full implementation, stakeholders could upload a proposed district map "
            "and see how it compares to the neutral ensemble baseline for each community type. "
            "A map that falls below the ensemble range on all community types would be "
            "considered community-preserving by this measure.",
            style={"fontSize": "0.875rem", "color": "#3d3d3d",
                   "lineHeight": "1.75", "marginBottom": "16px"}
        ),
        html.Div([
            html.P("Upload a proposed map assignment (coming soon)",
                   style={"fontSize": "0.82rem", "color": "#7a7a7a",
                          "fontStyle": "italic", "textAlign": "center",
                          "padding": "40px 0"})
        ], style={"border": "1px dashed #dddbd4", "borderRadius": "4px"})
    ], className="card"),
], className="main-content")
 
page_coi_map = html.Div([
    html.P("Finding 03", className="eyebrow"),
    html.H1("Communities of Interest", className="page-title"),
    html.P(
        "K-means clustering on 12 ACS socioeconomic variables defines 5 communities "
        "of interest across North Carolina precincts. District boundaries from the "
        "enacted North Carolina 2016 shown in black.",
        className="page-lead"
    ),

    # cluster legend
    html.Div([
        dbc.Row([
            dbc.Col(
                html.Div([
                    html.Div(style={"backgroundColor": CLUSTER_INFO[i]["color"],
                                   "width": "8px", "height": "8px",
                                   "borderRadius": "50%", "flexShrink": "0",
                                   "marginTop": "3px"}),
                    html.Div([
                        html.Span(f"Cluster {i} : ", className="cluster-name"),
                        html.Span(CLUSTER_INFO[i]["label"], className="cluster-desc"),
                    ])
                ], style={"display": "flex", "gap": "10px",
                          "alignItems": "flex-start"}),
            width=4)
            for i in range(5)
        ], className="g-2"),
    ], className="card card-sm", style={"marginBottom": "16px"}),

    html.Div([
        html.Iframe(srcDoc=CLUSTER_MAP_HTML,
                    style={"width": "100%", "height": "560px",
                           "border": "none", "borderRadius": "2px"})
    ], className="card", style={"padding": "6px"}),

html.Hr(className="rule", style={"marginTop": "32px"}),
html.P("Community Assessment", className="eyebrow"),
html.P(
    "How much does the 2016 enacted map fragment each community "
    "compared to neutrally drawn maps?",
    style={"fontSize": "0.85rem", "color": "#3d3d3d",
           "marginBottom": "20px", "maxWidth": "600px"}
),

dbc.Row([
    # effective splits
    dbc.Col(html.Div([
        html.P("Effective Splits by Community", className="card-title"),
        html.P(
            "Grey band = ensemble range. "
            "Red diamond = enacted map.",
            className="card-sub"
        ),
        dcc.Graph(id="graph-effective-splits",
                  style={"height": "350px"},
                  config={"displayModeBar": False})
    ], className="card"), width=12),
], className="g-3"),
], className="main-content")


page_citations = html.Div([
    html.P("References", className="eyebrow"),
    html.H1("Citations", className="page-title"),

    html.Div([
        html.P("Data Sources", className="card-title",
               style={"marginBottom": "14px"}),
        html.Ul([
            html.Li(["Precinct shapefiles: ",
                html.A("MGGG States GitHub",
                       href="https://github.com/mggg-states", target="_blank",
                       style={"color": "#8B0000", "textDecoration": "none",
                              "borderBottom": "1px solid #8B0000"})]),
            html.Li(["GerryChain MCMC library: ",
                html.A("MGGG GerryChain",
                       href="https://github.com/mggg/gerrychain", target="_blank",
                       style={"color": "#8B0000", "textDecoration": "none",
                              "borderBottom": "1px solid #8B0000"})]),
            html.Li("ACS 5-Year Estimates 2016: U.S. Census Bureau"),
        ], style={"fontSize": "0.85rem", "lineHeight": "2",
                  "color": "#3d3d3d", "paddingLeft": "18px"})
    ], className="card", style={"marginBottom": "16px"}),

    html.Div([
        html.P("Academic References", className="card-title",
               style={"marginBottom": "14px"}),
        html.Ul([
            html.Li("Cannon et al. \"Voting Rights, Markov Chains, and Optimization "
                    "by Short Bursts.\" Methodology and Computing in Applied Probability, 2023."),
            html.Li("DeFord, Duchin, Solomon. \"Recombination: A Family of Markov "
                    "Chains for Redistricting.\" Harvard Data Science Review, 2021."),
            html.Li("DeFord, Duchin, Solomon. \"A Computational Approach to Measuring "
                    "Vote Elasticity and Competitiveness.\" Statistics and Public Policy, 2020."),
            html.Li("Chen, Wang, Grofman et al. \"Turning Communities of Interest into "
                    "a Rigorous Standard for Fair Districting.\" Stanford JCRCL, 2022."),
            html.Li("Ratliff et al. \"Don't Trust a Single Gerrymandering Metric.\" "
                    "Election Law Journal, 2021."),
        ], style={"fontSize": "0.85rem", "lineHeight": "2",
                  "color": "#3d3d3d", "paddingLeft": "18px"})
    ], className="card", style={"marginBottom": "16px"}),

    html.Div([
        html.P("Legal Background", className="card-title",
               style={"marginBottom": "14px"}),
        html.Ul([
            html.Li("Thornburg v. Gingles, 478 U.S. 30 (1986)"),
            html.Li("Allen v. Milligan, 599 U.S. 1 (2023)"),
            html.Li("Voting Rights Act of 1965, 52 U.S.C. § 10301"),
        ], style={"fontSize": "0.85rem", "lineHeight": "2",
                  "color": "#3d3d3d", "paddingLeft": "18px"})
    ], className="card"),
], className="main-content")


PAGES = {
    "tab-overview":   page_overview,
    "tab-metrics":    page_metrics,
    "tab-coi-map":    page_coi_map,
    "tab-coi-splits": page_coi_splits,
    "tab-citations":  page_citations,
}

# ── Layout ────────────────────────────────────────────────────────────────────
app.layout = html.Div([
    dcc.Store(id="active-tab", data="tab-overview"),
    dbc.Row([
        dbc.Col(sidebar, width=2, style={"padding": "0"}),
        dbc.Col(html.Div(id="page-content",
                         children=page_overview), width=10, style={"padding": "0"}),
    ], style={"margin": "0", "minHeight": "100vh"}),
])

# ── Callbacks ─────────────────────────────────────────────────────────────────
@app.callback(
    Output("active-tab",    "data"),
    Output("nav-container", "children"),
    Output("page-content",  "children"),
    Input({"type": "nav-btn", "index": ALL}, "n_clicks"),
    prevent_initial_call=True
)
def navigate(n_clicks_list):
    ctx = callback_context
    if not ctx.triggered:
        return "tab-overview", make_nav("tab-overview"), PAGES["tab-overview"]
    btn_id = json.loads(ctx.triggered[0]["prop_id"].split(".")[0])["index"]
    return btn_id, make_nav(btn_id), PAGES[btn_id]


@app.callback(
    Output("graph-corr-heatmap",   "figure"),
    Output("graph-eg-seats",       "figure"),
    Output("graph-cross-election", "figure"),
    Input("election-selector",     "value"))
def update_metrics(election):
    if ENSEMBLE_DF is None:
        return empty_fig(), empty_fig(), empty_fig()
    df = ENSEMBLE_DF

    metric_cols = [
        f"{election} Dem Seats Won",
        f"{election} Efficiency Gap (wasted votes)",
        f"{election} Efficiency Gap (S,V)",
        f"{election} Mean-Median",
        f"{election} Declination",
        f"{election} GEO score ratio",
        "Polsby Popper Average",
    ]
    cols  = [c for c in metric_cols if c in df.columns]
    corr  = df[cols].dropna().corr()
    short = [c.replace(f"{election} ", "").replace(" (wasted votes)", "")
               .replace(" (S,V)", " S,V") for c in cols]
    corr.index = short
    corr.columns = short

    fig_heat = px.imshow(corr, text_auto=".2f",
                         color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                         color_continuous_midpoint=0)
    cl(fig_heat)

    eg_col    = f"{election} Efficiency Gap (wasted votes)"
    seats_col = f"{election} Dem Seats Won"
    if eg_col in df.columns and seats_col in df.columns:
        fig_seats = px.scatter(df.sample(min(2000, len(df))),
                               x=eg_col, y=seats_col, opacity=0.25,
                               color_discrete_sequence=["#1B4F72"],
                               labels={eg_col: "Efficiency Gap",
                                       seats_col: "Dem Seats Won"})
        cl(fig_seats)
    else:
        fig_seats = empty_fig()

    rows = []
    for e in ELECTIONS:
        scols = [f"{e} Efficiency Gap (wasted votes)", f"{e} Mean-Median",
                 f"{e} Declination", f"{e} GEO score ratio",
                 f"{e} Dem Seats Won", "Polsby Popper Average"]
        scols = [c for c in scols if c in df.columns]
        sub   = df[scols].dropna()
        seats = f"{e} Dem Seats Won"
        if seats not in sub.columns:
            continue
        for metric, val in sub.corr()[seats].drop(seats).items():
            rows.append({"election": e,
                         "metric": metric.replace(f"{e} ", "")
                                         .replace(" (wasted votes)", ""),
                         "correlation": val})
    cdf = pd.DataFrame(rows)
    fig_cross = px.bar(cdf, x="election", y="correlation", color="metric",
                       barmode="group",
                       color_discrete_sequence=["#1c1c1c", "#8B0000", "#1B4F72",
                                                "#1E5631", "#784212"],
                       labels={"correlation": "Correlation with Dem Seats Won",
                               "election": "Election"}) if not cdf.empty else empty_fig()
    cl(fig_cross)
    return fig_heat, fig_seats, fig_cross


@app.callback(
    Output("graph-eg-bvap",    "figure"),
    Output("graph-bvap-hist",  "figure"),
    Output("graph-cluster-eg", "figure"),
    Input("cluster-selector",  "value"))
def update_coi(cluster_id):
    if COI_SPLITS is None:
        return empty_fig(), empty_fig(), empty_fig()
    df = COI_SPLITS

    fig_s = px.scatter(df, x="eg", y="majority_bvap_split",
                       opacity=0.55, color_discrete_sequence=["#8B0000"],
                       labels={"eg": "Efficiency Gap",
                               "majority_bvap_split": "BVAP Effective Splits"})
    fig_s.add_hline(y=SB_BVAP_SPLIT, line_dash="dot", line_color="#784212",
                    line_width=1.5, annotation_text="Short Burst",
                    annotation_font_size=10,
                    annotation_position="bottom right")
    fig_s.add_hline(y=NEUTRAL_BVAP_SPLIT, line_dash="dot", line_color="#1E5631",
                    line_width=1.5, annotation_text="Neutral Seed",
                    annotation_font_size=10,
                    annotation_position="top right")
    cl(fig_s)

    fig_h = px.histogram(df, x="majority_bvap_split", nbins=20,
                         color_discrete_sequence=["#8B0000"],
                         labels={"majority_bvap_split": "BVAP Effective Splits"})
    fig_h.add_vline(x=SB_BVAP_SPLIT, line_dash="dot",
                    line_color="#784212", line_width=2)
    fig_h.add_vline(x=NEUTRAL_BVAP_SPLIT, line_dash="dot",
                    line_color="#1E5631", line_width=2)
    cl(fig_h)
    fig_h.update_layout(showlegend=False)

    col   = f"cluster_{cluster_id}_split"
    color = CLUSTER_INFO[cluster_id]["color"]
    label = CLUSTER_INFO[cluster_id]["label"]
    if col in df.columns:
        r = df[["eg", col]].corr().loc["eg", col]
        fig_c = px.scatter(df, x="eg", y=col, opacity=0.55,
                           color_discrete_sequence=[color],
                           labels={"eg": "Efficiency Gap",
                                   col: f"Effective Splits — {label}"},
                           title=f"r = {r:.3f}")
        cl(fig_c)
        fig_c.update_layout(title_font_family="IBM Plex Mono",
                            title_font_size=11, title_font_color="#7a7a7a")
    else:
        fig_c = empty_fig(f"{col} not found in data")

    return fig_s, fig_h, fig_c

@app.callback(
    Output("graph-coi-hist-main",  "figure"),
    Output("graph-coi-comparison", "figure"),
    Output("coi-summary-stats",    "children"),
    Input("coi-type-selector",     "value"))

def update_coi_splits(coi_type):
    if COI_SPLITS is None:
        return empty_fig(), empty_fig(), html.P("Data not available.",
                                                className="metric-def-text")
    df = COI_SPLITS
 
    # column mapping
    col_map = {
        "bvap":     "majority_bvap_split",
        "poverty":  "high_poverty_split",
        "urban":    "urban_split",
        "suburban": "suburban_split",
        "rural":    "rural_split",
    }
    label_map = {
        "bvap":     "Black Community (Majority BVAP)",
        "poverty":  "High Poverty Community",
        "urban":    "Urban Community",
        "suburban": "Suburban Community",
        "rural":    "Rural Community",
    }
 
    col     = col_map[coi_type]
    label   = label_map[coi_type]
    enacted = ENACTED[coi_type]
    ens     = ENSEMBLE[coi_type]
 
    # ── histogram ─────────────────────────────────────────────────────────────
    if col in df.columns:
        fig_hist = px.histogram(
            df, x=col, nbins=20,
            color_discrete_sequence=["#3150ad"],
            labels={col: "Effective Splits"}
        )
        # ensemble range band
        fig_hist.add_vrect(
            x0=ens["min"], x1=ens["max"],
            fillcolor="#dddbd4", opacity=0.4,
            layer="below", line_width=0,
            annotation_text="Ensemble range",
            annotation_position="top left",
            annotation_font_size=10,
            annotation_font_color="#7a7a7a"
        )
        # enacted line
        fig_hist.add_vline(
            x=enacted, line_dash="solid",
            line_color="#8B0000", line_width=2,
            annotation_text="Enacted map",
            annotation_position="top right",
            annotation_font_size=10,
            annotation_font_color="#8B0000"
        )
        # ensemble mean
        fig_hist.add_vline(
            x=ens["mean"], line_dash="dot",
            line_color="#7a7a7a", line_width=1.5,
            annotation_text="Ensemble mean",
            annotation_position="top left",
            annotation_font_size=10,
            annotation_font_color="#7a7a7a"
        )
        cl(fig_hist)
        fig_hist.update_layout(showlegend=False)
    else:
        fig_hist = empty_fig(f"{col} not in data")
 
    # ── comparison bar chart with all communities ────────────────────────────────
    communities = [
        {"name": "Black\n(BVAP)",   "col": "majority_bvap_split", "key": "bvap"},
        {"name": "High\nPoverty",   "col": "high_poverty_split",  "key": "poverty"},
        {"name": "Urban",           "col": "urban_split",         "key": "urban"},
        {"name": "Suburban",        "col": "suburban_split",      "key": "suburban"},
        {"name": "Rural",           "col": "rural_split",         "key": "rural"},
    ]
 
    comp_rows = []
    for c in communities:
        if c["col"] in df.columns:
            comp_rows.append({
                "community":    c["name"],
                "enacted":      ENACTED[c["key"]],
                "ens_mean":     ENSEMBLE[c["key"]]["mean"],
                "ens_min":      ENSEMBLE[c["key"]]["min"],
                "ens_max":      ENSEMBLE[c["key"]]["max"],
            })
 
    comp_df = pd.DataFrame(comp_rows)
 
    fig_comp = go.Figure()
 
    # ensemble range as error bars
    fig_comp.add_trace(go.Bar(
        name="Ensemble Mean",
        x=comp_df["community"],
        y=comp_df["ens_mean"],
        error_y=dict(
            type="data",
            symmetric=False,
            array=comp_df["ens_max"] - comp_df["ens_mean"],
            arrayminus=comp_df["ens_mean"] - comp_df["ens_min"],
            color="#7a7a7a",
            thickness=2,
            width=12
        ),
        marker_color="#dddbd4",
        marker_line_color="#aaa",
        marker_line_width=1,
    ))
 
    # enacted as scatter overlay
    fig_comp.add_trace(go.Scatter(
        name="Enacted Map",
        x=comp_df["community"],
        y=comp_df["enacted"],
        mode="markers",
        marker=dict(color="#8B0000", size=10, symbol="diamond"),
    ))
 
    fig_comp.update_layout(
        barmode="overlay",
        xaxis_title="Community Type",
        yaxis_title="Effective Splits",
        legend=dict(orientation="h", y=1.1),
    )
    cl(fig_comp)
 
    # ── summary stats ─────────────────────────────────────────────────────────
    pct_rank = (df[col] < enacted).mean() * 100 if col in df.columns else None
 
    if enacted < ens["min"]:
        assessment = "below ensemble range — preserves this community better than random drawing"
        assess_color = "#1E5631"
    elif enacted > ens["max"]:
        assessment = "above ensemble range — splits this community more than random drawing"
        assess_color = "#8B0000"
    else:
        assessment = "within ensemble range — typical of randomly drawn maps"
        assess_color = "#1B4F72"
 
    summary = html.Div([
        html.Div([
            html.P("Enacted map", className="metric-def-title"),
            html.P(f"{enacted:.1f} effective splits",
                   style={"fontSize": "1.5rem", "fontFamily": "IBM Plex Mono",
                          "color": "#1c1c1c", "marginBottom": "4px"}),
            html.P(f"Percentile rank: {pct_rank:.0f}th" if pct_rank else "",
                   style={"fontSize": "0.78rem", "color": "#7a7a7a",
                          "fontFamily": "IBM Plex Mono"}),
        ], style={"marginBottom": "20px"}),
 
        html.Div([
            html.P("Neutral ensemble", className="metric-def-title"),
            html.P(f"Mean: {ens['mean']:.1f}",
                   style={"fontSize": "0.85rem", "fontFamily": "IBM Plex Mono",
                          "color": "#3d3d3d"}),
            html.P(f"Range: {ens['min']:.1f} – {ens['max']:.1f}",
                   style={"fontSize": "0.85rem", "fontFamily": "IBM Plex Mono",
                          "color": "#3d3d3d"}),
        ], style={"marginBottom": "20px"}),
 
        html.Div([
            html.P("Assessment", className="metric-def-title"),
            html.P(f"The enacted map is {assessment}",
                   style={"fontSize": "0.82rem", "color": assess_color,
                          "lineHeight": "1.6", "fontWeight": "500"}),
        ]),
    ])
 
    return fig_hist, fig_comp, summary

@app.callback(
    Output("graph-effective-splits", "figure"),
    Input("nav-container",           "children"))
def update_community_assessment(_):

    # ── effective splits ──────────────────────────────────────────────────────
    if CLUSTER_COMPARISON is None:
        fig_splits = empty_fig()
    else:
        df = CLUSTER_COMPARISON.copy()

        fig_splits = go.Figure()

        # ensemble range
        fig_splits.add_trace(go.Bar(
            name="Ensemble Range",
            y=df["cluster"],
            x=df["ens_max"] - df["ens_min"],
            base=df["ens_min"],
            orientation="h",
            marker_color="#dddbd4",
            marker_line_width=0,
        ))

        # ensemble mean
        fig_splits.add_trace(go.Scatter(
            name="Ensemble Mean",
            y=df["cluster"],
            x=df["ens_mean"],
            mode="markers",
            marker=dict(color="#7a7a7a", size=8,
                       symbol="line-ns",
                       line=dict(width=2, color="#7a7a7a")),
        ))

        # enacted
        fig_splits.add_trace(go.Scatter(
            name="Enacted Map",
            y=df["cluster"],
            x=df["enacted"],
            mode="markers",
            marker=dict(color="#8B0000", size=10, symbol="diamond"),
        ))

        fig_splits.update_layout(
            xaxis_title="Effective Splits",
            yaxis_title="",
            barmode="overlay",
            legend=dict(orientation="h", y=1.1, font_size=10),
        )
        cl(fig_splits)

    return fig_splits

if __name__ == "__main__":
    app.run(jupyter_mode="external", debug=True)