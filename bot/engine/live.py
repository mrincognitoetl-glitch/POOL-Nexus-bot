from __future__ import annotations

from typing import Optional
from loguru import logger

from ..exchange import ExchangeClient


class LiveBroker:
    def __init__(
        self,
        client: ExchangeClient,
        symbol: str,
        fee_rate: float = 0.0,
        slippage_bps: float = 0.0,
    ) -> None:
        self.client = client
        self.symbol = symbol
        self.fee_rate = float(max(0.0, fee_rate))
        self.slippage_bps = float(max(0.0, slippage_bps))

    def market_buy_usd(self, usd_amount: float, last_price: float) -> Optional[float]:
        if usd_amount <= 0:
            return 0.0
        try:
            base_qty = usd_amount / float(last_price)
            base_qty = self.client.amount_to_lots(self.symbol, base_qty)
            if base_qty <= 0:
                logger.warning("Rounded buy quantity is zero; skipping order")
                return 0.0
            order = self.client.create_market_buy(self.symbol, base_qty)
            logger.info("Live BUY placed: {order}", order=order)
            return float(base_qty)
        except Exception as exc:
            logger.exception("Failed to place BUY: {exc}", exc=exc)
            return None

    def market_sell_all(self) -> Optional[float]:
        try:
            base, _ = self.client._get_symbol_parts(self.symbol)
            free_base = float(self.client.fetch_balance_free(base))
            free_base = self.client.amount_to_lots(self.symbol, free_base)
            if free_base <= 0:
                logger.info("No base asset to sell")
                return 0.0
            order = self.client.create_market_sell(self.symbol, free_base)
            logger.info("Live SELL placed: {order}", order=order)
            return float(free_base)
        except Exception as exc:
            logger.exception("Failed to place SELL: {exc}", exc=exc)
            return None


