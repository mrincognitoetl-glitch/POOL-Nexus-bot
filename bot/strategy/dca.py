from __future__ import annotations

from typing import Literal
import pandas as pd


Signal = Literal["buy", "sell", "hold"]


def generate_signal(data: pd.DataFrame, interval_bars: int = 10) -> Signal:
    # DCA: buy every N bars, no sells
    if len(data) < interval_bars:
        return "hold"
    if len(data) % interval_bars == 0:
        return "buy"
    return "hold"


