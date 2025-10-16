from __future__ import annotations

from typing import Literal
import pandas as pd

Signal = Literal["buy", "sell", "hold"]


def generate_signal(data: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> Signal:
    if len(data) < slow + signal + 2:
        return "hold"
    df = data.copy()
    ema_fast = df["close"].ewm(span=fast, adjust=False).mean()
    ema_slow = df["close"].ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    df["macd"] = macd_line
    df["signal"] = signal_line

    last = df.iloc[-1]
    prev = df.iloc[-2]
    crossed_up = prev["macd"] <= prev["signal"] and last["macd"] > last["signal"]
    crossed_down = prev["macd"] >= prev["signal"] and last["macd"] < last["signal"]

    if crossed_up:
        return "buy"
    if crossed_down:
        return "sell"
    return "hold"

