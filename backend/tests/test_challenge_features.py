"""
Tests for the features added for the Global FinTech Innovation Challenge 2026:
real benchmark curves, OAS-calibrated spreads, honest labels, planted-mispricing
validation and the India Retail Bond Checker.
"""
import os
import sys
from datetime import date
import statistics

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient

from api.main import app
from curves.benchmark import BenchmarkCurve
from data.market_snapshots import US_TREASURY_PAR_CURVE, US_CORPORATE_OAS_BPS
from data.universe import generate_representative_bond_universe, PLANTED_MISPRICINGS, ISSUER_DEFINITIONS
from india.retail_checker import check_bond, CheckerInput, gsec_yield, build_cash_flows

client = TestClient(app)


def test_benchmark_is_real_treasury_curve():
    bench = BenchmarkCurve()
    ten = next(p for p in US_TREASURY_PAR_CURVE["points"] if p["tenor"] == "10Y")
    assert abs(bench.get_benchmark_yield(10.0) - ten["yield"]) < 0.0005
    assert US_TREASURY_PAR_CURVE["as_of"] == "2026-12-21"


def test_spreads_track_real_oas_by_rating():
    bonds = generate_representative_bond_universe()
    by = {}
    for b in bonds:
        by.setdefault(b["rating"], []).append(b["credit_spread_bps"])
    oas = US_CORPORATE_OAS_BPS["by_bucket"]
    # Medians should sit near the real index level for the bucket (loose band: tenor, sector and noise)
    assert 0.6 * oas["AAA"] < statistics.median(by["AAA"]) < 1.6 * oas["AAA"]
    assert 0.6 * oas["A"] < statistics.median(by["A"]) < 1.6 * oas["A"]
    assert 0.6 * oas["BBB"] < statistics.median(by["BBB"]) < 1.6 * oas["BBB"]
    assert 0.6 * oas["B"] < statistics.median(by["B"]) < 1.6 * oas["B"]
    # Investment-grade median well under 200 bp (it was ~366 bp before recalibration)
    ig = [b["credit_spread_bps"] for b in bonds if b["rating_notch"] <= 10]
    assert statistics.median(ig) < 200


def test_issuers_are_fictional_and_labelled():
    real_names = {"Merck & Co", "Apple Inc", "JPMorgan Chase & Co", "Home Depot", "Boeing Co"}
    assert not real_names & {d["issuer"] for d in ISSUER_DEFINITIONS}
    b = generate_representative_bond_universe()[0]
    assert b["is_synthetic_demo"] is True
    assert "fictional" in b["data_source"].lower()


def test_planted_truth_is_hidden_from_bond_records():
    bonds = generate_representative_bond_universe()
    assert 15 <= len(PLANTED_MISPRICINGS) <= 45
    assert all("planted" not in k for k in bonds[0].keys())


def test_validation_endpoint_beats_chance():
    r = client.get("/api/validation").json()
    base_rate = r["planted_count"] / r["universe_size"]
    assert r["precision"] > 3 * base_rate  # flags are far better than random picks
    assert r["recall"] > 0.4
    assert r["wrong_direction"] == 0


def test_market_data_endpoint_lists_sources():
    r = client.get("/api/market-data").json()
    assert len(r["catalog"]) == 3
    assert all(c["url"].startswith("https://") for c in r["catalog"])


def test_india_par_bond_yield_equals_coupon():
    res = check_bond(CheckerInput(rating="AA", coupon_pct=9.0, frequency="annual",
                                  maturity_date=date(2029, 12, 22), price_per_bond=10000.0))
    assert abs(res["ytm_pct"] - 9.0) < 0.05
    assert res["verdict_code"] == "in_line"
    assert res["post_tax_ytm_pct"] < res["ytm_pct"]


def test_india_high_yield_for_rating_is_flagged():
    res = check_bond(CheckerInput(rating="AAA", coupon_pct=11.0, frequency="annual",
                                  maturity_date=date(2029, 12, 22), price_per_bond=10000.0))
    assert res["verdict_code"] == "high"
    assert any(f["title"] == "Yield far above its rating" for f in res["risk_flags"])


def test_india_premium_price_lowers_yield_and_rate_shock_is_negative():
    res = check_bond(CheckerInput(rating="AA", coupon_pct=9.0, frequency="annual",
                                  maturity_date=date(2031, 12, 22), price_per_bond=10400.0))
    assert res["ytm_pct"] < 9.0
    assert res["rate_risk"]["pct_change_up"] < 0 < res["rate_risk"]["pct_change_down"]


def test_india_monthly_dates_do_not_drift():
    flows = build_cash_flows(CheckerInput(rating="A", coupon_pct=12.0, frequency="monthly",
                                          maturity_date=date(2028, 6, 30), price_per_bond=10000.0))
    assert flows[-1]["date"] == date(2028, 6, 30)
    assert any(f["date"] == date(2027, 12, 30) for f in flows)  # not 28th after passing February


def test_gsec_interpolation_is_within_curve():
    assert 0.0695 <= gsec_yield(2.0) <= 0.0698


def test_india_endpoint_validates_input():
    bad = client.post("/api/india/check-bond", json={"rating": "ZZ", "coupon_pct": 9, "maturity_date": "2029-01-01"})
    assert bad.status_code == 422
