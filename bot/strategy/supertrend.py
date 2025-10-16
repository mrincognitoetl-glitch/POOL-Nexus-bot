from __future__ import annotations

from typing import Literal
import pandas as pd
import numpy as np


Signal = Literal["buy", "sell", "hold"]


def _true_range(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr


def _atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int) -> pd.Series:
    tr = _true_range(high, low, close)
    return tr.ewm(alpha=1.0 / period, adjust=False).mean()


def generate_signal(data: pd.DataFrame, atr_period: int = 10, multiplier: float = 3.0) -> Signal:
    if len(data) < atr_period + 3:
        return "hold"

    df = data.copy()
    atr = _atr(df["high"], df["low"], df["close"], atr_period)
    hl2 = (df["high"] + df["low"]) / 2.0
    upperband = hl2 + multiplier * atr
    lowerband = hl2 - multiplier * atr

    supertrend = pd.Series(np.nan, index=df.index)
    direction = pd.Series(1, index=df.index)

    for i in range(1, len(df)):
        curr_close = df.iloc[i]["close"]
        prev_super = supertrend.iloc[i - 1]
        curr_upper = upperband.iloc[i]
        curr_lower = lowerband.iloc[i]

        if np.isnan(prev_super):
            prev_super = curr_lower

        if curr_close > prev_super:
            supertrend.iloc[i] = curr_lower
            direction.iloc[i] = 1
        else:
            supertrend.iloc[i] = curr_upper
            direction.iloc[i] = -1

        # Bands cannot move against direction
        if direction.iloc[i] > 0 and i > 1:
            supertrend.iloc[i] = max(supertrend.iloc[i], supertrend.iloc[i - 1])
        elif direction.iloc[i] < 0 and i > 1:
            supertrend.iloc[i] = min(supertrend.iloc[i], supertrend.iloc[i - 1])

    last = df.iloc[-1]
    prev = df.iloc[-2]
    last_st = supertrend.iloc[-1]
    prev_st = supertrend.iloc[-2]

    crossed_up = prev["close"] <= prev_st and last["close"] > last_st
    crossed_down = prev["close"] >= prev_st and last["close"] < last_st

    if crossed_up:
        return "buy"
    if crossed_down:
        return "sell"
    return "hold"


