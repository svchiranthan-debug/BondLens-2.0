# BondLens

**Bond yields, checked against the real market.**

BondLens has two parts:

1. **India Retail Bond Checker** (new). A retail investor types in what an online bond platform shows them: rating, coupon, maturity, price. BondLens tells them what they will really earn before and after tax, whether that yield is normal for the rating against **real Indian market yields**, how much the price could move if rates change, every payment date in rupees, and what to be careful about.
2. **Relative-value research workstation.** A fair-spread model, peer engine, stress tests and research memos for corporate bonds, now running on the **real US Treasury curve**, with spreads calibrated to **real index spread levels**, and with an honest test of how often the model finds mispricings.

> Educational tool. Not investment, tax or legal advice.

---

## Why the India checker matters

SEBI cut the face value of privately placed corporate bonds (NCDs) to ₹10,000 in July 2024 (it was ₹10 lakh until 2022). Online bond platforms have been SEBI-regulated since November 2022, and dozens now sell bonds to individuals from ₹10,000. The platforms show a coupon or a "yield" and a rating, but a first-time investor has no easy way to answer the basic question: **is this yield normal for the risk, or is it high because something is wrong?** A 12.5% coupon on an A-rated bond looks attractive; BondLens shows it is about 240 bp above typical A-rated yields, which usually means the market sees risk the rating has not caught. Information gaps and thin secondary trading are well-known reasons Indian retail investors stay out of, or get hurt in, corporate bonds.

## What's real and what's simulated

| Part | Status | Source |
|---|---|---|
| US Treasury par yield curve | **Real**, 21 Dec 2026 | U.S. Department of the Treasury, Daily Par Yield Curve Rates |
| US corporate spreads by rating (AAA … B) | **Real**, 18 Dec 2026 (AA: 17 Dec) | ICE BofA index option-adjusted spreads via FRED |
| India G-sec curve, AAA/AA/A corporate yields, repo, T-bills | **Real**, 16 Dec 2026 | Aditya Birla Sun Life MF Daily Fixed Income Tracker (17 Dec 2026), data from ICRA / Refinitiv / CCIL / RBI |
| 204 US bonds in the research workstation | **Synthetic**, 60 **fictional** issuers | Generated; spread level anchored to the real OAS for each rating |
| Planted mispricings (27 bonds) | **Synthetic ground truth**, hidden from the model | Used only to measure the model |

All real inputs live in `backend/data/market_snapshots.py` with source URL and date, and are shown in the app under **More → Market Data Sources**.

---

## What's new for the Global FinTech Innovation Challenge 2026

BondLens existed before this challenge (commits `ab450cb`, `a47698c`). Everything below was added or changed during the challenge period:

- **New: India Retail Bond Checker** (`backend/india/retail_checker.py`, `frontend/src/components/IndiaBondChecker.tsx`, `POST /api/india/check-bond`). Yield to maturity, post-tax yield (slab + cess, simplified capital-gains rule), comparison with the real G-sec curve and the real AAA/AA/A corporate curves, a "normal range" band for the rating, ±1% rate-shock prices, a rupee payment calendar, plain-language risk flags, three worked examples.
- **New: Validation** (`backend/validation/signal_validation.py`, `GET /api/validation`). The generator now plants known mispricings in 15% of bonds and keeps the sizes outside the bond records. The model is scored on how many it finds: at the default 1.65σ flag, **precision 65%, recall 63%, zero wrong-direction calls** (base rate 13%). A threshold curve shows the trade-off.
- **Fixed: unrealistic credit spreads.** The old formula put the investment-grade median near 366 bp and A-rated bonds near 300 bp (real: ~80 bp). Spreads are now anchored to real index OAS by rating: AAA ≈ 50 bp, A ≈ 86 bp, BBB ≈ 124 bp, B ≈ 430 bp.
- **Fixed: hard-coded benchmark.** The Treasury curve is now the real 21 Dec 2026 curve. The 3D fair-spread surface is fitted to the data instead of a hard-coded formula.
- **Fixed: misleading labels.** Removed "Audited canonical dataset" and "Audited (100%)". Real company names replaced with fictional issuers. Every page now says what is real and what is simulated. The case study memo is generated from the data (it previously had hard-coded text about one company).
- **Presentation:** cleaner header (five main tabs + "More" menu, no overflow), the India checker as the landing page, cleaner 3D view, and one-service deployment: FastAPI now serves the built React app, so the whole product is one URL.
- **Tests:** 12 new tests (30 total) covering the real curve, spread calibration, honest labels, hidden ground truth, validation quality and the checker's maths.

### AI assistance and third-party resources

- Parts of the challenge-period code, tests and documentation were written with an AI coding assistant (Claude), reviewed and directed by me.
- Market data from the sources in the table above. Libraries: FastAPI, NumPy, SciPy, scikit-learn, pandas, React, Vite, Tailwind CSS, Plotly, lucide-react.

---

## Run it

**One command (Docker):**

```bash
docker build -t bondlens . && docker run -p 8000:8000 bondlens
# open http://localhost:8000
```

**Without Docker:**

```bash
# API + app on one port
cd frontend && npm ci && npm run build && cd ..
cd backend && pip install -r requirements.txt
PYTHONPATH=. uvicorn api.main:app --port 8000
# open http://localhost:8000   (API docs at /docs)
```

**Frontend dev mode:** run the API on port 8000 as above, then `cd frontend && npm run dev`.

**Tests:** `cd backend && PYTHONPATH=. pytest -q`

**Deploy on Render:** New → Blueprint (uses `render.yaml`, Docker, free plan), or New → Web Service → Docker. Health check: `/health`.

---

## Architecture

```
backend/
  data/market_snapshots.py   real, dated market data (US Treasury, ICE BofA OAS, India yields)
  data/universe.py           synthetic bond universe calibrated to real levels + planted ground truth
  india/retail_checker.py    India Retail Bond Checker
  validation/                planted-mispricing precision / recall
  curves/                    benchmark curve (PCHIP, Nelson-Siegel), spot bootstrapping
  fixed_income/              cash flows, YTM, Z-spread, duration, convexity
  valuation/                 fair-spread models (Huber, Ridge, OLS) with cross-validation
  relative_value/            scoring, spread decomposition, 3D surface, case-study memo
  peer_group/                Gower-similarity peer selection
  risk/                      rate and spread stress tests
  backtesting/               simulated walk-forward illustration (clearly labelled as simulated)
  analytics/provenance.py    traces each metric to its inputs and formula
  api/                       FastAPI app; serves the built frontend too
frontend/                    React + TypeScript + Tailwind + Plotly
```

## Limitations

- The research workstation's bonds are synthetic; its results show the method, not real trades.
- India benchmarks are one dated snapshot of index-level yields. Individual issuers can trade far from their rating bucket for good reasons; that is exactly what the checker flags for the user to investigate.
- BBB-range Indian yields have no market quote in the source and are a rough extension (shown as low confidence).
- Tax treatment is simplified (slab rate + 4% cess on interest; 12.5% long-term capital gains for listed bonds held over 12 months). TDS and surcharge are not modelled.
