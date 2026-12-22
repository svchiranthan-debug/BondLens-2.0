"""
Synthetic demo bond universe, calibrated to real market levels.

* Issuers are FICTIONAL (no real company is described or valued here).
* The benchmark curve is the real US Treasury par curve (dated snapshot).
* Credit spreads by rating are anchored to real ICE BofA index OAS levels (dated snapshot),
  plus a small tenor slope, a small sector effect and random noise.
* A known minority of bonds receive a "planted" mispricing. The size of each planted
  mispricing is kept OUTSIDE the bond records, so the valuation model never sees it.
  The signal-validation engine then measures how many planted mispricings the model finds.
"""

from datetime import date, timedelta
from typing import List, Dict, Any, Optional
import numpy as np

from fixed_income.pricing import run_full_bond_analytics
from curves.benchmark import BenchmarkCurve


# Explicit rating notch integer scale
RATING_NOTCH_MAP = {
    "AAA": 1,
    "AA+": 2, "AA": 3, "AA-": 4,
    "A+": 5, "A": 6, "A-": 7,
    "BBB+": 8, "BBB": 9, "BBB-": 10,
    "BB+": 11, "BB": 12, "BB-": 13,
    "B+": 14, "B": 15, "B-": 16,
    "CCC": 17
}

INV_RATING_NOTCH_MAP = {v: k for k, v in RATING_NOTCH_MAP.items()}

