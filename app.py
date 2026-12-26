from flask import Flask, request
import os, requests
import pandas as pd
import math

app = Flask(__name__)
POPULAR = {
"NASDAQ:NVDA":"NVIDIA - انفيديا",
"NASDAQ:AAPL":"Apple - ابل",
"NASDAQ:MSFT":"Microsoft - مايكروسوفت",
"NASDAQ:TSLA":"Tesla - تسلا",
"NASDAQ:AMZN":"Amazon - امازون",
"NASDAQ:GOOGL":"Google - قوقل",
"NASDAQ:META":"Meta - ميتا",
"NASDAQ:AMD":"AMD",
"NASDAQ:ARM":"Arm - ارم",
"NASDAQ:NFLX":"Netflix - نتفليكس",
"NYSE:SNAP":"Snap - سناب",
"NYSE:COIN":"Coinbase - كوين بيس",
"NYSE:PLTR":"Palantir - بالانتير",
}

def get_df(sym):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + sym + "?range=1y&interval=1d"
    r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, timeout=12)
    j = r.json()
    res = j['chart']['result'][0]
    q = res['indicators']['quote'][0]
    df = pd.DataFrame({"Close":q['close'],"High":q['high'],"Low":q['low'],"Open":q['open'],"Volume":q['volume']})
    return df.dropna(), res['meta']

def calc_rsi(close):
    d = close.diff(); g = d.where(d>0,0).rolling(14).mean(); l = -d.where(d<0,0).rolling(14).mean()
    return 100 - (100/(1+(g/l)))

def supertrend(df):
    hl2 = (df['High'] + df['Low']) / 2
    atr = (df['High'] - df['Low']).rolling(10).mean()
    upper = hl2 + (3 * atr); lower = hl2 - (3 * atr)
    trend = [1]*len(df); st=[0]*len(df)
    for i in range(1,len(df)):
        if df['Close'].iloc[i] > upper.iloc[i-1]: trend[i]=1
        elif df['Close'].iloc[i] < lower.iloc[i-1]: trend[i]=-1
        else: trend[i]=trend[i-1]
        st[i]=float(lower.iloc[i]) if trend[i]==1 else float(upper.iloc[i])
    return st[-1], trend[-1], float(atr.iloc[-1])

@app.route("/")
def home():
    symbol_tv = request.args.get("symbol","NASDAQ:ARM")
    symbol_clean = symbol_tv.split(":")[-1]
    typed = request.args.get("custom","").upper().strip()
    if typed:
        symbol_clean = typed; symbol_tv = "NASDAQ:"+typed
    tf = request.args.get("tf","5")
    view = request.args.get("view","home")
    bot = request.args.get("bot","0")=="1"
    try:
        df, meta = get_df(symbol_clean)
        close = df['Close']
        price = float(meta.get('regularMarketPrice') or close.iloc[-1])
        prev = float(meta.get('previousClose') or close.iloc[-2])
        chg = round((price-prev)/prev*100,2)
        # --- كل التحاليل ---
        ema20 = close.ewm(span=20).mean(); ema50 = close.ewm(span=50).mean(); ema100 = close.ewm(span=100).mean(); ema200 = close.ewm(span=200).mean()
        ema20_v=float(ema20.iloc[-1]); ema50_v=float(ema50.iloc[-1]); ema100_v=float(ema100.iloc[-1]); ema200_v=float(ema200.iloc[-1])
        sma20_v=float(close.rolling(20).mean().iloc[-1])
        rsi_v=float(calc_rsi(close).iloc[-1])
        macd_line = close.ewm(span=12).mean() - close.ewm(span=26).mean()
        macd_v=float(macd_line.iloc[-1]); macd_sig=float(macd_line.ewm(span=9).mean().iloc[-1])
        bb_mid=float(close.rolling(20).mean().iloc[-1]); bb_std=float(close.rolling(20).std().iloc[-1]); bb_up=bb_mid+2*bb_std; bb_low=bb_mid-2*bb_std
        support=float(close.tail(60).min()); resist=float(close.tail(60).max())
        st_val, st_trend, atr = supertrend(df)
        vwap=float((df['Close']*df['Volume']).sum()/df['Volume'].sum()) if df['Volume'].sum()>0 else price
        last_vol=float(df['Volume'].iloc[-1]); avg_vol=float(df['Volume'].mean()); vol_ratio=round(last_vol/avg_vol,2)
        money=1 if price>prev and last_vol>avg_vol else -1 if price<prev and last_vol>avg_vol else 0
        recent_high=float(close.tail(60).max()); recent_low=float(close.tail(60).min()); diff=recent_high-recent_low
        fib_618=round(recent_high-diff*0.382,2); fib_50=round(recent_high-diff*0.5,2); fib_382=round(recent_high-diff*0.618,2)
        fvg_top=round(price+atr*2.5,2); fvg_bot=round(price+atr*1.2,2)
        fair=round((ema200_v+ema50_v)/2*1.05,2)
        # --- منطق البوت - 12 تحليل ---
        analyses=[]
        score=0
        # 1 EMA
        if price>ema20_v and price>ema50_v: score+=10; analyses.append(("EMA 20/50","🟢 شراء","السعر فوق EMA20 و EMA50 - ترند صاعد"))
        elif price<ema20_v: score-=5; analyses.append(("EMA 20/50","🔴 بيع","السعر تحت EMA20 - ضغط بيع"))
        else: analyses.append(("EMA 20/50","🟡 محايد","السعر بين EMA20 و EMA50"))
        # 2 EMA200
        if price>ema200_v: score+=10; analyses.append(("EMA 200","🟢 شراء","السعر فوق EMA200 - ترند طويل صاعد"))
        else: score-=5; analyses.append(("EMA 200","🔴 بيع","السعر تحت EMA200 - ترند طويل هابط"))
        # 3 RSI
        if rsi_v<30: score+=10; analyses.append(("RSI","💚 شراء قوي","RSI "+str(round(rsi_v,1))+" تشبع بيع - ارتداد قريب"))
        elif rsi_v>70: score-=10; analyses.append(("RSI","🔴 بيع","RSI "+str(round(rsi_v,1))+" تشبع شراء - لا تدخل"))
        else: score+=5; analyses.append(("RSI","🟢 متوازن","RSI "+str(round(rsi_v,1))+" متوازن"))
        # 4 MACD
        if macd_v>macd_sig: score+=10; analyses.append(("MACD","🟢 شراء","MACD فوق الإشارة - زخم صاعد"))
        else: score-=5; analyses.append(("MACD","🔴 بيع","MACD تحت الإشارة - زخم هابط"))
        # 5 Bollinger
        if price<bb_low: score+=10; analyses.append(("Bollinger","💚 شراء","السعر لمس الحد السفلي - رخيص"))
        elif price>bb_up: score-=10; analyses.append(("Bollinger","🔴 بيع","السعر لمس الحد العلوي - غالي"))
        else: score+=5; analyses.append(("Bollinger","🟢 داخل الن
