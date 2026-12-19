from __future__ import annotations

import pandas as pd

from engine.daily_logger import log_daily_event
from engine.database import get_connection, init_db
from engine.sandbox_broker import SandboxBroker

INITIAL_CAPITAL = 500_000.0
MAX_RISK_PCT = 0.01  # 1% fixed-fractional risk per trade
MAX_TRADES_PER_DAY = 1
MAX_CONSECUTIVE_LOSSES = 3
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
    Runs a chronological 2-year Nifty 50 CNC paper-trading simulation using SandboxBroker:
    - Entry: Bullish pullback (close > ema_50, low <= ema_20, close >= ema_20)
    - Stop-Loss: entry_price - 1.5 * ATR(14)
    - Target: entry_price + 2.0 * (entry_price - stop_loss)
    - Guardrails: max 1 trade/day, conservative stop-before-target check,
      3-consecutive-loss circuit breaker with BLOCKED_SHADOW logging.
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

    consecutive_losses = 0
    locked_out = False
    open_trades: list[dict] = []
    closed_trades_count = 0
    winning_trades_count = 0
    total_net_pnl = 0.0
    total_fees_paid = 0.0
    blocked_shadow_signals = 0

    conn = get_connection()

    for current_date in all_dates:
        day_rows = grouped_by_date[current_date]
        day_map = {row["symbol"]: row for _, row in day_rows.iterrows()}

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
                    if consecutive_losses >= MAX_CONSECUTIVE_LOSSES:
                        locked_out = True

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
        # 2. Scan for New 20-EMA / 50-EMA Pullback Setups
        # ------------------------------------------------------------------
        trades_opened_today = 0

        for _, row in day_rows.iterrows():
            if pd.isna(row["ema_20"]) or pd.isna(row["ema_50"]) or pd.isna(row["atr_14"]):
                continue

            symbol = str(row["symbol"])
            close = float(row["close"])
            low = float(row["low"])
            ema_20 = float(row["ema_20"])
            ema_50 = float(row["ema_50"])
            atr_14 = float(row["atr_14"])

            if atr_14 <= 0:
                continue

            # Pullback entry condition in an established uptrend
            is_setup = (close > ema_50) and (low <= ema_20) and (close >= ema_20)
            if not is_setup:
                continue

            # Skip if already holding this symbol
            if any(t["symbol"] == symbol for t in open_trades):
                continue

            entry_price = close
            stop_loss = entry_price - (ATR_STOP_MULTIPLIER * atr_14)
            risk_per_share = entry_price - stop_loss
            if risk_per_share <= 0:
                continue

            target_price = entry_price + (RISK_REWARD_RATIO * risk_per_share)

            # Check hard guardrails (circuit breaker / daily trade cap)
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
                            quantity, fees_paid, net_pnl, status, block_reason
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'BLOCKED_SHADOW', ?);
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
                    },
                )
                continue

            # Calculate 1% fixed-fractional CNC position size via SandboxBroker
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
                        quantity, fees_paid, net_pnl, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'OPEN');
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
                },
            )

        # ------------------------------------------------------------------
        # 3. Persist End-of-Day Account State & Daily JSONL Summary
        # ------------------------------------------------------------------
        with conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO daily_state (
                    date, capital, consecutive_losses, is_locked_out, trades_taken_today
                ) VALUES (?, ?, ?, ?, ?);
                """,
                (
                    current_date,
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
                "cash": round(float(broker.cash), 2),
                "open_positions": len(open_trades),
                "consecutive_losses": int(consecutive_losses),
                "locked_out": bool(locked_out),
            },
        )

    conn.close()

    win_rate_pct = (
        round((winning_trades_count / closed_trades_count) * 100, 1)
        if closed_trades_count > 0
        else 0.0
    )

    return {
        "initial_capital": round(INITIAL_CAPITAL, 2),
        "final_cash": round(broker.cash, 2),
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