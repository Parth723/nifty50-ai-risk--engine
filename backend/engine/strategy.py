from __future__ import annotations

import pandas as pd

from engine.daily_logger import log_daily_event
from engine.database import get_connection, init_db
from engine.sandbox_broker import SandboxBroker
from engine.scoring import evaluate_setup

INITIAL_CAPITAL = 100_000.0
MAX_RISK_PCT = 0.01  # 1% fixed-fractional risk per trade
MAX_TRADES_PER_DAY = 1
MAX_CONSECUTIVE_LOSSES = 3
LOCKOUT_COOLDOWN_DAYS = 3  # Trading days before circuit breaker resets
ATR_STOP_MULTIPLIER = 1.5
RISK_REWARD_RATIO = 2.0


def load_candles_df() -> pd.DataFrame:
    """Loads Nifty 50 daily candles from SQLite and computes ATR-14 in memory."""
    conn = get_connection()
    df = pd.read_sql_query(
        """
        SELECT symbol, date, open, high, low, close, volume, ema_20, ema_50
        FROM candles
        ORDER BY symbol ASC, date ASC;
        """,
        conn,
    )
    conn.close()

    if df.empty:
        return df

    # Compute True Range & 14-day ATR per symbol
    prev_close = df.groupby("symbol")["close"].shift(1)
    tr1 = df["high"] - df["low"]
    tr2 = (df["high"] - prev_close).abs()
    tr3 = (df["low"] - prev_close).abs()
    df["true_range"] = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    df["atr_14"] = (
        df.groupby("symbol")["true_range"]
        .transform(lambda s: s.rolling(window=14, min_periods=14).mean())
    )
    df = df.drop(columns=["true_range"])

    return df.sort_values(["date", "symbol"]).reset_index(drop=True)


def reset_simulation_tables() -> None:
    """Clears prior simulation rows so strategy.py can be re-run idempotently."""
    conn = get_connection()
    with conn:
        conn.execute("DELETE FROM trades;")
        conn.execute("DELETE FROM daily_state;")
    conn.close()


