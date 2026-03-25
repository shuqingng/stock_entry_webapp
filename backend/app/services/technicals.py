from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class TechnicalResult:
    indicators: dict
    trendlines: list[dict]
    fvg_zones: list[dict]
    candlestick_signals: list[dict]


def ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    up = delta.clip(lower=0.0)
    down = -1 * delta.clip(upper=0.0)
    avg_gain = up.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = down.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / (avg_loss.replace(0, np.nan))
    return 100 - (100 / (1 + rs))


def macd(series: pd.Series) -> tuple[pd.Series, pd.Series]:
    fast = ema(series, 12)
    slow = ema(series, 26)
    line = fast - slow
    signal = ema(line, 9)
    return line, signal


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift()).abs()
    low_close = (df["low"] - df["close"].shift()).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return tr.rolling(period).mean()


def detect_candlestick_signals(df: pd.DataFrame) -> list[dict]:
    signals: list[dict] = []
    if len(df) < 3:
        return signals

    latest = df.iloc[-1]
    prev = df.iloc[-2]
    body = abs(latest["close"] - latest["open"])
    candle_range = max(latest["high"] - latest["low"], 1e-6)
    lower_shadow = min(latest["open"], latest["close"]) - latest["low"]
    upper_shadow = latest["high"] - max(latest["open"], latest["close"])

    if body / candle_range < 0.15:
        signals.append({"name": "Doji", "bias": "neutral"})

    if lower_shadow > 2 * body and upper_shadow < body:
        signals.append({"name": "Hammer", "bias": "bullish"})

    if upper_shadow > 2 * body and lower_shadow < body:
        signals.append({"name": "Shooting Star", "bias": "bearish"})

    if (
        latest["close"] > latest["open"]
        and prev["close"] < prev["open"]
        and latest["close"] > prev["open"]
        and latest["open"] < prev["close"]
    ):
        signals.append({"name": "Bullish Engulfing", "bias": "bullish"})

    if (
        latest["close"] < latest["open"]
        and prev["close"] > prev["open"]
        and latest["open"] > prev["close"]
        and latest["close"] < prev["open"]
    ):
        signals.append({"name": "Bearish Engulfing", "bias": "bearish"})

    return signals


def detect_fvg(df: pd.DataFrame, lookback: int = 120) -> list[dict]:
    subset = df.tail(lookback).copy()
    zones: list[dict] = []
    for i in range(2, len(subset)):
        c0 = subset.iloc[i - 2]
        c2 = subset.iloc[i]
        date = subset.index[i]

        if c0["high"] < c2["low"]:
            zones.append(
                {
                    "type": "bullish",
                    "top": float(c2["low"]),
                    "bottom": float(c0["high"]),
                    "date": str(date.date()),
                }
            )
        if c0["low"] > c2["high"]:
            zones.append(
                {
                    "type": "bearish",
                    "top": float(c0["low"]),
                    "bottom": float(c2["high"]),
                    "date": str(date.date()),
                }
            )
    return zones[-12:]


def trendlines_from_swings(df: pd.DataFrame, window: int = 5) -> list[dict]:
    highs = df["high"]
    lows = df["low"]
    high_points = []
    low_points = []

    for i in range(window, len(df) - window):
        if highs.iloc[i] == highs.iloc[i - window : i + window + 1].max():
            high_points.append((i, highs.iloc[i]))
        if lows.iloc[i] == lows.iloc[i - window : i + window + 1].min():
            low_points.append((i, lows.iloc[i]))

    lines: list[dict] = []
    for label, points in [("resistance", high_points), ("support", low_points)]:
        if len(points) >= 2:
            x = np.array([p[0] for p in points], dtype=float)
            y = np.array([p[1] for p in points], dtype=float)
            slope, intercept = np.polyfit(x, y, 1)
            start_x = max(0, len(df) - 90)
            end_x = len(df) - 1
            lines.append(
                {
                    "name": label,
                    "x0": str(df.index[start_x].date()),
                    "x1": str(df.index[end_x].date()),
                    "y0": float(slope * start_x + intercept),
                    "y1": float(slope * end_x + intercept),
                    "slope": float(slope),
                }
            )
    return lines


def compute_technicals(df: pd.DataFrame) -> TechnicalResult:
    close = df["close"]
    volume = df["volume"]
    ema20 = ema(close, 20)
    ema50 = ema(close, 50)
    rsi14 = rsi(close, 14)
    macd_line, macd_signal = macd(close)
    atr14 = atr(df, 14)

    indicators = {
        "close": float(close.iloc[-1]),
        "ema20": float(ema20.iloc[-1]),
        "ema50": float(ema50.iloc[-1]),
        "rsi14": float(rsi14.iloc[-1]) if not np.isnan(rsi14.iloc[-1]) else 50.0,
        "macd": float(macd_line.iloc[-1]),
        "macd_signal": float(macd_signal.iloc[-1]),
        "atr14": float(atr14.iloc[-1]) if not np.isnan(atr14.iloc[-1]) else 0.0,
        "volume_latest": float(volume.iloc[-1]),
        "volume_avg20": float(volume.tail(20).mean()),
    }

    return TechnicalResult(
        indicators=indicators,
        trendlines=trendlines_from_swings(df),
        fvg_zones=detect_fvg(df),
        candlestick_signals=detect_candlestick_signals(df),
    )
