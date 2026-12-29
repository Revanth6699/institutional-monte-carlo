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

## Mathematical models and formulas

The formulas below correspond to calculations implemented in the repository. They describe the model conventions used by the code; they are not a list of possible extensions. Unless stated otherwise, annualization uses 252 trading days and the simulation time step is \(\Delta t=1/252\).

### 1. Return construction and parameter estimation

**Log returns**

For an asset with observed price \(S_t\), the continuously compounded return is:

\[
r_t=\ln\left(\frac{S_t}{S_{t-1}}\right)
\]

**Simple returns**

When portfolio PnL, historical replay, or factor-stress calculations require simple returns, log returns are converted using:

\[
R_t=e^{r_t}-1
\]

Log returns are used for model calibration and volatility estimation. Simple returns are used for portfolio PnL and the relevant historical/stress calculations. They are not interchangeable when aggregating returns.

**Annualized GBM inputs**

For \(T\) valid daily log-return observations:

\[
\widehat{\mu}_{ann}=252\left(\frac{1}{T}\sum_{t=1}^{T}r_t\right),
\qquad
\widehat{\sigma}_{ann}=\sqrt{252}\,s_r
\]

where \(s_r\) is the sample standard deviation of daily log returns. The asset correlation matrix is estimated from synchronized return observations:

\[
\widehat{\rho}_{ij}=\operatorname{Corr}(r_i,r_j)
\]

**Where used:** market-data analytics and the parameter estimation feeding the GBM simulation.

### 2. Correlated Geometric Brownian Motion (GBM)

The continuous-time model represented by the simulator is:

\[
\frac{dS_i(t)}{S_i(t)}=\mu_i\,dt+\sigma_i\,dW_i(t)
\]

For correlated assets, Brownian shocks satisfy:

\[
\operatorname{Corr}(dW_i,dW_j)=\rho_{ij}
\]

The implemented discrete log-price increment is:

\[
\Delta\ln S_i=
\left(\mu_i-\frac{1}{2}\sigma_i^2\right)\Delta t
+\sigma_i\sqrt{\Delta t}\,Z_i
\]

with correlated standard-normal shocks generated from:

\[
Z=L\varepsilon,\qquad LL^\top=\rho,\qquad
\varepsilon\sim N(0,I)
\]

The simulated price after \(n\) steps is:

\[
S_{i,n}=S_{i,0}\exp\left(\sum_{k=1}^{n}\Delta\ln S_{i,k}\right)
\]

**Where used:** correlated multi-asset GBM path generation and chunked GBM simulation.

**Drift convention:** the simulator uses the drift supplied by the caller. For a risk-neutral equity-pricing input, the helper computes:

\[
\mu_i^{Q}=r_f-q_i
\]

where \(r_f\) is the supplied risk-free rate and \(q_i\) is the dividend yield. Physical-measure drift and risk-neutral drift must not be confused.

### 3. Merton jump-diffusion model

The implemented log-price increment adds a compound-Poisson jump component:

\[
\Delta\ln S_i=
\left(\mu_i-\lambda\kappa-\frac{1}{2}\sigma_i^2\right)\Delta t
+\sigma_i\sqrt{\Delta t}\,Z_i
+\sum_{j=1}^{N_i(\Delta t)}Y_{ij}
\]

The number of jumps follows:

\[
N_i(\Delta t)\sim\operatorname{Poisson}(\lambda\Delta t)
\]

Individual log-jump sizes are sampled as:

\[
Y_{ij}\sim N(\mu_J,\sigma_J^2)
\]

The compensator is:

\[
\kappa=E[e^Y-1]
=\exp\left(\mu_J+\frac{1}{2}\sigma_J^2\right)-1
\]

**Where used:** Merton jump-diffusion simulation and its chunked execution path. The jump calibration routine estimates jump intensity and jump-size parameters by maximizing a compound-Poisson mixture likelihood over observed returns.

### 4. Stationary bootstrap

The stationary bootstrap resamples historical return blocks with random lengths. At each step, the current observation is continued with probability \(1-p\), or a new starting observation is selected with probability:

\[
p=\frac{1}{\ell}
\]

where \(\ell\) is the configured mean block length. The selected historical return vectors are accumulated to form simulated log-return paths:

\[
S_{i,n}=S_{i,0}\exp\left(\sum_{k=1}^{n}r_{i,k}^{*}\right)
\]

Here \(r_{i,k}^{*}\) denotes a resampled historical log return.

**Where used:** stationary-bootstrap simulation, including the chunked bootstrap workflow. This preserves short-range historical sequencing more directly than independently sampling each day.

### 5. Heavy-tailed multivariate Student-t innovations

For the Student-t GBM engine, correlated innovations are generated by scaling Gaussian vectors with a chi-square random variable:

