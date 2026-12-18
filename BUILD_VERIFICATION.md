# Build and Verification Record

## Verified revision

- Branch: `main`
- Revision: `dc3d90357995d72a83f5bf67d47535a39630d23d`
- Automated workflow: [Project verification](https://github.com/Revanth6699/institutional-monte-carlo/actions/runs/50375666447)
- Runtime targets: Python 3.11 and Node.js 22

## Automated verification

All jobs passed on the verified revision.

| Check | Result |
|---|---:|
| Ruff lint | Passed |
| Ruff formatting | Passed; 86 backend files |
| mypy | Passed; 86 source files |
| Backend pytest suite | 57 passed |
| Frontend ESLint | Passed |
| Frontend TypeScript and Vite production build | Passed |
| Docker backend image | Built successfully |
| Docker frontend image | Built successfully |

The test suite covers the existing API and quantitative components plus common-calendar alignment, exchange-local Yahoo date normalization, FX forward-fill and overlap handling, provider missing-value validation, log/simple return consistency, historical stress replay, multi-factor stress, surrogate target generation and training/inference, and data-driven research report assembly.

Third-party deprecation/future warnings remain in the test environment; they did not fail the suite.

## Implemented data workflow

The Market Data page can ingest all configured historical sources:

- NIFTY 50: Yahoo Finance
- 10-year US Treasury yield: FRED DGS10
- S&P 500: Stooq
- Gold Futures: Stooq
- USD/INR: Stooq

Yahoo daily bars are normalized to the exchange-local session date before being represented at UTC midnight. Multi-market price series are outer-joined and forward-filled on the common valuation calendar, with an observation-availability mask retained. USD/INR conversion is forward-filled across nonmatching calendars and starts only where both price and FX coverage overlap. FRED missing-value markers are retained as missing observations rather than treated as infinite values.

Model calibration uses log returns. Portfolio PnL, historical replay and factor-stress calculations use simple returns derived from log returns with `expm1`.

## Implemented quantitative workflows

- Persistent three-state HMM model artifacts.
- LightGBM Latin-hypercube training API with parametric portfolio CVaR and Black–Scholes–Merton Delta/Gamma targets, held-out validation metrics, inference timing and persisted model artifacts.
- Rolling historical portfolio stress replay.
- Rate, FX, volatility, correlation and liquidity factor stress, with explicit per-asset duration, FX-beta and liquidity-haircut inputs.
- Market-data-driven portfolio risk and VaR backtesting.
- Research report assembly from ingested market data, calibration, portfolio risk, macro observations, model status, historical replay and an optional saved simulation summary.
- PDF, CSV and JSON report exports.

## Remaining verification boundary

The automated workflow verifies code, tests, frontend compilation and Docker image builds. It does **not** execute live downloads from Yahoo Finance, FRED or Stooq. Provider availability, rate limits and the actual current downloaded observations must be checked by running the one-click ingestion in the local application.

The DGS10 series is a 10-year constant-maturity yield proxy, not a complete risk-free yield curve. Rate duration, FX beta and liquidity haircuts in factor stress are explicit researcher inputs; they are not automatically inferred from portfolio holdings.

The frontend pages are linted and production-built, but the workflow does not perform screenshot-based visual regression against every chart, heatmap and historical timeline in the original master prompt. Final visual parity still requires manual review in the running application. The European pricing error target is not enforced as a universal 0.10% pass/fail threshold; Monte Carlo error estimates and confidence intervals remain the appropriate run-level diagnostics.

No Cloudflare deployment or public production deployment is included in this verification record. The project remains ready for local data-driven end-to-end testing before deployment integration.
