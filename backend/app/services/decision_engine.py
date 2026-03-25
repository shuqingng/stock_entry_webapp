from __future__ import annotations


def build_decision(
    daily: dict,
    weekly: dict,
    daily_signals: list[dict],
    weekly_signals: list[dict],
    daily_fvg: list[dict],
    news_summary: dict,
) -> tuple[int, str, dict[str, bool], list[str]]:
    checklist = {
        "weekly_uptrend": weekly["close"] > weekly["ema50"],
        "daily_structure_healthy": daily["close"] >= daily["ema50"] * 0.97,
        "momentum_not_overextended": daily["rsi14"] < 72,
        "value_zone_nearby": any(z["type"] == "bullish" for z in daily_fvg),
        "news_not_heavily_negative": news_summary["sentiment_score"] > -1.5,
    }

    score = 50
    rationale: list[str] = []

    if checklist["weekly_uptrend"]:
        score += 15
        rationale.append("Weekly trend is constructive above EMA50.")
    else:
        score -= 15
        rationale.append("Weekly trend is below EMA50, reducing conviction.")

    if checklist["daily_structure_healthy"]:
        score += 10
        rationale.append("Daily structure remains healthy versus EMA50.")
    else:
        score -= 10
        rationale.append("Daily structure is weak relative to EMA50.")

    if checklist["momentum_not_overextended"]:
        score += 8
    else:
        score -= 8
        rationale.append("RSI appears extended; pullback entry may be safer.")

    if checklist["value_zone_nearby"]:
        score += 10
        rationale.append("Bullish FVG/value zone identified for potential entry.")

    bullish_signals = sum(1 for s in daily_signals + weekly_signals if s["bias"] == "bullish")
    bearish_signals = sum(1 for s in daily_signals + weekly_signals if s["bias"] == "bearish")
    score += (bullish_signals - bearish_signals) * 3

    news_score = float(news_summary["sentiment_score"])
    score += int(news_score * 6)
    if news_score < -1.0:
        rationale.append("Recent current-affairs sentiment is negative.")
    elif news_score > 1.0:
        rationale.append("Recent current-affairs sentiment is supportive.")

    score = max(0, min(100, score))

    if score >= 70 and all(checklist.values()):
        verdict = "BUY"
    elif score >= 50:
        verdict = "WATCH"
    else:
        verdict = "AVOID"

    if not rationale:
        rationale.append("Signals are mixed; wait for clearer alignment.")
    return score, verdict, checklist, rationale
