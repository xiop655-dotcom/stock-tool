from flask import Flask, jsonify, request
from dataclasses import dataclass
from typing import Literal, Optional
import html
import json
import math
import os
import re
import requests
import numpy as np
import pandas as pd
from urllib.parse import quote


app = Flask(__name__)

WaveType = Literal["IMPULSE_UP", "IMPULSE_DOWN", "CORRECTION", "UNCLEAR"]


@dataclass
class WaveAnalysis:
    structure: WaveType
    confidence: int
    last_swing_high: Optional[float]
    last_swing_low: Optional[float]
    fib_382: Optional[float]
    fib_500: Optional[float]
    fib_618: Optional[float]
    pivots_count: int
        pivots: list[dict]
    summary: str


def find_pivots(df: pd.DataFrame, window: int = 5):
    highs = df["High"].to_numpy()
    lows = df["Low"].to_numpy()
    raw = []
    for i in range(window, len(df) - window):
        if highs[i] == np.max(highs[i - window : i + window + 1]):
            raw.append((i, "H", float(highs[i])))
        if lows[i] == np.min(lows[i - window : i + window + 1]):
            raw.append((i, "L", float(lows[i])))
    filtered = []
    for idx, kind, val in raw:
        if not filtered:
            filtered.append((idx, kind, val))
            continue
        p_idx, p_kind, p_val = filtered[-1]
        if kind == p_kind:
            if (kind == "H" and val > p_val) or (kind == "L" and val < p_val):
                filtered[-1] = (idx, kind, val)
        else:
            filtered.append((idx, kind, val))
    return filtered


def analyze_waves(df: pd.DataFrame, window: int = 5) -> WaveAnalysis:
    pivots = find_pivots(df, window=window)
    if len(pivots) < 4:
        return WaveAnalysis(
            "UNCLEAR",
            20,
            None,
            None,
            None,
            None,
            None,
            len(pivots),
                    [],
            "عدد القمم والقيعان غير كافٍ لتحديد موجة واضحة.",
        )

    last_4 = pivots[-4:]
    vals = [p[2] for p in last_4]
    kinds = [p[1] for p in last_4]
    swing_highs = [p[2] for p in pivots if p[1] == "H"]
    swing_lows = [p[2] for p in pivots if p[1] == "L"]
    last_high = swing_highs[-1] if swing_highs else None
    last_low = swing_lows[-1] if swing_lows else None

    structure: WaveType = "UNCLEAR"
    confidence = 40
    summary = "هيكل موجي مختلط يحتاج مراجعة يدوية."

    if kinds == ["L", "H", "L", "H"] and vals[2] > vals[0] and vals[3] > vals[1]:
        structure = "IMPULSE_UP"
        confidence = 72
        summary = "سلسلة قمم وقيعان صاعدة (HH/HL) تدعم موجة دافعة صاعدة."
    elif (
        kinds == ["H", "L", "H", "L"]
        and vals[2] < vals[0]
        and vals[3] < vals[1]
    ):
        structure = "IMPULSE_DOWN"
        confidence = 72
        summary = "سلسلة قمم وقيعان هابطة (LH/LL) تدعم موجة دافعة هابطة."
    elif len(swing_highs) >= 2 and len(swing_lows) >= 2:
        hr = abs(swing_highs[-1] - swing_highs[-2]) / max(swing_highs[-2], 1e-9)
        lr = abs(swing_lows[-1] - swing_lows[-2]) / max(swing_lows[-2], 1e-9)
        if hr < 0.05 and lr < 0.05:
            structure = "CORRECTION"
            confidence = 60
            summary = "تداخل وتقارب في القمم والقيعان يشير إلى مسار تصحيحي/عرضي."

    fib_382 = fib_500 = fib_618 = None
    if last_high is not None and last_low is not None and last_high > last_low:
        diff = last_high - last_low
        if structure == "IMPULSE_DOWN":
            fib_382 = round(last_low + diff * 0.382, 2)
            fib_500 = round(last_low + diff * 0.500, 2)
            fib_618 = round(last_low + diff * 0.618, 2)
        else:
            fib_382 = round(last_high - diff * 0.382, 2)
            fib_500 = round(last_high - diff * 0.500, 2)
            fib_618 = round(last_high - diff * 0.618, 2)
    pivots_list = [
        {"index": int(i), "type": k, "price": round(float(v), 2), "date": str(df.index[i].date())}
        for i, k, v in pivots
    ]
    return WaveAnalysis(
        structure,
        confidence,
        last_high,
        last_low,
        fib_382,
        fib_500,
        fib_618,
        len(pivots),
                pivots_list,
        summary,
    )


