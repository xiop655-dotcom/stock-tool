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
            col = "#22c55e"
            entry = round(price, 2)
            stop = round(entry - atr * 1.2, 2)
            t1 = round(entry + atr * 2, 2)
            t2 = round(res2, 2)
        else:
            dec = "WAIT"
            col = "#f59e0b"
            entry = round(sup + atr * 0.3, 2)
            stop = round(entry - atr, 2)
            t1 = round(res2, 2)
            t2 = round(res2 + atr, 2)
        el = round(entry * 0.99, 2)
        eh = round(entry * 1.01, 2)
        opts = ""
        for k, v in POP.items():
            sel = "selected" if k == sym_tv else ""
            opts += "<option value=" + k + " " + sel + ">" + v + "</option>"
        h = "<html><head><meta charset=utf-8></head>"
        h += "<body style='font-family:sans-serif;background:#0b0e11;color:white;padding:12px'>"
        h += "<h2>STOCK AI PRO - BOT</h2>"
        h += "<form method=get><select name=symbol>" + opts + "</select>"
        h += "<br><input name=custom placeholder='Symbol: ARM, SNAP'>"
        h += "<br><button style='width:100%;padding:12px;background:#2962ff;color:white;border:none;border-radius:10px;margin-top:8px'>Show</button></form>"
        h += "<div style='background:#12161c;padding:14px;border-radius:12px'>"
        h += "<b>" + sym + "</b> - $" + str(round(price, 2)) + " - " + str(chg) + "%"
        h += "<br>RSI: " + str(round(rsi, 1)) + " | EMA20: $" + str(round(e20, 2))
        h += "</div><br>"
        if not bot:
            h += "<a href='/?symbol=" + sym_tv + "&bot=1' style='display:block;text-align:center;background:#22c55e;color:white;padding:16px;border-radius:12px;font-weight:800;text-decoration:none'>RUN BOT - Analyze " + sym + "</a>"
        else:
            h += "<div style='background:" + col + ";padding:14px;border-radius:10px;text-align:center;font-weight:800'>" + dec + " - " + str(score) + "/100</div><br>"
            h += "<div style='background:#12161c;padding:14px;border-radius:12px'>"
            h += "<b>Entry Zone:</b> $" + str(el) + " - $" + str(eh)
            h += "<br><b>Entry:</b> $" + str(entry)
            h += "<br><b>Stop:</b> $" + str(stop)
            h += "<br><b>Target 1:</b> $" + str(t1)
            h += "<br><b>Target 2:</b> $" + str(t2)
            h += "</div><br>"
            h += "<a href='/?symbol=" + sym_tv + "&view=chart&bot=1' style='display:block;text-align:center;background:#2962ff;color:white;padding:14px;border-radius:10px;text-decoration:none'>Show on Chart</a>"
        if view == "chart":
            h += "<div style='background:#12161c;padding:10px;border-radius:12px'>"
            h += "<div id='tv' style='height:600px'></div>"
            h += "<script src='https://s3.tradingview.com/tv.js'></script>"
            h += "<script>new TradingView.widget({width:'100%',height:600,symbol:'" + sym_tv + "',interval:'5',theme:'dark',container_id:'tv'});</script>"
            h += "</div>"
        h += "<p style='text-align:center;color:#888;font-size:12px'>For education only</p></body></html>"
        return h
    except Exception as e:
        return "<h2>Error: " + str(e) + "</h2><a href='/'>Back</a>"
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
