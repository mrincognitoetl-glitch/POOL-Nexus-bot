from __future__ import annotations

from typing import Literal
import pandas as pd

Signal = Literal["buy", "sell", "hold"]


def generate_signal(data: pd.DataFrame, period: int = 20, std_mult: float = 2.0) -> Signal:
    if len(data) < period + 2:
        return "hold"
    df = data.copy()
    ma = df["close"].rolling(window=period, min_periods=period).mean()
    std = df["close"].rolling(window=period, min_periods=period).std(ddof=0)
    upper = ma + std_mult * std
    lower = ma - std_mult * std
    df["upper"] = upper
    df["lower"] = lower

    last = df.iloc[-1]
    prev = df.iloc[-2]

    crossed_up = prev["close"] <= prev["lower"] and last["close"] > last["lower"]
    crossed_down = prev["close"] >= prev["upper"] and last["close"] < last["upper"]

    if crossed_up:
        return "buy"
    if crossed_down:
        return "sell"
    return "hold"

