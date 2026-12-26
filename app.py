from flask import Flask, request
import os, requests
import pandas as pd

app = Flask(__name__)

POPULAR = {
"NASDAQ:ARM": "Arm - ارم",
"NASDAQ:NVDA": "NVIDIA - انفيديا",
"NASDAQ:AAPL": "Apple - ابل",
"NASDAQ:TSLA": "Tesla - تسلا",
"NASDAQ:MSFT": "Microsoft - مايكروسوفت",
"NYSE:SNAP": "Snap - سناب",
}

def get_df(sym):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + sym + "?range=1y&interval=1d"
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=12)
    j = r.json()
    res = j["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    df = pd.DataFrame({"Close": q["close"], "High": q["high"], "Low": q["low"], "Volume": q["volume"]})
    return df.dropna(), res["meta"]

def get_st(df):
    hl2 = (df["High"] + df["Low"]) / 2
    atr = (df["High"] - df["Low"]).rolling(10).mean()
    up = hl2 + (3 * atr)
    lo = hl2 - (3 * atr)
    trend = [1] * len(df)
    st = [0] * len(df)
    for i in range(1, len(df)):
        c = df["Close"].iloc[i]
        if c > up.iloc[i-1]:
            trend[i] = 
