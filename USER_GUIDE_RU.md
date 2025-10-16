## User Guide (Windows, PowerShell)

### Installation (for beginners)
Recommended one‑click launch:
1. Double‑click `run.bat` (or run `./install_and_run.ps1`).
2. The script will install Python if needed, set up the environment and start the GUI.

### Configuration
- For demo, no setup is required: use the "Quick Start (mock)" button in GUI.
- For live, enter API keys on the right in GUI and click "Save API". Keys are stored in system keyring (secure).
- Optionally use `.env` (not recommended for production as it is a plain text file).

Example:
```env
EXCHANGE=binance
SYMBOL=BTC/USDT
TIMEFRAME=1m
MODE=paper
API_KEY=
API_SECRET=
API_PASSWORD=
BASE_CURRENCY=USDT
START_BALANCE=1000
ORDER_SIZE_USD=50
LOG_LEVEL=INFO
LOG_FILE=C:\\POOL\\bot.log
LOG_ROTATION=10 MB
LOG_RETENTION=7 days
INTERVAL_SEC=60
ITERATIONS=1
FAST_SMA=10
SLOW_SMA=30
EMA_FAST=10
EMA_SLOW=30
RSI_PERIOD=14
RSI_BUY=30
RSI_SELL=70
MACD_FAST=12
MACD_SLOW=26
MACD_SIGNAL=9
BB_PERIOD=20
BB_STD=2
ST_ATR_PERIOD=10
ST_MULTIPLIER=3
ADX_PERIOD=14
ADX_THRESHOLD=20
STOCH_K=14
STOCH_D=3
STOCH_OVERBOUGHT=80
STOCH_OVERSOLD=20
FEE_RATE=0.0004
SLIPPAGE_BPS=2
```

### Launch from GUI
- Demo (mock): "Quick Start (mock)" — everything is configured automatically.
- Paper (exchange):
```powershell
python -m bot.main --mode paper --exchange binance --symbol BTC/USDT --timeframe 1m --order-size-usd 50 --start-balance 1000 --interval-sec 60 --iterations 3
```
- Paper (offline, mock — no exchange account):
```powershell
python -m bot.main --mode paper --exchange mock --symbol BTC/USDT --timeframe 1m --order-size-usd 50 --start-balance 1000 --interval-sec 10 --iterations 5
```
 - Live (basic, market orders):
```powershell
python -m bot.main --mode live --exchange binance --symbol BTC/USDT --timeframe 1m --order-size-usd 50 --interval-sec 60 --iterations 3
```
- Backtest (placeholder):
```powershell
python -m bot.main --mode backtest --exchange binance --symbol BTC/USDT --timeframe 1m
```

### Graphical interface (GUI)
```powershell
python -m bot.gui.app
```

### Quick start (out of the box)
```powershell
./install_and_run.ps1
```
The script installs Python if needed, creates .venv, installs dependencies, prepares .env and launches GUI. In GUI press "Quick Start (mock)" for instant demo without keys.

### API keys and security
- We recommend storing keys in system keyring. GUI has Load API / Save API for selected exchange (`EXCHANGE`).
- For tests you can leave keys empty and use `EXCHANGE=mock`.

### Risk management
- Configure via `.env`: `STOP_LOSS_PCT`, `TAKE_PROFIT_PCT`, `MAX_POSITION_USD`.
- Paper applies position cap; SL/TP evolves based on average entry tracking.

### API keys security
- Use keyring via GUI (Save API/Load API). Do not store keys in plain text.
- Enable trading‑only permissions (no withdrawals), use IP whitelist.

### Troubleshooting
- `run.bat` does nothing — run as Administrator or execute `./install_and_run.ps1` in PowerShell.
- PowerShell blocks scripts: run in current session
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
```
- No data in GUI — for demo use Quick Start (mock). For exchanges check internet and correct symbol/exchange.
- Order rejected — decrease `Order USD`, check min lot/tick size and your balance.

### Implemented now
- ccxt wrapper, loading/generating OHLCV (mock)
- Simple SMA crossover (10/30, configurable)
- Paper broker (paper trading)
- Interval loop
- Logging

### Roadmap
- Full live mode (orders via exchange)
- Backtesting and reports
- Scheduling (Task Scheduler)
 










  

  