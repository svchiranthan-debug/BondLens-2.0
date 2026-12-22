"""
India Retail Bond Checker.

A retail investor sees a corporate bond (NCD) on an online bond platform: a rating, a coupon,
a maturity and a price per bond. This module answers the questions they actually have:

  * What will I really earn (yield to maturity), before and after tax?
  * Is that yield normal for this rating and maturity, judged against REAL market yields?
  * How much could the price move if interest rates rise?
  * Exactly how much money arrives, and when?
  * What should I be careful about?

Market benchmarks come from data.market_snapshots.INDIA_MARKET (dated, sourced).
Tax treatment is simplified and is NOT tax advice.
"""

from dataclasses import dataclass
from datetime import date
from typing import Dict, Any, List, Optional
import math

import numpy as np
from scipy.optimize import brentq

from data.market_snapshots import INDIA_MARKET

RATING_SCALE = ["AAA", "AA+", "AA", "AA-", "A+", "A", "A-", "BBB+", "BBB", "BBB-"]
FREQ_MAP = {"annual": 1, "semi-annual": 2, "quarterly": 4, "monthly": 12, "cumulative": 0}
CESS = 0.04
LTCG_LISTED_RATE = 0.125


@dataclass
class CheckerInput:
    rating: str
    coupon_pct: float
    frequency: str
    maturity_date: date
    price_per_bond: float
    face_value: float = 10000.0
    units: int = 1
    tax_slab_pct: float = 30.0
    secured: bool = True
    listed: bool = True
    settlement_date: date = date(2026, 12, 22)


# --------------------------------------------------------------------------------------
# Market curves
# --------------------------------------------------------------------------------------

def gsec_yield(years: float) -> float:
    pts = INDIA_MARKET["gsec_curve"]
    xs = [p["years"] for p in pts]
    ys = [p["yield"] for p in pts]
    return float(np.interp(years, xs, ys))


def _bucket_yield(bucket: str, years: float) -> float:
    table = INDIA_MARKET["corporate_yields"][bucket]
    xs = sorted(table)
    ys = [table[x] for x in xs]
    return float(np.interp(years, xs, ys))  # flat beyond the last quoted tenor


def market_yield_for_rating(rating: str, years: float) -> Dict[str, Any]:
    """Typical market yield for a rating at a maturity, with how it was derived."""
    aaa, aa, a = (_bucket_yield(b, years) for b in ("AAA", "AA", "A"))
    step_aa = (aa - aaa) / 3.0
    step_a = (a - aa) / 3.0
    if rating == "AAA":
        y, how, conf = aaa, "Quoted AAA yield", "high"
    elif rating == "AA+":
        y, how, conf = aa - step_aa, "Between quoted AAA and AA", "medium"
    elif rating == "AA":
        y, how, conf = aa, "Quoted AA yield", "high"
    elif rating == "AA-":
        y, how, conf = aa + step_a, "Between quoted AA and A", "medium"
    elif rating == "A+":
        y, how, conf = a - step_a, "Between quoted AA and A", "medium"
    elif rating == "A":
        y, how, conf = a, "Quoted A yield", "high"
    elif rating == "A-":
        y, how, conf = a + step_a, "Extended past quoted A yield", "low"
    else:  # BBB range: no market quote in the source, extend the A-AA gap
        notch = RATING_SCALE.index(rating) - RATING_SCALE.index("A")
        y, how, conf = a + step_a * notch * 1.5, "No market quote for BBB; rough extension", "low"
    if years > 5.0 and rating not in ("AAA", "AA+", "AA", "AA-"):
        conf = "low"
        how += " (A curve is quoted only to 5 years)"
    band_bps = {"high": 30.0, "medium": 45.0, "low": 75.0}[conf]
    if RATING_SCALE.index(rating) >= RATING_SCALE.index("A+"):
        band_bps += 25.0
    return {"yield": y, "derivation": how, "confidence": conf, "band_bps": band_bps}


# --------------------------------------------------------------------------------------
# Cash flows
# --------------------------------------------------------------------------------------

def _add_months(d: date, months: int) -> date:
    m = d.month - 1 + months
    y = d.year + m // 12
    m = m % 12 + 1
    import calendar
    day = min(d.day, calendar.monthrange(y, m)[1])
    return date(y, m, day)


