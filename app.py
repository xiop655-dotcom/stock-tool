from flask import Flask, request
import os, requests
import pandas as pd

app = Flask(__name__)
STOCKS = {"NASDAQ:NVDA":"انفيديا","NASDAQ:AAPL":"ابل","NASDAQ:MSFT":"مايكروسوفت","NASDAQ:TSLA":"تسلا","NASDAQ:AMZN":"امازون","NASDAQ:GOOGL":"قوقل","NASDAQ:META":"ميتا","NASDAQ:AMD":"AMD","NASDAQ:ARM":"ارم","NASDAQ:NFLX":"نتفليكس"}

def get_df(symbol_clean):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + symbol_clean + "?range=1y&interval=1d"
    r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, timeout=10)
    j = r.json()
    res = j['chart']['result'][0]
    q = res['indicators']['quote'][0]
    df = pd.DataFrame({"Close":q['close'],"High":q['high'],"Low":q['low'],"Volume":q['volume']})
    df = df.dropna()
    return df, res['meta']

@app.route("/")
def home():
    symbol_tv = request.args.get("symbol","NASDAQ:ARM")
    symbol_clean = symbol_tv.split(":")[-1]
    typed = request.args.get("custom","").upper().strip()
    if typed:
        symbol_clean = typed; symbol_tv = "NASDAQ:" + typed
    tf = request.args.get("tf","5")
    analyze = request.args.get("analyze","0") == "1"
    try:
        df, meta = get_df(symbol_clean)
        close = df['Close']
        price = float(meta.get('regularMarketPrice') or close.iloc[-1])
        prev = float(meta.get('previousClose') or close.iloc[-2])
        chg = round((price-prev)/prev*100,2)
        ema20 = close.ewm(span=20).mean(); ema50 = close.ewm(span=50).mean(); ema200 = close.ewm(span=200).mean()
        ema20_v = float(ema20.iloc[-1]); ema50_v = float(ema50.iloc[-1]); ema200_v = float(ema200.iloc[-1])
        d = close.diff(); g = d.where(d>0,0).rolling(14).mean(); l = -d.where(d<0,0).rolling(14).mean()
        rsi = float(100 - (100/(1+(g/l))).iloc[-1])
        support = float(close.tail(60).min()); resist = float(close.tail(60).max())
        atr = float((df['High']-df['Low']).rolling(14).mean().iloc[-1])
        # تحليل تلقائي
        score = 0
        reasons = []
        if price > ema20_v: score += 20; reasons.append("✅ السعر فوق EMA20 - ترند صاعد")
        else: reasons.append("❌ السعر تحت EMA20 - ضغط بيع")
        if price > ema50_v: score += 20; reasons.append("✅ السعر فوق EMA50 - قوة")
        else: reasons.append("❌ السعر تحت EMA50 - ضعف")
        if 30 < rsi < 70: score += 15; reasons.append("✅ RSI متوازن " + str(round(rsi,1)))
        elif rsi < 30: score += 20; reasons.append("💚 RSI تشبع بيع " + str(round(rsi,1)) + " - ارتداد قريب")
        elif rsi > 70: score -= 10; reasons.append("🔴 RSI تشبع شراء " + str(round(rsi,1)) + " - لا تدخل")
        if chg > 0: score += 10; reasons.append("✅ اليوم صاعد " + str(chg) + "%")
        else: reasons.append("❌ اليوم هابط " + str(chg) + "%")
        if price < (ema200_v*1.05): score += 10; reasons.append("✅ السعر قريب من القيمة العادلة")
        if score >= 65: decision = "🟢 شراء قوي"; col = "#22c55e"; entry = round(price,2); stop = round(entry - atr*1.2,2); target = round(entry + atr*2.5,2)
        elif score >= 45: decision = "🟡 شراء حذر"; col = "#84cc16"; entry = round(ema20_v,2); stop = round(entry - atr*1.2,2); target = round(entry + atr*2,2)
        elif score >= 30: decision = "🟠 انتظار"; col = "#f59e0b"; entry = round(ema20_v,2); stop = round(entry - atr*1,2); target = round(resist,2)
        else: decision = "🔴 تجنب / بيع"; col = "#ef4444"; entry = round(price,2); stop = round(entry + atr*1.2,2); target = round(support,2)
        reasons_html = "<br>".join(reasons)
        options = ""
        for k,v in STOCKS.items():
            sel = "selected" if k==symbol_tv else ""
            options += '<option value="'+k+'" '+sel+'>'+v+' ('+k+')</option>'
        tf_btns = ""
        for k,label in [("1","1m"),("5","5m"),("15","15m"),("60","1H"),("D","1D")]:
            bg = "#22c55e" if k==tf else "#334155"
            tf_btns += "<a href='/?symbol="+symbol_tv+"&tf="+k+"&analyze="+("1" if analyze else "0")+"' style='background:"+bg+";color:white;padding:8px 12px;border-radius:8px;text-decoration:none;font-weight:bold'>"+label+"</a> "
        chg_col = "#22c55e" if chg>=0 else "#ef4444"
        html = "<html dir='rtl'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
        html += "<style>body{font-family:sans-serif;background:#0f172a;color:white;padding:10px} .card{background:#1e293b;padding:12px;border-radius:14px;margin-bottom:10px} .big{font-size:28px;font-weight:bold} select,input,button{padding:10px;border-radius:10px;border:none;font-size:15px;width:100%;margin-top:8px} button{background:#22c55e;color:white;font-weight:bold} .chart-wrap{position:relative} .ai-btn{position:absolute;top:12px;right:12px;z-index:100;background:#22c55e;color:white;border:none;padding:12px 16px;border-radius:12px;font-weight:bold;font-size:15px;cursor:pointer;width:auto;box-shadow:0 4px 12px rgba(0,0,0,0.4)} .ai-box{position:absolute;top:60px;right:12px;left:12px;z-index:100;background:rgba(15,23,42,0.95);border:2px solid #22c55e;border-radius:14px;padding:14px} .close-btn{background:#ef4444;color:white;border:none;padding:6px 12px;border-radius:8px;width:auto;float:left}</style></head><body>"
        html += "<h2>STOCK AI PRO - حلل هالسهم داخل الشارت 🤖</h2>"
        html += "<div class='card'><form method='get'><select name='symbol'>"+options+"</select><input name='custom' placeholder='اكتب رمز: ARM...'><button>عرض السهم</button></form></div>"
        html += "<div class='card'><b>"+symbol_clean+"</b> <span style='color:#22c55e'>● LIVE</span><div class='big'>$"+str(round(price,2))+" <span style='font-size:15px;color:"+chg_col+"'>"+str(chg)+"%</span></div><p>RSI: "+str(round(rsi,1))+" | EMA20: $"+str(round(ema20_v,2))+" | EMA50: $"+str(round(ema50_v,2))+"</p><div style='display:flex;gap:6px;flex-wrap:wrap'>"+tf_btns+"</div></div>"
        # الشارت مع زر التحليل جواه
        html += "<div class='card' style='padding:6px'><div class='chart-wrap'>"
        html += "<a href='/?symbol="+symbol_tv+"&tf="+tf+"&analyze=1' style='text-decoration:none'><button class='ai-btn' type='button'>🤖 حلل هالسهم</button></a>"
        if analyze:
            html += "<div class='ai-box'><a href='/?symbol="+symbol_tv+"&tf="+tf+"&analyze=0'><button class='close-btn' type='button'>✕ اقفل</button></a>"
            html += "<h3 style='margin-top:0'>🤖 تحليل " + symbol_clean + " - داخل الشارت</h3>"
            html += "<div style='background:"+col+";padding:10px;border-radius:10px;font-weight:bold;text-align:center;font-size:18px'>"+decision+" - "+str(score)+"/100</div>"
            html += "<p style='line-height:1.8'>"+reasons_html+"</p>"
            html += "<p><b>دخول:</b> $"+str(entry)+" | <b>وقف:</b> $"+str(stop)+" | <b>هدف:</b> $"+str(target)+"</p>"
            html += "<p><b>دعم:</b> $"+str(round(support,2))+" | <b>مقاومة:</b> $"+str(round(resist,2))+" | <b>ATR:</b> $"+str(round(atr,2))+"</p>"
            html += "<p style='font-size:12px;color:#94a3b8'>هذا التحليل يطلع لك داخل الشارت، مو برا، ويتحدث مع كل سهم تختاره</p></div>"
        html += "<div class='tradingview-widget-container' style='height:580px'><div id='tradingview_123' style='height:580px'></div><script type='text/javascript' src='https://s3.tradingview.com/tv.js'></script><script type='text/javascript'> new TradingView.widget({\"width\":\"100%\",\"height\":580,\"symbol\":\""+symbol_tv+"\",\"interval\":\""+tf+"\",\"timezone\":\"Asia/Kuwait\",\"theme\":\"dark\",\"style\":\"1\",\"locale\":\"ar\",\"toolbar_bg\":\"#f1f3f6\",\"enable_publishing\":false,\"allow_symbol_change\":true,\"container_id\":\"tradingview_123\",\"studies\":[\"MASimple@tv-basicstudies\",\"RSI@tv-basicstudies\",\"MACD@tv-basicstudies\"]}); </script></div>"
        html += "</div></div>"
        html += "<p style='text-align:center;color:#94a3b8;font-size:13px'>الطريقة: اختر سهم من فوق، بعدين اضغط زر <b>🤖 حلل هالسهم</b> اللي داخل الشارت، بيطلع لك التحليل فوق الشموع</p>"
        html += "<p style='font-size:12px;text-align:center;color:#94a3b8'>للتعليم فقط - مو نصيحة مالية</p></body></html>"
        return html
    except Exception as e:
        return "<h2>خطأ: " + str(e) + "</h2><a href='/'>ارجع</a>"
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",10000)))