\[
T=Z\sqrt{\frac{\nu-2}{U}},
\qquad
Z\sim N(0,I),\quad U\sim\chi_{\nu}^{2}
\]

The implementation then applies the asset correlation factor \(L\) and volatility scaling in the GBM increment. The restriction \(\nu>2\) ensures finite innovation covariance.

**Where used:** multivariate Student-t GBM simulation and its chunked simulation workflow.

### 6. Covariance, volatility, and dependence

**Sample covariance**

For synchronized return vectors \(x_t\in\mathbb{R}^{m}\):

\[
\widehat{\Sigma}
=\frac{1}{T-1}\sum_{t=1}^{T}(x_t-\bar{x})(x_t-\bar{x})^\top
\]

**EWMA covariance**

The implementation uses exponentially decaying observation weights:

\[
w_t=\frac{(1-\alpha)\alpha^{T-t}}
{\sum_{j=1}^{T}(1-\alpha)\alpha^{T-j}},
\qquad
\bar{x}_w=\sum_{t=1}^{T}w_tx_t
\]

\[
\widehat{\Sigma}_{EWMA}
=\sum_{t=1}^{T}w_t(x_t-\bar{x}_w)(x_t-\bar{x}_w)^\top
\]

The configured decay factor defaults to \(\alpha=0.94\).

**Ledoit–Wolf shrinkage**

The implementation also estimates a shrinkage covariance matrix of the form:

\[
\widehat{\Sigma}_{LW}
=(1-\delta)S+\delta F
\]

where \(S\) is the sample covariance, \(F\) is the shrinkage target, and \(\delta\) is estimated by the Ledoit–Wolf procedure.

**GARCH(1,1)**

The volatility model fits a constant-mean GARCH(1,1):

\[
r_t=c+\epsilon_t,\qquad
\epsilon_t=\sigma_t z_t
\]

\[
\sigma_t^2=\omega+\alpha\epsilon_{t-1}^2+\beta\sigma_{t-1}^2
\]

The configured innovation distribution can be Student-t (the default) or another distribution supported by the fitting library.

**Where used:** covariance estimation for correlated simulations and portfolio risk; GARCH fitting for conditional volatility estimates and one-step variance forecasts.

### 7. Gaussian Hidden Markov Model (HMM)

The regime model uses a latent state \(z_t\in\{1,\ldots,K\}\) with transition probabilities:

\[
P_{ij}=P(z_t=j\mid z_{t-1}=i)
\]

Each state emits a feature vector \(x_t\) under a Gaussian distribution. The implemented HMM uses diagonal emission covariance:

\[
x_t\mid z_t=k\sim N(m_k,\operatorname{diag}(v_k))
\]

The feature vector contains the synchronized asset log returns and a rolling measure derived from their cross-sectional squared returns. The fitted states are ordered by ascending covariance trace for consistent presentation.

Filtered state probabilities are updated recursively:

\[
\alpha_t(k)\propto
p(x_t\mid z_t=k)\sum_{j=1}^{K}\alpha_{t-1}(j)P_{jk}
\]

and normalized so that \(\sum_k\alpha_t(k)=1\).

For regime-conditioned simulation, state-specific daily means and covariance estimates are annualized as implemented:

\[
\mu_{k,ann}=
252\left(m_{k,returns}+\frac{1}{2}\operatorname{diag}(\Sigma_{k,returns})\right),
\qquad
\Sigma_{k,ann}=252\Sigma_{k,returns}
\]

**Where used:** market-regime fitting, filtered/smoothed regime probabilities, regime-conditioned VaR, and regime-switching Monte Carlo paths. The regime simulator samples the next state using the fitted transition matrix and then generates an asset return increment using that state's parameters.

### 8. Copula dependence estimation

The copula fitting routine first converts each asset's observations to rank-based pseudo-observations:

\[
u_{t,j}=\frac{\operatorname{rank}(x_{t,j})-0.5}{T}
\]

For a Gaussian copula, these are transformed to normal scores:

\[
z_{t,j}=\Phi^{-1}(u_{t,j})
\]

and dependence is estimated from the correlation matrix of the transformed observations. For a Student-t copula, the corresponding transformation uses the Student-t inverse CDF and estimates degrees of freedom by likelihood optimization.

The implementation also reports Kendall's rank correlation and empirical upper-tail dependence:

\[
\widehat{\lambda}_{U,ij}
=
\frac{
\Pr(X_i>q_i,\ X_j>q_j)
}{
1-q
}
\]

where \(q_i\) and \(q_j\) are the empirical \(q\)-quantiles and the configured tail threshold is \(q=0.95\).

