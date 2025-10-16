from __future__ import annotations

from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timezone, timedelta

import pandas as pd
import numpy as np

try:
    import ccxt  # type: ignore
except Exception as import_error:  # pragma: no cover
    ccxt = None  # lazy guard for environments without ccxt


def _parse_timeframe_to_seconds(tf: str) -> int:
    tf = tf.strip().lower()
    if tf.endswith("ms"):
        return max(1, int(tf[:-2]) // 1000)
    unit = tf[-1]
    num = int(tf[:-1]) if tf[:-1].isdigit() else 1
    if unit == "s":
        return num
    if unit == "m":
        return num * 60
    if unit == "h":
        return num * 3600
    if unit == "d":
        return num * 86400
    # fallback 1m
    return 60


class _MockClient:
    def __init__(self) -> None:
        self._last_close: float = 20000.0

    def fetch_ohlcv(self, symbol: str, timeframe: str = "1m", limit: int = 200) -> List[List[float]]:
        # Generate synthetic candles as a simple random walk (mock)
        seconds = _parse_timeframe_to_seconds(timeframe)
        now = datetime.now(tz=timezone.utc)
        start = now - timedelta(seconds=seconds * (limit - 1))

        prices = [self._last_close]
        rng = np.random.default_rng()
        for _ in range(limit - 1):
            drift = 0.0
            shock = rng.normal(0, prices[-1] * 0.001)
            prices.append(max(1.0, prices[-1] + drift + shock))

        ohlcv: List[List[float]] = []
        for i, close in enumerate(prices):
            ts = int((start + timedelta(seconds=seconds * i)).timestamp() * 1000)
            open_ = prices[i - 1] if i > 0 else close
            high = max(open_, close) * (1 + rng.uniform(0, 0.002))
            low = min(open_, close) * (1 - rng.uniform(0, 0.002))
            vol = float(rng.uniform(0.1, 5.0))
            ohlcv.append([ts, float(open_), float(high), float(low), float(close), vol])

        self._last_close = float(prices[-1])
        return ohlcv

    def fetch_ticker(self, symbol: str) -> dict:
        return {"last": float(self._last_close), "close": float(self._last_close)}


class ExchangeClient:
    def __init__(
        self,
        exchange_id: str,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        api_password: Optional[str] = None,
    ) -> None:
        if exchange_id == "mock":
            self.client = _MockClient()
            self._markets: Dict[str, Any] = {}
            return

        if ccxt is None:
            raise RuntimeError("ccxt is not installed. Please install requirements.txt")

        if not hasattr(ccxt, exchange_id):
            raise ValueError(f"Unknown exchange id: {exchange_id}")

        exchange_class = getattr(ccxt, exchange_id)
        self.client = exchange_class({
            "enableRateLimit": True,
            "apiKey": api_key,
            "secret": api_secret,
            "password": api_password,
        })
        # Load markets for precision/limits
        try:
            self._markets = self.client.load_markets()
        except Exception:
            self._markets = {}

    def fetch_ohlcv(self, symbol: str, timeframe: str, limit: int = 200) -> pd.DataFrame:
        candles: List[List[float]] = self.client.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
        if not candles:
            raise RuntimeError("No OHLCV data returned")

        df = pd.DataFrame(
            candles,
            columns=["timestamp", "open", "high", "low", "close", "volume"],
        )
        # convert ms → naive UTC datetime
        df["time"] = df["timestamp"].apply(
            lambda ms: datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).replace(tzinfo=None)
        )
        df = df[["time", "open", "high", "low", "close", "volume"]]
        return df

    def fetch_last_price(self, symbol: str) -> float:
        ticker = self.client.fetch_ticker(symbol)
        last = ticker.get("last")
        if last is None:
            # fallback to close
            last = ticker.get("close")
        if last is None:
            raise RuntimeError("Ticker has neither last nor close price")
        return float(last)

    # -------------------- Live trading helpers --------------------
    def _get_symbol_parts(self, symbol: str) -> Tuple[str, str]:
        base, quote = symbol.split("/") if "/" in symbol else (symbol[:3], symbol[3:])
        return base, quote

    def _market_info(self, symbol: str) -> Dict[str, Any]:
        if hasattr(self.client, "markets") and getattr(self.client, "markets"):
            return self.client.markets.get(symbol, {})
        return {}

    def amount_to_lots(self, symbol: str, amount: float) -> float:
        info = self._market_info(symbol)
        precision = info.get("precision", {})
        step = info.get("limits", {}).get("amount", {}).get("min")
        # Prefer precision amount if present
        if "amount" in precision and precision["amount"] is not None:
            p = int(precision["amount"])
            if p >= 0:
                return float(round(amount, p))
        if step:
            # round down to step
            return float((amount // step) * step)
        return float(amount)

    def price_to_tick(self, symbol: str, price: float) -> float:
        info = self._market_info(symbol)
        precision = info.get("precision", {})
        step = info.get("limits", {}).get("price", {}).get("min")
        if "price" in precision and precision["price"] is not None:
            p = int(precision["price"])
            if p >= 0:
                return float(round(price, p))
        if step:
            return float((price // step) * step)
        return float(price)

    def fetch_balance_free(self, currency: str) -> float:
        if isinstance(self.client, _MockClient):
            # Simple mock: infinite quote balance simulation
            return float("inf")
        bal = self.client.fetch_balance()
        free = bal.get("free", {}).get(currency)
        if free is None:
            # Some exchanges return total
            total = bal.get("total", {}).get(currency)
            if total is None:
                return 0.0
            return float(total)
        return float(free)

    def fetch_order_book(self, symbol: str, limit: Optional[int] = 20) -> Dict[str, Any]:
        if isinstance(self.client, _MockClient):
            import numpy as np
            last = self.fetch_last_price(symbol)
            rng = np.random.default_rng()
            bids = [[last * (1 - i*0.001), float(rng.uniform(0.01, 1.0))] for i in range(1, (limit or 20)+1)]
            asks = [[last * (1 + i*0.001), float(rng.uniform(0.01, 1.0))] for i in range(1, (limit or 20)+1)]
            return {"bids": bids, "asks": asks}
        return self.client.fetch_order_book(symbol, limit=limit)

    def create_market_buy(self, symbol: str, amount: float) -> Dict[str, Any]:
        if isinstance(self.client, _MockClient):
            return {"id": "mock-buy", "symbol": symbol, "amount": float(amount), "type": "market", "side": "buy"}
        return self.client.create_order(symbol, type="market", side="buy", amount=amount)

    def create_market_sell(self, symbol: str, amount: float) -> Dict[str, Any]:
        if isinstance(self.client, _MockClient):
            return {"id": "mock-sell", "symbol": symbol, "amount": float(amount), "type": "market", "side": "sell"}
        return self.client.create_order(symbol, type="market", side="sell", amount=amount)

    def fetch_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        if isinstance(self.client, _MockClient):
            return []
        return self.client.fetch_open_orders(symbol) if symbol else self.client.fetch_open_orders()

    def cancel_order(self, order_id: str, symbol: Optional[str] = None) -> Dict[str, Any]:
        if isinstance(self.client, _MockClient):
            return {"id": order_id, "status": "canceled"}
        return self.client.cancel_order(order_id, symbol) if symbol else self.client.cancel_order(order_id)


