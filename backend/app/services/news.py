from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import httpx
import yfinance as yf

POSITIVE_WORDS = {
    "beat",
    "growth",
    "surge",
    "record",
    "upgrade",
    "bullish",
    "profit",
    "strong",
    "expands",
    "partnership",
}
NEGATIVE_WORDS = {
    "miss",
    "lawsuit",
    "probe",
    "downgrade",
    "cut",
    "bearish",
    "decline",
    "weak",
    "recession",
    "risk",
    "ban",
    "fine",
}


def _score_text(text: str) -> int:
    words = set(text.lower().split())
    score = sum(1 for w in POSITIVE_WORDS if w in words) - sum(1 for w in NEGATIVE_WORDS if w in words)
    return max(-5, min(5, score))


def _event_tags(text: str) -> list[str]:
    t = text.lower()
    tags = []
    keyword_tags = {
        "earnings": ["earnings", "quarter", "guidance"],
        "regulatory": ["regulator", "regulatory", "antitrust", "ban", "fine"],
        "litigation": ["lawsuit", "court", "sued", "settlement"],
        "macro": ["inflation", "rates", "fed", "recession", "macro"],
        "product": ["launch", "ai", "product", "platform", "chip"],
    }
    for tag, keys in keyword_tags.items():
        if any(k in t for k in keys):
            tags.append(tag)
    return tags or ["general"]


def _rss_news(ticker: str) -> list[dict]:
    url = f"https://news.google.com/rss/search?q={ticker}%20stock"
    with httpx.Client(timeout=8.0, follow_redirects=True) as client:
        resp = client.get(url)
        resp.raise_for_status()
        xml = resp.text
    items = []
    chunks = xml.split("<item>")[1:9]
    for chunk in chunks:
        title = chunk.split("<title>", 1)[1].split("</title>", 1)[0]
        pub = chunk.split("<pubDate>", 1)[1].split("</pubDate>", 1)[0]
        link = chunk.split("<link>", 1)[1].split("</link>", 1)[0]
        try:
            published = parsedate_to_datetime(pub)
        except Exception:
            published = datetime.now(timezone.utc)
        items.append({"title": title, "publisher": "GoogleNews", "link": link, "published": published})
    return items


def fetch_news(ticker: str) -> list[dict]:
    out: list[dict] = []
    try:
        raw = yf.Ticker(ticker).news or []
        for item in raw[:12]:
            title = item.get("title", "")
            link = item.get("link") or item.get("canonicalUrl", {}).get("url", "")
            provider = item.get("publisher", "YahooFinance")
            ts = item.get("providerPublishTime")
            published = datetime.fromtimestamp(ts, tz=timezone.utc) if ts else datetime.now(timezone.utc)
            out.append({"title": title, "publisher": provider, "link": link, "published": published})
    except Exception:
        out = []

    if len(out) < 5:
        try:
            out.extend(_rss_news(ticker))
        except Exception:
            pass
    return out[:12]


def analyze_news(ticker: str) -> dict:
    items = fetch_news(ticker)
    now = datetime.now(timezone.utc)
    scored_items = []
    weighted_sum = 0.0
    weight_total = 0.0

    for item in items:
        title = item["title"]
        age_days = max((now - item["published"]).total_seconds() / 86400.0, 0.0)
        decay = 1 / (1 + age_days / 3)
        score = _score_text(title)
        tags = _event_tags(title)
        weighted_sum += score * decay
        weight_total += decay
        scored_items.append(
            {
                "title": title,
                "publisher": item["publisher"],
                "link": item["link"],
                "published": item["published"].isoformat(),
                "score": score,
                "tags": tags,
            }
        )

    net = weighted_sum / weight_total if weight_total else 0.0
    sentiment = "neutral"
    if net > 0.8:
        sentiment = "positive"
    elif net < -0.8:
        sentiment = "negative"

    return {
        "sentiment": sentiment,
        "sentiment_score": round(net, 3),
        "headlines": scored_items[:8],
    }
