import pandas as pd

from engine.database import get_connection, init_db
from engine.sandbox_broker import SandboxBroker


def run_backtest_simulation(initial_capital: float = 500_000.0) -> dict:
    """
    Runs a chronological Daily 20-EMA Pullback simulation across stored Nifty 50 candles,
    enforcing 1 trade/day, 1% risk sizing, 2.0R target, and a 3-loss circuit breaker.
    """
    init_db()
    conn = get_connection()
    broker = SandboxBroker(initial_capital=initial_capital)

    # Clear prior simulation runs for clean repeatability
    with conn:
        conn.execute("DELETE FROM trades;")
        conn.execute("DELETE FROM daily_state;")

    candles_df = pd.read_sql_query("SELECT * FROM candles ORDER BY date ASC, symbol ASC", conn)
    if candles_df.empty:
        raise RuntimeError("No candles found in DB. Run providers/yfinance_loader.py first.")

    # Compute rolling 14-day High-Low range proxy for stop distance per symbol
    candles_df["range_14"] = (
        (candles_df["high"] - candles_df["low"])
        .groupby(candles_df["symbol"])
        .transform(lambda s: s.rolling(14, min_periods=5).mean())
    ).fillna(candles_df["close"] * 0.02)

    all_dates = sorted(candles_df["date"].unique())
    open_positions: dict[str, dict] = {}
    consecutive_losses = 0
    is_locked_out = False

    for current_date in all_dates:
        day_rows = candles_df[candles_df["date"] == current_date]
        trades_taken_today = 0

        # 1. Check exits on any open CNC delivery positions first
        for _, row in day_rows.iterrows():
            sym = row["symbol"]
            if sym not in open_positions:
                continue

            pos = open_positions[sym]
            exit_price = None

            # Conservative check: stop-loss checked before target on same candle
            if row["low"] <= pos["stop_loss"]:
                exit_price = pos["stop_loss"]
            elif row["high"] >= pos["target_price"]:
                exit_price = pos["target_price"]

            if exit_price is not None:
                filled_exit, net_pnl = broker.execute_sell(
                    entry_price=pos["entry_price"],
                    exit_price=exit_price,
                    quantity=pos["quantity"],
                )
                total_fees = broker.compute_delivery_charges(
                    buy_value=pos["entry_price"] * pos["quantity"],
                    sell_value=filled_exit * pos["quantity"],
                )
                with conn:
                    conn.execute(
                        """
                        UPDATE trades
                        SET exit_date = ?, exit_price = ?, fees_paid = ?, net_pnl = ?, status = 'CLOSED'
                        WHERE id = ?;
                        """,
                        (current_date, filled_exit, total_fees, net_pnl, pos["trade_id"]),
                    )

                if net_pnl < 0:
                    consecutive_losses += 1
                    if consecutive_losses >= 3:
                        is_locked_out = True
                else:
                    consecutive_losses = 0

                del open_positions[sym]

        # 2. Scan for new Daily 20-EMA Pullback entries at market close
        for _, row in day_rows.iterrows():
            sym = row["symbol"]
            if sym in open_positions:
                continue

            # Uptrend + pullback near 20-EMA + bullish close recovery
            in_uptrend = row["close"] > row["ema_20"] and row["ema_20"] > row["ema_50"]
            touched_ema20 = row["low"] <= row["ema_20"] * 1.005
            bullish_candle = row["close"] > row["open"]

            if not (in_uptrend and touched_ema20 and bullish_candle):
                continue

            entry_est = float(row["close"])
            stop_loss = round(entry_est - (1.5 * float(row["range_14"])), 2)
            risk_per_share = entry_est - stop_loss
            if risk_per_share <= 0:
                continue
            target_price = round(entry_est + (2.0 * risk_per_share), 2)

            # Check Risk Guardrails -> log BLOCKED_SHADOW if triggered
            block_reason = None
            if is_locked_out:
                block_reason = f"CIRCUIT_BREAKER_ACTIVE ({consecutive_losses} consecutive losses)"
            elif trades_taken_today >= 1:
                block_reason = "MAX_1_TRADE_PER_DAY_LIMIT"

            if block_reason:
                with conn:
                    conn.execute(
                        """
                        INSERT INTO trades (
                            symbol, signal_date, entry_price, stop_loss, target_price,
                            quantity, status, block_reason
                        ) VALUES (?, ?, ?, ?, ?, 0, 'BLOCKED_SHADOW', ?);
                        """,
                        (sym, current_date, entry_est, stop_loss, target_price, block_reason),
                    )
                continue

            # Size position at 1% max capital risk and execute in SandboxBroker
            total_equity = broker.cash + sum(
                p["entry_price"] * p["quantity"] for p in open_positions.values()
            )
            qty = broker.calculate_position_size(
                capital=total_equity, entry_price=entry_est, stop_loss=stop_loss, risk_pct=0.01
            )
            if qty <= 0:
                continue

            fill = broker.execute_buy(limit_price=entry_est, quantity=qty)
            with conn:
                cur = conn.execute(
                    """
                    INSERT INTO trades (
                        symbol, signal_date, entry_price, stop_loss, target_price,
                        quantity, fees_paid, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'OPEN');
                    """,
                    (sym, current_date, fill.filled_price, stop_loss, target_price, qty, fill.fees),
                )
                open_positions[sym] = {
                    "trade_id": cur.lastrowid,
                    "entry_price": fill.filled_price,
                    "stop_loss": stop_loss,
                    "target_price": target_price,
                    "quantity": qty,
                }
            trades_taken_today += 1

        # 3. Record end-of-day account state
        eod_equity = round(
            broker.cash + sum(p["entry_price"] * p["quantity"] for p in open_positions.values()), 2
        )
        with conn:
            conn.execute(
                """
                INSERT INTO daily_state (date, capital, consecutive_losses, is_locked_out, trades_taken_today)
                VALUES (?, ?, ?, ?, ?);
                """,
                (current_date, eod_equity, consecutive_losses, int(is_locked_out), trades_taken_today),
            )

    # Summarize results
    stats = conn.execute("""
        SELECT
            COUNT(*) FILTER (WHERE status = 'CLOSED') AS closed_trades,
            COUNT(*) FILTER (WHERE status = 'CLOSED' AND net_pnl > 0) AS wins,
            COUNT(*) FILTER (WHERE status = 'BLOCKED_SHADOW') AS blocked_signals,
            COALESCE(SUM(net_pnl) FILTER (WHERE status = 'CLOSED'), 0) AS total_net_pnl,
            COALESCE(SUM(fees_paid), 0) AS total_fees
        FROM trades;
    """).fetchone()

    conn.close()
    closed = stats["closed_trades"] or 0
    win_rate = round((stats["wins"] / closed) * 100, 1) if closed else 0.0

    return {
        "initial_capital": initial_capital,
        "final_cash": round(broker.cash, 2),
        "closed_trades": closed,
        "win_rate_pct": win_rate,
        "total_net_pnl": round(stats["total_net_pnl"], 2),
        "total_fees_paid": round(stats["total_fees"], 2),
        "blocked_shadow_signals": stats["blocked_signals"],
        "locked_out_at_end": is_locked_out,
    }


if __name__ == "__main__":
    summary = run_backtest_simulation()
    print("\n=== Nifty 50 2-Year Paper Simulation Summary ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")