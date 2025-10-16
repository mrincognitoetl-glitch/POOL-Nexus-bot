## POOL Nexus — out-of-the-box trading bot

### Start in 1 minute (recommended)
- Way A — double click:
  1) Run `run.bat` (double‑click).
  2) The script installs Python if needed, prepares environment and opens GUI.
- Way B — via PowerShell:
  1) Open PowerShell in the project folder and run:
  ```powershell
  ./install_and_run.ps1
  ```
  2) The graphical interface (GUI) will open.

In GUI press "Quick Start (mock)" — demo launch without keys. For exchanges — fill API fields on the right and click "Save API".

### Requirements
- None: installer will setup Python at first run. Internet connection is required for the first install.

### Manual install (optional)
```powershell
cd C:\POOL
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` if needed (parameters like `SYMBOL`, `TIMEFRAME`, `ORDER_SIZE_USD`, etc.). For paper mode API keys are not required.

### Run (paper)
```powershell
python -m bot.main --mode paper --exchange binance --symbol BTC/USDT --timeframe 1m --order-size-usd 50 --start-balance 1000
```

CLI parameters override values from `.env`.

### Run (mock offline)
```powershell
python -m bot.main --mode paper --exchange mock --symbol BTC/USDT --timeframe 1m --order-size-usd 50 --start-balance 1000 --interval-sec 10 --iterations 5
```

### Run (live — basic)
Note: enable trading permissions only (no withdrawals); set `LOG_FILE` for logs.
```powershell
python -m bot.main --mode live --exchange binance --symbol BTC/USDT --timeframe 1m --order-size-usd 50 --interval-sec 60 --iterations 3
```

### Run GUI directly
```powershell
python -m bot.gui.app
```

### Quick start (detailed)
1) Open GUI (via `run.bat` or `install_and_run.ps1`)
2) Click "Quick Start (mock)": instant demo without keys
3) Switch to exchange:
   - Enter API Key / Secret / (Password if required) on the right
   - Click "Save API" (keys stored in system keyring)
   - Set Mode to `live` and click Start

### API keys (secure storage)
- Set EXCHANGE and load keys via GUI (Load API) or save (Save API). Keys are encrypted by system keyring.
- Alternative: `.env` variables (less secure).

### Risk management
- Configure in `.env`: `STOP_LOSS_PCT`, `TAKE_PROFIT_PCT`, `MAX_POSITION_USD`.
- Paper mode enforces position cap; SL/TP expands as entry‑price tracking evolves.

### FAQ
- `run.bat` does nothing?
  - Right‑click → Run as administrator or run `install_and_run.ps1` in PowerShell.
- PowerShell blocks scripts?
  - Run: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force`
- GUI opened but no data?
  - Use `Quick Start (mock)` for demo. For exchanges check internet and `SYMBOL`/`EXCHANGE`.
- Order rejected?
  - Lower `Order USD`, check min lot/tick size and balance.

### Strategy parameters in .env
Supported: SMA/EMA/RSI/MACD/Bollinger/SuperTrend/ADX/Stochastic (see `env.example`).

### Implemented
- CCXT wrapper (OHLCV/ticker, live orders)
- Strategies SMA/EMA/RSI/MACD/Bollinger
- Paper broker and portfolio (fees/slippage)
- Loguru logging
  - console and file with rotation

### Next
- Backtest metrics (PnL, DD, Sharpe)
- Risk management (SL/TP)
- Results storage

