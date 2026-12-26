from flask import Flask, request
import yfinance as yf
import os, json
import pandas as pd
import numpy as np

app = Flask(__name__)
STOCKS = {"NVDA":"انفيديا","AAPL":"ابل","MSFT":"مايكروسوفت","TSLA":"تسلا","AMZN":"امازون","GOOGL":"قوقل","META":"ميتا","AMD":"AMD","NFLX":"نتفليكس","AVGO":"برودكوم"}

def calc_rsi(close, period=14):
    delta = close.diff()
    gain = delta.where(delta>0,0).rolling(period).mean()
    loss = -delta.where(delta<0,0).rolling(period).mean()
    rs = gain/loss
    return 100 - (100/(1+rs))

def get_quick(sym):
    try:
        t = yf.Ticker(sym)
        h = t.history(period="2d")
        if len(h)<2: return {"sym":sym,"price":0,"chg":0}
        p = float(h['Close'].iloc[-1]); prev = float(h['Close'].iloc[-2])
        chg = round((p-prev)/prev*100,2)
        return {"sym":sym,"price":round(p,2),"chg":chg}
    except:
        return {"sym":sym,"price":0,"chg":0}

@app.route("/")
def home():
    symbol = request.args.get("symbol","NVDA").upper().strip() or "NVDA"
    typed = request.args.get("custom","").upper().strip()
    if typed: symbol = typed
    invest = request.args.get("invest","1000")
    try: invest_f = float(invest)
    except: invest_f = 1000
    try:
        tk = yf.Ticker(symbol)
        info = tk.info
        hist5 = tk.history(period="5d", interval="5m")
        hist1y = tk.history(period="1y")
        close = hist1y['Close']
        price = float(info.get('currentPrice') or close.iloc[-1])
        pe = info.get('trailingPE') or 0
        eps = info.get('trailingEps') or 0
        roe = info.get('returnOnEquity') or 0
        cap = info.get('marketCap') or 0
        name = info.get('longName') or symbol
        growth = info.get('earningsGrowth') or 0.15
        margin = info.get('profitMargins') or 0
        # فني
        sma20 = float(close.rolling(20).mean().iloc[-1]); sma50 = float(close.rolling(50).mean().iloc[-1]); sma200 = float(close.rolling(200).mean().iloc[-1]) if len(close)>200 else float(close.mean())
        rsi = float(calc_rsi(close).iloc[-1])
        ema12 = float(close.ewm(span=12).mean().iloc[-1]); ema26 = float(close.ewm(span=26).mean().iloc[-1]); macd = ema12-ema26
        support = float(close.tail(60).min()); resist = float(close.tail(60).max())
        atr = float(hist1y['High'].sub(hist1y['Low']).rolling(14).mean().iloc[-1])
        # قيمة عادلة
        fair_pe = 25 if growth>0.2 else (20 if growth>0.1 else 15)
        fair_value = round(eps*fair_pe,2) if eps>0 else round(price,2)
        upside = round(((fair_value-price)/price)*100,1) if price else 0
        # دخول وخروج
        entry = round(support + atr*0.5,2); stop = round(entry - atr*1.5,2); target1 = round(price + atr*2,2); target2 = round(resist,2)
        # AI Score
        score = 0
        if 30<rsi<70: score+=10
        if macd>0: score+=15
        if price>sma50: score+=15
        if price>sma200: score+=15
        if pe and pe<30: score+=10
        if roe and roe>0.15: score+=10
        if upside>10: score+=15
        if growth>0.1: score+=10
        if score>=75: ai="شراء قوي - الذكاء الاصطناعي متفائل"; ai_c="#22c55e"; ai_emoji="🚀"
        elif score>=55: ai="شراء - إشارة إيجابية"; ai_c="#84cc16"; ai_emoji="📈"
        elif score>=40: ai="انتظار - لا تدخل الحين"; ai_c="#f59e0b"; ai_emoji="⏳"
        else: ai="بيع / تجنب - إشارة سلبية"; ai_c="#ef4444"; ai_emoji="🔴"
        # توقع بكرا
        vol = close.pct_change().std()
        pred_chg = round(float((close.iloc[-1]-close.iloc[-5])/close.iloc[-5]*100 + (0.5 if macd>0 else -0.5)),2)
        pred_price = round(price*(1+pred_chg/100),2)
        # نبض السوق
        market = [get_quick(s) for s in ["SPY","QQQ","DIA","^IXIC"]]
        extras = [get_quick(s) for s in ["GC=F","CL=F","BTC-USD","EURUSD=X"]]
        # شموع
        candles=[]
        for idx,row in hist5.iterrows():
            candles.append({"time":int(idx.timestamp()),"open":round(float(row['Open']),2),"high":round(float(row['High']),2),"low":round(float(row['Low']),2),"close":round(float(row['Close']),2)})
        # حاسبة
        profit_if_target = round(invest_f/target1*target1 - invest_f + (target1-entry)/entry*invest_f,2) if entry else 0
        # نجوم
        profit_target = round((target1-entry)/entry*100,2) if entry else 0
        risk = round((entry-stop)/entry*100,2) if entry else 0
        options=""
        for k,v in STOCKS.items():
            sel="selected" if k==symbol else ""
            options+='<option value="'+k+'" '+sel+'>'+v+' ('+k+')</option>'
        candles_json=json.dumps(candles)
        # بناء السوق
        m_html=""
        for m in market+extras:
            col="#22c55e" if m["chg"]>=0 else "#ef4444"
            m_html+="<div class='box'><b>"+m["sym"]+"</b><br>$"+str(m["price"])+"<br><span style='color:"+col+"'>"+str(m["chg"])+"%</span></div>"
        # اكثر صعودا
        trending = [get_quick(s) for s in ["NVDA","TSLA","AMD","PLTR","SOFI","COIN"]]
        trending = sorted(trending, key=lambda x: x["chg"], reverse=True)
        t_html=""
        for t in trending[:5]:
            col="#22c55e" if t["chg"]>=0 else "#ef4444"
            t_html+="<div class='box'><b>"+t["sym"]+"</b> $"+str(t["price"])+" <span style='color:"+col+"'>"+str(t["chg"])+"%</span></div>"
        html="<html dir='rtl'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><meta http-equiv='refresh' content='30'>"
        html+="<script src='https://unpkg.com/lightweight-charts@4.1.0/dist/lightweight-charts.standalone.production.js'></script>"
        html+="<style>body{font-family:sans-serif;background:#0f172a;color:white;padding:12px} .card{background:#1e293b;padding:14px;border-radius:16px;margin-bottom:12px;box-shadow:0 4px 20px rgba(0,0,0,0.3)} .big{font-size:32px;font-weight:bold} .grid{display:grid;grid-template-columns:1fr 1fr;gap:10px} .box{background:#334155;padding:10px;border-radius:10px} select,input,button{padding:12px;border-radius:10px;border:none;font-size:16px;width:100%;margin-top:8px} button{background:linear-gradient(90deg,#22c55e,#16a34a);color:white;font-weight:bold} #chart{height:400px} .live{color:#22c55e;animation:blink 1s infinite} @keyframes blink{50%{opacity:0.3}} .gauge{height:12px;background:#334155;border-radius:10px;overflow:hidden} .fill{height:100%;background:linear-gradient(90deg,#ef4444,#f59e0b,#22c55e)}</style></head><body>"
        html+="<h2>🔥 STOCK AI PRO - محلل الأسهم الذكي</h2>"
        html+="<div class='card'><h3>🌍 نبض السوق الحي</h3><div class='grid'>"+m_html+"</div></div>"
        html+="<div class='card'><h3>🔥 الأكثر صعودا اليوم</h3><div class='grid'>"+t_html+"</div></div>"
        html+="<div class='card'><form method='get'><label>اختر سهم:</label><select name='symbol'>"+options+"</select><label>او اكتب رمز:</label><input name='custom' placeholder='NVDA...'><button>عرض التحليل 🚀</button></form></div>"
        html+="<div class='card'><b>"+name+" ("+symbol+")</b> <span class='live'>● LIVE</span><div class='big'>$"+str(round(price,2))+"</div>"
        html+="<div style='background:"+ai_c+";padding:12px;border-radius:12px;margin-top:10px;font-weight:bold;font-size:18px'>"+ai_emoji+" "+ai+" - "+str(score)+"/100</div>"
        html+="<div class='gauge' style='margin-top:10px'><div class='fill' style='width:"+str(score)+"%'></div></div>"
        html+="<p>🤖 توقع بكرا: $"+str(pred_price)+" ("+str(pred_chg)+"%) - "+("صاعد" if pred_chg>0 else "هابط")+"</p></div>"
        html+="<div class='card'><h3>🕯️ شموع يابانية - 5 دقايق - حية</h3><div id='chart'></div><p style='font-size:12px;color:#94a3b8'>أخضر دخول | أحمر وقف | أزرق هدف | أصفر قيمة عادلة</p></div>"
        html+="<div class='card'><h3>💰 القيمة العادلة + حاسبة الربح</h3><div style='font-size:26px;font-weight:bold;color:"+("#22c55e" if upside>0 else "#ef4444")+"'>$"+str(fair_value)+" ("+str(upside)+"%)</div>"
        html+="<form method='get'><input type='hidden' name='symbol' value='"+symbol+"'><label>كم تبي تستثمر؟ ($)</label><input name='invest' value='"+str(int(invest_f))+"'><button>احسب ربحي</button></form>"
        html+="<p>لو دخلت بـ $"+str(int(invest_f))+" عند $"+str(entry)+" وطلعت عند الهدف $"+str(target1)+"، ربحك تقريبا: <b style='color:#22c55e'>$"+str(round(invest_f*profit_target/100,2))+" ("+str(profit_target)+"%)</b><br>المخاطرة: "+str(risk)+"% | العائد / المخاطرة: "+str(round(profit_target/max(risk,0.1),2))+"x</p></div>"
        html+="<div class='card'><h3>🎯 نقاط الدخول والخروج</h3><div class='grid'>"
        html+="<div class='box' style='border:2px solid #22c55e'>دخول 🟢<br><b>$"+str(entry)+"</b></div>"
        html+="<div class='box' style='border:2px solid #3b82f6'>هدف 1 🔵<br><b>$"+str(target1)+"</b></div>"
        html+="<div class='box' style='border:2px solid #a855f7'>هدف 2 🟣<br><b>$"+str(target2)+"</b></div>"
        html+="<div class='box' style='border:2px solid #ef4444'>وقف 🔴<br><b>$"+str(stop)+"</b></div>"
        html+="</div><p>RSI: "+str(round(rsi,1))+" | MACD: "+str(round(macd,2))+" | SMA50: $"+str(round(sma50,2))+" | دعم: $"+str(round(support,2))+" | مقاومة: $"+str(round(resist,2))+"</p></div>"
        html+="<div class='card'><h3>💎 التحليل المالي</h3><div class='grid'>"
        html+="<div class='box'>P/E: "+str(round(pe,2))+"</div><div class='box'>EPS: $"+str(round(eps,2))+"</div>"
        html+="<div class='box'>ROE: "+str(round(roe*100,1))+"%</div><div class='box'>هامش: "+str(round(margin*100,1))+"%</div>"
        html+="<div class='box'>قيمة سوقية: $"+str(round(cap/1e12,2))+"T</div><div class='box'>نمو الأرباح: "+str(round(growth*100,1))+"%</div>"
        html+="</div></div>"
        html+="<p style='font-size:12px;color:#94a3b8;text-align:center'>STOCK AI PRO - تحليل آلي للتعليم، مو توصية شراء او بيع.</p>"
        html+="<script>var candles="+candles_json+"; var chart=LightweightCharts.createChart(document.getElementById('chart'),{layout:{background:{color:'#1e293b'},textColor:'white'},grid:{vertLines:{color:'#334155'},horzLines:{color:'#334155'}},width:document.getElementById('chart').clientWidth,height:400}); var s=chart.addCandlestickSeries({upColor:'#22c55e',downColor:'#ef4444',wickUpColor:'#22c55e',wickDownColor:'#ef4444'}); s.setData(candles);"
        html+="s.createPriceLine({price:"+str(entry)+",color:'#22c55e',lineWidth:2,lineStyle:0,title:'دخول'});"
        html+="s.createPriceLine({price:"+str(stop)+",color:'#ef4444',lineWidth:2,lineStyle:0,title:'وقف'});"
        html+="s.createPriceLine({price:"+str(target1)+",color:'#3b82f6',lineWidth:2,lineStyle:0,title:'هدف'});"
        html+="s.createPriceLine({price:"+str(fair_value)+",color:'#f59e0b',lineWidth:2,lineStyle:1,title:'عادلة'});"
        html+="chart.timeScale().fitContent();</script></body></html>"
        return html
    except Exception as e:
        return "<h2>خطأ: "+str(e)+"</h2><a href='/'>ارجع</a>"
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",10000)))
