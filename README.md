# Institutional Multi-Asset Regime-Aware Monte Carlo Risk & Derivatives Pricing Engine

A local quantitative research platform combining historical data ingestion, multi-asset stochastic simulation, ML model fitting, derivatives pricing, portfolio risk, stress testing, telemetry, and a React analytical interface.

## Fixed architecture

- Python 3.11+, FastAPI, Pydantic v2
- NumPy, SciPy, Pandas, PyArrow, Numba, hmmlearn, arch, LightGBM, scikit-learn, statsmodels
- React, TypeScript, Vite, Tailwind CSS, Recharts, Axios, React Router, Lucide React
- pytest, Ruff, mypy, ESLint, TypeScript strict mode
- Docker and Docker Compose

## Run locally

### Backend

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.api.main:app --host 0.0.0.0 --port 8000
```

API docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Set `VITE_API_BASE_URL` if the API is not at `http://localhost:8000/api/v1`.

### Docker Compose

```bash
docker compose up --build
```

Frontend: http://localhost:8080 · Backend: http://localhost:8000

## Data

Open Market Data and use **Download all configured market data** to ingest NIFTY 50, FRED DGS10, S&P 500, Gold Futures and USD/INR. Individual downloads and local CSV imports are also available. Raw provider responses and normalized Parquet data are retained locally. FRED DGS10 is stored in published percentage points and as a decimal-valued series. Cross-market prices are outer-joined and forward-filled on a common valuation calendar with an observation-availability mask; USD/INR is forward-filled before currency conversion. Synthetic data generation is explicit and is never silently mixed with historical data.

## Implemented quantitative components

- Market source registry, retrying downloads, raw preservation, validation, log returns, FX conversion, Parquet serialization, calendar alignment and drift monitoring.
- Correlated multi-asset GBM, Merton jump diffusion, Politis–Romano stationary bootstrap, multivariate Student-t synthetic generator, Ledoit–Wolf covariance, EWMA covariance and Higham-style PSD correlation projection.
- Antithetic normal generation, pilot-sample control variates and deterministic chunk random streams.
- Three-state Gaussian HMM (hmmlearn), GARCH(1,1) (arch), Gaussian/Student-t copula estimation and a persistent LightGBM Latin-hypercube training API for portfolio CVaR and Black–Scholes–Merton Delta/Gamma, with independent validation metrics and inference latency.
- Black–Scholes–Merton, Greeks, European Monte Carlo validation, arithmetic Asian and barrier Monte Carlo pricing.
- Historical/parametric VaR, Expected Shortfall, drawdown, component volatility attribution, Kupiec/Christoffersen tests, rolling historical stress replay, and explicit rate/FX/volatility/correlation/liquidity factor stress.
- Thread-pool simulation jobs, REST API, JSON telemetry, React workflows connected to ingested market data, and automatically assembled PDF/CSV/JSON research reports.

## Mathematical and data limitations

See `docs/MATHEMATICAL_CONVENTIONS.md`. The application does not trade. Provider access can fail or change. Model fitting requires sufficient real input observations. The exact Monte Carlo engine remains authoritative; the surrogate is not wired as a replacement for pricing or risk. Hardware-specific performance targets must be measured on the target machine. Continuous barrier bridge correction assumes diffusion dynamics and must not be applied to jump paths.

## Verification status

See [`BUILD_VERIFICATION.md`](BUILD_VERIFICATION.md) for executed test results and requirements that remain unverified.

## Tests

```bash
pytest backend/tests -q
ruff check backend
mypy backend
```

Frontend checks:

```bash
cd frontend
npm run build
npm run lint
```

## Project structure

The repository follows the directory structure in the engineering specification. Backend calculations remain in Python; frontend components consume the FastAPI REST API.
