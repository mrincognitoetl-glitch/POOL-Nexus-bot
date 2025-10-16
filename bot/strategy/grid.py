from __future__ import annotations

from typing import Literal
import pandas as pd


Signal = Literal["buy", "sell", "hold"]


def generate_signal(data: pd.DataFrame, grid_center: float | None = None, grid_step_pct: float = 1.0) -> Signal:
    # Simple grid: buy when price falls below center by k*step, sell when above
    if len(data) < 2:
        return "hold"
    last = float(data.iloc[-1]["close"])
    if grid_center is None:
        # center: mean of last 100 bars
        center = float(data["close"].tail(100).mean())
    else:
        center = float(grid_center)
    threshold = grid_step_pct / 100.0
    if last <= center * (1 - threshold):
        return "buy"
    if last >= center * (1 + threshold):
        return "sell"
    return "hold"


