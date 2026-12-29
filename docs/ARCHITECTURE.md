# System Architecture

This document describes the current repository structure and the intended runtime flow. It is an implementation-oriented map, not a claim that every component is independently deployed or horizontally scaled.

## 1. Runtime topology

```mermaid
flowchart TB
    subgraph Client["Client"]
        UI["React 18 + TypeScript<br/>Vite interface"]
    end

    subgraph API["Application API"]
        REST["FastAPI application<br/>backend/api/main.py"]
        ROUTES["Versioned route modules<br/>request validation and orchestration"]
        SCHEMAS["Pydantic schemas"]
    end

    subgraph DATA["Market data pipeline"]
        SOURCES["External providers<br/>and local CSV imports"]
        LOAD["Source registry and loaders"]
        VALIDATE["Validation and preprocessing"]
        PARQUET["Normalized datasets<br/>Parquet storage"]
    end

    subgraph QUANT["Quantitative services"]
        ANALYTICS["Historical analytics<br/>returns, drift, volatility"]
        REGIME["Regime estimation<br/>Gaussian HMM"]
        VOL["Volatility and dependence<br/>GARCH, EWMA, covariance, copulas"]
        SIM["Simulation engines<br/>GBM, jump diffusion, bootstrap"]
        PRICING["Derivative valuation<br/>closed-form and Monte Carlo"]
        RISK["Portfolio risk and stress<br/>VaR, ES, drawdown, backtesting"]
    end

    subgraph PERSIST["Local persistence"]
        STORE["Market data storage"]
        ARTIFACTS["Model artifacts"]
        REPORTS["Generated research outputs"]
    end

    UI <-->|"HTTP / JSON"| REST
    REST --> ROUTES
    ROUTES --> SCHEMAS
    ROUTES --> LOAD
    SOURCES --> LOAD
    LOAD --> VALIDATE
    VALIDATE --> PARQUET
    PARQUET --> STORE
    ROUTES --> ANALYTICS
    ANALYTICS --> REGIME
    ANALYTICS --> VOL
    REGIME --> SIM
    VOL --> SIM
    SIM --> PRICING
    SIM --> RISK
    PRICING --> ROUTES
    RISK --> ROUTES
    REGIME <--> ARTIFACTS
    ROUTES --> REPORTS
```

## 2. Request lifecycle

1. The React client sends an HTTP request to the versioned FastAPI API.
2. FastAPI routes validate inputs with Pydantic schemas and coordinate the requested operation.
3. Data operations resolve a configured source or a local CSV import through the data source registry.
4. Loaders retrieve the data; validation and preprocessing normalize observations and prepare aligned datasets.
5. Analytics and model-calibration services derive historical inputs such as returns, drift, volatility, covariance, and regime estimates.
6. The selected simulation, pricing, or risk module computes the requested result.
7. The API serializes the result as JSON. Where applicable, model artifacts and research exports are persisted separately from request/response payloads.

## 3. Backend module boundaries

| Module | Responsibility |
| --- | --- |
| `backend/api/` | FastAPI application, route handlers, request schemas, and shared dependencies |
| `backend/data/` | Source registry, provider/local loaders, validation, preprocessing, calendars, and data utilities |
| `backend/engine/` | Stochastic path generation, resampling, covariance, correlation, and simulation primitives |
| `backend/ml_models/` | Statistical and machine-learning model fitting, including market-regime estimation |
| `backend/pricing/` | Derivative valuation, Greeks, path-dependent pricing, and pricing validation |
| `backend/risk/` | Portfolio risk measures, stress testing, attribution, drawdown, and backtesting |
| `backend/storage/` | Runtime data directories for imported, raw, processed, and cached data |
| `backend/artifacts/` | Persisted model artifacts used by supported model workflows |
| `backend/tests/` | Automated backend tests |

The route layer is the orchestration boundary. Quantitative calculations belong in domain modules rather than being duplicated inside HTTP handlers.

## 4. Data lifecycle

```text
Provider / CSV
     |
     v
Source registry
     |
     v
Loader
     |
     v
Validation and preprocessing
     |
     v
Normalized time series
     |
     +------> Local data storage
     |
     v
Analytics and calibration
     |
     +------> Model artifacts
     |
     v
Simulation / pricing / risk
     |
     v
API response and research exports
```

Important data-handling principles:

- Provider-specific retrieval is separated from downstream quantitative calculations.
- Local CSV imports are supported alongside configured external sources.
- Data validation and normalization occur before analytics consume observations.
- Multi-asset calculations require aligned time series; the project documents its calendar and return conventions in [Mathematical Conventions](MATHEMATICAL_CONVENTIONS.md).
- Synthetic data is a fallback/testing capability controlled by configuration. It should remain distinguishable from observed market data.

## 5. Deployment topology

Docker Compose defines two application services:

| Service | Container responsibility | Local endpoint |
| --- | --- | --- |
| `backend` | FastAPI process | `http://localhost:8000` |
| `frontend` | React/Vite application container | `http://localhost:8080` |

The backend exposes a health endpoint at `/health` and interactive API documentation at `/docs`. Compose uses named volumes for backend market-data storage and model artifacts so that these runtime files survive container recreation.

The frontend communicates with the backend over HTTP. In local Vite development, the frontend is served separately and uses the configured API base URL.

## 6. Engineering boundaries and limitations

- The repository is a research platform, not an order-management or trade-execution system.
- Docker Compose is a local multi-container setup; it should not be described as a highly available production deployment.
- External data-provider availability, credentials, rate limits, and historical coverage remain outside the application's control.
- Model outputs depend on input quality, calibration windows, assumptions, and random seeds.
- The architecture diagram is a logical view. It does not imply a message queue, distributed compute cluster, database server, or independently deployed model services.

## Related documentation

- [Project overview and setup](../README.md)
- [Mathematical conventions](MATHEMATICAL_CONVENTIONS.md)
- [Build verification record](../BUILD_VERIFICATION.md)
