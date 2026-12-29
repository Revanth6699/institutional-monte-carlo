# Institutional Monte Carlo

A regime-aware, multi-asset quantitative research platform for market-data analysis, stochastic simulation, derivatives valuation, and portfolio risk assessment.

The project brings historical market data, statistical and machine-learning models, Monte Carlo engines, and research reporting into one locally runnable system. It is designed as an engineering and quantitative-research project—not as a trading system or investment-advice product.

<p align="center">
  <strong>FastAPI · Python · NumPy · SciPy · hmmlearn · LightGBM · React · TypeScript · Docker</strong>
</p>

---

## Overview

Institutional Monte Carlo helps investigate how portfolios and financial instruments may behave under different market conditions. It combines historical observations with configurable stochastic models to generate simulated outcomes, estimate risk, and evaluate pricing and stress scenarios.

### Core capabilities

| Area | Capabilities |
| --- | --- |
| Market data | Provider-based ingestion, local CSV imports, validation, normalized Parquet storage, and synchronized multi-market calendars |
| Stochastic simulation | Correlated Geometric Brownian Motion, Merton jump diffusion, stationary bootstrap, and multivariate Student-t generation |
| Market regimes | Three-state Gaussian Hidden Markov Model for regime estimation |
| Volatility and dependence | GARCH(1,1), EWMA covariance, Ledoit–Wolf shrinkage, and Gaussian/Student-t copula estimation |
| Derivatives | Black–Scholes–Merton valuation and Greeks, plus European, Asian, and barrier Monte Carlo pricing |
| Portfolio risk | Value at Risk, Expected Shortfall, drawdown, volatility attribution, and VaR backtesting |
| Stress testing | Historical scenario replay and configurable rate, FX, volatility, correlation, and liquidity shocks |
| Research outputs | API-driven workflows and PDF, CSV, and JSON research report exports |

## System architecture

The application is organized around a Python quantitative backend and a React analytical interface.

```text
Historical Providers / Local CSV
              |
              v
     Data Ingestion Layer
              |
              v
 Validation · Normalization · Parquet
              |
              v
  Analytics and Model Calibration
              |
              v
 Simulation · Pricing · Portfolio Risk
              |
              v
       FastAPI REST API
              |
              v
   React + TypeScript Interface
              |
              v
      Research Reports
```

### Technology stack

**Backend**
- Python 3.11
- FastAPI, Pydantic
- NumPy, SciPy, Pandas, PyArrow, Numba
- hmmlearn, arch, LightGBM, scikit-learn, statsmodels

**Frontend**
- React 18, TypeScript, Vite
- Tailwind CSS, Recharts, Axios, React Router, Lucide

**Engineering**
- Docker and Docker Compose
- pytest, Ruff, mypy
- ESLint and TypeScript build checks

## Getting started

### Prerequisites

- Python 3.11
- Node.js 22 and npm
- Docker Desktop (optional, for containerized startup)

### Option 1: Run with Docker Compose

From the repository root:

```bash
docker compose up --build
```

Once the containers are ready:

| Service | URL |
| --- | --- |
| Frontend | http://localhost:8080 |
| Backend API | http://localhost:8000 |
| Interactive API documentation | http://localhost:8000/docs |

### Option 2: Run locally

**1. Create and activate a Python environment**

```bash
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

**2. Install backend dependencies and start the API**

```bash
pip install -r backend/requirements.txt
uvicorn backend.api.main:app --reload --host 0.0.0.0 --port 8000
```

**3. Install frontend dependencies and start the interface**

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

The Vite development server is available at http://localhost:5173. The frontend uses `http://localhost:8000/api/v1` as its default API base URL; configure `VITE_API_BASE_URL` when using a different backend address.

## Market data

The ingestion layer supports configured historical sources and local CSV imports. The verification record documents these configured sources:

| Dataset | Provider |
| --- | --- |
| NIFTY 50 | Yahoo Finance |
| US 10-year Treasury yield (DGS10) | FRED |
| S&P 500 | Stooq |
| Gold Futures | Stooq |
| USD/INR | Stooq |

Raw provider responses and normalized datasets are retained locally. Multi-market series are aligned to a common valuation calendar, with an observation-availability mask retained to distinguish carried-forward values from fresh provider observations.

Synthetic data generation is explicit. It is not silently combined with historical provider data.

Provider availability, rate limits, and downloaded observations depend on the external data services. Automated CI does not guarantee that live provider downloads will succeed.

## Quantitative methodology

The implementation includes multiple model families so that simulation and risk results can be examined under different assumptions:

- **Diffusion and jump models:** correlated GBM and Merton jump diffusion.
- **Resampling and heavy tails:** stationary bootstrap and multivariate Student-t generation.
- **Regime and volatility models:** Gaussian HMM and GARCH(1,1).
- **Dependence estimation:** Gaussian and Student-t copulas, with covariance estimation and positive-semidefinite correlation handling.
- **Variance reduction:** antithetic sampling, pilot-sample control variates, and deterministic chunk random streams.
- **Pricing:** Black–Scholes–Merton valuation and Greeks, with Monte Carlo methods for supported path-dependent contracts.
- **Risk measurement:** historical and parametric VaR, Expected Shortfall, drawdown, component volatility attribution, and Kupiec/Christoffersen backtests.

For the component responsibilities, request lifecycle, data flow, and deployment topology, see [System Architecture](docs/ARCHITECTURE.md). For assumptions, conventions, and model boundaries, see [Mathematical Conventions](docs/MATHEMATICAL_CONVENTIONS.md).

## API and research workflows

The backend exposes versioned REST endpoints for data ingestion, analytics, model fitting, simulation, pricing, portfolio risk, stress testing, and report generation.

Use the interactive API reference at `/docs` after starting the backend to inspect the available request and response schemas. The API is the integration boundary between the quantitative backend and the frontend.

## Verification

The repository includes automated backend tests, static analysis, frontend checks, and Docker image builds.

The [Build Verification Record](BUILD_VERIFICATION.md) documents the exact revision and checks that were executed, including the test count and the verification boundary. Treat that record as revision-specific; it is not a claim that every later commit or live data-provider integration has been re-verified.

Run the backend test suite:

```bash
pytest backend/tests -q
```

Run backend lint and type checks:

```bash
ruff check backend
mypy --config-file backend/pyproject.toml backend
```

Run frontend checks:

```bash
cd frontend
npm run lint
npm run build
```

## Repository structure

```text
.
├── backend/                  # FastAPI services and quantitative engines
├── frontend/                 # React + TypeScript interface
├── data/                     # Data-related project resources
├── docs/                     # Mathematical and engineering documentation
├── reports/                  # Research report resources
├── BUILD_VERIFICATION.md     # Revision-specific verification record
├── docker-compose.yml
├── Dockerfile
└── README.md
```

## Limitations and responsible use

This is a quantitative research and software-engineering project. It does not execute trades, provide investment advice, or guarantee future market behavior.

Simulation outputs are conditional on input data, calibration windows, model assumptions, random seeds, and implementation choices. Historical performance is not predictive certainty. Some stress parameters are explicit researcher inputs rather than automatically inferred portfolio characteristics. External market-data services may change availability or coverage.

Review the mathematical conventions and verification record before interpreting results.

## License

See [LICENSE](LICENSE).
