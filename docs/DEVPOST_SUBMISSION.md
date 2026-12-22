# Devpost submission: BondLens

## Tagline
Check any Indian corporate bond's yield against the real market before you buy it.

## Inspiration
SEBI cut the minimum ticket for corporate bonds to ₹10,000, and online bond platforms now sell them to anyone. The listings show a coupon and a rating, but nothing tells a first-time investor whether 12.5% on an A-rated bond is a good deal or a warning sign. Professionals answer that by comparing the yield with what similar bonds pay. I already had a bond relative-value engine, so I pointed it at that retail question.

## What it does
**India Retail Bond Checker.** Enter what the platform shows: rating, coupon, payment frequency, maturity, price, number of bonds, your tax slab. BondLens returns:
- the real yield to maturity and the yield after tax;
- where that yield sits against **real** Indian G-sec and AAA/AA/A corporate yields (16 Dec 2026), with a "normal range" for the rating;
- a plain-language verdict: in line, too low (you may be overpaying), or unusually high (the market probably sees risk the rating doesn't show);
- what one bond would be worth if rates moved by 1%;
- every payment in rupees, before and after tax;
- risk flags: unsecured, below-AA, bought above face value, long maturity, thin secondary market.

**Research workstation.** A fair-spread model (robust Huber regression), peer engine, stress tests and auto-generated research memos for corporate bonds, running on the real US Treasury curve (21 Dec 2026), with spreads calibrated to real ICE BofA index spreads.

**Validation.** Because the workstation's bonds are synthetic, I planted 27 known mispricings and hid the answers from the model. It finds them with 65% precision and 63% recall at the default threshold (vs a 13% base rate), with zero wrong-direction calls. You can move the threshold and watch the trade-off.

## How I built it
FastAPI + NumPy/SciPy/scikit-learn backend; React + TypeScript + Tailwind + Plotly frontend; one Docker service on Render where FastAPI serves both the API and the app. Cash flows, YTM (Brent root-finding), after-tax IRR, duration by finite differences, curve interpolation. All real market data sits in one file with source links and dates.

## Challenges
The original synthetic data put investment-grade spreads around 366 bp, four times reality, and labelled itself "audited". I recalibrated everything to real index levels, renamed every issuer to a fictional one, removed the misleading labels, and replaced a simulated "backtest" with a test that can actually fail: planted mispricings the model has to find.

## Accomplishments
- A checker a first-time investor can use in under a minute, grounded in real, dated market yields.
- An honest accuracy number instead of a marketing one.
- 30 automated tests.

## What I learned
Credibility comes from saying exactly what is real. A smaller honest claim (65% precision on a planted test) is more convincing than a big unsupported one.

## What's next
Daily automatic refresh of the market snapshot, issuer-level data from exchange filings, and a "compare with an FD" view.

## Built with
python, fastapi, numpy, scipy, scikit-learn, react, typescript, tailwindcss, plotly, docker, render

## What's new vs pre-existing (required disclosure)
BondLens's research workstation existed before the challenge. New during the challenge: the India Retail Bond Checker, the planted-mispricing validation, real market data (US Treasury, ICE BofA OAS, India yields), recalibrated spreads, fictional issuers and honest labelling, data-driven case study, the redesigned navigation and single-service deployment, and 12 new tests. AI assistance (Claude) was used for parts of the code, tests and write-up. Third-party data: U.S. Treasury, FRED / ICE BofA, Aditya Birla Sun Life MF Fixed Income Tracker (ICRA / Refinitiv / CCIL / RBI data).

---

# 2-minute video script

**0:00–0:15 — Problem.** (Screen: the checker page.) "Since SEBI cut corporate bonds to ₹10,000 a ticket, anyone can buy them online. But a listing just says 'A-rated, 12.5%'. Is that a good deal, or a warning?"

**0:15–0:50 — Demo 1.** Click "AA NBFC, 3 years". "BondLens works out the real yield, 8.99%, and after my 30% tax, 6.19%. Against real Indian market yields from 16 December, AA bonds of this maturity pay about 8.98%, so this one is fairly priced." Point at the chart: the bond sits on the AA curve.

**0:50–1:20 — Demo 2.** Click "A-rated, 12.5% monthly". "Now the one that looks attractive. It pays about 240 basis points more than typical A-rated bonds. That's rarely free money: the market usually sees risk the rating hasn't caught. BondLens flags it: unsecured, below AA, bought above face value." Scroll to the payment calendar: "And here's every rupee, every month."

**1:20–1:45 — The engine.** Click Research, then Validation. "Underneath is a bond relative-value engine on the real US Treasury curve. I planted 27 mispricings and hid them from the model. It finds them with 65% precision, five times the base rate, and never gets the direction wrong."

**1:45–2:00 — Close.** Click More → Market Data Sources. "Every real number has a date and a source. BondLens: check a bond's yield against the real market before you buy."
