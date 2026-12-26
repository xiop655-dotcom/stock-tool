from flask import Flask, request
import os, json, requests
import pandas as pd
app = Flask(__name__)
STOCKS = {"NASDAQ:NVDA":"انفيديا","NASDAQ:AAPL":"ابل","NASDAQ:MSFT":"مايكروسوفت","NASDAQ:TSLA":"تسلا","NASDAQ:AMZN":"امازون","NASDAQ:GOOGL":"قوقل","NASDAQ:META":"ميتا","NASDAQ:AMD":"AMD","NASDAQ:ARM":"ارم","NASDAQ:NFLX":"نتفليكس","NYSE:SNAP":"سناب"}
def get_info(symbol_clean):
    try:
        url = "https://query1.finance.yahoo.com/v8/finance/chart/" + symbol_clean + "?range=1y&interval=1d"
        r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, timeout=10)
        j = r.json()
        res = j['chart']['result'][0]
        q = res['indicators']['quote'][0]
        df = pd.DataFrame({"Close":q['close'],"High":q['high'],"Low":q['low'],"Volume":q['volume']})
        df = df.dropna()
        close = df['Close']
        price = float(res['meta'].get('regularMarketPrice') or close.iloc[-1])
        prev = float(res['meta'].get('previousClose') or close.iloc[-2])
        chg = round((price-prev)/prev*100,2)
        ema20 = float(close.ewm(span=20).mean().iloc[-1])
        ema50 = float(close.ewm(span=50).mean().iloc[-1])
        d = close.diff()
        g = d.where(d>0,0).rolling(14).mean()
        l = -d.where(d<0,0).rolling(14).mean()
        rsi = float(100 - (100/(1+(g/l))).iloc[-1])
        support = float(close.tail(60).min())
        resist = float(close.tail(60).max())
        atr = float((df['High']-df['Low']).rolling(14).mean().iloc[-1])
        hl2 = (df['High'] + df['Low']) / 2
        atr2 = (df['High'] - df['Low']).rolling(10).mean()
        up = hl2 + (3 * atr2)
