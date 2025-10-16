from __future__ import annotations

import argparse
import time
from loguru import logger

from .config import load_settings, Settings
from .logging import setup_logging
from .exchange import ExchangeClient
from .engine.paper import Portfolio, PaperBroker
from .engine.live import LiveBroker
from .engine.risk import RiskConfig, enforce_position_limits
from .strategy.sma import generate_signal as sma_signal
from .strategy.ema import generate_signal as ema_signal
from .strategy.rsi import generate_signal as rsi_signal
from .strategy.macd import generate_signal as macd_signal
from .strategy.bollinger import generate_signal as bb_signal
from .strategy.supertrend import generate_signal as st_signal
from .strategy.adx import generate_signal as adx_signal
from .strategy.stochastic import generate_signal as stoch_signal
from .strategy.dca import generate_signal as dca_signal
from .strategy.grid import generate_signal as grid_signal


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Simple crossover trading bot")
    parser.add_argument("--mode", type=str, help="paper | live | backtest")
    parser.add_argument("--exchange", type=str)
    parser.add_argument("--symbol", type=str)
    parser.add_argument("--timeframe", type=str)
    parser.add_argument("--order-size-usd", type=float)
    parser.add_argument("--start-balance", type=float)
    parser.add_argument("--log-level", type=str)
    parser.add_argument("--log-file", type=str)
    parser.add_argument("--log-rotation", type=str)
    parser.add_argument("--log-retention", type=str)
    parser.add_argument("--interval-sec", type=int, help="Loop interval in seconds")
    parser.add_argument("--iterations", type=int, help="Number of iterations (0 = infinite)")
    parser.add_argument("--strategy", type=str, help="sma|ema|rsi|macd|bollinger|supertrend|adx|stochastic|dca|grid")
    parser.add_argument("--fast-sma", type=int, help="SMA fast period")
    parser.add_argument("--slow-sma", type=int, help="SMA slow period")
    parser.add_argument("--ema-fast", type=int, help="EMA fast period")
    parser.add_argument("--ema-slow", type=int, help="EMA slow period")
    parser.add_argument("--rsi-period", type=int)
    parser.add_argument("--rsi-buy", type=float)
    parser.add_argument("--rsi-sell", type=float)
    parser.add_argument("--macd-fast", type=int)
    parser.add_argument("--macd-slow", type=int)
    parser.add_argument("--macd-signal", type=int)
    parser.add_argument("--bb-period", type=int)
    parser.add_argument("--bb-std", type=float)
    parser.add_argument("--st-atr-period", type=int)
    parser.add_argument("--st-multiplier", type=float)
    parser.add_argument("--adx-period", type=int)
    parser.add_argument("--adx-threshold", type=float)
    parser.add_argument("--stoch-k", type=int)
    parser.add_argument("--stoch-d", type=int)
    parser.add_argument("--stoch-overbought", type=float)
    parser.add_argument("--stoch-oversold", type=float)
    parser.add_argument("--dca-interval-bars", type=int)
    parser.add_argument("--grid-center", type=float)
    parser.add_argument("--grid-step-pct", type=float)
    return parser.parse_args()


def merge_cli_overrides(settings: Settings, args: argparse.Namespace) -> Settings:
    overrides = {}
    for field in [
        ("mode", str),
        ("exchange", str),
        ("symbol", str),
        ("timeframe", str),
        ("order_size_usd", float),
        ("start_balance", float),
        ("log_level", str),
        ("log_file", str),
        ("log_rotation", str),
        ("log_retention", str),
        ("interval_sec", int),
        ("iterations", int),
        ("strategy", str),
        ("fast_sma", int),
        ("slow_sma", int),
        ("ema_fast", int),
        ("ema_slow", int),
        ("rsi_period", int),
        ("rsi_buy", float),
        ("rsi_sell", float),
        ("macd_fast", int),
        ("macd_slow", int),
        ("macd_signal", int),
        ("bb_period", int),
        ("bb_std", float),
        ("st_atr_period", int),
        ("st_multiplier", float),
        ("adx_period", int),
        ("adx_threshold", float),
        ("stoch_k", int),
        ("stoch_d", int),
        ("stoch_overbought", float),
        ("stoch_oversold", float),
        ("dca_interval_bars", int),
        ("grid_center", float),
        ("grid_step_pct", float),
        ("fee_rate", float),
        ("slippage_bps", float),
    ]:
        arg_name, _ = field
        cli_name = arg_name.replace("_", "-")
        value = getattr(args, cli_name.replace("-", "_"))
        if value is not None:
            overrides[arg_name] = value
    return settings.model_copy(update=overrides)