def run_simulation() -> dict[str, float | int | bool]:
    """
    Runs a chronological Nifty 50 CNC paper-trading simulation using SandboxBroker:
    - Entry: Bullish pullback (close > ema_50, low <= ema_20, close >= ema_20)
    - Ranking: Scores all same-day candidates via engine.scoring.evaluate_setup()
      and picks the highest-ranked setup instead of alphabetical order.
    - Stop-Loss: entry_price - 1.5 * ATR(14)
    - Target 1: entry_price + 2.0 * (entry_price - stop_loss)
    - Equity: Daily mark-to-market equity (cash + open positions at close)
    - Circuit breaker: 3 consecutive losses -> 3-trading-day lockout with BLOCKED_SHADOW logging.
    """
    init_db()
    reset_simulation_tables()

    df = load_candles_df()
    if df.empty:
        raise RuntimeError(
            "No candles found in SQLite. Run `python -m providers.yfinance_loader` first."
        )

    broker = SandboxBroker(initial_capital=INITIAL_CAPITAL)
    all_dates = sorted(df["date"].unique())
    grouped_by_date = {dt: group for dt, group in df.groupby("date")}
    history_by_symbol = {
        sym: grp.sort_values("date").reset_index(drop=True)
        for sym, grp in df.groupby("symbol")
    }

    consecutive_losses = 0
    locked_out = False
    lockout_days_remaining = 0
    open_trades: list[dict] = []
    latest_close: dict[str, float] = {}
    closed_trades_count = 0
    winning_trades_count = 0
    total_net_pnl = 0.0
    total_fees_paid = 0.0
    blocked_shadow_signals = 0

    conn = get_connection()

    for current_date in all_dates:
        day_rows = grouped_by_date[current_date]
        day_map = {row["symbol"]: row for _, row in day_rows.iterrows()}

        # Track latest close per symbol for mark-to-market equity valuation
        for sym, row in day_map.items():
            latest_close[str(sym)] = float(row["close"])

        # ------------------------------------------------------------------
        # 0. Advance Circuit-Breaker Cooldown (if active)
        # ------------------------------------------------------------------
        if locked_out:
            lockout_days_remaining -= 1
            if lockout_days_remaining <= 0:
                locked_out = False
                consecutive_losses = 0
                lockout_days_remaining = 0
                log_daily_event(
                    current_date,
                    "LOCKOUT_RELEASED",
                    {"reason": f"Completed {LOCKOUT_COOLDOWN_DAYS}-day cooldown"},
                )

        # ------------------------------------------------------------------
        # 1. Manage Open Positions (Conservative Stop-Before-Target Check)
        # ------------------------------------------------------------------
        still_open: list[dict] = []
        for trade in open_trades:
            symbol = trade["symbol"]
            row = day_map.get(symbol)
            if row is None:
                still_open.append(trade)
                continue

            low = float(row["low"])
            high = float(row["high"])
            stop_loss = float(trade["stop_loss"])
            target_price = float(trade["target_price"])

            trigger_price: float | None = None
            exit_reason: str | None = None

            if low <= stop_loss:
                trigger_price = stop_loss
                exit_reason = "STOP_LOSS"
            elif high >= target_price:
                trigger_price = target_price
                exit_reason = "TARGET"

            if trigger_price is not None and exit_reason is not None:
                qty = int(trade["quantity"])
                entry_price = float(trade["entry_price"])
                entry_fees = float(trade["fees_paid"])

                filled_exit, net_pnl = broker.execute_sell(
                    entry_price=entry_price,
                    exit_price=trigger_price,
                    quantity=qty,
                )

                buy_value = entry_price * qty
                sell_value = filled_exit * qty
                round_trip_fees = broker.compute_delivery_charges(
                    buy_value=buy_value, sell_value=sell_value
                )
                sell_side_fees = round(round_trip_fees - entry_fees, 2)

                total_net_pnl += net_pnl
                total_fees_paid += sell_side_fees
                closed_trades_count += 1

                if net_pnl > 0:
                    winning_trades_count += 1
                    consecutive_losses = 0
                else:
                    consecutive_losses += 1
                    if consecutive_losses >= MAX_CONSECUTIVE_LOSSES and not locked_out:
                        locked_out = True
                        lockout_days_remaining = LOCKOUT_COOLDOWN_DAYS

                with conn:
                    conn.execute(
                        """
                        UPDATE trades
                        SET exit_date = ?, exit_price = ?, fees_paid = ?, net_pnl = ?, status = 'CLOSED'
                        WHERE id = ?;
                        """,
                        (
                            current_date,
                            round(filled_exit, 2),
                            round(round_trip_fees, 2),
                            round(net_pnl, 2),
                            trade["id"],
                        ),
                    )

                log_daily_event(
                    current_date,
                    "POSITION_EXIT",
                    {
                        "symbol": symbol,
                        "exit_price": round(float(filled_exit), 2),
                        "exit_reason": exit_reason,
                        "net_pnl": round(float(net_pnl), 2),
                        "fees_paid": round(float(sell_side_fees), 2),
                        "consecutive_losses": int(consecutive_losses),
                    },
                )
            else:
                still_open.append(trade)

        open_trades = still_open

        # ------------------------------------------------------------------
        # 2. Collect, Score, and Rank Same-Day Pullback Candidates
        # ------------------------------------------------------------------
        candidates: list[dict] = []
        open_symbols = {t["symbol"] for t in open_trades}

        for _, row in day_rows.iterrows():
            if pd.isna(row["ema_20"]) or pd.isna(row["ema_50"]) or pd.isna(row["atr_14"]):
                continue

            symbol = str(row["symbol"])
            if symbol in open_symbols:
                continue

            close = float(row["close"])
            low = float(row["low"])
            ema_20 = float(row["ema_20"])
            ema_50 = float(row["ema_50"])
            atr_14 = float(row["atr_14"])

            if atr_14 <= 0:
                continue

            is_setup = (close > ema_50) and (low <= ema_20) and (close >= ema_20)
            if not is_setup:
                continue

            entry_price = close
            stop_loss = entry_price - (ATR_STOP_MULTIPLIER * atr_14)
            risk_per_share = entry_price - stop_loss
            if risk_per_share <= 0:
                continue

            target_price = entry_price + (RISK_REWARD_RATIO * risk_per_share)

            # Strictly slice history up to current_date (zero look-ahead bias)
            sym_hist = history_by_symbol[symbol]
            hist_slice = sym_hist[sym_hist["date"] <= current_date]
            evaluation = evaluate_setup(
                hist_slice,
                entry_price=entry_price,
                stop_loss=stop_loss,
                min_rr=RISK_REWARD_RATIO,
            )

            candidates.append(
                {
                    "symbol": symbol,
                    "entry_price": entry_price,
                    "stop_loss": stop_loss,
                    "target_price": target_price,
                    "evaluation": evaluation,
                }
            )

        # Rank strongest setup first instead of alphabetical symbol order
        candidates.sort(
            key=lambda c: (
                -c["evaluation"].score,
                -c["evaluation"].gates_passed,
                c["symbol"],
            )
        )

        # ------------------------------------------------------------------
        # 3. Execute Best-Ranked Candidate & Shadow-Log Blocked Setups
        # ------------------------------------------------------------------
        trades_opened_today = 0

        for cand in candidates:
            symbol = cand["symbol"]
            entry_price = cand["entry_price"]
            stop_loss = cand["stop_loss"]
            target_price = cand["target_price"]
            ev = cand["evaluation"]

            block_reason: str | None = None
            if locked_out:
                block_reason = "3_LOSS_LOCKOUT"
            elif trades_opened_today >= MAX_TRADES_PER_DAY:
                block_reason = "DAILY_CAP_REACHED"

            if block_reason is not None:
                blocked_shadow_signals += 1
                with conn:
                    conn.execute(
                        """
                        INSERT INTO trades (
                            symbol, signal_date, entry_price, stop_loss, target_price,
                            quantity, fees_paid, net_pnl, status, block_reason,
                            setup_score, gates_passed, candle_pattern, target_2
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'BLOCKED_SHADOW', ?, ?, ?, ?, ?);
                        """,
                        (
                            symbol,
                            current_date,
                            round(entry_price, 2),
                            round(stop_loss, 2),
                            round(target_price, 2),
                            0,
                            0.0,
                            0.0,
                            block_reason,
                            ev.score,
                            ev.gates_passed,
                            ev.candle_signal.pattern,
                            ev.target_2,
                        ),
                    )

                log_daily_event(
                    current_date,
                    "TRADE_BLOCKED_SHADOW",
                    {
                        "symbol": symbol,
                        "entry_price": round(float(entry_price), 2),
                        "stop_loss": round(float(stop_loss), 2),
                        "target_price": round(float(target_price), 2),
                        "block_reason": block_reason,
                        "setup_score": ev.score,
                        "gates_passed": ev.gates_passed,
                        "candle_pattern": ev.candle_signal.pattern,
                    },
                )
                continue

            qty = broker.calculate_position_size(
                capital=broker.cash,
                entry_price=entry_price,
                stop_loss=stop_loss,
                risk_pct=MAX_RISK_PCT,
            )
            if qty <= 0:
                continue

            try:
                fill = broker.execute_buy(limit_price=entry_price, quantity=qty)
            except ValueError:
                continue

            total_fees_paid += fill.fees
            trades_opened_today += 1

            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO trades (
                        symbol, signal_date, entry_price, stop_loss, target_price,
                        quantity, fees_paid, net_pnl, status,
                        setup_score, gates_passed, candle_pattern, target_2
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'OPEN', ?, ?, ?, ?);
                    """,
                    (
                        symbol,
                        current_date,
                        round(fill.filled_price, 2),
                        round(stop_loss, 2),
                        round(target_price, 2),
                        int(fill.quantity),
                        round(fill.fees, 2),
                        0.0,
                        ev.score,
                        ev.gates_passed,
                        ev.candle_signal.pattern,
                        ev.target_2,
                    ),
                )
                trade_id = cursor.lastrowid

            open_trades.append(
                {
                    "id": trade_id,
                    "symbol": symbol,
                    "entry_price": fill.filled_price,
                    "stop_loss": stop_loss,
                    "target_price": target_price,
                    "quantity": fill.quantity,
                    "fees_paid": fill.fees,
                }
            )

            log_daily_event(
                current_date,
                "ORDER_EXECUTED",
                {
                    "symbol": symbol,
                    "entry_price": round(float(fill.filled_price), 2),
                    "stop_loss": round(float(stop_loss), 2),
                    "target_price": round(float(target_price), 2),
                    "quantity": int(fill.quantity),
                    "fees_paid": round(float(fill.fees), 2),
                    "setup_score": ev.score,
                    "gates_passed": ev.gates_passed,
                    "candle_pattern": ev.candle_signal.pattern,
                },
            )

        # ------------------------------------------------------------------
        # 4. Persist Mark-to-Market Equity & End-of-Day Account State
        # ------------------------------------------------------------------
        open_market_value = sum(
            int(t["quantity"]) * latest_close.get(t["symbol"], float(t["entry_price"]))
            for t in open_trades
        )
        total_equity = broker.cash + open_market_value

        with conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO daily_state (
                    date, capital, cash, consecutive_losses, is_locked_out, trades_taken_today
                ) VALUES (?, ?, ?, ?, ?, ?);
                """,
                (
                    current_date,
                    round(total_equity, 2),
                    round(broker.cash, 2),
                    int(consecutive_losses),
                    int(locked_out),
                    int(trades_opened_today),
                ),
            )

        log_daily_event(
            current_date,
            "EOD_SUMMARY",
            {
                "equity": round(float(total_equity), 2),
                "cash": round(float(broker.cash), 2),
                "open_positions": len(open_trades),
                "consecutive_losses": int(consecutive_losses),
                "locked_out": bool(locked_out),
            },
        )

    conn.close()

    open_market_value = sum(
        int(t["quantity"]) * latest_close.get(t["symbol"], float(t["entry_price"]))
        for t in open_trades
    )
    final_equity = broker.cash + open_market_value

    win_rate_pct = (
        round((winning_trades_count / closed_trades_count) * 100, 1)
        if closed_trades_count > 0
        else 0.0
    )

    return {
        "initial_capital": round(INITIAL_CAPITAL, 2),
        "final_cash": round(final_equity, 2),
        "closed_trades": closed_trades_count,
        "win_rate_pct": win_rate_pct,
        "total_net_pnl": round(total_net_pnl, 2),
        "total_fees_paid": round(total_fees_paid, 2),
        "blocked_shadow_signals": blocked_shadow_signals,
        "locked_out_at_end": locked_out,
    }


if __name__ == "__main__":
    summary = run_simulation()
    print("\n=== Nifty 50 2-Year Paper Simulation Summary ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")
