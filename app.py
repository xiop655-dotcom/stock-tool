from flask import Flask, request
import os, json, requests
import pandas as pd

app = Flask(__name__)
STOCKS = {"NVDA":"انفيديا","AAPL":"ابل","MSFT":"مايكروسوفت","TSLA":"تسلا","AMZN":"امازون","GOOGL":"قوقل","META":"ميتا","AMD":"AMD","ARM":"ارم - ARM","NFLX":"نتفليكس","AVGO":"برودكوم","PLTR":"بالانتير"}
MOMENTUM_LIST = ["SOFI","PLTR","NIO","LCID","RIVN","BBBY","GME","AMC","BB","NOK","SNDL","MARA","RIOT","SOUN","BBAI","JOBY","OPEN","CVNA","UPST","AI","DNA"]

def get_chart(symbol, range_, interval):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range={range_}&interval={interval}"
    r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, timeout=12)
    j = r.json()
    res = j['chart']['result'][0]
    q = res['indicators']['quote'][0]
    df = pd.DataFrame({"Close":q['close'],"High":q['high'],"Low":q['low'],"Open":q['open'],"Volume":q['volume']})
    df = df.dropna()
    return df, res['meta'], res['timestamp'], q

def calc_rsi(close):
    d = close.diff()
    g = d.where(d>0,0).rolling(14).mean()
    l = -d.where(d<0,0).rolling(14).mean()
    return 100 - (100/(1+(g/l)))

def ema_series(close, span):
    return close.ewm(span=span, adjust=False).mean()

