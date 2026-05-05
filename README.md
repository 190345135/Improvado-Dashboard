# Improvado — Marketing Insights Dashboard

A working recreation of the Improvado **Executive Summary** dashboard built for the TCS take-home challenge. Single-page HTML app, ~9k rows of generated marketing data, interactive filtering across channels / sources / campaigns / date ranges.

**Live demo:** https://ricardo123443.github.io/Improvado-Dashboard/

## What it does

- **8 KPI scorecards** — Spend, CPM, CTR, CPC, Video Views, Impressions, Conversions, Conv. Rate. Each with a 12-bucket sparkline and a "vs prior period" delta computed from the last N days of the visible window.
- **Time-series chart** — monthly spend by channel, with hover tooltips showing all four channels at the hovered point.
- **Three drill-down tables** — Channel Performance, Data Source Performance, Campaign Performance. Each row click acts as a cross-filter.
- **Filters** — multi-select dropdowns for Source / Channel / Campaign, plus date-range presets (Q1–Q4, Last 30 days, All Year). Active selections render as removable chips.

## Files

| File | What it is |
|---|---|
| `index.html` | The dashboard. Self-contained — only external dep is Chart.js from CDN. |
| `data.csv` | 8,972 rows of generated marketing data, one row per campaign per day for 2025. |
| `generate_data.py` | The script that produced `data.csv`. Channel/source/campaign hierarchy with industry-typical baselines + a few baked-in stories (Q4 lift, summer dip, one cut campaign, one Q2 B2B overperformer). |

## Running locally

```bash
python -m http.server 8765
# then open http://localhost:8765
```

A real HTTP server is required (rather than opening `index.html` directly) because the dashboard fetches `data.csv` over HTTP.

## Tech notes

- Pure vanilla JavaScript, no framework — kept it dependency-light so the deliverable is one file you can read top-to-bottom.
- All filtering and aggregation runs client-side over the in-memory dataset. ~9k rows × 9 columns is well within what browsers handle instantly.
- Chart.js v4 for the line charts and sparklines (animations disabled — they cause render flicker on filter changes).
