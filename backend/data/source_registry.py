from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    symbol: str
    name: str
    currency: str
    kind: str
    primary_url: str
    fallback_url: str | None = None


SOURCES = {
    "NIFTY50": Source(
        "^NSEI",
        "NIFTY 50",
        "INR",
        "index",
        "https://query1.finance.yahoo.com/v8/finance/chart/%5ENSEI?period1=0&period2=4102444800&interval=1d&events=history",
    ),
    "DGS10": Source(
        "DGS10", "US 10-Year Treasury Yield", "USD", "yield", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10"
    ),
    "SP500": Source(
        "^GSPC",
        "S&P 500",
        "USD",
        "index",
        "https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?period1=0&period2=4102444800&interval=1d&events=history",
        "https://stooq.com/q/d/l/?s=^spx&i=d",
    ),
    "GOLD": Source(
        "GC=F",
        "Gold Futures",
        "USD",
        "future",
        "https://query1.finance.yahoo.com/v8/finance/chart/GC%3DF?period1=0&period2=4102444800&interval=1d&events=history",
        "https://stooq.com/q/d/l/?s=gc.f&i=d",
    ),
    "USDINR": Source(
        "INR=X",
        "USD/INR",
        "INR per USD",
        "fx",
        "https://query1.finance.yahoo.com/v8/finance/chart/INR%3DX?period1=0&period2=4102444800&interval=1d&events=history",
        "https://stooq.com/q/d/l/?s=usdinr&i=d",
    ),
}


def list_assets():
    return [vars(v) | {"id": k} for k, v in SOURCES.items()]
