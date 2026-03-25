# Stock Entry Timing Web App

This project provides a local full-stack app for long-term stock entry timing support using:
- Candlestick patterns
- Trendline approximation
- Fair Value Gap (FVG) detection
- Indicators (EMA, RSI, MACD, ATR, volume)
- Current-affairs/news sentiment

It outputs both:
- Score-based signal (`0-100` + `BUY/WATCH/AVOID`)
- Rule-based checklist (pass/fail conditions)

## Structure

- `backend/`: FastAPI analysis API
- `frontend/`: static web UI (ticker input + chart + annotations/details)

## Quick Start

1. Create and activate a Python environment:
   - `python3 -m venv .venv`
   - `source .venv/bin/activate`
2. Install backend dependencies:
   - `pip install -r backend/requirements.txt`
3. Run backend API:
   - `uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 --app-dir backend`
4. Serve frontend in a second terminal:
   - `python3 -m http.server 5173 --directory frontend`
5. Open:
   - `http://127.0.0.1:5173`

## API

- `GET /health`
- `GET /analyze?ticker=META&period=1y&timeframe=daily_weekly`

## Notes

- Free data sources can be delayed/limited.
- News sentiment is heuristic keyword-based and should be treated as directional context.
- Trendline/FVG detection is algorithmic approximation.
- This tool is not financial advice.
