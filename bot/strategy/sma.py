from __future__ import annotations

from typing import Literal
import pandas as pd


Signal = Literal["buy", "sell", "hold"]


def generate_signal(data: pd.DataFrame, fast: int = 10, slow: int = 30) -> Signal:
    if len(data) < max(fast, slow) + 2:
        return "hold"

    df = data.copy()
    df["sma_fast"] = df["close"].rolling(window=fast, min_periods=fast).mean()
    df["sma_slow"] = df["close"].rolling(window=slow, min_periods=slow).mean()
    df.dropna(inplace=True)
    if df.empty:
        return "hold"

    last = df.iloc[-1]
    prev = df.iloc[-2]

    crossed_up = prev["sma_fast"] <= prev["sma_slow"] and last["sma_fast"] > last["sma_slow"]
    crossed_down = prev["sma_fast"] >= prev["sma_slow"] and last["sma_fast"] < last["sma_slow"]

    if crossed_up:
        return "buy"
    if crossed_down:
        return "sell"
    return "hold"


