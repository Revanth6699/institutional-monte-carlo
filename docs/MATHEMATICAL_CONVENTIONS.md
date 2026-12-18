# Mathematical conventions

- Daily annualization uses 252 trading days (`dt = 1/252`).
- Per-asset provider returns are computed from consecutive valid positive observations. For synchronized multi-asset valuation, provider timestamps are first normalized to each exchange's local session date and represented at UTC midnight, then outer-joined and forward-filled; an observation-availability mask is retained. A forward-filled value can create a zero return on a market-closed date and is not counted as a fresh provider observation.
- Physical drift and risk-neutral drift are distinct inputs. The GBM simulator uses the supplied drift as-is; callers must choose the measure explicitly.
- The USD/INR conversion uses INR per USD and forward-fills the FX series across nonmatching market dates. Verify the provider's quotation convention before applying conversion.
- DGS10 is a 10-year constant-maturity Treasury yield and is not treated as a universal instantaneous risk-free curve.
- Merton jump parameters at daily frequency may be weakly identified.
- Historical VaR and ES are loss-positive measures. Portfolio risk inputs are decimal returns and weights.
- Monte Carlo standard errors use sample standard deviation divided by square root of path count.
- Brownian-bridge barrier correction assumes lognormal diffusion between monitoring points; it is not applicable to jump paths.
- Numba and Python/NumPy results may differ across hardware or library versions; deterministic seeds are guaranteed within a fixed execution configuration.


- Model calibration and volatility estimation use synchronized log returns. Portfolio PnL, rolling historical replay and factor-stress covariance use simple returns obtained as `expm1(log_return)`; log returns are never compounded as if they were simple returns.
