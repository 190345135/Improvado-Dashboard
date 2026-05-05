"""
Builds the dummy marketing dataset for the Improvado dashboard.

A year of daily campaign-level rows. Numbers aren't random — there's a story
in there so the video walkthrough has things to actually point at:

  - Q4 lift across all channels, biggest spike during Black Friday week
  - July summer dip
  - B2B channels (Paid Search, LinkedIn) bleed traffic on weekends, consumer
    channels barely move
  - One Programmatic campaign on StackAdapt is a chronic underperformer and
    gets cut on Aug 1 — its budget gets reallocated, so it just disappears
    from the data after that date
  - "Persistent 24/7 attitude" on LinkedIn has a Q2 boost (60%) — meant to
    look like a successful B2B campaign push during a single quarter
  - "Business-focused zero tolerance architecture" ramps up over the year,
    simulating an always-on optimization that keeps getting better

Output: data.csv, ~9k rows.
"""

import csv
import random
from datetime import date, timedelta

random.seed(42)

START = date(2025, 1, 1)
END = date(2025, 12, 31)

# Channel -> source -> campaign tree.
# Campaign names are intentionally Faker-bs() flavored to match the look in the screenshot.
HIERARCHY = {
    "Programmatic": {
        "Amazon Ad Server (Sizmek)": [
            "Visionary holistic emulation",
            "Cross-platform value-added framework",
            "Reverse-engineered intermediate productivity",
        ],
        "StackAdapt": [
            "Centralized modular throughput",
            "Networked value-added time-frame",
            "Persevering executive collaboration",
        ],
        "Google Display & Video 360": [
            "Profound intangible policy",
            "Optimized non-volatile portal",
            "Robust contextual paradigm",
        ],
    },
    "Paid Search": {
        "Google Search Ads 360": [
            "Business-focused zero tolerance architecture",
            "Synchronized assignment contingency",
            "Re-contextualized leading-edge orchestration",
            "Streamlined upward-trending solution",
        ],
        "Bing Ads (Microsoft Advertising)": [
            "Automated uniform software",
            "Open-source bottom-line workflow",
        ],
    },
    "Paid Social": {
        "Facebook": [
            "Cross-platform holistic frame",
            "Adaptive front-end engagement",
            "User-centric responsive interface",
            "Multi-tiered intuitive collaboration",
        ],
        "LinkedIn Ads": [
            "Persistent 24/7 attitude",
            "Decentralized stable customer loyalty",
            "Enterprise-grade reciprocal alignment",
        ],
    },
    "Organic": {
        "Google Organic": [
            "Organic — Branded keywords",
            "Organic — Long-tail informational",
            "Organic — Product comparison pages",
        ],
    },
}

# Channel-level baselines per campaign per day.
# Numbers picked from typical industry ranges — display has cheap CPM but low CTR,
# search has expensive CPC but high CTR and conversion rate, etc.
CHANNEL_BASE = {
    "Programmatic":   {"imp": 220_000, "ctr": 0.0035, "cpc": 1.20, "conv": 0.006, "vvr": 0.32},
    "Paid Search":    {"imp": 45_000,  "ctr": 0.062,  "cpc": 3.80, "conv": 0.045, "vvr": 0.0},
    "Paid Social":    {"imp": 90_000,  "ctr": 0.024,  "cpc": 2.40, "conv": 0.018, "vvr": 0.22},
    "Organic":        {"imp": 28_000,  "ctr": 0.048,  "cpc": 0.0,  "conv": 0.030, "vvr": 0.0},
}

# Within a channel, sources don't all perform equally. LinkedIn is the most
# aggressive tweak: ~70% the CTR of Facebook but 1.4x the conversion rate at
# nearly 2x the CPC — basically the textbook B2B-vs-consumer trade.
SOURCE_QUALITY = {
    "Amazon Ad Server (Sizmek)":        {"ctr": 1.10, "conv": 1.05},
    "StackAdapt":                       {"ctr": 0.85, "conv": 0.90},
    "Google Display & Video 360":       {"ctr": 1.00, "conv": 1.00},
    "Google Search Ads 360":            {"ctr": 1.05, "conv": 1.10},
    "Bing Ads (Microsoft Advertising)": {"ctr": 0.85, "conv": 0.95, "cpc": 0.75},
    "Facebook":                         {"ctr": 1.00, "conv": 0.95},
    "LinkedIn Ads":                     {"ctr": 0.70, "conv": 1.40, "cpc": 1.80},
    "Google Organic":                   {"ctr": 1.00, "conv": 1.20},
}

# Campaign-specific stories — these are the things the video calls out.
CAMPAIGN_NOTES = {
    "Centralized modular throughput": {
        "perf_mult": 0.55,                  # consistently underperforms
        "active_until": date(2025, 7, 31),  # gets cut on Aug 1
    },
    "Persistent 24/7 attitude": {
        "boost_window": (date(2025, 4, 1), date(2025, 6, 30)),
        "boost_mult": 1.60,                 # Q2 B2B push
    },
    "Business-focused zero tolerance architecture": {
        "ramp": True,                       # 0.7 -> 1.4 over the year
    },
}


