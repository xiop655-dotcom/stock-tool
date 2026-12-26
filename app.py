from flask import Flask, request
import os, json, requests
import pandas as pd
import numpy as np

app = Flask(__name__)
STOCKS = {"NVDA":"انفيديا","AAPL":"ابل","MSFT":"مايكروسوفت","TSLA":"تسلا","AMZN":"امازون","GOOGL":"قوقل","META":"ميتا","AMD":"AMD","NFLX":"نتفليكس","AVGO":"برودكوم","PLTR":"بالانتير","COIN":"كوين بيس"}
# اسهم زخم رخيصة - تحت 10$ غالبا
MOMENTUM_LIST = ["SOFI","PLTR","NIO","LCID","RIVN","BBBY","GME","AMC","BB","NOK","SNDL","TLRY","MARA","RIOT","CLSK","SOUN","BBAI","JOBY","ACHR","FFIE","NKLA","MULN","GPRO","OPEN","CVNA","UPST","AI","SOUN","DNA","CGC","ACB"]

def get_chart(symbol, range_, interval):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range={range_}&interval={interval}"
    r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, timeout=12)
    j = r.json()
    res = j['chart']['result'][0]
    q = res['indicators']['quote'][0]
    df = pd.DataFrame({"Close":q['close'],"High":q['high'],"Low":q['low'],"Open":q['open'],"Volume":q['volume']})
    df = df.dropna()
    return df, res['meta'], res['timestamp'], q

def calc_rsi(close, period=14):
    d = close.diff()
    g = d.where(d>0,0).rolling(period).mean()
    l = -d.where(d<0,0).rolling(period).mean()
    rs = g/l
    return 100 - (100/(1+rs))

def get_momentum():
    out = []
    for sym in MOMENTUM_LIST[:20]:
        try:
            df, meta, _, _ = get_chart(sym, "5d", "1d")
            if len(df)<2: continue
            price = float(df['Close'].iloc[-1]); prev = float(df['Close'].iloc[-2])
            chg = round((price-prev)/prev*100,2)
            vol = float(df['Volume'].iloc[-1]); avg_vol = float(df['Volume'].mean())
            vol_ratio = round(vol/avg_vol,2) if avg_vol else 0
            # زخم = تغير + حجم عالي + سعر تحت 10
            if price < 10 and vol_ratio > 1.2:
                out.append({"sym":sym,"price":price,"chg":chg,"vol_ratio":vol_ratio,"score":round(chg+vol_ratio*5,1)})
        except:
            continue
    out = sorted(out, key=lambda x: x['score'], reverse=True)[:8]
    return out

@app.route("/")
def home():
    symbol = request.args.get("symbol","NVDA").upper().strip() or "NVDA"
    typed = request.args.get("custom","").upper().strip()
    if typed: symbol = typed
    tf = request.args.get("tf","5m")
    tf_map = {"1m":("1d","1m"),"5m":("5d","5m"),"15m":("5d","15m"),"1h":("1mo","60m"),"1d":("1y","1d")}
    range_, interval = tf_map.get(tf, ("5d","5m"))
    invest = request.args.get("invest","1000")
    try: invest_f = float(invest)
    except: invest_f = 1000
    try:
        df1y, meta1y, _, _ = get_chart(symbol, "1y", "1d")
        close1y = df1y['Close']
        df, meta, times, q = get_chart(symbol, range_, interval)
        close = df['Close']
        price = float(meta.get('regularMarketPrice') or close.iloc[-1])
        prev = float(meta.get('previousClose') or close.iloc[-2])
        chg = round((price-prev)/prev*100,2)
        sma20 = float(close1y.rolling(20).mean().iloc[-1]); sma50 = float(close1y.rolling(50).mean().iloc[-1]); sma200 = float(close1y.rolling(200).mean().iloc[-1]) if len(close1y)>200 else float(close1y.mean())
        rsi_series = calc_rsi(close1y)
        rsi = float(rsi_series.iloc[-1])
        rsi_all = [round(float(x),1) if not pd.isna(x) else 50 for x in rsi_series.tail(100)]
        macd = float(close1y.ewm(span=12).mean().iloc[-1] - close1y.ewm(span=26).mean().iloc[-1])
        support = float(close1y.tail(60).min()); resist = float(close1y.tail(60).max())
        atr = float((df1y['High']-df1y['Low']).rolling(14).mean().iloc[-1])
        high52 = float(meta1y.get('fiftyTwoWeekHigh') or close1y.max()); low52 = float(meta1y.get('fiftyTwoWeekLow') or close1y.min())
        fair_value = round((sma200 + sma50)/2 * 1.05,2)
        upside = round(((fair_value-price)/price)*100,1)
        # دخول منطقي - يجمع 3 شروط
        # اذا RSI < 35: دخول عند السعر الحالي لانه تشبع بيع
        # اذا السعر قريب من الدعم: دخول عند الدعم
        # اذا السعر فوق SMA20: دخول عند SMA20
        if rsi < 35:
            entry_logic = round(price,2); entry_reason = "RSI تشبع بيع ("+str(round(rsi,1))+") - دخول فوري منطقي"
        elif abs(price - support)/price < 0.03:
            entry_logic = round(support + atr*0.3,2); entry_reason = "السعر قريب من الدعم - دخول عند الدعم"
        elif price > sma20:
            entry_logic = round(sma20,2); entry_reason = "السعر فوق SMA20 - انتظر رجوع لـ SMA20"
        else:
            entry_logic = round(support + atr*0.5,2); entry_reason = "دخول عند الدعم + ATR"
        stop = round(entry_logic - atr*1.2,2)
        target1 = round(entry_logic + atr*2,2)
        target2 = round(resist,2)
        profit_pct = round((target1-entry_logic)/entry_logic*100,2) if entry_logic else 0
        risk_pct = round((entry_logic-stop)/entry_logic*100,2) if entry_logic else 0
        rr = round(profit_pct/max(risk_pct,0