**Where used:** fitting and inspecting Gaussian/Student-t dependence structures, rank dependence, and empirical upper-tail co-movement.

### 9. Derivatives pricing

**Black–Scholes–Merton**

For spot \(S\), strike \(K\), maturity \(\tau\), continuously compounded rate \(r\), dividend yield \(q\), and volatility \(\sigma\):

\[
d_1=\frac{\ln(S/K)+(r-q+\frac{1}{2}\sigma^2)\tau}
{\sigma\sqrt{\tau}},
\qquad
d_2=d_1-\sigma\sqrt{\tau}
\]

\[
C=Se^{-q\tau}\Phi(d_1)-Ke^{-r\tau}\Phi(d_2)
\]

\[
P=Ke^{-r\tau}\Phi(-d_2)-Se^{-q\tau}\Phi(-d_1)
\]

**Where used:** analytical European call/put valuation, the reference price for Monte Carlo validation, and the vanilla-option control variate in barrier pricing.

**Monte Carlo discounted payoff**

For simulated terminal prices \(S_T^{(n)}\) and payoff \(g(S_T)\):

\[
\widehat{V}
=e^{-r\tau}\frac{1}{N}\sum_{n=1}^{N}g(S_T^{(n)})
\]

The European payoff is \(g(S_T)=\max(S_T-K,0)\) for a call and \(g(S_T)=\max(K-S_T,0)\) for a put.

**Antithetic variates and control variates**

The pricing engines pair Gaussian shocks \(Z\) and \(-Z\). They also use an independently estimated pilot coefficient \(\beta\) to adjust the discounted target payoff \(X\) with a control payoff \(Y\):

\[
X_{adj}=X-\beta(Y-E[Y]),
\qquad
\beta=\frac{\operatorname{Cov}(X,Y)}{\operatorname{Var}(Y)}
\]

The European pricer uses the discounted terminal underlying as its control. The Asian pricer uses a geometric-average Asian payoff, and the barrier pricer uses a vanilla European payoff.

**Asian options**

For equally spaced monitoring prices \(S_1,\ldots,S_n\), the arithmetic average is:

\[
A_{arith}=\frac{1}{n}\sum_{i=1}^{n}S_i
\]

The geometric average is:

\[
A_{geom}=\exp\left(\frac{1}{n}\sum_{i=1}^{n}\ln S_i\right)
\]

The implemented Asian Monte Carlo engine prices arithmetic-average call/put payoffs and uses the geometric-average option as a control variate.

**Barrier options and Brownian-bridge correction**

For continuous-monitoring correction under the lognormal diffusion assumption, let \(b\) be the log barrier and \(x_0,x_1\) the log asset values at the two ends of a time interval. For endpoints on the non-hit side of the barrier, the conditional crossing probability used by the bridge is:

\[
p_{cross}=
\exp\left(
-\frac{2d_0d_1}{\sigma^2\Delta t}
\right)
\]

where \(d_0,d_1\) are the positive log distances from the barrier at the two endpoints. The interval survival probabilities are combined across monitoring intervals to estimate whether the barrier was crossed.

**Where used:** European, arithmetic-average Asian, and up/down in/out barrier Monte Carlo pricing. The Brownian-bridge correction is only the continuous-monitoring option for diffusion paths; it is not applied to jump paths.

### 10. Portfolio PnL and risk measures

**Portfolio return and PnL**

For asset simple-return vector \(R_t\), portfolio weights \(w\), and initial capital \(V_0\):

\[
R_{p,t}=w^\top R_t,
\qquad
PnL_t=V_0\,w^\top R_t
\]

**Historical and Monte Carlo VaR**

Using a loss-positive convention:

\[
VaR_c(L)=Q_c(L)
\]

For return samples \(R\), the equivalent historical VaR is:

\[
VaR_c=-Q_{1-c}(R)
\]

The parametric normal VaR implemented from sample mean \(\bar R\) and sample standard deviation \(s_R\) is:

\[
VaR_c=-\left(\bar R+\Phi^{-1}(1-c)s_R\right)
\]

**Expected Shortfall**

For losses \(L\), the implementation takes the mean of observations at or beyond the empirical confidence quantile:

\[
ES_c=E[L\mid L\ge VaR_c]
\]

**Drawdown**

For an equity or simulated price series \(V_t\):

\[
Peak_t=\max_{0\le s\le t}V_s,
\qquad
DD_t=\frac{V_t}{Peak_t}-1,
\qquad
MDD=\min_t DD_t
\]

**Portfolio volatility and component contributions**

For covariance matrix \(\Sigma\) and weights \(w\):

\[
\sigma_p=\sqrt{w^\top\Sigma w}
\]

\[
MRC_i=\frac{(\Sigma w)_i}{\sigma_p},
\qquad
CRC_i=w_i\,MRC_i
\]

