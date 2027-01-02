import numpy as np
import pandas as pd


def validate_market_data(frame: pd.DataFrame) -> dict:
    issues = []
    warnings = []
    if frame.empty:
        issues.append("empty_dataset")
    if frame.index.has_duplicates:
        issues.append("duplicate_timestamps")
    numeric = frame.select_dtypes(include=[np.number])
    if numeric.isna().any().any():
        warnings.append("missing_values_present")
    if np.isinf(numeric.to_numpy(dtype=float)).any():
        issues.append("infinite_values")
    if "Close" in frame:
        close = frame["Close"].dropna()
        if (close <= 0).any():
            issues.append("non_positive_close")
        if len(close) > 1:
            returns = pd.Series(np.log(close / close.shift(1)), index=close.index).dropna()
            med = float(returns.median())
            mad = float(np.median(np.abs(returns - med)))
            extreme = np.abs(returns - med) > 10 * max(1.4826 * mad, 1e-12)
            if extreme.any():
                warnings.append(f"robust_extreme_return_observations:{int(extreme.sum())}")
            repeated = close.diff().eq(0)
            if repeated.any():
                warnings.append(f"repeated_close_observations:{int(repeated.sum())}")
    if all(c in frame for c in ["High", "Low", "Close"]):
        bad = (
            (frame["High"] < frame["Low"])
            | (frame["High"] < frame["Close"])
            | (frame["Low"] > frame["Close"])
        )
        if "Open" in frame:
            bad = bad | (frame["Open"] < frame["Low"]) | (frame["Open"] > frame["High"])
        if bad.fillna(False).any():
            issues.append("invalid_ohlc_relationship")
    return {
        "valid": not issues,
        "issues": issues,
        "warnings": warnings,
        "rows": int(len(frame)),
        "missing_by_column": frame.isna().sum().astype(int).to_dict(),
    }
