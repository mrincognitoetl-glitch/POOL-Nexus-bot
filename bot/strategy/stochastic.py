from __future__ import annotations

from typing import Literal
import pandas as pd


Signal = Literal["buy", "sell", "hold"]


def generate_signal(data: pd.DataFrame, k_period: int = 14, d_period: int = 3, overbought: float = 80.0, oversold: float = 20.0) -> Signal:
    if len(data) < k_period + d_period + 2:
        return "hold"
    df = data.copy()
    lowest_low = df["low"].rolling(window=k_period, min_periods=k_period).min()
    highest_high = df["high"].rolling(window=k_period, min_periods=k_period).max()
    stoch_k = 100 * (df["close"] - lowest_low) / (highest_high - lowest_low)
    stoch_d = stoch_k.rolling(window=d_period, min_periods=d_period).mean()
    df["k"] = stoch_k
    df["d"] = stoch_d
    df.dropna(inplace=True)
    if df.empty:
        return "hold"
    last = df.iloc[-1]
    prev = df.iloc[-2]
    crossed_up = prev["k"] <= prev["d"] and last["k"] > last["d"] and last["k"] < overbought
    crossed_down = prev["k"] >= prev["d"] and last["k"] < last["d"] and last["k"] > oversold
    if crossed_up:
        return "buy"
    if crossed_down:
        return "sell"
    return "hold"


