from __future__ import annotations

import threading
import queue
import tkinter as tk
from tkinter import ttk
from typing import Optional

import matplotlib
matplotlib.use("Agg")  # non-interactive backend for thread safety
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from loguru import logger

from ..config import load_settings, Settings
from ..logging import setup_logging
from ..exchange import ExchangeClient
from ..engine.paper import Portfolio, PaperBroker
from ..engine.live import LiveBroker
from .. import __version__

# Import run-once helpers from main to keep logic consistent
from ..main import run_paper_once, run_live_once
from ..secrets import save_api_credentials, load_api_credentials


class LogQueueHandler:
    def __init__(self) -> None:
        self._q: "queue.Queue[str]" = queue.Queue()

    def sink(self, message: str) -> None:
        try:
            self._q.put_nowait(message.rstrip("\n"))
        except Exception:
            pass

    def try_get(self) -> Optional[str]:
        try:
            return self._q.get_nowait()
        except queue.Empty:
            return None


class BotGUIApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"POOL Nexus v{__version__}")
        self.geometry("1200x800")

        self.settings: Settings = load_settings()
        self._running: bool = False
        self._iteration: int = 0

        self._client: Optional[ExchangeClient] = None
        self._portfolio: Optional[Portfolio] = None
        self._paper_broker: Optional[PaperBroker] = None
        self._live_broker: Optional[LiveBroker] = None

        self._log_handler = LogQueueHandler()

        self._build_ui()
        self._configure_logging()
        self._schedule_log_pump()

    # ---------------- UI ----------------
    def _build_ui(self) -> None:
        root = ttk.Panedwindow(self, orient=tk.VERTICAL)
        root.pack(fill=tk.BOTH, expand=True)

        # Controls frame
        controls = ttk.Frame(root)
        root.add(controls, weight=0)

        # Row 0
        self.mode_var = tk.StringVar(value=self.settings.mode)
        ttk.Label(controls, text="Mode:").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        ttk.Radiobutton(controls, text="paper", value="paper", variable=self.mode_var).grid(row=0, column=1, sticky="w")
        ttk.Radiobutton(controls, text="live", value="live", variable=self.mode_var).grid(row=0, column=2, sticky="w")
        ttk.Radiobutton(controls, text="backtest", value="backtest", variable=self.mode_var).grid(row=0, column=3, sticky="w")

        ttk.Label(controls, text="Exchange:").grid(row=0, column=4, sticky="e")
        self.exchange_var = tk.StringVar(value=self.settings.exchange)
        ttk.Entry(controls, textvariable=self.exchange_var, width=12).grid(row=0, column=5, sticky="w", padx=4)

        ttk.Label(controls, text="Symbol:").grid(row=0, column=6, sticky="e")
        self.symbol_var = tk.StringVar(value=self.settings.symbol)
        ttk.Entry(controls, textvariable=self.symbol_var, width=12).grid(row=0, column=7, sticky="w", padx=4)

        ttk.Label(controls, text="Timeframe:").grid(row=0, column=8, sticky="e")
        self.tf_var = tk.StringVar(value=self.settings.timeframe)
        ttk.Entry(controls, textvariable=self.tf_var, width=8).grid(row=0, column=9, sticky="w", padx=4)

        # Row 1
        ttk.Label(controls, text="Strategy:").grid(row=1, column=0, sticky="w", padx=4)
        self.strategy_var = tk.StringVar(value=self.settings.strategy)
        self.strategy_cb = ttk.Combobox(
            controls,
            textvariable=self.strategy_var,
            values=[
                "sma", "ema", "rsi", "macd", "bollinger",
                "supertrend", "adx", "stochastic",
            ],
            width=14,
            state="readonly",
        )
        self.strategy_cb.grid(row=1, column=1, sticky="w")

        ttk.Label(controls, text="Order USD:").grid(row=1, column=2, sticky="e")
        self.order_usd_var = tk.DoubleVar(value=self.settings.order_size_usd)
        ttk.Entry(controls, textvariable=self.order_usd_var, width=10).grid(row=1, column=3, sticky="w", padx=4)

        ttk.Label(controls, text="Start balance:").grid(row=1, column=4, sticky="e")
        self.start_balance_var = tk.DoubleVar(value=self.settings.start_balance)
        ttk.Entry(controls, textvariable=self.start_balance_var, width=10).grid(row=1, column=5, sticky="w", padx=4)

        ttk.Label(controls, text="Interval s:").grid(row=1, column=6, sticky="e")
        self.interval_var = tk.IntVar(value=self.settings.interval_sec)
        ttk.Entry(controls, textvariable=self.interval_var, width=6).grid(row=1, column=7, sticky="w", padx=4)

        ttk.Label(controls, text="Iterations:").grid(row=1, column=8, sticky="e")
        self.iterations_var = tk.IntVar(value=self.settings.iterations)
        ttk.Entry(controls, textvariable=self.iterations_var, width=6).grid(row=1, column=9, sticky="w", padx=4)

        # Row 2 (exec + logging)
        ttk.Label(controls, text="Fee rate:").grid(row=2, column=0, sticky="e")
        self.fee_var = tk.DoubleVar(value=self.settings.fee_rate)
        ttk.Entry(controls, textvariable=self.fee_var, width=8).grid(row=2, column=1, sticky="w", padx=4)

        ttk.Label(controls, text="Slippage bps:").grid(row=2, column=2, sticky="e")
        self.slip_var = tk.DoubleVar(value=self.settings.slippage_bps)
        ttk.Entry(controls, textvariable=self.slip_var, width=8).grid(row=2, column=3, sticky="w", padx=4)

        ttk.Label(controls, text="Log level:").grid(row=2, column=4, sticky="e")
        self.log_level_var = tk.StringVar(value=self.settings.log_level)
        self.log_level_cb = ttk.Combobox(controls, textvariable=self.log_level_var, values=["DEBUG","INFO","WARNING","ERROR"], width=10, state="readonly")
        self.log_level_cb.grid(row=2, column=5, sticky="w")

        # API buttons
        self.api_show_btn = ttk.Button(controls, text="Load API", command=self.on_load_api)
        self.api_show_btn.grid(row=2, column=6, sticky="w", padx=4)
        self.api_save_btn = ttk.Button(controls, text="Save API", command=self.on_save_api)
        self.api_save_btn.grid(row=2, column=7, sticky="w", padx=4)

        self.start_btn = ttk.Button(controls, text="Start", command=self.on_start)
        self.start_btn.grid(row=2, column=8, sticky="e", padx=4, pady=6)
        self.stop_btn = ttk.Button(controls, text="Stop", command=self.on_stop, state=tk.DISABLED)
        self.stop_btn.grid(row=2, column=9, sticky="w", padx=4, pady=6)

        # Quick Start (mock demo)
        self.quick_btn = ttk.Button(controls, text="Quick Start (mock)", command=self.on_quick_start)
        self.quick_btn.grid(row=2, column=10, sticky="w", padx=4, pady=6)

        for i in range(10):
            controls.columnconfigure(i, weight=1)

        # Plot + side panel
        middle = ttk.Panedwindow(root, orient=tk.HORIZONTAL)
        root.add(middle, weight=1)

        plot_frame = ttk.Frame(middle)
        middle.add(plot_frame, weight=3)
        side_frame = ttk.Frame(middle, width=280)
        middle.add(side_frame, weight=1)

        self.fig = Figure(figsize=(6, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.ax.set_title("Chart")
        self.ax.grid(True)
        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Side info
        ttk.Label(side_frame, text="Portfolio", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=8, pady=(8,0))
        self.cash_lbl = ttk.Label(side_frame, text="cash: -")
        self.cash_lbl.pack(anchor="w", padx=8)
        self.pos_lbl = ttk.Label(side_frame, text="position: -")
        self.pos_lbl.pack(anchor="w", padx=8)
        self.price_lbl = ttk.Label(side_frame, text="last price: -")
        self.price_lbl.pack(anchor="w", padx=8)

        # Order book
        ttk.Separator(side_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=6)
        ttk.Label(side_frame, text="Order Book", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=8)
        self.book_box = tk.Text(side_frame, height=10, state=tk.DISABLED)
        self.book_box.pack(fill=tk.X, padx=8, pady=(0,8))

        ttk.Separator(side_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=6)
        ttk.Label(side_frame, text="API credentials", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=8)
        ttk.Label(side_frame, text="API Key").pack(anchor="w", padx=8)
        self.api_key_var = tk.StringVar(value=self.settings.api_key or "")
        ttk.Entry(side_frame, textvariable=self.api_key_var, show="*", width=32).pack(anchor="w", padx=8)
        ttk.Label(side_frame, text="API Secret").pack(anchor="w", padx=8)
        self.api_secret_var = tk.StringVar(value=self.settings.api_secret or "")
        ttk.Entry(side_frame, textvariable=self.api_secret_var, show="*", width=32).pack(anchor="w", padx=8)
        ttk.Label(side_frame, text="API Password (opt) ").pack(anchor="w", padx=8)
        self.api_password_var = tk.StringVar(value=self.settings.api_password or "")
        ttk.Entry(side_frame, textvariable=self.api_password_var, show="*", width=32).pack(anchor="w", padx=8)

        # Logs
        logs_frame = ttk.Frame(root)
        root.add(logs_frame, weight=0)
        ttk.Label(logs_frame, text="Logs").pack(anchor="w")
        self.log_text = tk.Text(logs_frame, height=12, state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def _configure_logging(self) -> None:
        setup_logging(self.settings.log_level, self.settings.log_file, self.settings.log_rotation, self.settings.log_retention)
        logger.add(self._log_handler.sink, level=self.settings.log_level)

    # ---------------- Runtime ----------------
    def on_start(self) -> None:
        if self._running:
            return
        self._running = True
        self.start_btn.configure(state=tk.DISABLED)
        self.stop_btn.configure(state=tk.NORMAL)

        # Build settings snapshot from UI
        self.settings = self._collect_settings()
        self._iteration = 0

        # Build clients/brokers
        try:
            self._client = ExchangeClient(
                exchange_id=self.settings.exchange,
                api_key=self.settings.api_key,
                api_secret=self.settings.api_secret,
                api_password=self.settings.api_password,
            )
        except Exception as exc:
            logger.exception("Failed to init exchange: {exc}", exc=exc)
            self.on_stop()
            return

        if self.mode_var.get() == "paper":
            self._portfolio = Portfolio(base_currency=self.settings.base_currency, start_balance=self.settings.start_balance)
            self._paper_broker = PaperBroker(self._portfolio, fee_rate=self.settings.fee_rate, slippage_bps=self.settings.slippage_bps)
            self._tick_paper()
        elif self.mode_var.get() == "live":
            self._live_broker = LiveBroker(self._client, self.settings.symbol, fee_rate=self.settings.fee_rate, slippage_bps=self.settings.slippage_bps)
            self._tick_live()
        else:
            # Backtest in a worker thread to avoid UI freeze
            threading.Thread(target=self._run_backtest_worker, daemon=True).start()

    def on_stop(self) -> None:
        self._running = False
        self.start_btn.configure(state=tk.NORMAL)
        self.stop_btn.configure(state=tk.DISABLED)

    def _collect_settings(self) -> Settings:
        return Settings(
            exchange=self.exchange_var.get(),
            symbol=self.symbol_var.get(),
            timeframe=self.tf_var.get(),
            mode=self.mode_var.get(),
            api_key=(self.api_key_var.get().strip() or self.settings.api_key),
            api_secret=(self.api_secret_var.get().strip() or self.settings.api_secret),
            api_password=(self.api_password_var.get().strip() or self.settings.api_password),
            base_currency=self.settings.base_currency,
            start_balance=float(self.start_balance_var.get()),
            order_size_usd=float(self.order_usd_var.get()),
            log_level=self.log_level_var.get(),
            log_file=self.settings.log_file,
            log_rotation=self.settings.log_rotation,
            log_retention=self.settings.log_retention,
            interval_sec=int(self.interval_var.get()),
            iterations=int(self.iterations_var.get()),
            strategy=self.strategy_var.get(),
            fast_sma=self.settings.fast_sma,
            slow_sma=self.settings.slow_sma,
            ema_fast=self.settings.ema_fast,
            ema_slow=self.settings.ema_slow,
            rsi_period=self.settings.rsi_period,
            rsi_buy=self.settings.rsi_buy,
            rsi_sell=self.settings.rsi_sell,
            macd_fast=self.settings.macd_fast,
            macd_slow=self.settings.macd_slow,
            macd_signal=self.settings.macd_signal,
            bb_period=self.settings.bb_period,
            bb_std=self.settings.bb_std,
            st_atr_period=getattr(self.settings, "st_atr_period", 10),
            st_multiplier=getattr(self.settings, "st_multiplier", 3.0),
            adx_period=getattr(self.settings, "adx_period", 14),
            adx_threshold=getattr(self.settings, "adx_threshold", 20.0),
            stoch_k=getattr(self.settings, "stoch_k", 14),
            stoch_d=getattr(self.settings, "stoch_d", 3),
            stoch_overbought=getattr(self.settings, "stoch_overbought", 80.0),
            stoch_oversold=getattr(self.settings, "stoch_oversold", 20.0),
            fee_rate=self.fee_var.get(),
            slippage_bps=self.slip_var.get(),
        )

    def on_quick_start(self) -> None:
        # Minimal onboarding: mock exchange, paper mode, sane defaults
        self.mode_var.set("paper")
        self.exchange_var.set("mock")
        self.symbol_var.set("BTC/USDT")
        self.tf_var.set("1m")
        self.strategy_var.set("ema")
        self.order_usd_var.set(50.0)
        self.start_balance_var.set(1000.0)
        self.interval_var.set(10)
        self.iterations_var.set(5)
        self.on_start()

    # Scheduling
    def _tick_paper(self) -> None:
        if not self._running or self._client is None or self._portfolio is None or self._paper_broker is None:
            return
        try:
            run_paper_once(self.settings, self._client, self._portfolio, self._paper_broker)
            self._iteration += 1
            self._update_side_info()
            self._update_chart()
        except Exception as exc:
            logger.exception("paper tick failed: {exc}", exc=exc)
            self.on_stop()
            return
        if self.settings.iterations > 0 and self._iteration >= self.settings.iterations:
            self.on_stop()
            return
        self.after(max(1000, int(self.settings.interval_sec * 1000)), self._tick_paper)

    def _tick_live(self) -> None:
        if not self._running or self._client is None or self._live_broker is None:
            return
        try:
            run_live_once(self.settings, self._client, self._live_broker)
            self._iteration += 1
            self._update_side_info()
            self._update_chart()
        except Exception as exc:
            logger.exception("live tick failed: {exc}", exc=exc)
            self.on_stop()
            return
        if self.settings.iterations > 0 and self._iteration >= self.settings.iterations:
            self.on_stop()
            return
        self.after(max(1000, int(self.settings.interval_sec * 1000)), self._tick_live)

    def _run_backtest_worker(self) -> None:
        try:
            # Reuse backtest by running the function from main in a worker thread
            from ..main import run_backtest  # local import to avoid circulars at import-time
            run_backtest(self._collect_settings())
        finally:
            self.after(0, self.on_stop)

    # Rendering
    def _update_side_info(self) -> None:
        try:
            last = self._client.fetch_last_price(self.settings.symbol) if self._client else float('nan')
            self.price_lbl.config(text=f"last price: {last:.4f}")
        except Exception:
            self.price_lbl.config(text="last price: -")
        if self._portfolio is not None:
            pos = self._portfolio.get_position(self.settings.symbol)
            self.cash_lbl.config(text=f"cash: ${self._portfolio.cash_balance:.2f}")
            self.pos_lbl.config(text=f"position: {pos.quantity:.6f}")
        else:
            self.cash_lbl.config(text="cash: -")
            self.pos_lbl.config(text="position: -")

    def _update_chart(self) -> None:
        try:
            if not self._client:
                return
            candles = self._client.fetch_ohlcv(self.settings.symbol, self.settings.timeframe, limit=200)
            # simple candlestick drawing
            times = range(len(candles))
            self.ax.clear()
            self.ax.grid(True)
            self.ax.set_title(f"{self.settings.symbol} {self.settings.timeframe}")
            for i in range(len(candles)):
                row = candles.iloc[i]
                color = "green" if row["close"] >= row["open"] else "red"
                self.ax.plot([i, i], [row["low"], row["high"]], color=color, linewidth=1)
                self.ax.plot([i, i], [row["open"], row["close"]], color=color, linewidth=5)
            self.canvas.draw_idle()
        except Exception:
            pass
        # Update order book text
        try:
            if self._client:
                ob = self._client.fetch_order_book(self.settings.symbol, limit=10)
                bids = ob.get("bids", [])[:5]
                asks = ob.get("asks", [])[:5]
                lines = ["Bids:"] + [f"{p:.2f} x {q:.4f}" for p, q in bids] + ["", "Asks:"] + [f"{p:.2f} x {q:.4f}" for p, q in asks]
                self.book_box.configure(state=tk.NORMAL)
                self.book_box.delete("1.0", tk.END)
                self.book_box.insert(tk.END, "\n".join(lines))
                self.book_box.configure(state=tk.DISABLED)
        except Exception:
            pass

    # API handlers
    def on_load_api(self) -> None:
        try:
            key, secret, pwd = load_api_credentials(self.exchange_var.get())
            if key:
                self.api_key_var.set(key)
            if secret:
                self.api_secret_var.set(secret)
            if pwd:
                self.api_password_var.set(pwd)
            logger.info("API credentials loaded from keyring for {ex}", ex=self.exchange_var.get())
        except Exception as exc:
            logger.exception("Failed to load API from keyring: {exc}", exc=exc)

    def on_save_api(self) -> None:
        try:
            save_api_credentials(
                self.exchange_var.get(),
                self.api_key_var.get().strip(),
                self.api_secret_var.get().strip(),
                (self.api_password_var.get().strip() or None),
            )
            logger.info("API credentials saved to keyring for {ex}", ex=self.exchange_var.get())
        except Exception as exc:
            logger.exception("Failed to save API to keyring: {exc}", exc=exc)

    # Logs pump
    def _schedule_log_pump(self) -> None:
        msg = self._log_handler.try_get()
        while msg is not None:
            self._append_log(msg)
            msg = self._log_handler.try_get()
        self.after(200, self._schedule_log_pump)

    def _append_log(self, message: str) -> None:
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)


def main() -> None:
    app = BotGUIApp()
    app.mainloop()


if __name__ == "__main__":
    main()


