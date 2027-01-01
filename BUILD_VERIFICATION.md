# Build and Verification Record

## Verified source revision

- Repository: `Revanth6699/institutional-monte-carlo`
- Branch: `main`
- Source revision verified: `60f1a22aa13f04b17d68bc5c823a93d8c763ec86`
- GitHub Actions run: [Project CI — run #135](https://github.com/Revanth6699/institutional-monte-carlo/actions/runs/52921567697)
- Runtime targets: Python 3.11 in CI; local backend tests run in the project's Windows virtual environment.

This record describes verification performed against source revision `60f1a22`. The documentation update that creates this record is a separate commit and does not change the verified application source.

## Automated verification

### Local backend tests

Executed from the repository root:

```powershell
python -m pytest backend/tests -q
```

Result: **67 passed, 0 failed**.

The run emitted third-party deprecation and future-compatibility warnings from Starlette/httpx, statsmodels, and hmmlearn. They did not fail the test suite.

### GitHub Actions

All jobs passed on source revision `60f1a22` in [run #135](https://github.com/Revanth6699/institutional-monte-carlo/actions/runs/52921567697):

| Check | Result |
| --- | --- |
| Backend Ruff lint | Passed |
| Backend Ruff formatting | Passed |
| Backend static typing (mypy) | Passed |
| Backend automated tests | Passed |
| Frontend ESLint | Passed |
| Frontend TypeScript and production build | Passed |
| Docker backend image build | Passed |
| Docker frontend image build | Passed |

## Runtime verification

The following manual API-level checks were performed against the locally running backend.

### Derivatives pricing

A European call request was executed with spot 100, strike 100, one-year maturity, 3% rate, 20% volatility, 100,000 paths, and seed 42.

- Monte Carlo price: 9.409708
- Analytical Black–Scholes–Merton price: 9.413403
- Absolute pricing difference: 0.003695 (approximately 0.0393%)
- The analytical value was inside the reported Monte Carlo 95% confidence interval.
- Antithetic variates and the control variate were active.

This is a successful validation run for the tested European call input; it is not a universal accuracy guarantee or a test of every option configuration.

### Multi-asset simulation and portfolio report

A two-asset NIFTY50/SP500 simulation was executed with 10,000 paths, a 252-day horizon, and seed 42.

- Simulation status: completed.
- The empirical cross-asset correlation matrix was supplied to the simulation; its off-diagonal correlation was approximately 0.1354.
- A research report was generated with portfolio weights of 60% NIFTY50 and 40% SP500 and capital of 1,000,000.
- The report included portfolio risk statistics and the associated simulation summary.

This verifies the tested two-asset workflow, not every possible portfolio, calendar, or correlation configuration.

### Report exports

- PDF research report generated and its PDF file signature checked.
- CSV research report generated; 149 rows were read, and all 4,724 historical drawdown values were confirmed present.
- JSON research report generated and inspected.

## Verification boundary and limitations

- Automated CI checks code quality, typing, tests, frontend compilation, and Docker image builds. It does not prove production-scale performance or exhaustive correctness.
- Manual runtime checks cover the specific requests and configurations recorded above, not every API route, input combination, pricing model, or failure mode.
- CI does not guarantee that live Yahoo Finance, FRED, or Stooq downloads will succeed. Provider availability, rate limits, and downloaded observations depend on those external services.
- Multi-market calendars are aligned using the implemented forward-fill and observation-availability conventions. Carried-forward values should not be interpreted as fresh market observations.
- The DGS10 series is a 10-year constant-maturity yield proxy, not a complete risk-free yield curve.
- Rate duration, FX beta, and liquidity haircuts in factor stress are explicit researcher inputs; they are not automatically inferred from portfolio holdings.
- GOLD data previously failed the OHLC relationship quality check; do not treat that dataset as validated without correcting and rechecking it.
- The project is a quantitative research and software-engineering system. It is not a trading system, investment advice, or a production-readiness certification.