STOCKS = {
    "NASDAQ:NVDA": "انفيديا",
    "NASDAQ:AAPL": "ابل",
    "NASDAQ:MSFT": "مايكروسوفت",
    "NASDAQ:TSLA": "تسلا",
    "NASDAQ:AMZN": "امازون",
    "NASDAQ:GOOGL": "قوقل",
    "NASDAQ:META": "ميتا",
    "NASDAQ:AMD": "AMD",
    "NASDAQ:ARM": "ارم",
    "NASDAQ:NFLX": "نتفليكس",
    "NYSE:SNAP": "سناب",
}

YAHOO_SYMBOL_PATTERN = re.compile(r"^[A-Z0-9.^=_-]{1,20}$")


def get_info(symbol_clean):
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        + symbol_clean
        + "?range=1y&interval=1d"
    )
    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()
    result = data.get("chart", {}).get("result")
    if not result:
        raise ValueError("لا توجد بيانات للسهم")

    res = result[0]
    quote = res["indicators"]["quote"][0]
    df = pd.DataFrame(
        {
            "Close": quote["close"],
            "High": quote["high"],
            "Low": quote["low"],
            "Volume": quote["volume"],
        }
    ).dropna()
    if len(df) < 2:
        raise ValueError("البيانات غير كافية")

    close = df["Close"]
    meta = res["meta"]
    price = float(meta.get("regularMarketPrice") or close.iloc[-1])
    prev = float(meta.get("previousClose") or close.iloc[-2])
    chg = round((price - prev) / prev * 100, 2) if prev else 0.0

    ema20 = float(close.ewm(span=20).mean().iloc[-1])
    ema50 = float(close.ewm(span=50).mean().iloc[-1])
    delta = close.diff()
    gains = delta.where(delta > 0, 0).rolling(14).mean()
    losses = -delta.where(delta < 0, 0).rolling(14).mean()
    rs = gains / losses.replace(0, float("nan"))
    rsi_series = 100 - (100 / (1 + rs))
    rsi = float(rsi_series.iloc[-1]) if pd.notna(rsi_series.iloc[-1]) else 50.0

    support = float(close.tail(60).min())
    resist = float(close.tail(60).max())
    atr_series = (df["High"] - df["Low"]).rolling(14).mean()
    atr = float(atr_series.iloc[-1]) if pd.notna(atr_series.iloc[-1]) else 0.0
    hl2 = (df["High"] + df["Low"]) / 2
    atr10 = (df["High"] - df["Low"]).rolling(10).mean()
    up = hl2 + (3 * atr10)
    dn = hl2 - (3 * atr10)

    score = 0
    if price > ema20:
        score += 20
    if rsi < 30:
        score += 20
    elif rsi < 70:
        score += 10

    if score >= 30:
        decision = "BUY"
        color = "#00c853"
        entry = round(price, 2)
        stop = round(entry - atr * 1.2, 2)
        target1 = round(entry + atr * 2, 2)
        target2 = round(resist, 2)
    else:
        decision = "WAIT"
        color = "#ffab00"
        entry = round(support + atr * 0.3, 2)
        stop = round(entry - atr, 2)
        target1 = round(resist, 2)
        target2 = round(resist + atr, 2)

    return {
        "symbol": symbol_clean,
        "price": round(price, 2),
        "change": chg,
        "ema20": round(ema20, 2),
        "ema50": round(ema50, 2),
        "rsi": round(rsi, 1),
        "support": round(support, 2),
        "resist": round(resist, 2),
        "atr": round(atr, 2),
        "entry": entry,
        "stop": stop,
        "target1": target1,
        "target2": target2,
        "decision": decision,
        "color": color,
        "up": float(up.iloc[-1]) if pd.notna(up.iloc[-1]) else float(price),
        "dn": float(dn.iloc[-1]) if pd.notna(dn.iloc[-1]) else float(price),
    }


