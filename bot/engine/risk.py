from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RiskConfig:
    stop_loss_pct: float = 0.0   # e.g., 2.0 means -2%
    take_profit_pct: float = 0.0 # e.g., 4.0 means +4%
    max_position_usd: float = 0.0
    daily_loss_limit_pct: float = 0.0


def enforce_position_limits(current_position_usd: float, cfg: RiskConfig) -> bool:
    if cfg.max_position_usd > 0 and current_position_usd >= cfg.max_position_usd:
        return False
    return True


def should_stop_loss(entry_price: float, last_price: float, cfg: RiskConfig) -> bool:
    if cfg.stop_loss_pct <= 0:
        return False
    return (last_price / entry_price - 1.0) * 100.0 <= -cfg.stop_loss_pct


def should_take_profit(entry_price: float, last_price: float, cfg: RiskConfig) -> bool:
    if cfg.take_profit_pct <= 0:
        return False
    return (last_price / entry_price - 1.0) * 100.0 >= cfg.take_profit_pct