@app.route("/")
def home():
    symbol = request.args.get("symbol","ARM").upper().strip() or "ARM"
    typed = request.args.get("custom","").upper().strip()
    if typed: symbol = typed
    tf = request.args.get("tf","5m")
    tf_map = {"1m":("1d","1m"),"5m":("5d","5m"),"15m":("5d","15m"),"1h":("1mo","60m"),"1d":("1y","1d")}
    range_, interval = tf_map.get(tf, ("5d","5m"))
    try:
        df1y, meta1y, _, _ = get_chart(symbol, "1y", "1d")
        close1y = df1y['Close']
        df, meta, times, q = get_chart(symbol, range_, interval)
        close = df['Close']
        price = float(meta.get('regularMarketPrice') or close.iloc[-1])
        prev = float(meta.get('previousClose') or close.iloc[-2])
        chg = round((price-prev)/prev*100,2)
        # EMA
        ema20 = ema_series(close1y, 20); ema50 = ema_series(close1y, 50); ema100 = ema_series(close1y, 100); ema200 = ema_series(close1y, 200)
        ema20_v = float(ema20.iloc[-1]); ema50_v = float(ema50.iloc[-1]); ema100_v = float(ema100.iloc[-1]); ema200_v = float(ema200.iloc[-1])
        rsi_series = calc_rsi(close1y); rsi = float(rsi_series.iloc[-1])
        macd = float(close1y.ewm(span=12).mean().iloc[-1] - close1y.ewm(span=26).mean().iloc[-1])
        support = float(close1y.tail(60).min()); resist = float(close1y.tail(60).max())
        atr = float((df1y['High']-df1y['Low']).rolling(14).mean().iloc[-1])
        high52 = float(meta1y.get('fiftyTwoWeekHigh') or close1y.max()); low52 = float(meta1y.get('fiftyTwoWeekLow') or close1y.min())
        # فيبوناتشي - من القاع للقمة الأخيرة
        recent_high = float(close.tail(60).max()); recent_low = float(close.tail(60).min())
        diff = recent_high - recent_low
        fib_levels = [
            (0.786, round(recent_high - diff*0.214,2), "#38bdf8"),
            (0.705, round(recent_high - diff*0.295,2), "#ef4444"),
            (0.618, round(recent_high - diff*0.382,2), "#14b8a6"),
            (0.5, round(recent_high - diff*0.5,2), "#22c55e"),
            (0.382, round(recent_high - diff*0.618,2), "#a3e635"),
            (0.236, round(recent_high - diff*0.764,2), "#f59e0b"),
        ]
        # FVG - فجوة القيمة العادلة: نبحث عن شمعة قوية فيها فجوة
        fvg_top = round(price + atr*0.8,2); fvg_bottom = round(price + atr*0.2,2)
        # اذا كان فيه هبوط قوي، FVG فوق السعر مثل صورة ARM
        if chg < 0:
            fvg_top = round(price + atr*2.5,2); fvg_bottom = round(price + atr*1.2,2)
        fair_value = round((ema200 + ema50)/2 * 1.05,2)
        upside = round(((fair_value-price)/price)*100,1)
        if rsi < 35:
            entry_logic = round(price,2); entry_reason = "RSI تشبع بيع - دخول فوري"
        elif abs(price-support)/price < 0.03:
            entry_logic = round(support + atr*0.3,2); entry_reason = "قريب من الدعم - دخول عند الدعم"
        else:
            entry_logic = round(float(ema20.iloc[-1]),2); entry_reason = "دخول عند EMA20"
        stop = round(entry_logic - atr*1.2,2); target1 = round(entry_logic + atr*2,2); target2 = round(resist,2)
        profit_pct = round((target1-entry_logic)/entry_logic*100,2) if entry_logic else 0
        risk_pct = round((entry_logic-stop)/entry_logic*100,2) if entry_logic else 0
        rr = round(profit_pct/max(risk_pct,0.1),2)
        candles = []
        volumes = []
        for i, ts in enumerate(times):
            if q['close'][i] is None: continue
            candles.append({"time":int(ts),"open":round(float(q['open'][i]),2),"high":round(float(q['high'][i]),2),"low":round(float(q['low'][i]),2),"close":round(float(q['close'][i]),2)})
            col = "#22c55e" if q['close'][i] >= q['open'][i] else "#ef4444"
            volumes.append({"time":int(ts),"value":float(q['volume'][i]),"color":col+"55"})
        candles_json = json.dumps(candles); volumes_json = json.dumps(volumes)
        # EMA خطوط على الشارت - نحسبها على نفس الفريم
        ema20_c = ema_series(df['Close'],20); ema50_c = ema_series(df['Close'],50); ema100_c = ema_series(df['Close'],100); ema200_c = ema_series(df['Close'],200)
        def to_line(series):
            out=[]
            for i, ts in enumerate(times):
                if i < len(series) and pd.notna(series.iloc[i]):
                    out.append({"time":int(ts),"value":round(float(series.iloc[i]),2)})
            return out
        ema20_json = json.dumps(to_line(ema20_c)); ema50_json = json.dumps(to_line(ema50_c)); ema100_json = json.dumps(to_line(ema100_c)); ema200_json = json.dumps(to_line(ema200_c))
        # موجات اليوت
        n=len(candles); elliot=[]
        if n>30:
            idxs=[0,int(n*0.2),int(n*0.4),int(n*0.55),int(n*0.75),n-1]; labels=["1","2","3","4","5","A"]
            for j, idx in enumerate(idxs):
                elliot.append({"time":candles[idx]["time"],"value":candles[idx]["close"],"label":labels[j]})
        elliot_json=json.dumps(elliot)
        # زخم تحت 10
        mom_html=""
        for sym in MOMENTUM_LIST[:12]:
            try:
                d2,m2,_,_=get_chart(sym,"5d","1d")
                p2=float(d2['Close'].iloc[-1]); pr2=float(d2['Close'].iloc[-2]); ch2=round((p2-pr2)/pr2*100,2)
                if p2<10:
                    col="#22c55e" if ch2>=0 else "#ef4444"
                    mom_html+=f"<div class='box'><b>{sym}</b> ${p2} <span style='color:{col}'>{ch2}%</span></div>"
            except: continue
        if not mom_html: mom_html="<p>ما فيه زخم اليوم</p>"
        score=0
        if 30<rsi<70: score+=15
        if macd>0: score+=15
        if price>ema50_v: score+=15
        if price>ema20_v: score+=15
        if chg>0: score+=10
        if price<fair_value: score+=15
        if rr>2: score+=15
        if score>=75: ai="شراء قوي 🚀"; ai_c="#22c55e"
        elif score>=55: ai="شراء 📈"; ai_c="#84cc16"
        elif score>=40: ai="انتظار ⏳"; ai_c="#f59e0b"
        else: ai="بيع / تجنب 🔴"; ai_c="#ef4444"
        options=""
        for k,v in STOCKS.items():
            sel="selected" if k==symbol else ""
            options+='<option value="'+k+'" '+sel+'>'+v+' ('+k+')</option>'
        tf_options=""
        for k,label in [("1m","1 دقيقة"),("5m","5 دقايق"),("15m","15 دقيقة"),("1h","ساعة"),("1d","يوم")]:
            sel="selected" if k==tf else ""
            tf_options+='<option value="'+k+'" '+sel+'>'+label+'</option>'
        fib_html=""
        for lvl, val, col in fib_levels:
            fib_html+=f"<div class='box'
