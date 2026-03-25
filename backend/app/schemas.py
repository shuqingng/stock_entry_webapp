from typing import Any

from pydantic import BaseModel, Field


class AnalyzeResponse(BaseModel):
    ticker: str
    timeframe: str
    score: int = Field(ge=0, le=100)
    verdict: str
    checklist: dict[str, bool]
    rationale: list[str]
    indicators: dict[str, Any]
    trendlines: list[dict[str, Any]]
    fvg_zones: list[dict[str, Any]]
    candlestick_signals: dict[str, Any]
    news_summary: dict[str, Any]
    chart: dict[str, Any]
