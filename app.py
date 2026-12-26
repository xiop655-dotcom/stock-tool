from flask import Flask, request
import os, requests
import pandas as pd
app = Flask(__name__)
POP = {"NASDAQ:ARM": "Arm", "NASDAQ:NVDA": "Nvidia", "NASDAQ:AAPL": "Apple", "NASDAQ:TSLA": "Tesla", "NYSE:SNAP": "Snap"}
def get_df(sym):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + sym + "?range=1y&interval=1d"
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=12)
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
    tf = request.args.get("tf", "5")
    view = request.args.get("view", "home")
    bot = request.args.get("bot", "0") == "1"
    try:
        df, meta = get_df(sym)
        close = df["C"]
        price = float(meta.get("regularMarketPrice") or close.iloc[-1])
        prev = float(meta.get("previousClose") or close.iloc[-2])
        chg = round((price - prev) / prev * 100, 2)
        e20 = float(close.ewm(span=20).mean().iloc[-1])
        e50 = float(close.ewm(span=50).mean().iloc[-1])
        e200 = float(close.ewm(span=200).mean().iloc[-1])
        d = close.diff()
        g = d.where(d > 0, 0).rolling(14).mean()
        l = -d.where(d < 0, 0).rolling(14).mean()
        rsi = float(100 - (100 / (1 + (g / l))).iloc[-1])
        sup = float(close.tail(60).min())
        res = float(close.tail(60).max())
        atr = float((df["H"] - df["L"]).rolling(14).mean().iloc[-1])
        hl2 = (df["H"] + df["L"]) / 2
        atr2 = (df["H"] - df["L"]).rolling(10).mean()
        up = hl2 + (3 * atr2)
        lo = hl2 - (3 * atr2)
        trend = 1
        st = 0
        for i in range(1, len(df)):
            c = df["C"].iloc[i]
            if c > up.iloc[i-1]:
                trend = 1
            elif c < lo.iloc[i-1]:
                trend = -1
            if trend == 1:
                st = float(lo.iloc[i])
            else:
                st = float(up.iloc[i])
        vwap = float((df["C"] * df["V"]).sum() / df["V"].sum())
        lv = float(df["V"].iloc[-1])
        av = float(df["V"].mean())
        vr = round(lv / av, 2)
        score = 0
        ana = []
        if price > e20 and price > e50:
            score += 20
            ana.append("EMA شراء")
        else:
            ana.append("EMA بيع")
        if price > e200:
            score += 10
            ana.append("EMA200 شراء")
        else:
            ana.append("EMA200 بيع")
        if rsi < 30:
            score += 15
            ana.append("RSI شراء قوي")
        elif rsi > 70:
            ana.append("RSI بيع")
        else:
            score += 10
            ana.append("RSI متوازن")
        if trend == 1:
            score += 20
            ana.append("Supertrend شراء")
        else:
            ana.append("Supertrend بيع")
        if lv > av and price > prev:
            score += 20
            ana.append("Smart Money شراء")
        else:
            ana.append("Smart Money محايد")
        if price > vwap:
            score += 5
            ana.append("VWAP شراء")
        else:
            ana.append("VWAP بيع")
        if score >= 60:
            dec = "شراء قوي"
            col = "#22c55e"
            entry = round(price, 2)
            stop = round(entry - atr * 1.2, 2)
            t1 = round(entry + atr * 2, 2)
            t2 = round(res, 2)
        elif score >= 30:
            dec = "شراء حذر"
            col = "#84cc16"
            entry = round(e20, 2)
            stop = round(entry - atr * 1.2, 2)
            t1 = round(entry + atr * 2, 2)
            t2 = round(res, 2)
        else:
            dec = "انتظار"
            col = "#f59e0b"
            entry = round(sup + atr * 0.3, 2)
            stop = round(entry - atr, 2)
            t1 = round(res, 2)
            t2 = round(res + atr, 2
