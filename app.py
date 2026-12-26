from flask import Flask, request
import yfinance as yf
import os, json
import pandas as pd
import numpy as np

app = Flask(__name__)

STOCKS = {"NVDA":"انفيديا","AAPL":"ابل","MSFT":"مايكروسوفت","TSLA":"تسلا","AMZN":"امازون","GOOGL":"قوقل","META":"ميتا","AMD":"AMD","NFLX":"نتفليكس","AVGO":"برودكوم"}

def rsi_calc(close, period=14):
    delta = close.diff()
    gain = delta.where(delta>0,0).rolling(period).mean()
    loss = -delta.where(delta<0,0).rolling(period).mean()
    rs = gain/loss
    return 100 - (100/(1+rs))

@app.route("/")
def home():
    symbol = request.args.get("symbol","NVDA").upper().strip() or "NVDA"
    try:
        tk = yf.Ticker(symbol)
        info = tk.info
        hist = tk.history(period="1y")
        close = hist['Close']
        dates = [str(d)[:10] for d in hist.index]
        prices = [round(float(x),2) for x in close]
        vol = hist['Volume']

        price = float(info.get('currentPrice') or prices[-1])
        pe = info.get('trailingPE',0) or 0
        peg = info.get('pegRatio',0) or 0
        pb = info.get('priceToBook',0) or 0
        roe = info.get('returnOnEquity',0) or 0
        debt = info.get('debtToEquity',0) or 0
        cap = info.get('marketCap',0) or 0
        high52 = info.get('fiftyTwoWeekHigh',0) or 0
        low52 = info.get('fiftyTwoWeekLow',0) or 0
        div = info.get('dividendYield',0) or 0
        name = info.get('longName', symbol)
        eps = info.get('trailingEps',0) or 0
        rev = info.get('totalRevenue',0) or 0
        margin = info.get('profitMargins',0) or 0

        # --- فني ---
        sma20 = close.rolling(20).mean().iloc[-1]
        sma50 = close.rolling(50).mean().iloc[-1]
        sma200 = close.rolling(200).mean().iloc[-1] if len(close)>200 else close.mean()
        ema12 = close.ewm(span=12).mean().iloc[-1]
        ema26 = close.ewm(span=26).mean().iloc[-1]
        macd = ema12-ema26
        signal = close.ewm(span=12).mean().diff().ewm(span=9).mean().iloc[-1]
        rsi = float(rsi_calc(close).iloc[-1])
        std = close.rolling(20).std().iloc[-1]
        bb_up = sma20 + 2*std
        bb_low = sma20 - 2*std
        atr = float(hist['High'].sub(hist['Low']).rolling(14).mean().iloc[-1])
        avg_vol = float(vol.mean())
        last_vol = float(vol.iloc[-1])
        support = float(close.tail(60).min())
        resist = float(close.tail(60).max())
        chg6 = round(((prices[-1]-prices[-120])/prices[-120]*100),2) if len(prices)>120 else 0
        chg1y = round(((prices[-1]-prices[0])/prices[0]*100),2) if prices else 0

        # RSI تفسير
        if rsi > 70: rsi_t="تشبع شراء - احتمال تصحيح 🔴"
        elif rsi < 30: rsi_t="تشبع بيع - فرصة ارتداد 🟢"
        else: rsi_t="متوازن 🟡"
        # MACD
        macd_t = "إيجابي - زخم صاعد 🟢" if macd>0 else "سلبي - زخم هابط 🔴"
        # SMA
        sma_t = "السعر فوق المتوسطات - اتجاه صاعد 🟢" if price > sma50 and price > sma200 else "السعر تحت المتوسطات - اتجاه هابط 🔴"
        # Bollinger
        if price >= bb_up: bb_t="عند الحد العلوي - ممكن تهدئة"
        elif price <= bb_low: bb_t="عند الحد السفلي - ممكن ارتداد"
        else: bb_t="داخل القناة - طبيعي"
        # موجات اليوت - تبسيط
        # نحدد 5 موجات: نبحث عن قمم وقيعان
        # موجة 1: بداية لنهاية الصعود الاول، 2: تصحيح، 3: اقوى موجة، 4: تصحيح، 5: اخيرة
        # حساب تقريبي: نقسم السنة لـ 5 اقسام
        n=len(prices)
        w = [prices[int(n*0.2)], prices[int(n*0.4)], prices[int(n*0.6)], prices[int(n*0.8)], prices[-1]]
        if w[2] > w[0] and w[2] > w[4]:
            elliot = "نحن غالباً في الموجة 4 أو 5 - الموجة 3 كانت الأقوى، انتبه للتصحيح"
            elliot_wave = "الموجة 4 / 5"
        elif price > sma50:
            elliot = "السهم في موجة دافعة صاعدة - ممكن يكون بالموجة 3 أو 5"
            elliot_wave = "موجة دافعة 3 أو 5"
        else:
            elliot = "السهم في موجة تصحيحية - ممكن يكون بالموجة 2 أو 4 أو C"
            elliot_wave = "موجة تصحيحية A-B-C"
        # تقييم عام
        score = 0
        if rsi<70 and rsi>30: score+=10
        if macd>0: score+=15
        if price>sma50: score+=15
        if price>sma200: score+=15
        if pe and pe<30: score+=15
        if roe and roe>0.15: score+=15
        if chg6>0: score+=15
        if score>=70: verdict="إيجابي قوي 🟢 - الاتجاه يدعم الصعود"
        elif score>=50: verdict="إيجابي متوسط 🟡 - انتظر تأكيد"
        else: verdict="سلبي 🔴 - الحذر واجب"

        options = "".join([f'<option value="{k}" {"selected" if k==symbol else ""}>{v} ({k})</option>' for k,v in STOCKS.items()])

        return f"""
        <html dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
        <style>body{{font-family:sans-serif;background:#0f172a;color:white;padding:12px}} .card{{background:#1e293b;padding:14px;border-radius:14px;margin-bottom:10px}} .big{{font-size:30px;font-weight:bold}} .grid{{display:grid;grid-template-columns:1fr 1fr;gap:10px}} .box{{background:#334155;padding:10px;border-radius:10px}} select,input,button{{padding:12px;border-radius:10px;border:none;font-size:16px;width:100%;margin-top:8px}} button{{background:#22c55e;color:white;font-weight:bold}} h3{{margin-top:0}}</style></head>
        <body>
        <h2>📊 محلل الأسهم الاحترافي</h2>
        <div class="card"><form method="get"><select name="symbol">{options}</select><input name="symbol" placeholder="أو اكتب رمز: NVDA..."><button>عرض التحليل 🔍</button></form></div>
        <div class="card"><b>{name} ({symbol})</b><div class="big">${price:.2f}</div><div>تغير 6 شهور: {chg6}% | سنة: {chg1y}%</div><div style="background:#22c55e;padding:10px;border-radius:10px;margin-top:8px;font-weight:bold">النتيجة: {score}/100 - {verdict}</div></div>
        <div class="card"><canvas id="c"></canvas></div>
        <div class="card"><h3>📈 التحليل الفني</h3><div class="grid">
        <div class="box">RSI (14): <b>{rsi:.1f}</b><br>{rsi_t}</div>
        <div class="box">MACD: <b>{macd:.2f}</b><br>{macd_t}</div>
        <div class="box">SMA 20: ${sma20:.2f}<br>SMA 50: ${sma50:.2f}<br>SMA 200: ${sma200:.2f}<br>{sma_t}</div>
        <div class="box">Bollinger: <br>علوي ${bb_up:.2f}<br>سفلي ${bb_low:.2f}<br>{bb_t}</div>
        <div class="box">الدعم: ${support:.2f}<br>المقاومة: ${resist:.2f}</div>
        <div class="box">ATR (التذبذب): ${atr:.2f}<br>حجم اليوم: {int(last_vol):,}<br>متوسط الحجم: {int(avg_vol):,}</div>
        </div></div>
        <div class="card"><h3>🌊 موجات إليوت</h3><p><b>{elliot_wave}</b></p><p>{elliot}</p><p style
