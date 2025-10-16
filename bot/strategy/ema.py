from __future__ import annotations

from typing import Literal
import pandas as pd

Signal = Literal["buy", "sell", "hold"]


def generate_signal(data: pd.DataFrame, fast: int = 10, slow: int = 30) -> Signal:
    if len(data) < max(fast, slow) + 2:
        return "hold"

    df = data.copy()
    df["ema_fast"] = df["close"].ewm(span=fast, adjust=False).mean()
    df["ema_slow"] = df["close"].ewm(span=slow, adjust=False).mean()
    last = df.iloc[-1]
    prev = df.iloc[-2]

    crossed_up = prev["ema_fast"] <= prev["ema_slow"] and last["ema_fast"] > last["ema_slow"]
    crossed_down = prev["ema_fast"] >= prev["ema_slow"] and last["ema_fast"] < last["ema_slow"]

    if crossed_up:
        return "buy"
    if crossed_down:
        return "sell"
    return "hold"

