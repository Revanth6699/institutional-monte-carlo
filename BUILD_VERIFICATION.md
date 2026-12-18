# Build verification record

## Executed successfully in the build environment

- Python bytecode compilation: `python -m compileall -q backend`.
- Backend test suite: **41 tests passed** with pytest.
- FastAPI integration tests cover health, data source registry, historical analytics currency validation, option pricing, asynchronous simulation submission/polling, portfolio risk, and PDF report generation.
- Simulation smoke tests exercised GBM, Merton jump diffusion, stationary bootstrap, and regime-switching streaming kernels.
- Persistent simulation artifact recovery was exercised after removing the in-memory job entry.
- Numba kernel benchmark was executed; the Python, NumPy and Numba outputs agreed numerically and Numba compilation was excluded from steady-state timing.
- LightGBM surrogate training and inference were executed with a small validation sample.
- All TypeScript/TSX files passed TypeScript transpilation syntax diagnostics.

## Not verified in this environment

- A full frontend `npm run build` and ESLint run were not executed because dependency installation did not complete in this environment; the frontend dependency tree is declared and pinned in `frontend/package.json`.
- Docker and Docker Compose builds were not executed because the Docker CLI/daemon was unavailable.
- Historical provider downloads were not executed as an integration test; provider access is network- and provider-dependent.
- PyArrow, hmmlearn and arch were not installed in the validation environment. Their dependencies are declared in `backend/requirements.txt`; Parquet persistence, full HMM fitting and full GARCH fitting therefore were not executed here. The tests verify explicit dependency errors when those packages are absent.

## Specification items that remain short of the full Definition of Complete

- Calendar alignment currently uses a UTC business-day union index and observation masks; dedicated exchange holiday calendars are not implemented.
- The LightGBM surrogate exposes 25,000-point Latin-hypercube training by default, independent validation, and inference timing, but the complete production target-generation pipeline for CVaR/Delta/Gamma is not connected to an API training job.
- Stress testing currently executes user-defined asset shocks; the full historical replay and complete rate/FX/volatility/correlation/liquidity scenario suite is not fully implemented.
- The React pages are wired to live API responses, but not every requested chart, heatmap, historical timeline, report section, or diagnostic visualization from the master specification is present.
- PDF/CSV/JSON export works for a supplied executed result payload; automatic assembly of every specified report section is not fully wired.
- The 0.10% European pricing benchmark is not asserted as a universal pass criterion; Monte Carlo error and confidence intervals are returned for each run.

This record deliberately distinguishes executed verification from declared functionality. No unexecuted build or test is represented as passed.
