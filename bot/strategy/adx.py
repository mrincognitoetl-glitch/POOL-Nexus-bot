from __future__ import annotations

from typing import Literal
import pandas as pd
import numpy as np


Signal = Literal["buy", "sell", "hold"]


def _dx(high: pd.Series, low: pd.Series, close: pd.Series, period: int) -> pd.Series:
    up = high.diff()
    down = -low.diff()
    plus_dm = np.where((up > down) & (up > 0), up, 0.0)
    minus_dm = np.where((down > up) & (down > 0), down, 0.0)
    tr = (high - low).to_numpy()
    tr = np.maximum(tr, (high - close.shift(1)).abs().to_numpy())
    tr = np.maximum(tr, (low - close.shift(1)).abs().to_numpy())

    atr = pd.Series(tr).ewm(alpha=1.0 / period, adjust=False).mean()
    plus_di = 100 * pd.Series(plus_dm).ewm(alpha=1.0 / period, adjust=False).mean() / atr
    minus_di = 100 * pd.Series(minus_dm).ewm(alpha=1.0 / period, adjust=False).mean() / atr
    dx = (100 * (plus_di - minus_di).abs() / (plus_di + minus_di)).fillna(0.0)
    return dx


def _adx(high: pd.Series, low: pd.Series, close: pd.Series, period: int) -> pd.Series:
    dx = _dx(high, low, close, period)
    return dx.ewm(alpha=1.0 / period, adjust=False).mean()


def generate_signal(data: pd.DataFrame, period: int = 14, threshold: float = 20.0) -> Signal:
    if len(data) < period + 2:
        return "hold"
    df = data.copy()
    adx = _adx(df["high"], df["low"], df["close"], period)
    df["adx"] = adx
    last = df.iloc[-1]["adx"]
    prev = df.iloc[-2]["adx"]
    if prev <= threshold and last > threshold:
        return "buy"
    if prev >= threshold and last < threshold:
        return "sell"
    return "hold"


