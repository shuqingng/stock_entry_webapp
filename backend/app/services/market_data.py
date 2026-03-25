from __future__ import annotations

import pandas as pd
import yfinance as yf


def fetch_ohlcv(ticker: str, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
    data = yf.download(
        tickers=ticker,
        period=period,
        interval=interval,
        auto_adjust=False,
        progress=False,
        threads=False,
    )
    if data.empty:
        raise ValueError(f"No market data found for ticker '{ticker}'.")
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = [col[0] for col in data.columns]

    renamed = data.rename(
        columns={
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Adj Close": "adj_close",
            "Volume": "volume",
        }
    )
    return renamed.dropna().copy()


def to_weekly(df: pd.DataFrame) -> pd.DataFrame:
    weekly = pd.DataFrame()
    weekly["open"] = df["open"].resample("W").first()
    weekly["high"] = df["high"].resample("W").max()
    weekly["low"] = df["low"].resample("W").min()
    weekly["close"] = df["close"].resample("W").last()
    weekly["volume"] = df["volume"].resample("W").sum()
    return weekly.dropna().copy()
