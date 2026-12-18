# Mathematical conventions

- Daily annualization uses 252 trading days (`dt = 1/252`).
- Historical log returns are computed only from consecutive valid positive prices; no forward-filled observation is used for return estimation.
- Physical drift and risk-neutral drift are distinct inputs. The GBM simulator uses the supplied drift as-is; callers must choose the measure explicitly.
- The USD/INR conversion uses INR per USD. Verify the provider's quotation convention before applying conversion.
- DGS10 is a 10-year constant-maturity Treasury yield and is not treated as a universal instantaneous risk-free curve.
- Merton jump parameters at daily frequency may be weakly identified.
- Historical VaR and ES are loss-positive measures. Portfolio risk inputs are decimal returns and weights.
- Monte Carlo standard errors use sample standard deviation divided by square root of path count.
- Brownian-bridge barrier correction assumes lognormal diffusion between monitoring points; it is not applicable to jump paths.
- Numba and Python/NumPy results may differ across hardware or library versions; deterministic seeds are guaranteed within a fixed execution configuration.
