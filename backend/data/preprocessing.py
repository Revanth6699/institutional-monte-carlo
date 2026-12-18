from __future__ import annotations

import numpy as np
import pandas as pd


def close_prices(frame: pd.DataFrame) -> pd.Series:
    if "Close" not in frame: raise ValueError("Close column is required")
    s=pd.to_numeric(frame["Close"],errors="coerce")
    return s.where(s>0)

def log_returns(prices: pd.DataFrame|pd.Series) -> pd.DataFrame|pd.Series:
    if isinstance(prices,pd.Series):
        p=prices.where(prices>0); return np.log(p/p.shift(1)).replace([np.inf,-np.inf],np.nan).dropna()
    p=prices.where(prices>0); r=np.log(p/p.shift(1)); return r.replace([np.inf,-np.inf],np.nan)

def align_prices(price_map: dict[str,pd.Series]) -> tuple[pd.DataFrame,pd.DataFrame]:
    prices=pd.concat(price_map,axis=1,join="outer").sort_index()
    availability=prices.notna()
    return prices,availability

def convert_usd_to_inr(usd_prices: pd.Series, usdinr: pd.Series) -> pd.Series:
    fx=usdinr.reindex(usd_prices.index)
    if (fx.dropna()<=0).any(): raise ValueError("USD/INR rates must be positive")
    return usd_prices*fx

def build_returns(prices: pd.DataFrame) -> pd.DataFrame:
    # No forward fill: only consecutive valid observations generate returns.
    return log_returns(prices)

def serialize_parquet(frame: pd.DataFrame, path, metadata: dict|None=None) -> None:
    from pathlib import Path
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    frame.to_parquet(path,engine="pyarrow",index=True)
    if metadata:
        import json
        from pathlib import Path
        Path(str(path)+".metadata.json").write_text(json.dumps(metadata,indent=2,default=str))