The component contributions sum to portfolio volatility (subject to numerical precision).

**Where used:** portfolio PnL, historical/parametric/Monte Carlo and regime-conditioned VaR, Expected Shortfall, simulated drawdown statistics, and volatility attribution.

### 11. Factor stress and risk backtesting

**Deterministic factor shocks**

The stress engine applies explicit rate, FX, and liquidity assumptions:

\[
\Delta V_{rate}=-V_0\sum_i w_iD_i\Delta y
\]

\[
\Delta V_{FX}=V_0\sum_i w_i\beta_i^{FX}\Delta FX
\]

\[
\Delta V_{liq}=-V_0\sum_i w_i h_i
\]

where the rate shock \(\Delta y\) is converted from basis points to decimal units. The engine then scales historical volatilities, multiplies off-diagonal correlations by the configured correlation multiplier, projects the result to a valid correlation matrix, and constructs stressed covariance:

\[
\Sigma_{stress}
=
\operatorname{diag}(\sigma_{stress})\,
\rho_{stress}\,
\operatorname{diag}(\sigma_{stress})
\]

The stressed parametric CVaR uses the normal-tail expression:

\[
CVaR_c
=
V_0\left[
-\mu_p+
\sigma_{p,stress}
\frac{\phi(\Phi^{-1}(c))}{1-c}
\right]
\]

**VaR violation and Kupiec test**

A VaR violation occurs when realized portfolio loss exceeds the forecast VaR. If \(n\) forecasts contain \(x\) violations, the observed violation rate is \(\hat p=x/n\). The Kupiec unconditional-coverage likelihood-ratio statistic is:

\[
LR_{uc}
=
-2\left[
\ell(c_0)-\ell(\hat p)
\right]
\]

\[
\ell(p)=x\ln p+(n-x)\ln(1-p),
\qquad c_0=1-c
\]

The Christoffersen independence test uses the observed counts of transitions between non-violations and violations to test whether exceptions cluster over time. The implementation combines the unconditional-coverage and independence statistics for conditional coverage.

**Where used:** explicit multi-factor stress scenarios and chronological rolling-window VaR backtesting.

### 12. Monte Carlo uncertainty

For simulated terminal values \(X_1,\ldots,X_N\), the sample mean and its Monte Carlo standard error are:

\[
\bar X=\frac{1}{N}\sum_{i=1}^{N}X_i,
\qquad
MCSE(\bar X)=\frac{s_X}{\sqrt{N}}
\]

For a Monte Carlo option price, the standard error is computed from the independent estimator observations used by that pricing routine (including antithetic pair averages where applicable). The reported normal-approximation 95% interval is:

\[
\widehat V\ \pm\ 1.96\,MCSE(\widehat V)
\]

**Where used:** streamed simulation summaries and European, Asian, and barrier Monte Carlo pricing outputs.

### Notation and conventions

| Symbol | Meaning |
| --- | --- |
| \(S_t\), \(S_0\), \(S_T\) | Asset price at time \(t\), initial price, and terminal price |
| \(r_t\) | Continuously compounded (log) return |
| \(R_t\) | Simple return |
| \(\mu\) | Drift parameter; physical or risk-neutral depending on the caller |
| \(\sigma\) | Volatility (standard deviation per square-root year) |
| \(\Delta t\) | Simulation time step; defaults to \(1/252\) year |
| \(Z,\varepsilon\) | Standard-normal innovation vectors |
| \(\rho\), \(L\) | Correlation matrix and its Cholesky factor |
| \(\Sigma\) | Covariance matrix |
| \(\lambda\) | Jump arrival intensity per year |
| \(\mu_J,\sigma_J\) | Mean and standard deviation of log jump size |
| \(\kappa\) | Expected percentage jump compensation, \(E[e^Y-1]\) |
| \(\nu\) | Student-t degrees of freedom |
| \(\alpha\) | EWMA decay factor |
| \(z_t\), \(P_{ij}\) | Hidden regime at time \(t\) and regime transition probability |
| \(S,K,\tau,r,q\) | Option spot, strike, maturity in years, risk-free rate, and dividend yield |
| \(\Phi,\phi\) | Standard-normal cumulative distribution and density functions |
| \(w_i\), \(V_0\) | Portfolio weight of asset \(i\) and initial capital |
| \(c\) | Confidence level for VaR/ES/CVaR |
| \(D_i,\beta_i^{FX},h_i\) | Rate duration, FX sensitivity, and liquidity haircut for asset \(i\) |
| \(Q_c(\cdot)\) | Empirical or model quantile at probability \(c\) |
| \(N,T,n\) | Number of simulation paths, observations, and time steps (context-dependent) |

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
