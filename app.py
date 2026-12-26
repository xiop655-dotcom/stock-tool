from flask import Flask, request
import yfinance as yf
import os, json
import pandas as pd

app = Flask(__name__)

STOCKS = {"NVDA":"انفيديا","AAPL":"ابل","MSFT":"مايكروسوفت","TSLA":"تسلا","AMZN":"امازون","GOOGL":"قوقل","META":"ميتا","AMD":"AMD","NFLX":"نتفليكس","AVGO":"برودكوم"}

def calc_rsi(close, period=14):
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
        pe = info.get('trailingPE') or 0
        peg = info.get('pegRatio') or 0
        pb = info.get('priceToBook') or 0
        roe = info.get('returnOnEquity') or 0
        debt = info.get('debtToEquity') or 0
        cap = info.get('marketCap') or 0
        high52 = info.get('fiftyTwoWeekHigh') or 0
        low52 = info.get('fiftyTwoWeekLow') or 0
        div = info.get('dividendYield') or 0
        name = info.get('longName') or symbol
        eps = info.get('trailingEps') or 0
        rev = info.get('totalRevenue') or 0
        margin = info.get('profitMargins') or 0
        sma20 = float(close.rolling(20).mean().iloc[-1])
        sma50 = float(close.rolling(50).mean().iloc[-1])
        sma200 = float(close.rolling(200).mean().iloc[-1]) if len(close)>200 else float(close.mean())
        ema12 = float(close.ewm(span=12).mean().iloc[-1])
        ema26 = float(close.ewm(span=26).mean().iloc[-1])
        macd = ema12-ema26
        rsi = float(calc_rsi(close).iloc[-1])
        std = float(close.rolling(20).std().iloc[-1])
        bb_up = sma20 + 2*std
        bb_low = sma20 - 2*std
        atr = float(hist['High'].sub(hist['Low']).rolling(14).mean().iloc[-1])
        avg_vol = float(vol.mean())
        last_vol = float(vol.iloc[-1])
        support = float(close.tail(60).min())
        resist = float(close.tail(60).max())
        chg6 = round(((prices[-1]-prices[-120])/prices[-120]*100),2) if len(prices)>120 else 0
        chg1y = round(((prices[-1]-prices[0])/prices[0]*100),2) if prices else 0
        if rsi > 70:
            rsi_t = "تشبع شراء - احتمال تصحيح"
        elif rsi < 30:
            rsi_t = "تشبع بيع - فرصة ارتداد"
        else:
            rsi_t = "متوازن"
        macd_t = "ايجابي - زخم صاعد" if macd>0 else "سلبي - زخم هابط"
        sma_t = "السعر فوق المتوسطات - صاعد" if price > sma50 and price > sma200 else "السعر تحت المتوسطات - هابط"
        if price >= bb_up:
            bb_t = "عند الحد العلوي"
        elif price <= bb_low:
            bb_t = "عند الحد السفلي"
        else:
            bb_t = "داخل القناة"
        if price > sma50:
            elliot_wave = "موجة دافعة 3 او 5"
            elliot = "السهم في موجة دافعة صاعدة - الموجة 3 هي الاقوى"
        else:
            elliot_wave = "موجة تصحيحية A-B-C"
            elliot = "السهم في موجة تصحيحية - ممكن يكون بالموجة 2 او 4 او C"
        score = 0
        if 30 < rsi < 70: score += 10
        if macd > 0: score += 15
        if price > sma50: score += 15
        if price > sma200: score += 15
        if pe and pe < 30: score += 15
        if roe and roe > 0.15: score += 15
        if chg6 > 0: score += 15
        if score >= 70:
            verdict = "ايجابي قوي - الاتجاه يدعم الصعود"
        elif score >= 50:
            verdict = "ايجابي متوسط - انتظر تأكيد"
        else:
            verdict = "سلبي - الحذر واجب"
        options = ""
        for k,v in STOCKS.items():
            sel = "selected" if k==symbol else ""
            options += '<option value="'+k+'" '+sel+'>'+v+' ('+k+')</option>'
        dates_json = json.dumps(dates)
        prices_json = json.dumps(prices)
        html = "<html dir='rtl'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
        html += "<script src='https://cdn.jsdelivr.net/npm/chart.js'></script>"
        html += "<style>body{font-family:sans-serif;background:#0f172a;color:white;padding:12px} .card{background:#1e293b;padding:14px;border-radius:14px;margin-bottom:10px} .big{font-size:30px;font-weight:bold} .grid{display:grid;grid-template-columns:1fr 1fr;gap:10px} .box{background:#334155;padding:10px;border-radius:10px} select,input,button{padding:12px;border-radius:10px;border:none;font-size:16px;width:100%;margin-top:8px} button{background:#22c55e;color:white;font-weight:bold}</style></head><body>"
        html += "<h2>محلل الاسهم الاحترافي</h2>"
        html += "<div class='card'><form method='get'><select name='symbol'>"+options+"</select><input name='symbol' placeholder='او اكتب رمز: NVDA...'><button>عرض التحليل</button></form></div>"
        html += "<div class='card'><b>"+name+" ("+symbol+")</b><div class='big'>$"+str(round(price,2))+"</div><div>تغير 6 شهور: "+str(chg6)+"% | سنة: "+str(chg1y)+"%</div><div style='background:#22c55e;padding:10px;border-radius:10px;margin-top:8px;font-weight:bold'>النتيجة: "+str(score)+"/100 - "+verdict+"</div></div>"
        html += "<div class='card'><canvas id='c'></canvas></div>"
        html += "<div class='card'><h3>التحليل الفني</h3><div class='grid'>"
        html += "<div class='box'>RSI: <b>"+str(round(rsi,1))+"</b><br>"+rsi_t+"</div>"
        html += "<div class='box'>MACD: <b>"+str(round(macd,2))+"</b><br>"+macd_t+"</div>"
        html += "<div class='box'>SMA 20: $"+str(round(sma20,2))+"<br>SMA 50: $"+str(round(sma50,2))+"<br>SMA 200: $"+str(round(sma200,2))+"<br>"+sma_t+"</div>"
        html += "<div class='box'>Bollinger علوي $"+str(round(bb_up,2))+"<br>سفلي $"+str(round(bb_low,2))+"<br>"+bb_t+"</div>"
        html += "<div class='box'>الدعم: $"+str(round(support,2))+"<br>المقاومة: $"+str(round(resist,2))+"</div>"
        html += "<div class='box'>ATR: $"+str(round(atr,2))+"<br>حجم اليوم: "+str(int(last_vol))+"<br>متوسط: "+str(int(avg_vol))+"</div>"
        html += "</div></div>"
        html += "<div class='card'><h3>موجات اليوت</h3><p><b>"+elliot_wave+"</b></p><p>"+elliot+"</p></div>"
        html += "<div class='card'><h3>التحليل المالي</h3><div class='grid'>"
        html += "<div class='box'>P/E: "+str(round(pe,2))+"</div><div class='box'>PEG: "+str(round(peg,2))+"</div>"
        html += "<div class='box'>P/B: "+str(round(pb,2))+"</div><div class='box'>EPS: $"+str(round(eps,2))+"</div>"
        html += "<div class='box'>ROE: "+str(round(roe*100,1))+"%</div><div class='box'>هامش الربح: "+str(round(margin*100,1))+"%</div>"
        html += "<div class='box'>الدين: "+str(round(debt,2))+"</div><div class='box'>توزيعات: "+str(round(div*100,2))+"%</div>"
        html += "<div class='box'>القيمة السوقية: $"+str(round(cap/1e12,2))+" تريليون</div><div class='box'>الايرادات: $"+str(round(rev/1e9,1))+" مليار</div>"
        html += "<div class='box'>اعلى سنة: $"+str(round(high52,2))+"</div><div class='box'>اقل سنة: $"+str(round(low52,2))+"</div>"
        html += "</div></div>"
        html += "<p style='font-size:12px;color:#94a3b8;text-align:center'>تحليل آلي للتعليم، مو توصية شراء او بيع.</p>"
        html += "<script>var labels="+dates_json+"; var dataPrices="+prices_json+"; new Chart(document.getElementById('c'),{type:'line',data:{labels:labels,datasets:[{label:'سعر "+symbol+"',data:dataPrices,borderColor:'#22c55e',backgroundColor:'rgba(34,197,94,0.2)',fill:true,tension:0.3}]},options:{plugins:{legend:{labels:{color:'white'}}},scales:{x:{ticks:{color:'white',maxTicksLimit:6}},y:{ticks:{color:'white'}}}}});</script></body></html>"
        return html
    except Exception as e:
        return "<h2>خطأ: "+str(e)+"</h2><a href='/'>ارجع</a>"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",10000)))