# Representative institutional issuers across sectors
ISSUER_DEFINITIONS = [
    # Technology
    {"issuer": "Northwind Software", "sector": "Technology", "rating": "AAA", "seniority": "Senior Unsecured"},
    {"issuer": "Cobaltline Systems", "sector": "Technology", "rating": "AA+", "seniority": "Senior Unsecured"},
    {"issuer": "Arcadia Cloud Corp", "sector": "Technology", "rating": "AA+", "seniority": "Senior Unsecured"},
    {"issuer": "Helixon Networks", "sector": "Technology", "rating": "AA-", "seniority": "Senior Unsecured"},
    {"issuer": "Ledgerlake Software", "sector": "Technology", "rating": "BBB", "seniority": "Senior Unsecured"},
    {"issuer": "Brightwave Semiconductor", "sector": "Technology", "rating": "BBB-", "seniority": "Senior Unsecured"},
    {"issuer": "Quillon Microdevices", "sector": "Technology", "rating": "BBB+", "seniority": "Senior Unsecured"},
    {"issuer": "Vantagrid Computing", "sector": "Technology", "rating": "AA-", "seniority": "Senior Unsecured"},
    {"issuer": "Silvermere Hardware", "sector": "Technology", "rating": "BBB", "seniority": "Senior Unsecured"},
    {"issuer": "Redfern Storage", "sector": "Technology", "rating": "BB", "seniority": "Senior Unsecured"},

    # Financials
    {"issuer": "Harbourgate Bancorp", "sector": "Financials", "rating": "A-", "seniority": "Senior Unsecured"},
    {"issuer": "Meridian Union Bank", "sector": "Financials", "rating": "A-", "seniority": "Senior Unsecured"},
    {"issuer": "Calderon Capital Markets", "sector": "Financials", "rating": "A-", "seniority": "Senior Unsecured"},
    {"issuer": "Stonebridge Securities", "sector": "Financials", "rating": "BBB+", "seniority": "Senior Unsecured"},
    {"issuer": "Westhaven Financial", "sector": "Financials", "rating": "BBB+", "seniority": "Senior Unsecured"},
    {"issuer": "Ironbark Bank", "sector": "Financials", "rating": "BBB+", "seniority": "Senior Unsecured"},
    {"issuer": "Fenwick Asset Management", "sector": "Financials", "rating": "AA-", "seniority": "Senior Unsecured"},
    {"issuer": "Larchmont Credit Corp", "sector": "Financials", "rating": "BBB", "seniority": "Senior Unsecured"},
    {"issuer": "Pinecrest Auto Finance", "sector": "Financials", "rating": "BB+", "seniority": "Senior Unsecured"},
    {"issuer": "Ashby Student Lending", "sector": "Financials", "rating": "B+", "seniority": "Senior Unsecured"},

    # Energy & Utilities
    {"issuer": "Solenne Petroleum", "sector": "Energy", "rating": "AA-", "seniority": "Senior Unsecured"},
    {"issuer": "Granite Ridge Energy", "sector": "Energy", "rating": "AA-", "seniority": "Senior Unsecured"},
    {"issuer": "Westmarch Exploration", "sector": "Energy", "rating": "A-", "seniority": "Senior Unsecured"},
    {"issuer": "Copperfield Oil & Gas", "sector": "Energy", "rating": "BB+", "seniority": "Senior Unsecured"},
    {"issuer": "Brightmeadow Power", "sector": "Utilities", "rating": "A-", "seniority": "Senior Unsecured"},
    {"issuer": "Larkspur Electric", "sector": "Utilities", "rating": "BBB+", "seniority": "Senior Unsecured"},
    {"issuer": "Tidewater Utilities", "sector": "Utilities", "rating": "BBB+", "seniority": "Senior Unsecured"},
    {"issuer": "Prairieline Pipelines", "sector": "Energy", "rating": "BBB", "seniority": "Senior Unsecured"},
    {"issuer": "Deepkeel Drilling", "sector": "Energy", "rating": "B", "seniority": "Senior Secured"},

    # Healthcare
    {"issuer": "Aldermoor Health Products", "sector": "Healthcare", "rating": "AAA", "seniority": "Senior Unsecured"},
    {"issuer": "Kestrel Pharmaceuticals", "sector": "Healthcare", "rating": "A", "seniority": "Senior Unsecured"},
    {"issuer": "Meridale Therapeutics", "sector": "Healthcare", "rating": "A+", "seniority": "Senior Unsecured"},
    {"issuer": "Ostrava Biopharma", "sector": "Healthcare", "rating": "A-", "seniority": "Senior Unsecured"},
    {"issuer": "Haverford Health Plans", "sector": "Healthcare", "rating": "A+", "seniority": "Senior Unsecured"},
    {"issuer": "Linwood Biosciences", "sector": "Healthcare", "rating": "A+", "seniority": "Senior Unsecured"},
    {"issuer": "Cornerway Pharmacy Group", "sector": "Healthcare", "rating": "BBB", "seniority": "Senior Unsecured"},
    {"issuer": "Brackenridge Pharma", "sector": "Healthcare", "rating": "B-", "seniority": "Senior Secured"},

    # Industrials & Aerospace
    {"issuer": "Ironvale Machinery", "sector": "Industrials", "rating": "A", "seniority": "Senior Unsecured"},
    {"issuer": "Fieldstone Agri Equipment", "sector": "Industrials", "rating": "A", "seniority": "Senior Unsecured"},
    {"issuer": "Corbeth Industrial Controls", "sector": "Industrials", "rating": "A", "seniority": "Senior Unsecured"},
    {"issuer": "Skyward Defense Systems", "sector": "Industrials", "rating": "A-", "seniority": "Senior Unsecured"},
    {"issuer": "Altamere Aerospace", "sector": "Industrials", "rating": "BBB-", "seniority": "Senior Unsecured"},
    {"issuer": "Granfield Industries", "sector": "Industrials", "rating": "BBB+", "seniority": "Senior Unsecured"},
    {"issuer": "Bluecrest Airways", "sector": "Industrials", "rating": "BB+", "seniority": "Senior Secured"},
    {"issuer": "Northstar Air Group", "sector": "Industrials", "rating": "B+", "seniority": "Senior Secured"},

    # Consumer & Retail
    {"issuer": "Parcelstream Commerce", "sector": "Consumer", "rating": "AA-", "seniority": "Senior Unsecured"},
    {"issuer": "Everyday Mart Stores", "sector": "Consumer", "rating": "AA", "seniority": "Senior Unsecured"},
    {"issuer": "Hearthstone Home Retail", "sector": "Consumer", "rating": "A", "seniority": "Senior Unsecured"},
    {"issuer": "Brightleaf Household Goods", "sector": "Consumer", "rating": "AA-", "seniority": "Senior Unsecured"},
    {"issuer": "Cascade Beverage Co", "sector": "Consumer", "rating": "A+", "seniority": "Senior Unsecured"},
    {"issuer": "Summit Snacks & Drinks", "sector": "Consumer", "rating": "A+", "seniority": "Senior Unsecured"},
    {"issuer": "Maplewood Department Stores", "sector": "Consumer", "rating": "A", "seniority": "Senior Unsecured"},
    {"issuer": "Ridgeway Motor Co", "sector": "Consumer", "rating": "BB+", "seniority": "Senior Unsecured"},
    {"issuer": "Ardent Motors", "sector": "Consumer", "rating": "BBB", "seniority": "Senior Unsecured"},
    {"issuer": "Seabreeze Cruise Lines", "sector": "Consumer", "rating": "B", "seniority": "Senior Secured"},

    # Telecommunications
    {"issuer": "Telvana Communications", "sector": "Telecommunications", "rating": "BBB", "seniority": "Senior Unsecured"},
    {"issuer": "Clearpath Wireless", "sector": "Telecommunications", "rating": "BBB+", "seniority": "Senior Unsecured"},
    {"issuer": "Skylark Mobile", "sector": "Telecommunications", "rating": "BBB-", "seniority": "Senior Unsecured"},
    {"issuer": "Cablestone Broadband", "sector": "Telecommunications", "rating": "BB+", "seniority": "Senior Unsecured"},
    {"issuer": "Orbitrex Satellite TV", "sector": "Telecommunications", "rating": "B", "seniority": "Senior Secured"}
]

