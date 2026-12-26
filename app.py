
from flask import Flask, request
import os, requests
import pandas as pd
app = Flask(__name__)
POP = {"NASDAQ:ARM": "ARM", "NASDAQ:NVDA": "NVDA", "NASDAQ:AAPL": "AAPL", "NYSE:SNAP": "SNAP"}
def get_df(sym):
    u = "https://query1.finance.yahoo.com/v8/finance/chart/" + sym + "?range=1y&interval=1d"
    r = requests.get(u, headers={"User-Agent": "Mozilla/5.0"}, timeout=12)
    j = r.json()
    res = j["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    df = pd.DataFrame({"C": q["close"], "H": q["high"], "L": q["low"], "V": q["volume"]})
    return df.dropna(), res["meta"]
@app.route("/")
def home():
    sym_tv = request.args.get("symbol", "NASDAQ:ARM")
    sym = sym_tv.split(":")[-1]
    typed = request.args.get("custom", "").upper().strip()
    if typed:
        sym = typed
        sym_tv = "NASDAQ:" + typed
    bot = request.args.get("bot", "0") == "1"
    view = request.args.get("view", "home")
    try:
        df, meta = get_df(sym)
        close = df["C"]
        price = float(meta.get("regularMarketPrice") or close.iloc[-1])
        prev = float(meta.get("previousClose") or close.iloc[-2])
        chg = round((price - prev) / prev * 100, 2)
        e20 = float(close.ewm(span=20).mean().iloc[-1])
        e50 = float(close.ewm(span=50).mean().iloc[-1])
        d = close.diff()
        g = d.where(d > 0, 0).rolling(14).mean()
        l = -d.where(d < 0, 0).rolling(14).mean()
        rsi = float(100 - (100 / (1 + (g / l))).iloc[-1])
        sup = float(close.tail(60).min())
        res2 = float(close.tail(60).max())
        atr = float((df["H"] - df["L"]).rolling(14).mean().iloc[-1])
        score = 0
        if price > e20:
            score += 20
        if rsi < 30:
            score += 20
        elif rsi < 70:
            score += 10
        if score >= 30:
            dec = "BUY"
            col = "#00c853"
            entry = round(price, 2)
            stop = round(entry - atr * 1.2, 2)
            t1 = round(entry + atr * 2, 2)
            t2 = round(res2, 2)
        else:
            dec = "WAIT"
            col = "#ffab00"
            entry = round(sup + atr * 0.3, 2)
            stop = round(entry - atr, 2)
            t1 = round(res2, 2)
            t2 = round(res2 + atr, 2)
        el = round(entry * 0.99, 2)
        eh = round(entry * 1.01, 2)
        chg_c = "#00c853" if chg >= 0 else "#ff5252"
        opts = ""
        for k, v in POP.items():
            sel = "selected" if k == sym_tv else ""
            opts += "<option value=" + k + " " + sel + ">" + v + "</option>"
        h = "<html><head><meta charset=utf-8><meta name=viewport content='width=device-width, initial-scale=1'>"
        h += "<style>body{margin:0;font-family:Arial;background:#0a0e14;color:#fff} .top{padding:14px 18px;display:flex;justify-content:space-between;align-items:center;background:#11161f;border-bottom:1px solid #222} .logo{font-weight:900;font-size:20px} .logo b{color:#2962ff} .pill{background:#1c2533;padding:7px 12px;border-radius:20px;font-size:12px} .wrap{max-width:900px;margin:0 auto;padding:16px} .hero{background:linear-gradient(135deg,#16233f,#0a0e14);border:1px solid #2a3a5a;border-radius:20px;padding:22px} .price{font-size:38px;font-weight:900;margin:6px 0} .card{background:#121826;border:1px solid #232c3d;border-radius:18px;padding:18px;margin-top:14px} .grid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px} .box{background:#1a2233;padding:14px;border-radius:14px;text-align:center} .box small{color:#9aa8c0} .box b{font-size:18px;display:block;margin-top:4px} select,input{width:100%;padding:13px;border-radius:12px;border:1px solid #2a3550;background:#1a2233;color:#fff;margin-top:8px} .bigbtn{width:100%;padding:18px;border:none;border-radius:16px;font-weight:900;font-size:19px;color:#fff;background:linear-gradient(135deg,#00c853,#00a152);box-shadow:0 8px 24px rgba(0,200,83,0.35)} .bluebtn{width:100%;padding:14px;border:none;border-radius:14px;font-weight:800;color:#fff;background:#2962ff;margin-top:10px} .tag{display:inline-block;padding:6px 12px;border-radius:20px;font-size:12px;font-weight:800}</style></head>"
        h += "<body><div class=top><div class=logo>STOCK <b>AI PRO</b></div><div class=pill>LIVE - USA</div></div><div class=wrap>"
        h += "<div class=hero><div style='color:#9aa8c0;font-size:13px'>" + sym + " - NASDAQ</div><div class=price>$" + str(round(price, 2)) + " <span style='font-size:16px;color:" + chg_c + "'>" + str(chg) + "%</span></div><div style='color:#9aa8c0'>RSI " + str(round(rsi, 1)) + " - EMA20 $" + str(round(e20, 2)) + " - EMA50 $" + str(round(e50, 2)) + "</div>"
        h += "<form
