from __future__ import annotations

from typing import Literal
import pandas as pd

Signal = Literal["buy", "sell", "hold"]


def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period, min_periods=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period, min_periods=period).mean()
    rs = gain / loss.replace(0, pd.NA)
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(method="bfill").fillna(50)


def generate_signal(data: pd.DataFrame, period: int = 14, buy: float = 30.0, sell: float = 70.0) -> Signal:
    if len(data) < period + 2:
        return "hold"
    df = data.copy()
    df["rsi"] = _rsi(df["close"], period)
    last = df.iloc[-1]["rsi"]
    prev = df.iloc[-2]["rsi"]
    if prev >= buy and last < buy:
        return "buy"
    if prev <= sell and last > sell:
        return "sell"
    return "hold"