# Maturity tenor profiles for issuers
TENOR_PROFILES = [
    {"tenor_yrs": 2.5,  "coupon_spread": 0.0030},
    {"tenor_yrs": 5.0,  "coupon_spread": 0.0065},
    {"tenor_yrs": 7.0,  "coupon_spread": 0.0090},
    {"tenor_yrs": 10.0, "coupon_spread": 0.0125},
    {"tenor_yrs": 20.0, "coupon_spread": 0.0160},
    {"tenor_yrs": 30.0, "coupon_spread": 0.0185},
]


# Real index OAS levels by rating bucket (bps) are the anchor for the synthetic spreads
from data.market_snapshots import US_CORPORATE_OAS_BPS

_ANCHOR_BY_NOTCH = {
    1: US_CORPORATE_OAS_BPS["by_bucket"]["AAA"],
    3: US_CORPORATE_OAS_BPS["by_bucket"]["AA"],
    6: US_CORPORATE_OAS_BPS["by_bucket"]["A"],
    9: US_CORPORATE_OAS_BPS["by_bucket"]["BBB"],
    12: US_CORPORATE_OAS_BPS["by_bucket"]["BB"],
    15: US_CORPORATE_OAS_BPS["by_bucket"]["B"],
    17: 900.0,  # CCC: no anchor used by the demo universe
}

PLANTED_SHARE = 0.15
PLANTED_MISPRICINGS: Dict[str, float] = {}


def rating_anchor_spread_bps(rating_notch: int) -> float:
    """Index OAS for the rating bucket, interpolated (log-linear) between bucket midpoints."""
    knots = sorted(_ANCHOR_BY_NOTCH.items())
    xs = np.array([k for k, _ in knots], dtype=float)
    ys = np.log(np.array([v for _, v in knots], dtype=float))
    return float(np.exp(np.interp(float(rating_notch), xs, ys)))