def get_signal(settings: Settings, candles):
    st = settings.strategy
    if st == "sma":
        return sma_signal(candles, fast=settings.fast_sma, slow=settings.slow_sma)
    if st == "ema":
        return ema_signal(candles, fast=settings.ema_fast, slow=settings.ema_slow)
    if st == "rsi":
        return rsi_signal(candles, period=settings.rsi_period, buy=settings.rsi_buy, sell=settings.rsi_sell)
    if st == "macd":
        return macd_signal(candles, fast=settings.macd_fast, slow=settings.macd_slow, signal=settings.macd_signal)
    if st == "bollinger":
        return bb_signal(candles, period=settings.bb_period, std_mult=settings.bb_std)
    if st == "supertrend":
        return st_signal(candles, atr_period=settings.st_atr_period, multiplier=settings.st_multiplier)
    if st == "adx":
        return adx_signal(candles, period=settings.adx_period, threshold=settings.adx_threshold)
    if st == "stochastic":
        return stoch_signal(candles, k_period=settings.stoch_k, d_period=settings.stoch_d, overbought=settings.stoch_overbought, oversold=settings.stoch_oversold)
    if st == "dca":
        return dca_signal(candles, interval_bars=getattr(settings, "dca_interval_bars", 10))
    if st == "grid":
        return grid_signal(candles, grid_center=getattr(settings, "grid_center", None), grid_step_pct=getattr(settings, "grid_step_pct", 1.0))
    return sma_signal(candles, fast=settings.fast_sma, slow=settings.slow_sma)


def run_paper_once(settings: Settings, client: ExchangeClient, portfolio: Portfolio, broker: PaperBroker) -> None:
    limit = 300
    if settings.strategy in ("sma", "ema"):
        limit = max(300, max(settings.slow_sma, settings.ema_slow) + 5)
    elif settings.strategy == "rsi":
        limit = max(300, settings.rsi_period + 5)
    elif settings.strategy == "macd":
        limit = max(300, settings.macd_slow + settings.macd_signal + 5)
    elif settings.strategy == "bollinger":
        limit = max(300, settings.bb_period + 5)
    elif settings.strategy == "supertrend":
        limit = max(300, settings.st_atr_period + 5)
    elif settings.strategy == "adx":
        limit = max(300, settings.adx_period + 5)
    elif settings.strategy == "stochastic":
        limit = max(300, max(settings.stoch_k, settings.stoch_d) + 5)
    elif settings.strategy == "dca":
        limit = max(300, int(getattr(settings, "dca_interval_bars", 10)) + 5)
    elif settings.strategy == "grid":
        limit = 300

    candles = client.fetch_ohlcv(settings.symbol, settings.timeframe, limit=limit)
    signal = get_signal(settings, candles)
    last_price = client.fetch_last_price(settings.symbol)

    risk = RiskConfig(
        stop_loss_pct=settings.stop_loss_pct,
        take_profit_pct=settings.take_profit_pct,
        max_position_usd=settings.max_position_usd,
    )

    position = portfolio.get_position(settings.symbol)
    position_usd = position.quantity * last_price

    if signal == "buy":
        if not enforce_position_limits(position_usd, risk):
            logger.info("Position limit reached; skipping BUY")
        else:
            qty = broker.market_buy_usd(settings.symbol, settings.order_size_usd, last_price)
            logger.info("[{st}] BUY {symbol}: ~${usd:.2f}, got {qty}", st=settings.strategy, symbol=settings.symbol, usd=settings.order_size_usd, qty=qty)
    elif signal == "sell":
        proceeds = broker.market_sell_all(settings.symbol, last_price)
        if proceeds > 0:
            logger.info("[{st}] SELL {symbol}: proceeds ${proceeds:.2f}", st=settings.strategy, symbol=settings.symbol, proceeds=proceeds)
        else:
            logger.info("[{st}] SELL signal but no position to close", st=settings.strategy)
    else:
        logger.info("[{st}] HOLD: no action", st=settings.strategy)

    position = portfolio.get_position(settings.symbol)
    total_value = portfolio.cash_balance + position.quantity * last_price
    logger.info(
        "Portfolio {base}: cash=${cash:.2f}, pos={qty} {sym}, total=${total:.2f}",
        base=settings.base_currency,
        cash=portfolio.cash_balance,
        qty=position.quantity,
        sym=settings.symbol,
        total=total_value,
    )


def run_paper(settings: Settings) -> None:
    setup_logging(settings.log_level, settings.log_file, settings.log_rotation, settings.log_retention)
    logger.info("Starting PAPER mode on {symbol} with strategy {st}", symbol=settings.symbol, st=settings.strategy)

    client = ExchangeClient(
        exchange_id=settings.exchange,
        api_key=settings.api_key,
        api_secret=settings.api_secret,
        api_password=settings.api_password,
    )
    portfolio = Portfolio(base_currency=settings.base_currency, start_balance=settings.start_balance)
    broker = PaperBroker(portfolio, fee_rate=settings.fee_rate, slippage_bps=settings.slippage_bps)

    iteration = 0
    while True:
        iteration += 1
        logger.info("Iteration {it}", it=iteration)
        run_paper_once(settings, client, portfolio, broker)
        if settings.iterations > 0 and iteration >= settings.iterations:
            break
        logger.info("Sleep {sec}s", sec=settings.interval_sec)
        time.sleep(settings.interval_sec)


