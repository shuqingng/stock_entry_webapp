from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.schemas import AnalyzeResponse
from app.services.decision_engine import build_decision
from app.services.market_data import fetch_ohlcv, to_weekly
from app.services.news import analyze_news
from app.services.technicals import compute_technicals

app = FastAPI(title="Stock Entry Timing API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"ok": True}


def _to_chart_payload(df):
    return {
        "timestamps": [d.strftime("%Y-%m-%d") for d in df.index.to_pydatetime()],
        "open": [float(v) for v in df["open"].tolist()],
        "high": [float(v) for v in df["high"].tolist()],
        "low": [float(v) for v in df["low"].tolist()],
        "close": [float(v) for v in df["close"].tolist()],
        "volume": [float(v) for v in df["volume"].tolist()],
    }


@app.get("/analyze", response_model=AnalyzeResponse)
def analyze(
    ticker: str = Query(..., min_length=1, max_length=10),
    period: str = Query("1y"),
    timeframe: str = Query("daily_weekly"),
) -> AnalyzeResponse:
    symbol = ticker.upper().strip()
    try:
        daily_df = fetch_ohlcv(symbol, period=period, interval="1d")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    weekly_df = to_weekly(daily_df)
    if len(daily_df) < 60 or len(weekly_df) < 20:
        raise HTTPException(status_code=400, detail="Not enough historical data for robust analysis.")

    daily_t = compute_technicals(daily_df)
    weekly_t = compute_technicals(weekly_df)
    news_summary = analyze_news(symbol)

    score, verdict, checklist, rationale = build_decision(
        daily=daily_t.indicators,
        weekly=weekly_t.indicators,
        daily_signals=daily_t.candlestick_signals,
        weekly_signals=weekly_t.candlestick_signals,
        daily_fvg=daily_t.fvg_zones,
        news_summary=news_summary,
    )

    return AnalyzeResponse(
        ticker=symbol,
        timeframe=timeframe,
        score=score,
        verdict=verdict,
        checklist=checklist,
        rationale=rationale,
        indicators={"daily": daily_t.indicators, "weekly": weekly_t.indicators},
        trendlines=daily_t.trendlines,
        fvg_zones=daily_t.fvg_zones,
        candlestick_signals={
            "daily": daily_t.candlestick_signals,
            "weekly": weekly_t.candlestick_signals,
        },
        news_summary=news_summary,
        chart=_to_chart_payload(daily_df.tail(200)),
    )
