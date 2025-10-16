from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass
class Position:
    symbol: str
    quantity: float
    avg_entry_price: float = 0.0


class Portfolio:
    def __init__(self, base_currency: str, start_balance: float) -> None:
        self.base_currency = base_currency
        self.cash_balance = float(start_balance)
        self.holdings: Dict[str, Position] = {}

    def get_position(self, symbol: str) -> Position:
        return self.holdings.get(symbol, Position(symbol=symbol, quantity=0.0, avg_entry_price=0.0))

    def update_position(self, symbol: str, quantity: float, avg_entry_price: float = 0.0) -> None:
        if quantity <= 0.0:
            self.holdings.pop(symbol, None)
            return
        self.holdings[symbol] = Position(symbol=symbol, quantity=quantity, avg_entry_price=avg_entry_price)


class PaperBroker:
    def __init__(self, portfolio: Portfolio, fee_rate: float = 0.0, slippage_bps: float = 0.0) -> None:
        self.portfolio = portfolio
        self.fee_rate = float(max(0.0, fee_rate))
        self.slippage_bps = float(max(0.0, slippage_bps))

    def _apply_slippage(self, price: float, side: str) -> float:
        # side: buy increases effective price, sell decreases
        factor = (self.slippage_bps / 10000.0)
        if factor <= 0.0:
            return price
        if side == "buy":
            return price * (1.0 + factor)
        return price * (1.0 - factor)

    def _apply_fee_quote(self, quote_amount: float) -> float:
        if self.fee_rate <= 0.0:
            return quote_amount
        return quote_amount * (1.0 - self.fee_rate)

    def _apply_fee_base(self, base_amount: float) -> float:
        if self.fee_rate <= 0.0:
            return base_amount
        return base_amount * (1.0 - self.fee_rate)

    def market_buy_usd(self, symbol: str, usd_amount: float, last_price: float) -> float:
        if usd_amount <= 0:
            return 0.0
        effective_price = self._apply_slippage(last_price, side="buy")
        usd_to_spend = min(usd_amount, self.portfolio.cash_balance)
        if usd_to_spend <= 0:
            return 0.0
        gross_qty = usd_to_spend / effective_price
        net_qty = self._apply_fee_base(gross_qty)
        position = self.portfolio.get_position(symbol)
        new_qty = position.quantity + net_qty
        if new_qty > 0:
            # volume-weighted average entry price using effective fill price
            new_avg = (
                position.quantity * position.avg_entry_price + net_qty * effective_price
            ) / new_qty
        else:
            new_avg = 0.0
        self.portfolio.update_position(symbol, new_qty, new_avg)
        # fee charged in quote currency, we already net the base qty; spend full usd_to_spend
        self.portfolio.cash_balance -= usd_to_spend
        return float(net_qty)

    def market_sell_all(self, symbol: str, last_price: float) -> float:
        position = self.portfolio.get_position(symbol)
        if position.quantity <= 0:
            return 0.0
        effective_price = self._apply_slippage(last_price, side="sell")
        gross_proceeds = position.quantity * effective_price
        net_proceeds = self._apply_fee_quote(gross_proceeds)
        self.portfolio.cash_balance += net_proceeds
        self.portfolio.update_position(symbol, 0.0, 0.0)
        return float(net_proceeds)


