# Historical input data

The application downloads historical market observations on demand. Raw provider responses are preserved under `backend/storage/raw`; normalized Parquet files are stored under `backend/storage/processed`. The configured sources are Yahoo Finance chart endpoints for NIFTY 50, S&P 500, Gold Futures and USD/INR, plus FRED CSV for DGS10. Provider availability and terms can change. These are not represented as exchange-direct feeds. Synthetic fallback is disabled by default and must be explicitly enabled in configuration; synthetic data are labelled with seed and generator metadata.

NIFTY 50 is a price index unless a total-return series is explicitly selected; the loader does not relabel it as TRI. Gold GC=F is a futures continuous-series proxy and can contain contract-roll discontinuities; it is not spot gold. DGS10 is preserved in published percentage points and an additional decimal-valued column is created; it is a 10-year constant-maturity yield, not a universal overnight discount rate. USD/INR conversion assumes INR per USD and is applied to USD-denominated prices before INR returns are calculated when INR is selected.

## Configured provider links

- NIFTY 50 Yahoo chart API: https://query1.finance.yahoo.com/v8/finance/chart/%5ENSEI?range=max&interval=1d&events=history
- NIFTY Indices historical data: https://www.niftyindices.com/reports/historical-data
- NSE reports: https://www.nseindia.com/all-reports
- FRED DGS10 CSV: https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10
- S&P 500 Yahoo chart API: https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?range=max&interval=1d&events=history
- S&P 500 Stooq CSV fallback: https://stooq.com/q/d/l/?s=^spx&i=d
- Gold Futures Yahoo chart API: https://query1.finance.yahoo.com/v8/finance/chart/GC%3DF?range=max&interval=1d&events=history
- Gold Futures Stooq CSV fallback: https://stooq.com/q/d/l/?s=gc.f&i=d
- USD/INR Yahoo chart API: https://query1.finance.yahoo.com/v8/finance/chart/INR%3DX?range=max&interval=1d&events=history
- USD/INR Stooq CSV fallback: https://stooq.com/q/d/l/?s=usdinr&i=d

The source registry is the executable source of truth for the endpoints used by the loader.


## Multi-market calendar treatment

Yahoo daily timestamps are first normalized to the exchange-local session date and represented at UTC midnight. The synchronized valuation panel then outer-joins the configured provider date indexes and forward-fills each asset across dates on which that provider has no observation. The backend also persists a per-asset observation-availability mask, so a carried-forward value is distinguishable from a fresh provider observation. FX conversion forward-fills INR per USD across nonmatching market dates before converting USD-denominated prices. The synchronized return matrix therefore uses the common valuation calendar; a market-closed asset can contribute a zero return on a date when another market is open. Raw per-asset provider observations remain preserved separately.


Model calibration consumes synchronized log returns. Portfolio PnL, rolling historical replay and factor-stress calculations consume simple returns derived as `expm1(log_return)`. This separation prevents log returns from being incorrectly compounded as simple returns.
