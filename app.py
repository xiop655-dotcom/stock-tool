from flask import Flask, request
import os, requests
import pandas as pd
app = Flask(__name__)
POP = {
"NASDAQ:ARM": "Arm",
"NASDAQ:NVDA": "Nvidia",
"NASDAQ:AAPL": "Apple",
"NYSE:SNAP": "Snap",
}
def get_df(sym):
    u = "https://query1.finance.yahoo.com"
    u += "/v8/finance/chart/" + sym
    u += "?range=1y&interval=1d"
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
        ana = []
        if price > e20:
            score += 20
            ana.append("EMA شراء")
        else:
            ana.append("EMA بيع")
        if rsi < 30:
            score += 20
            ana.append("RSI شراء قوي")
        elif rsi > 70:
            ana.append("RSI بيع")
        else:
            score += 10
            ana.append("RSI متوازن")
        if score >= 30:
            dec = "شراء"
            col = "#22c55e"
            entry = round(price, 2)
            stop = round(entry - atr * 1.2, 2)
            t1 = round(entry + atr * 2, 2)
            t2 = round(res2, 2)
        else:
            dec = "انتظار"
            col = "#f59e0b"
            entry = round(sup + atr * 0.3, 2)
            stop = round(entry - atr, 2)
            t1 = round(res2, 2)
            t2 = round(res2 + atr, 2)
        el = round(entry * 0.99, 2)
        eh = round(entry * 1.01, 2)
        ana_txt = "<br>".join(ana)
        opts = ""
        for k, v in POP.items():
            sel = "selected" if k == sym_tv else ""
            opts += "<option value=" + k + " " + sel + ">" + v + "</option>"
        h = "<html dir=rtl><head><meta charset=utf-8></head>"
        h += "<body style='font-family:sans-serif;background:#0b0e11;color:white;padding:12px'>"
        h += "<h2>STOCK AI PRO - البوت</h2>"
        h += "<form method=get><select name=symbol>" + opts + "</select>"
        h += "<br><input name=custom placeholder='رمز: ARM, SNAP'>"
        h += "<br><button style='width:100%;padding:12px;background:#2962ff;color:white;border:none;border-radius:10px;margin-top:8px'>عرض</button></form>"
        h += "<div style='background:#12161c;padding:14px;border-radius:12px'>"
        h += "<b>" + sym + "</b> - $" + str(round(price, 2)) + " - " + str(chg) + "%"
        h += "<br>RSI: " + str(round(rsi, 1))
        h += " | EMA20: $" + str(round(e20, 2))
        h += "</div><br>"
        if not bot:
            h += "<a href='/?symbol=" + sym_tv + "&bot=1' style='display:block;text-align:center;background:#22c55e;color:white;padding:16px;border-radius:12px;font-weight:800;text-decoration:none'>شغل البوت وحلل " + sym + "</a>"
        else:
            h += "<div style='background:" + col + ";padding:14px;border-radius:10px;text-align:center;font-weight:800'>" + dec + " - " + str(score) + "/100</div><br>"
            h += "<div style='background:#12161c;padding:14px;border-radius:12px'>"
            h += "<b>منطقة الدخول:</b> $" + str(el) + " -