def seasonality(d: date, channel: str) -> float:
    m, day = d.month, d.day
    mult = 1.0

    # holiday lift
    if m in (10, 11, 12):
        mult *= 1.30
    if (m == 11 and day >= 24) or (m == 12 and day <= 2):
        mult *= 1.45                # black friday / cyber week
    if m == 12 and day >= 22:
        mult *= 0.75                # late-Dec budget pullback (a real thing)

    # summer
    if m == 7:
        mult *= 0.85
    if m == 8 and day <= 15:
        mult *= 0.92                # August comes back slowly

    # weekends — B2B drops, consumer holds steady
    if d.weekday() >= 5:
        if channel == "Paid Search":
            mult *= 0.75
        elif channel == "Paid Social":
            mult *= 0.92            # most LinkedIn-specific drop happens in source_seasonality
        elif channel == "Organic":
            mult *= 0.90

    return mult


def source_seasonality(d: date, source: str) -> float:
    # LinkedIn weekends are a graveyard. Layer this on top of channel-level.
    if d.weekday() >= 5 and source == "LinkedIn Ads":
        return 0.55
    return 1.0


def campaign_modifier(d: date, campaign: str) -> float:
    note = CAMPAIGN_NOTES.get(campaign)
    if not note:
        return 1.0

    mult = note.get("perf_mult", 1.0)

    if note.get("ramp"):
        days_total = (END - START).days
        progress = (d - START).days / days_total
        mult *= 0.7 + (1.4 - 0.7) * progress

    win = note.get("boost_window")
    if win and win[0] <= d <= win[1]:
        mult *= note.get("boost_mult", 1.0)

    return mult


def is_active(d: date, campaign: str) -> bool:
    note = CAMPAIGN_NOTES.get(campaign, {})
    end = note.get("active_until")
    return not (end and d > end)


def jitter(scale: float = 0.18) -> float:
    return 1.0 + random.uniform(-scale, scale)


def round_int(x: float) -> int:
    return max(0, int(round(x)))


def main():
    rows = []
    d = START
    while d <= END:
        for channel, sources in HIERARCHY.items():
            for source, campaigns in sources.items():
                for camp in campaigns:
                    if not is_active(d, camp):
                        continue

                    base = CHANNEL_BASE[channel]
                    sq = SOURCE_QUALITY.get(source, {})

                    vol_mult = (
                        seasonality(d, channel)
                        * source_seasonality(d, source)
                        * campaign_modifier(d, camp)
                    )

                    impressions = round_int(base["imp"] * vol_mult * jitter() * sq.get("imp", 1.0))
                    ctr         = base["ctr"] * sq.get("ctr", 1.0) * jitter(0.10)
                    clicks      = round_int(impressions * ctr)
                    cpc         = base["cpc"] * sq.get("cpc", 1.0) * jitter(0.08)
                    spend       = round(clicks * cpc, 2) if cpc > 0 else 0.0
                    conv_rate   = base["conv"] * sq.get("conv", 1.0) * jitter(0.15)
                    conversions = round_int(clicks * conv_rate)
                    vvr         = base["vvr"] * jitter(0.15)
                    video_views = round_int(impressions * vvr) if vvr > 0 else 0

                    rows.append({
                        "date": d.isoformat(),
                        "channel": channel,
                        "source": source,
                        "campaign": camp,
                        "impressions": impressions,
                        "clicks": clicks,
                        "spend": spend,
                        "conversions": conversions,
                        "video_views": video_views,
                    })
        d += timedelta(days=1)

    out = "data.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "date", "channel", "source", "campaign",
            "impressions", "clicks", "spend", "conversions", "video_views"
        ])
        writer.writeheader()
        writer.writerows(rows)

    # quick sanity check — rough industry ranges should hold
    total_spend  = sum(r["spend"] for r in rows)
    total_imp    = sum(r["impressions"] for r in rows)
    total_clicks = sum(r["clicks"] for r in rows)
    total_conv   = sum(r["conversions"] for r in rows)
    total_vv     = sum(r["video_views"] for r in rows)

    print(f"Wrote {len(rows):,} rows to {out}")
    print(f"---- Annual totals ----")
    print(f"Spend:        ${total_spend:>15,.0f}")
    print(f"Impressions:  {total_imp:>16,}")
    print(f"Clicks:       {total_clicks:>16,}")
    print(f"Conversions:  {total_conv:>16,}")
    print(f"Video Views:  {total_vv:>16,}")
    print(f"---- Derived ----")
    print(f"CTR:           {total_clicks/total_imp*100:>6.2f}%")
    print(f"CPC:          ${total_spend/total_clicks:>6.2f}")
    print(f"CPM:          ${total_spend/total_imp*1000:>6.2f}")
    print(f"Conv rate:     {total_conv/total_clicks*100:>6.2f}%")


if __name__ == "__main__":
    main()