def build_cash_flows(inp: CheckerInput) -> List[Dict[str, Any]]:
    """Per-bond cash flows from settlement to maturity (Actual/365)."""
    freq = FREQ_MAP[inp.frequency]
    face = inp.face_value
    flows = []
    if freq == 0:  # cumulative: interest compounds annually, everything paid at maturity
        yrs = (inp.maturity_date - inp.settlement_date).days / 365.0
        amount = face * (1 + inp.coupon_pct / 100.0) ** yrs
        flows.append({"date": inp.maturity_date, "years": yrs, "interest": amount - face, "principal": face})
        return flows
    step = 12 // freq
    dates = []
    k = 0
    d = inp.maturity_date
    while d > inp.settlement_date:
        dates.append(d)
        k += 1
        d = _add_months(inp.maturity_date, -step * k)  # always step from maturity, so month-ends don't drift
    dates.reverse()
    coupon = face * inp.coupon_pct / 100.0 / freq
    for cd in dates:
        yrs = (cd - inp.settlement_date).days / 365.0
        flows.append({"date": cd, "years": yrs, "interest": coupon, "principal": face if cd == inp.maturity_date else 0.0})
    return flows


def _pv(rate: float, flows: List[Dict[str, Any]], key=lambda f: f["interest"] + f["principal"]) -> float:
    return sum(key(f) / (1 + rate) ** f["years"] for f in flows)


def _irr(price: float, flows, key=lambda f: f["interest"] + f["principal"]) -> float:
    return brentq(lambda r: _pv(r, flows, key) - price, -0.5, 2.0, xtol=1e-10)


# --------------------------------------------------------------------------------------
# Main entry point
# --------------------------------------------------------------------------------------

