"""
Real, dated market snapshots used by BondLens.

Everything in this file is an observed market number copied from a public source,
with the source and the observation date kept next to it, so the UI can show
exactly where each benchmark comes from. Nothing here is simulated.

To refresh: replace the numbers and the `as_of` dates with a newer publication
from the same sources.
"""

from typing import Dict, List, Any

# --------------------------------------------------------------------------------------
# United States
# --------------------------------------------------------------------------------------

US_TREASURY_PAR_CURVE: Dict[str, Any] = {
    "as_of": "2026-12-21",
    "source": "U.S. Department of the Treasury, Daily Treasury Par Yield Curve Rates",
    "source_url": "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve",
    "points": [
        {"tenor": "1M", "years": 1 / 12, "yield": 0.0431},
        {"tenor": "2M", "years": 2 / 12, "yield": 0.0445},
        {"tenor": "3M", "years": 0.25, "yield": 0.0445},
        {"tenor": "4M", "years": 4 / 12, "yield": 0.0454},
        {"tenor": "6M", "years": 0.50, "yield": 0.0465},
        {"tenor": "1Y", "years": 1.0, "yield": 0.0476},
        {"tenor": "2Y", "years": 2.0, "yield": 0.0486},
        {"tenor": "3Y", "years": 3.0, "yield": 0.0486},
        {"tenor": "5Y", "years": 5.0, "yield": 0.0486},
        {"tenor": "7Y", "years": 7.0, "yield": 0.0493},
        {"tenor": "10Y", "years": 10.0, "yield": 0.0502},
        {"tenor": "20Y", "years": 20.0, "yield": 0.0544},
        {"tenor": "30Y", "years": 30.0, "yield": 0.0541},
    ],
}

# ICE BofA US corporate index option-adjusted spreads (basis points), via FRED.
US_CORPORATE_OAS_BPS: Dict[str, Any] = {
    "as_of": "2026-12-18",
    "source": "ICE BofA US Corporate / High Yield Index Option-Adjusted Spreads (FRED series BAMLC0A1CAAA, BAMLC0A2CAA, BAMLC0A3CA, BAMLC0A4CBBB, BAMLH0A1HYBB, BAMLH0A2HYB)",
    "source_url": "https://fred.stlouisfed.org/series/BAMLC0A4CBBB",
    "note": "AA value is the 2026-12-17 print (latest available on FRED at capture).",
    "by_bucket": {"AAA": 47.0, "AA": 70.0, "A": 80.0, "BBB": 122.0, "BB": 217.0, "B": 409.0},
}

# --------------------------------------------------------------------------------------
# India
# --------------------------------------------------------------------------------------

INDIA_MARKET: Dict[str, Any] = {
    "as_of": "2026-12-16",
    "source": "Aditya Birla Sun Life Mutual Fund, Daily Fixed Income Tracker (17 Dec 2026), data from ICRA / Refinitiv / CCIL / RBI",
    "source_url": "https://mutualfund.adityabirlacapital.com/-/media/knowledgecenter/pdf/all-about-market/daily-fixed-income-tracker-17-dec-2026.pdf",
    "repo_rate": 0.0600,
    # Government of India securities (G-sec) curve, annualised yields.
    "gsec_curve": [
        {"tenor": "3M", "years": 0.25, "yield": 0.061342},  # 91-day T-bill auction cut-off
        {"tenor": "6M", "years": 0.50, "yield": 0.0664},    # 182-day T-bill auction cut-off
        {"tenor": "1Y", "years": 1.0, "yield": 0.0695},
        {"tenor": "3Y", "years": 3.0, "yield": 0.0698},
        {"tenor": "5Y", "years": 5.0, "yield": 0.0720},
        {"tenor": "10Y", "years": 10.0, "yield": 0.0734},
    ],
    # Corporate bond yields by rating and tenor (annualised).
    "corporate_yields": {
        "AAA": {1.0: 0.0850, 3.0: 0.0811, 5.0: 0.0811, 10.0: 0.0798},
        "AA": {1.0: 0.0889, 3.0: 0.0898, 5.0: 0.0900, 10.0: 0.0889},
        "A": {1.0: 0.1023, 3.0: 0.1017, 5.0: 0.1017},
    },
}


def snapshot_catalog() -> List[Dict[str, str]]:
    """Short list of every real data source in the app, for the UI and README."""
    return [
        {"name": "US Treasury par yield curve", "as_of": US_TREASURY_PAR_CURVE["as_of"],
         "source": US_TREASURY_PAR_CURVE["source"], "url": US_TREASURY_PAR_CURVE["source_url"]},
        {"name": "US corporate spreads by rating (OAS)", "as_of": US_CORPORATE_OAS_BPS["as_of"],
         "source": US_CORPORATE_OAS_BPS["source"], "url": US_CORPORATE_OAS_BPS["source_url"]},
        {"name": "India G-sec curve and corporate yields by rating", "as_of": INDIA_MARKET["as_of"],
         "source": INDIA_MARKET["source"], "url": INDIA_MARKET["source_url"]},
    ]