def generate_representative_bond_universe(settlement_date: Optional[date] = None) -> List[Dict[str, Any]]:
    """
    Constructs an institutional universe of 120+ fixed-income securities.
    Calculates exact clean/dirty prices, YTM, Macaulay/Modified duration,
    convexity, G-spread against Treasury benchmark, and realistic liquidity metrics.
    """
    if settlement_date is None:
        settlement_date = date(2026, 12, 21)

    bench = BenchmarkCurve()
    bonds = []
    PLANTED_MISPRICINGS.clear()
    
    # Pseudo-random generator with fixed seed for determinism and repeatability
    rng = np.random.RandomState(42)

    isin_counter = 1001

    for issuer_info in ISSUER_DEFINITIONS:
        issuer = issuer_info["issuer"]
        sector = issuer_info["sector"]
        rating = issuer_info["rating"]
        seniority = issuer_info["seniority"]
        rating_notch = RATING_NOTCH_MAP[rating]

        # Select 2 to 4 maturities for each issuer
        num_bonds = 2 if rating_notch > 13 else (3 if rating_notch > 7 else 4)
        chosen_tenors = rng.choice(TENOR_PROFILES, size=num_bonds, replace=False)
        chosen_tenors = sorted(chosen_tenors, key=lambda x: x["tenor_yrs"])

        for profile in chosen_tenors:
            tenor = profile["tenor_yrs"]
            
            # Base benchmark yield for this tenor
            bench_yield = bench.get_benchmark_yield(tenor)

            # Credit spread anchored to the real index OAS for this rating (bps)
            base_spread_bps = rating_anchor_spread_bps(rating_notch)
            # Term structure of credit: longer bonds pay a little more (flatter for high yield)
            if rating_notch <= 10:
                base_spread_bps += (tenor - 7.0) * 2.5
            else:
                base_spread_bps += (tenor - 5.0) * 1.0
            base_spread_bps = max(15.0, base_spread_bps)

            # Small sector effect, proportional to the spread level
            sector_bias = {
                "Technology": -0.05,
                "Healthcare": -0.04,
                "Consumer": 0.02,
                "Financials": 0.06,
                "Energy": 0.07,
                "Industrials": 0.03,
                "Utilities": -0.01,
                "Telecommunications": 0.08
            }.get(sector, 0.0) * base_spread_bps

            # Ordinary market noise: grows with credit risk (heteroskedastic)
            noise_sigma = 3.0 + 0.06 * base_spread_bps
            idiosyncratic_noise = rng.normal(0.0, noise_sigma)

            # Planted mispricing (ground truth for validation, never stored on the bond)
            planted_bps = 0.0
            if rng.uniform() < PLANTED_SHARE:
                size = max(18.0, 0.30 * base_spread_bps) * rng.uniform(1.0, 1.6)
                planted_bps = size if rng.uniform() < 0.5 else -size

            observed_spread_bps = max(10.0, base_spread_bps + sector_bias + idiosyncratic_noise + planted_bps)
            market_ytm = bench_yield + (observed_spread_bps / 10000.0)

            # Coupon rate set around original issuance par yield with small jitter
            coupon_rate = round(float(bench_yield + (base_spread_bps / 10000.0) + rng.uniform(-0.004, 0.004)), 4)
            coupon_rate = max(0.015, coupon_rate)

            # Dates
            maturity_date = settlement_date + timedelta(days=int(tenor * 365.25))
            issue_date = settlement_date - timedelta(days=int(rng.uniform(180, 1200)))

            # Demo identifier in ISIN-like format (not a real ISIN)
            isin = f"US{isin_counter:09d}"
            if planted_bps != 0.0:
                PLANTED_MISPRICINGS[isin] = round(planted_bps, 1)
            isin_counter += 1

            # Liquidity characteristics
            # Higher rating / recent issue / larger size -> lower bid-ask spread and higher volume
            is_ig = rating_notch <= 10
            base_volume_mm = 45.0 if is_ig else 12.0
            volume_mm = round(max(1.5, base_volume_mm * rng.uniform(0.6, 1.8) / (1.0 + (tenor / 25.0))), 2)
            
            # Bid-ask spread: 1.5 to 12 cents (0.015 to 0.120 clean price points)
            bid_ask_spread_pts = round(float(0.02 + (rating_notch * 0.008) + (20.0 / max(5.0, volume_mm)) * 0.01), 3)

            # Calculate exact bond analytics (Cashflows, Dirty, Clean, Duration, Convexity, DV01)
            analytics = run_full_bond_analytics(
                settlement_date=settlement_date,
                maturity_date=maturity_date,
                coupon_rate=coupon_rate,
                ytm=market_ytm,
                frequency=2,
                face_value=100.0,
                day_count="30/360"
            )

            clean_price = analytics.clean_price
            dirty_price = analytics.dirty_price
            bid_price = round(clean_price - (bid_ask_spread_pts / 2.0), 4)
            ask_price = round(clean_price + (bid_ask_spread_pts / 2.0), 4)

            # Liquidity score from 0 to 100 (composite of bid-ask tightness, volume, and age)
            bid_ask_score = max(0.0, 100.0 - (bid_ask_spread_pts * 400.0))
            volume_score = min(100.0, (volume_mm / 40.0) * 100.0)
            liquidity_score = round(0.55 * bid_ask_score + 0.45 * volume_score, 1)

            # Institutional Bid-Ask Spread in Spread (Yield) Basis Points:
            # ΔSpread_cost ≈ (ΔPrice_cost / ModDuration) * 100
            bid_ask_spread_cost_bps = round((bid_ask_spread_pts / max(0.5, analytics.modified_duration)) * 100.0, 1)

            # Calculate Zero-Volatility Spread (Z-Spread) vs Bootstrapped Spot Curve
            g_spread_bps = round((analytics.ytm - bench_yield) * 10000.0, 1)
            from fixed_income.pricing import calculate_z_spread_bps
            z_spread_bps = calculate_z_spread_bps(
                dirty_price=dirty_price,
                cash_flows=analytics.cash_flows,
                spot_curve_fn=bench.get_spot_rate,
                frequency=2
            )
            g_to_z_diff_bps = round(z_spread_bps - g_spread_bps, 1)

            bonds.append({
                "isin": isin,
                "issuer": issuer,
                "sector": sector,
                "rating": rating,
                "rating_notch": rating_notch,
                "seniority": seniority,
                "currency": "USD",
                "face_value": 100.0,
                "coupon": coupon_rate,
                "coupon_pct": round(coupon_rate * 100, 3),
                "frequency": 2,
                "settlement_date": settlement_date.isoformat(),
                "issue_date": issue_date.isoformat(),
                "maturity_date": maturity_date.isoformat(),
                "maturity_years": round(tenor, 2),
                "clean_price": clean_price,
                "dirty_price": dirty_price,
                "accrued_interest": analytics.accrued_interest,
                "bid_price": bid_price,
                "ask_price": ask_price,
                "bid_ask_spread_pts": bid_ask_spread_pts,
                "bid_ask_spread_bps": round(bid_ask_spread_pts * 100, 1),
                "bid_ask_spread_cost_bps": bid_ask_spread_cost_bps,
                "trading_volume_mm": volume_mm,
                "liquidity_score": liquidity_score,
                "ytm": round(analytics.ytm, 6),
                "ytm_pct": round(analytics.ytm * 100, 3),
                "benchmark_yield": round(bench_yield, 6),
                "benchmark_yield_pct": round(bench_yield * 100, 3),
                "credit_spread_bps": round(observed_spread_bps, 1),
                "g_spread_bps": g_spread_bps,
                "z_spread_bps": z_spread_bps,
                "g_to_z_diff_bps": g_to_z_diff_bps,
                "macaulay_duration": analytics.macaulay_duration,
                "modified_duration": analytics.modified_duration,
                "convexity": analytics.convexity,
                "dv01": analytics.dv01,
                "price_sensitivity": analytics.price_sensitivity,
                "is_synthetic_demo": True,
                "data_source": "Synthetic demo bond (fictional issuer); benchmark = real US Treasury curve; spread level calibrated to real ICE BofA OAS"
            })

    return bonds


