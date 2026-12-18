from __future__ import annotations

from typing import overload

import numpy as np
import pandas as pd


def close_prices(frame: pd.DataFrame) -> pd.Series:
    if "Close" not in frame:
        raise ValueError("Close column is required")
    s = pd.to_numeric(frame["Close"], errors="coerce")
    return s.where(s > 0)


@overload
def log_returns(prices: pd.Series) -> pd.Series: ...


@overload
def log_returns(prices: pd.DataFrame) -> pd.DataFrame: ...


def log_returns(prices: pd.DataFrame | pd.Series) -> pd.DataFrame | pd.Series:
    if isinstance(prices, pd.Series):
        series_prices = prices.where(prices > 0)
        series_values = np.log(series_prices / series_prices.shift(1))
        series_result = pd.Series(series_values, index=series_prices.index)
        return series_result.replace([np.inf, -np.inf], np.nan).dropna()

    frame_prices = prices.where(prices > 0)
    frame_values = np.log(frame_prices / frame_prices.shift(1))
    frame_result = pd.DataFrame(
        frame_values,
        index=frame_prices.index,
        columns=frame_prices.columns,
    )
    return frame_result.replace([np.inf, -np.inf], np.nan)


def align_prices(price_map: dict[str, pd.Series]) -> tuple[pd.DataFrame, pd.DataFrame]:
    prices = pd.concat(price_map, axis=1, join="outer").sort_index()
    availability = prices.notna()
    return prices, availability


def convert_usd_to_inr(usd_prices: pd.Series, usdinr: pd.Series) -> pd.Series:
    fx = usdinr.reindex(usd_prices.index)
    if (fx.dropna() <= 0).any():
        raise ValueError("USD/INR rates must be positive")
    return usd_prices * fx


def build_returns(prices: pd.DataFrame) -> pd.DataFrame:
    # No forward fill: only consecutive valid observations generate returns.
    return log_returns(prices)


def serialize_parquet(frame: pd.DataFrame, path, metadata: dict | None = None) -> None:
    from pathlib import Path

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(path, engine="pyarrow", index=True)
    if metadata:
        import json

        Path(str(path) + ".metadata.json").write_text(json.dumps(metadata, indent=2, default=str))


def simple_returns(prices: pd.DataFrame | pd.Series) -> pd.DataFrame | pd.Series:
    """Compute simple returns from the same valid consecutive price observations."""
    returns = log_returns(prices)
    if isinstance(returns, pd.Series):
        return pd.Series(np.expm1(returns.to_numpy()), index=returns.index, name=returns.name)
    return pd.DataFrame(
        np.expm1(returns.to_numpy()),
        index=returns.index,
        columns=returns.columns,
    )
