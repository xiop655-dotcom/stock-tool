from flask import Flask, request
import html
import os
import requests
import pandas as pd


app = Flask(__name__)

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
        """
    else:
        content = f'<div class="card error">تعذر تحميل بيانات السهم: {html.escape(error)}</div>'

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
</body>
</html>"""
    return page


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