class BondUniverseRepository:
    """
    Thread-safe repository for querying and caching the bond universe and benchmark curves.
    """
    _instance: Optional["BondUniverseRepository"] = None

    def __init__(self, settlement_date: Optional[date] = None):
        self.settlement_date = settlement_date or date(2026, 12, 21)
        self.benchmark_curve = BenchmarkCurve()
        self._bonds: List[Dict[str, Any]] = generate_representative_bond_universe(self.settlement_date)
        self._bond_map: Dict[str, Dict[str, Any]] = {b["isin"]: b for b in self._bonds}

    @classmethod
    def get_instance(cls) -> "BondUniverseRepository":
        if cls._instance is None:
            cls._instance = BondUniverseRepository()
        return cls._instance

    def get_all_bonds(self) -> List[Dict[str, Any]]:
        return self._bonds

    def get_bond(self, isin: str) -> Optional[Dict[str, Any]]:
        return self._bond_map.get(isin)

    def filter_bonds(
        self,
        sector: Optional[str] = None,
        min_rating_notch: Optional[int] = None,
        max_rating_notch: Optional[int] = None,
        min_duration: Optional[float] = None,
        max_duration: Optional[float] = None,
        min_spread_bps: Optional[float] = None,
        max_spread_bps: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        results = self._bonds
        if sector and sector != "All":
            results = [b for b in results if b["sector"] == sector]
        if min_rating_notch is not None:
            results = [b for b in results if b["rating_notch"] >= min_rating_notch]
        if max_rating_notch is not None:
            results = [b for b in results if b["rating_notch"] <= max_rating_notch]
        if min_duration is not None:
            results = [b for b in results if b["modified_duration"] >= min_duration]
        if max_duration is not None:
            results = [b for b in results if b["modified_duration"] <= max_duration]
        if min_spread_bps is not None:
            results = [b for b in results if b["credit_spread_bps"] >= min_spread_bps]
        if max_spread_bps is not None:
            results = [b for b in results if b["credit_spread_bps"] <= max_spread_bps]
        return results
