import pandas as pd
import yfinance as yf
from ta.trend import EMAIndicator
from ta.volatility import AverageTrueRange

from engine.database import get_connection, init_db

# Liquid Nifty 50 blue-chips across sectors
NIFTY_WATCHLIST = [
    "RELIANCE.NS",
    "TCS.NS",
    "HDFCBANK.NS",
    "ICICIBANK.NS",
    "INFY.NS",
    "BHARTIARTL.NS",
    "LT.NS",
    "SUNPHARMA.NS",
    "M&M.NS",
    "TITAN.NS",
]


def fetch_and_store_candles(symbols: list[str] = NIFTY_WATCHLIST, period: str = "2y") -> int:
    """
    Downloads real daily NSE OHLCV candles via yfinance, computes EMA-20, EMA-50,
    and ATR-14, and upserts them into SQLite.
    """
    init_db()
    conn = get_connection()
    total_rows = 0

    for symbol in symbols:
        print(f"Fetching {period} daily data for {symbol}...")
        df = yf.download(symbol, period=period, interval="1d", auto_adjust=True, progress=False)
        if df.empty:
            print(f"  [WARN] No data returned for {symbol}")
            continue

        # Handle yfinance v1.x MultiIndex columns if present
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = df.dropna(subset=["Open", "High", "Low", "Close", "Volume"]).copy()
        df["ema_20"] = EMAIndicator(close=df["Close"], window=20).ema_indicator()
        df["ema_50"] = EMAIndicator(close=df["Close"], window=50).ema_indicator()
        df["atr_14"] = AverageTrueRange(
            high=df["High"], low=df["Low"], close=df["Close"], window=14
        ).average_true_range()

        # Drop warm-up rows where indicators are NaN
        df = df.dropna(subset=["ema_20", "ema_50", "atr_14"])

        records = [
            (
                symbol,
                idx.strftime("%Y-%m-%d"),
                round(float(row["Open"]), 2),
                round(float(row["High"]), 2),
                round(float(row["Low"]), 2),
                round(float(row["Close"]), 2),
                int(row["Volume"]),
                round(float(row["ema_20"]), 2),
                round(float(row["ema_50"]), 2),
            )
            for idx, row in df.iterrows()
        ]

        with conn:
            conn.executemany(
                """
                INSERT INTO candles (symbol, date, open, high, low, close, volume, ema_20, ema_50)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(symbol, date) DO UPDATE SET
                    open=excluded.open,
                    high=excluded.high,
                    low=excluded.low,
                    close=excluded.close,
                    volume=excluded.volume,
                    ema_20=excluded.ema_20,
                    ema_50=excluded.ema_50;
                """,
                records,
            )
        total_rows += len(records)
        print(f"  Stored {len(records)} candles for {symbol}")

    conn.close()
    return total_rows


if __name__ == "__main__":
    count = fetch_and_store_candles()
    print(f"\nDone! Total daily candles stored in SQLite: {count}")