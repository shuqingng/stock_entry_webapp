const apiBase = "http://127.0.0.1:8000";

const tickerInput = document.getElementById("tickerInput");
const analyzeBtn = document.getElementById("analyzeBtn");
const statusEl = document.getElementById("status");
const decisionCards = document.getElementById("decisionCards");
const detailsEl = document.getElementById("details");

function card(title, value, extra = "") {
  return `<div class="card"><strong>${title}</strong><div>${value}</div><div class="small">${extra}</div></div>`;
}

function renderChart(data) {
  const candle = {
    x: data.chart.timestamps,
    open: data.chart.open,
    high: data.chart.high,
    low: data.chart.low,
    close: data.chart.close,
    type: "candlestick",
    name: data.ticker,
  };

  const shapes = [];
  for (const line of data.trendlines) {
    shapes.push({
      type: "line",
      x0: line.x0,
      y0: line.y0,
      x1: line.x1,
      y1: line.y1,
      line: { width: 2, color: line.name === "support" ? "#22c55e" : "#f97316" },
    });
  }

  for (const zone of data.fvg_zones.slice(-6)) {
    shapes.push({
      type: "rect",
      xref: "paper",
      x0: 0.0,
      x1: 1.0,
      y0: zone.bottom,
      y1: zone.top,
      fillcolor: zone.type === "bullish" ? "rgba(34,197,94,0.12)" : "rgba(239,68,68,0.12)",
      line: { width: 0 },
      layer: "below",
    });
  }

  Plotly.newPlot("chart", [candle], {
    paper_bgcolor: "#0e1320",
    plot_bgcolor: "#0e1320",
    font: { color: "#e5e7eb" },
    margin: { t: 20, l: 60, r: 20, b: 40 },
    xaxis: { rangeslider: { visible: false } },
    yaxis: { fixedrange: false },
    shapes,
  });
}

function renderDetails(data) {
  decisionCards.innerHTML = [
    card("Ticker", data.ticker),
    card("Verdict", `<strong>${data.verdict}</strong>`, `Score: ${data.score}/100`),
    card("Daily RSI", data.indicators.daily.rsi14.toFixed(2)),
    card("Weekly RSI", data.indicators.weekly.rsi14.toFixed(2)),
    card("News Sentiment", data.news_summary.sentiment, `Net: ${data.news_summary.sentiment_score}`),
  ].join("");

  const checklistRows = Object.entries(data.checklist)
    .map(([k, v]) => `<li>${k}: <strong>${v ? "PASS" : "FAIL"}</strong></li>`)
    .join("");
  const rationale = data.rationale.map((r) => `<li>${r}</li>`).join("");
  const candlesDaily = data.candlestick_signals.daily.map((s) => `${s.name} (${s.bias})`).join(", ") || "None";
  const candlesWeekly = data.candlestick_signals.weekly.map((s) => `${s.name} (${s.bias})`).join(", ") || "None";
  const headlines = data.news_summary.headlines
    .slice(0, 5)
    .map((h) => `<li><a href="${h.link}" target="_blank">${h.title}</a> (${h.publisher}, score: ${h.score})</li>`)
    .join("");

  detailsEl.innerHTML = `
    <div class="card"><strong>Rule-Based Checklist</strong><ul>${checklistRows}</ul></div>
    <div class="card"><strong>Rationale</strong><ul>${rationale}</ul></div>
    <div class="card"><strong>Candlestick Signals</strong><div class="small">Daily: ${candlesDaily}</div><div class="small">Weekly: ${candlesWeekly}</div></div>
    <div class="card"><strong>Current Affairs Headlines</strong><ul>${headlines}</ul></div>
  `;
}

async function runAnalysis() {
  const ticker = tickerInput.value.trim().toUpperCase();
  if (!ticker) return;

  statusEl.textContent = `Analyzing ${ticker}...`;
  decisionCards.innerHTML = "";
  detailsEl.innerHTML = "";

  try {
    const res = await fetch(`${apiBase}/analyze?ticker=${encodeURIComponent(ticker)}&timeframe=daily_weekly`);
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Analysis failed.");
    }
    const data = await res.json();
    renderChart(data);
    renderDetails(data);
    statusEl.textContent = "Done.";
  } catch (err) {
    statusEl.textContent = `Error: ${err.message}`;
  }
}

analyzeBtn.addEventListener("click", runAnalysis);
runAnalysis();
