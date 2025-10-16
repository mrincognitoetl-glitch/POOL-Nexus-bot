from typing import Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import os


class Settings(BaseModel):
    exchange: str = Field(default="binance")
    symbol: str = "BTC/USDT"
    timeframe: str = "1m"
    mode: str = "paper"  # paper | backtest | live

    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    api_password: Optional[str] = None

    base_currency: str = "USDT"
    start_balance: float = 1000.0
    order_size_usd: float = 50.0

    log_level: str = "INFO"
    log_file: Optional[str] = None
    log_rotation: str = "10 MB"
    log_retention: str = "7 days"

    # General
    interval_sec: int = 60
    iterations: int = 1

    # Strategy selection
    strategy: str = "sma"  # sma | ema | rsi | macd | bollinger | supertrend | adx | stochastic | dca | grid

    # SMA
    fast_sma: int = 10
    slow_sma: int = 30

    # EMA
    ema_fast: int = 10
    ema_slow: int = 30

    # RSI
    rsi_period: int = 14
    rsi_buy: float = 30.0
    rsi_sell: float = 70.0

    # MACD
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9

    # Bollinger Bands
    bb_period: int = 20
    bb_std: float = 2.0

    # SuperTrend
    st_atr_period: int = 10
    st_multiplier: float = 3.0

    # ADX
    adx_period: int = 14
    adx_threshold: float = 20.0

    # Stochastic
    stoch_k: int = 14
    stoch_d: int = 3
    stoch_overbought: float = 80.0
    stoch_oversold: float = 20.0

    # DCA
    dca_interval_bars: int = 10

    # Grid
    grid_center: float | None = None
    grid_step_pct: float = 1.0

    # Execution settings
    fee_rate: float = 0.0
    slippage_bps: float = 0.0

    # Risk management
    stop_loss_pct: float = 0.0
    take_profit_pct: float = 0.0
    max_position_usd: float = 0.0


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        exchange=os.getenv("EXCHANGE", "binance"),
        symbol=os.getenv("SYMBOL", "BTC/USDT"),
        timeframe=os.getenv("TIMEFRAME", "1m"),
        mode=os.getenv("MODE", "paper"),
        api_key=(os.getenv("API_KEY") or None),
        api_secret=(os.getenv("API_SECRET") or None),
        api_password=(os.getenv("API_PASSWORD") or None),
        base_currency=os.getenv("BASE_CURRENCY", "USDT"),
        start_balance=float(os.getenv("START_BALANCE", "1000")),
        order_size_usd=float(os.getenv("ORDER_SIZE_USD", "50")),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        log_file=os.getenv("LOG_FILE") or None,
        log_rotation=os.getenv("LOG_ROTATION", "10 MB"),
        log_retention=os.getenv("LOG_RETENTION", "7 days"),
        interval_sec=int(os.getenv("INTERVAL_SEC", "60")),
        iterations=int(os.getenv("ITERATIONS", "1")),
        strategy=os.getenv("STRATEGY", "sma").lower(),
        fast_sma=int(os.getenv("FAST_SMA", "10")),
        slow_sma=int(os.getenv("SLOW_SMA", "30")),
        ema_fast=int(os.getenv("EMA_FAST", "10")),
        ema_slow=int(os.getenv("EMA_SLOW", "30")),
        rsi_period=int(os.getenv("RSI_PERIOD", "14")),
        rsi_buy=float(os.getenv("RSI_BUY", "30")),
        rsi_sell=float(os.getenv("RSI_SELL", "70")),
        macd_fast=int(os.getenv("MACD_FAST", "12")),
        macd_slow=int(os.getenv("MACD_SLOW", "26")),
        macd_signal=int(os.getenv("MACD_SIGNAL", "9")),
        bb_period=int(os.getenv("BB_PERIOD", "20")),
        bb_std=float(os.getenv("BB_STD", "2")),
        st_atr_period=int(os.getenv("ST_ATR_PERIOD", "10")),
        st_multiplier=float(os.getenv("ST_MULTIPLIER", "3")),
        adx_period=int(os.getenv("ADX_PERIOD", "14")),
        adx_threshold=float(os.getenv("ADX_THRESHOLD", "20")),
        stoch_k=int(os.getenv("STOCH_K", "14")),
        stoch_d=int(os.getenv("STOCH_D", "3")),
        stoch_overbought=float(os.getenv("STOCH_OVERBOUGHT", "80")),
        stoch_oversold=float(os.getenv("STOCH_OVERSOLD", "20")),
        fee_rate=float(os.getenv("FEE_RATE", "0")),
        slippage_bps=float(os.getenv("SLIPPAGE_BPS", "0")),
        stop_loss_pct=float(os.getenv("STOP_LOSS_PCT", "0")),
        take_profit_pct=float(os.getenv("TAKE_PROFIT_PCT", "0")),
        max_position_usd=float(os.getenv("MAX_POSITION_USD", "0")),
        dca_interval_bars=int(os.getenv("DCA_INTERVAL_BARS", "10")),
        grid_center=(float(os.getenv("GRID_CENTER")) if os.getenv("GRID_CENTER") else None),
        grid_step_pct=float(os.getenv("GRID_STEP_PCT", "1")),
    )