@app.route("/api/candles")
def api_candles():
    requested_symbol = request.args.get("symbol", "").upper().strip()
    symbol_clean = requested_symbol.split(":")[-1].strip()
    if not YAHOO_SYMBOL_PATTERN.fullmatch(symbol_clean):
        return jsonify({"error": "رمز سهم غير صالح"}), 400

    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        + quote(symbol_clean, safe="")
    )
    try:
        response = requests.get(
            url,
            params={"range": "1y", "interval": "1d"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException:
        return jsonify({"error": "تعذر تحميل بيانات السهم"}), 502

    chart_data = data.get("chart") if isinstance(data, dict) else None
    result = chart_data.get("result") if isinstance(chart_data, dict) else None
    if not result:
        return jsonify({"error": "لا توجد بيانات للسهم"}), 404

    try:
        stock_data = result[0]
        timestamps = stock_data["timestamp"]
        quote_data = stock_data["indicators"]["quote"][0]
        volume_values = quote_data.get("volume") or []
        candles = []
        volumes = []
        closes = []
        for index, timestamp in enumerate(timestamps):
            values = [
                quote_data[field][index]
                for field in ("open", "high", "low", "close")
            ]
            if any(value is None for value in values):
                continue

            open_price, high, low, close = map(float, values)
            if not all(
                math.isfinite(value)
                for value in (open_price, high, low, close)
            ):
                continue

            candle_time = int(timestamp)
            candles.append(
                {
                    "time": candle_time,
                    "open": open_price,
                    "high": high,
                    "low": low,
                    "close": close,
                }
            )
            volume = volume_values[index] if index < len(volume_values) else None
            try:
                volume = float(volume) if volume is not None else 0
                if not math.isfinite(volume):
                    volume = 0
            except (TypeError, ValueError):
                volume = 0
            volumes.append(
                {
                    "time": candle_time,
                    "value": volume,
                    "color": "#26a69a" if close >= open_price else "#ef5350",
                }
            )
            closes.append(close)

        if not candles:
            return jsonify({"error": "لا توجد بيانات كافية للرسم"}), 404

        ema_values = pd.Series(closes).ewm(span=20).mean()
        ema20 = [
            {"time": candle["time"], "value": float(ema_values.iloc[index])}
            for index, candle in enumerate(candles)
        ]
        wave_analysis = analyze_waves(
            pd.DataFrame(
                {
                    "High": [candle["high"] for candle in candles],
                    "Low": [candle["low"] for candle in candles],
                }
            )
        )
    except (KeyError, IndexError, TypeError, ValueError, OverflowError):
        return jsonify({"error": "تعذر قراءة بيانات السهم"}), 502

    return jsonify(
        {
            "symbol": symbol_clean,
            "candles": candles,
            "volume": volumes,
            "ema20": ema20,
            "wave_analysis": {
                "structure": wave_analysis.structure,
                "confidence": wave_analysis.confidence,
                "fib_382": wave_analysis.fib_382,
                "fib_500": wave_analysis.fib_500,
                "fib_618": wave_analysis.fib_618,
                "pivots_count": wave_analysis.pivots_count,
                "summary": wave_analysis.summary,
            },
        }
    )


@app.route("/")
def home():
    symbol_tv = request.args.get("symbol", "NASDAQ:NVDA")
    typed = request.args.get("custom", "").upper().strip()
    if typed:
        symbol_clean = typed
        symbol_tv = typed
    else:
        symbol_clean = symbol_tv.split(":")[-1]

    try:
        info = get_info(symbol_clean)
    except (requests.RequestException, ValueError, KeyError, IndexError) as exc:
        info = None
        error = str(exc)

    name = STOCKS.get(symbol_tv, symbol_clean)
    options = []
    for exchange_symbol, arabic_name in STOCKS.items():
        selected = " selected" if exchange_symbol == symbol_tv else ""
        options.append(
            f'<option value="{html.escape(exchange_symbol)}"{selected}>'
            f"{html.escape(arabic_name)}</option>"
        )

    if info:
        change_color = "#00c853" if info["change"] >= 0 else "#ff5252"
        content = f"""
        <div class="hero">
          <div class="muted">{html.escape(name)} - {html.escape(symbol_clean)}</div>
          <div class="price">${info["price"]:.2f}
            <span style="color:{change_color};font-size:16px">{info["change"]:+.2f}%</span>
          </div>
          <div class="muted">RSI {info["rsi"]:.1f} - EMA20 ${info["ema20"]:.2f} - EMA50 ${info["ema50"]:.2f}</div>
          <div class="tag" style="background:{info["color"]};margin-top:14px">{info["decision"]}</div>
        </div>
        <div class="grid">
          <div class="box"><small>الدخول</small><b>${info["entry"]:.2f}</b></div>
          <div class="box"><small>الوقف</small><b>${info["stop"]:.2f}</b></div>
          <div class="box"><small>الهدف 1</small><b>${info["target1"]:.2f}</b></div>
          <div class="box"><small>الهدف 2</small><b>${info["target2"]:.2f}</b></div>
        </div>
        <div class="card chart-card">
          <div class="chart-title">{html.escape(name)} - الرسم البياني اليومي</div>
          <div id="stock-chart" data-symbol="{html.escape(symbol_clean, quote=True)}"></div>
          <div id="wave-summary" class="muted" role="status"></div>
          <div id="chart-error" class="muted" role="status"></div>
        </div>
        """
        chart_analysis = json.dumps(
            {
                "entry": info["entry"],
                "stop": info["stop"],
                "target1": info["target1"],
                "target2": info["target2"],
            }
        )
        chart_script = """
        <script src="https://unpkg.com/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"></script>
        <script>
          (async function () {
            const container = document.getElementById("stock-chart");
            const error = document.getElementById("chart-error");
            const analysis = __ANALYSIS__;
            if (!window.LightweightCharts) {
              error.textContent = "تعذر تحميل مكتبة الرسم البياني";
              return;
            }

            const chart = LightweightCharts.createChart(container, {
              width: container.clientWidth,
              height: 440,
              layout: { background: { color: "#121826" }, textColor: "#9aa8c0" },
              grid: {
                vertLines: { color: "#1f2938" },
                horzLines: { color: "#1f2938" }
              },
              rightPriceScale: { borderColor: "#334155" },
              timeScale: { borderColor: "#334155", timeVisible: false }
            });
            const candles = chart.addCandlestickSeries({
              upColor: "#26a69a",
              downColor: "#ef5350",
              borderVisible: false,
              wickUpColor: "#26a69a",
              wickDownColor: "#ef5350"
            });
            const ema = chart.addLineSeries({
              color: "#2962ff",
              lineWidth: 2,
              title: "EMA20"
            });
            const volume = chart.addHistogramSeries({
              priceScaleId: "volume",
              priceFormat: { type: "volume" }
            });
            chart.priceScale("volume").applyOptions({
              scaleMargins: { top: 0.82, bottom: 0 }
            });

            try {
              const response = await fetch(
                "/api/candles?symbol=" + encodeURIComponent(container.dataset.symbol)
              );
              const data = await response.json();
              if (!response.ok) {
                throw new Error(data.error || "تعذر تحميل بيانات الرسم");
              }
              candles.setData(data.candles);
              ema.setData(data.ema20);
              volume.setData(data.volume);
              const wave = data.wave_analysis;
              document.getElementById("wave-summary").textContent =
                wave.summary + " (" + wave.confidence + "%)";
              [
                { price: analysis.entry, title: "Entry", color: "#42a5f5" },
                { price: analysis.stop, title: "Stop", color: "#ef5350" },
                { price: analysis.target1, title: "Target 1", color: "#00c853" },
                { price: analysis.target2, title: "Target 2", color: "#ab47bc" }
              ].concat([
                { price: wave.fib_382, title: "Fib 38.2%", color: "#ffca28" },
                { price: wave.fib_500, title: "Fib 50%", color: "#ffa726" },
                { price: wave.fib_618, title: "Fib 61.8%", color: "#ff7043" }
              ].filter(function (level) {
                return level.price !== null;
              })).forEach(function (level) {
                candles.createPriceLine({
                  price: level.price,
                  color: level.color,
                  lineWidth: 1,
                  lineStyle: LightweightCharts.LineStyle.Dashed,
                  axisLabelVisible: true,
                  title: level.title
                });
              });
              chart.timeScale().fitContent();
            } catch (exception) {
              error.textContent = exception.message;
            }

            window.addEventListener("resize", function () {
              chart.applyOptions({ width: container.clientWidth });
            });
          })();
        </script>
        """.replace("__ANALYSIS__", chart_analysis)
    else:
        content = f'<div class="card error">تعذر تحميل بيانات السهم: {html.escape(error)}</div>'
        chart_script = ""

    page = f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Stock AI Pro</title>
  <style>
    *{{box-sizing:border-box}}
    body{{margin:0;font-family:Arial,sans-serif;background:#0a0e14;color:#fff}}
    .top{{padding:14px 18px;display:flex;justify-content:space-between;align-items:center;background:#11161f;border-bottom:1px solid #222}}
    .logo{{font-weight:900;font-size:20px}}.logo b{{color:#2962ff}}
    .pill{{background:#1c2533;padding:7px 12px;border-radius:20px;font-size:12px}}
    .wrap{{max-width:900px;margin:auto;padding:16px}}
    .hero,.card{{background:#121826;border:1px solid #232c3d;border-radius:18px;padding:18px;margin-top:14px}}
    .hero{{background:linear-gradient(135deg,#16233f,#0a0e14)}}
    .chart-title{{font-weight:700;margin-bottom:12px}}
    #stock-chart{{width:100%;height:440px;direction:ltr}}
    #chart-error{{margin-top:8px}}
    .price{{font-size:38px;font-weight:900;margin:8px 0}}
    .muted{{color:#9aa8c0}}
    .grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:14px}}
    .box{{background:#1a2233;padding:14px;border-radius:14px;text-align:center}}
    .box small{{display:block;color:#9aa8c0;margin-bottom:5px}}.box b{{font-size:18px}}
    select,input{{width:100%;padding:13px;border-radius:12px;border:1px solid #2a3550;background:#1a2233;color:#fff;margin-top:8px}}
    .bluebtn{{width:100%;padding:14px;border:none;border-radius:14px;font-weight:800;color:#fff;background:#2962ff;margin-top:10px}}
    .tag{{display:inline-block;padding:7px 13px;border-radius:20px;font-size:13px;font-weight:800}}
    .error{{color:#ff5252}}
    @media(max-width:600px){{.grid{{grid-template-columns:1fr 1fr}}.price{{font-size:30px}}}}
  </style>
</head>
<body>
  <div class="top"><div class="logo">STOCK <b>AI PRO</b></div><div class="pill">LIVE - USA</div></div>
  <div class="wrap">
    {content}
    <div class="card">
      <form method="get">
        <label for="symbol">اختر سهمًا</label>
        <select id="symbol" name="symbol">{''.join(options)}</select>
        <label for="custom" style="display:block;margin-top:10px">أو اكتب رمز السهم</label>
        <input id="custom" name="custom" value="{html.escape(typed)}" placeholder="NVDA">
        <button class="bluebtn" type="submit">تحليل السهم</button>
      </form>
    </div>
  </div>
  {chart_script}
</body>
</html>"""
    return page


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