def run_backtest(settings: Settings) -> None:
    setup_logging(settings.log_level, settings.log_file, settings.log_rotation, settings.log_retention)
    logger.info("Starting BACKTEST on {symbol} with strategy {st}", symbol=settings.symbol, st=settings.strategy)

    # naive backtest: walk through candles, trade on signal changes; use PaperBroker for fees/slippage
    client = ExchangeClient(
        exchange_id=settings.exchange,
        api_key=settings.api_key,
        api_secret=settings.api_secret,
        api_password=settings.api_password,
    )

    # Load enough candles
    limit = 2000
    candles = client.fetch_ohlcv(settings.symbol, settings.timeframe, limit=limit)
    if len(candles) < 100:
        logger.error("Not enough candles for backtest: {n}", n=len(candles))
        return

    portfolio = Portfolio(base_currency=settings.base_currency, start_balance=settings.start_balance)
    broker = PaperBroker(portfolio, fee_rate=settings.fee_rate, slippage_bps=settings.slippage_bps)

    prev_signal = "hold"
    equity_curve = []
    for idx in range(max(50, len(candles)//10), len(candles)):
        window = candles.iloc[:idx].copy()
        signal = get_signal(settings, window)
        last_price = float(window.iloc[-1]["close"])

        if signal == "buy" and prev_signal != "buy":
            broker.market_buy_usd(settings.symbol, settings.order_size_usd, last_price)
        elif signal == "sell" and prev_signal != "sell":
            broker.market_sell_all(settings.symbol, last_price)
        prev_signal = signal

        position = portfolio.get_position(settings.symbol)
        equity = portfolio.cash_balance + position.quantity * last_price
        equity_curve.append(float(equity))

    if not equity_curve:
        logger.warning("Backtest produced empty equity curve")
        return

    start = settings.start_balance
    end = equity_curve[-1]
    pnl = end - start
    ret = (end / start - 1.0) * 100.0

    # max drawdown
    peak = equity_curve[0]
    max_dd = 0.0
    for v in equity_curve:
        if v > peak:
            peak = v
        dd = (peak - v) / peak
        if dd > max_dd:
            max_dd = dd

    logger.info("Backtest result: PnL=${pnl:.2f} ({ret:.2f}%), MaxDD={dd:.2%}", pnl=pnl, ret=ret, dd=max_dd)


def run_live_once(settings: Settings, client: ExchangeClient, broker: LiveBroker) -> None:
    limit = 300
    if settings.strategy in ("sma", "ema"):
        limit = max(300, max(settings.slow_sma, settings.ema_slow) + 5)
    elif settings.strategy == "rsi":
        limit = max(300, settings.rsi_period + 5)
    elif settings.strategy == "macd":
        limit = max(300, settings.macd_slow + settings.macd_signal + 5)
    elif settings.strategy == "bollinger":
        limit = max(300, settings.bb_period + 5)
    elif settings.strategy == "supertrend":
        limit = max(300, settings.st_atr_period + 5)
    elif settings.strategy == "adx":
        limit = max(300, settings.adx_period + 5)
    elif settings.strategy == "stochastic":
        limit = max(300, max(settings.stoch_k, settings.stoch_d) + 5)

    candles = client.fetch_ohlcv(settings.symbol, settings.timeframe, limit=limit)
    signal = get_signal(settings, candles)
    last_price = client.fetch_last_price(settings.symbol)

    if signal == "buy":
        qty = broker.market_buy_usd(settings.order_size_usd, last_price)
        logger.info("[{st}] LIVE BUY {symbol}: ~${usd:.2f}, got {qty}", st=settings.strategy, symbol=settings.symbol, usd=settings.order_size_usd, qty=qty)
    elif signal == "sell":
        qty = broker.market_sell_all()
        logger.info("[{st}] LIVE SELL {symbol}: qty {qty}", st=settings.strategy, symbol=settings.symbol, qty=qty)
    else:
        logger.info("[{st}] HOLD: no action", st=settings.strategy)


def run_live(settings: Settings) -> None:
    setup_logging(settings.log_level, settings.log_file, settings.log_rotation, settings.log_retention)
    logger.info("Starting LIVE mode on {symbol} with strategy {st}", symbol=settings.symbol, st=settings.strategy)

    client = ExchangeClient(
        exchange_id=settings.exchange,
        api_key=settings.api_key,
        api_secret=settings.api_secret,
        api_password=settings.api_password,
    )
    broker = LiveBroker(client, settings.symbol, fee_rate=settings.fee_rate, slippage_bps=settings.slippage_bps)

    iteration = 0
    while True:
        iteration += 1
        logger.info("Iteration {it}", it=iteration)
        run_live_once(settings, client, broker)
        if settings.iterations > 0 and iteration >= settings.iterations:
            break
        logger.info("Sleep {sec}s", sec=settings.interval_sec)
        time.sleep(settings.interval_sec)


def main() -> None:
    base_settings = load_settings()
    args = parse_args()
    settings = merge_cli_overrides(base_settings, args)

    if settings.mode == "paper":
        run_paper(settings)
    elif settings.mode == "backtest":
        run_backtest(settings)
    elif settings.mode == "live":
        run_live(settings)
    else:
        setup_logging(settings.log_level)
        logger.error("Unknown mode: {mode}", mode=settings.mode)


if __name__ == "__main__":
    main()