def check_bond(inp: CheckerInput) -> Dict[str, Any]:
    if inp.rating not in RATING_SCALE:
        raise ValueError(f"Rating must be one of {', '.join(RATING_SCALE)}")
    if inp.maturity_date <= inp.settlement_date:
        raise ValueError("Maturity date must be after today")
    if inp.price_per_bond <= 0 or inp.face_value <= 0 or inp.units <= 0:
        raise ValueError("Price, face value and number of bonds must be positive")

    flows = build_cash_flows(inp)
    years = flows[-1]["years"]
    price = inp.price_per_bond

    # 1. Yield to maturity (effective annual, the number comparable with market yields)
    ytm = _irr(price, flows)

    # 2. Market comparison
    g = gsec_yield(years)
    mkt = market_yield_for_rating(inp.rating, years)
    fair_y = mkt["yield"]
    band = mkt["band_bps"] / 10000.0
    spread_vs_gsec_bps = (ytm - g) * 10000.0
    gap_vs_rating_bps = (ytm - fair_y) * 10000.0

    if ytm > fair_y + band:
        verdict_code = "high"
        verdict = (f"This bond pays about {gap_vs_rating_bps:.0f} bp (basis points) more than typical {inp.rating}-rated bonds of similar maturity. "
                   "That is rarely a free gift: when a bond yields much more than its rating suggests, the market usually sees extra risk "
                   "(weak finances, a coming downgrade, poor liquidity or complex terms). Read the rating rationale and the offer document before investing.")
    elif ytm < fair_y - band:
        verdict_code = "low"
        verdict = (f"This bond pays about {abs(gap_vs_rating_bps):.0f} bp less than typical {inp.rating}-rated bonds of similar maturity. "
                   "You may be overpaying. Compare it with other bonds of the same rating before buying.")
    else:
        verdict_code = "in_line"
        verdict = (f"The yield is in line with typical {inp.rating}-rated bonds of similar maturity "
                   f"({gap_vs_rating_bps:+.0f} bp vs the market level). The price looks fair for the risk the rating describes.")

    # 3. Tax (simplified)
    slab = inp.tax_slab_pct / 100.0 * (1 + CESS)
    holding_years = years
    if inp.listed and holding_years > 1.0:
        cg_rate = LTCG_LISTED_RATE * (1 + CESS)
        cg_rule = "Listed and held over 12 months: long-term capital gain taxed at 12.5% + cess"
    else:
        cg_rate = slab
        cg_rule = "Unlisted, or held 12 months or less: gain taxed at your slab rate + cess"
    capital_gain = inp.face_value - price  # per bond, if held to maturity

    def after_tax(f):
        amt = f["interest"] * (1 - slab) + f["principal"]
        if f["principal"] > 0:
            amt -= capital_gain * cg_rate
        return amt

    post_tax_ytm = _irr(price, flows, key=after_tax)
    gsec_post_tax = g * (1 - slab)

    # 4. Interest-rate risk: price change if market yields rise / fall by 1%
    price_up = _pv(ytm + 0.01, flows)
    price_dn = _pv(ytm - 0.01, flows)
    mod_duration = (price_dn - price_up) / (2 * price * 0.01)

    # 5. Cash-flow calendar for the whole investment
    total_invested = price * inp.units
    calendar_rows = []
    for f in flows:
        calendar_rows.append({
            "date": f["date"].isoformat(),
            "interest": round(f["interest"] * inp.units, 2),
            "principal": round(f["principal"] * inp.units, 2),
            "total": round((f["interest"] + f["principal"]) * inp.units, 2),
            "interest_after_tax": round(f["interest"] * (1 - slab) * inp.units, 2),
        })
    total_interest = sum(r["interest"] for r in calendar_rows)
    total_received = sum(r["total"] for r in calendar_rows)

    # 6. Risk flags (plain language)
    flags = []
    r_idx = RATING_SCALE.index(inp.rating)
    if r_idx >= RATING_SCALE.index("A+"):
        flags.append({"level": "high" if r_idx >= RATING_SCALE.index("BBB+") else "medium",
                      "title": f"{inp.rating} is below the AA range",
                      "detail": "Lower-rated issuers are more likely to delay or miss payments. Keep any one issuer to a small part of your savings."})
    if not inp.secured:
        flags.append({"level": "medium", "title": "Unsecured",
                      "detail": "No specific assets back this bond. If the company fails, secured lenders are paid first."})
    if verdict_code == "high":
        flags.append({"level": "high", "title": "Yield far above its rating",
                      "detail": "Check the rating agency's latest rationale and any 'rating watch' or outlook change."})
    if price > inp.face_value * 1.005:
        flags.append({"level": "low", "title": "Bought above face value",
                      "detail": f"You get back ₹{inp.face_value:,.0f} per bond at maturity but pay ₹{price:,.0f}. The headline coupon overstates your return; use the yield shown here."})
    if mod_duration > 4.0:
        flags.append({"level": "medium", "title": "Long maturity, price can swing",
                      "detail": f"If market rates rise by 1%, the price could fall about {mod_duration:.1f}%. This only matters if you sell before maturity."})
    flags.append({"level": "low", "title": "Plan to hold to maturity",
                  "detail": "Corporate bonds in India trade thinly. Selling early can be slow or force a lower price."})
    if inp.frequency == "cumulative":
        flags.append({"level": "low", "title": "No income until maturity",
                      "detail": "Cumulative bonds pay everything at the end. Your money is locked in for the full term."})

    return {
        "inputs": {
            "rating": inp.rating, "coupon_pct": inp.coupon_pct, "frequency": inp.frequency,
            "maturity_date": inp.maturity_date.isoformat(), "price_per_bond": price,
            "face_value": inp.face_value, "units": inp.units, "tax_slab_pct": inp.tax_slab_pct,
            "secured": inp.secured, "listed": inp.listed, "settlement_date": inp.settlement_date.isoformat(),
        },
        "years_to_maturity": round(years, 2),
        "ytm_pct": round(ytm * 100, 3),
        "post_tax_ytm_pct": round(post_tax_ytm * 100, 3),
        "gsec_yield_pct": round(g * 100, 3),
        "gsec_post_tax_pct": round(gsec_post_tax * 100, 3),
        "spread_vs_gsec_bps": round(spread_vs_gsec_bps, 1),
        "market_yield_for_rating_pct": round(fair_y * 100, 3),
        "fair_band_pct": [round((fair_y - band) * 100, 3), round((fair_y + band) * 100, 3)],
        "gap_vs_rating_bps": round(gap_vs_rating_bps, 1),
        "benchmark_derivation": mkt["derivation"],
        "benchmark_confidence": mkt["confidence"],
        "verdict_code": verdict_code,
        "verdict": verdict,
        "rate_risk": {
            "modified_duration": round(mod_duration, 2),
            "price_if_rates_up_1pct": round(price_up, 2),
            "price_if_rates_down_1pct": round(price_dn, 2),
            "pct_change_up": round((price_up / price - 1) * 100, 2),
            "pct_change_down": round((price_dn / price - 1) * 100, 2),
        },
        "tax": {
            "interest_rule": f"Interest taxed at your slab ({inp.tax_slab_pct:.0f}%) + 4% cess",
            "capital_gain_rule": cg_rule,
            "capital_gain_per_bond": round(capital_gain, 2),
            "note": "Simplified. TDS may be deducted on interest and is credited against your tax. Not tax advice.",
        },
        "money": {
            "total_invested": round(total_invested, 2),
            "total_interest": round(total_interest, 2),
            "total_received": round(total_received, 2),
            "net_gain_before_tax": round(total_received - total_invested, 2),
        },
        "cash_flows": calendar_rows,
        "risk_flags": flags,
        "market_data": {
            "as_of": INDIA_MARKET["as_of"],
            "source": INDIA_MARKET["source"],
            "source_url": INDIA_MARKET["source_url"],
            "gsec_curve": INDIA_MARKET["gsec_curve"],
            "corporate_yields": {k: {str(t): v for t, v in d.items()} for k, d in INDIA_MARKET["corporate_yields"].items()},
            "repo_rate": INDIA_MARKET["repo_rate"],
        },
        "disclaimer": "Educational tool. Not investment, tax or legal advice. Market levels are a dated snapshot; check current prices before investing.",
    }
