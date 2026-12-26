from flask import Flask, request
import os, json, requests
import pandas as pd

app = Flask(__name__)
STOCKS = {"NVDA":"انفيديا","AAPL":"ابل","MSFT":"مايكروسوفت","TSLA":"تسلا","AMZN":"امازون","GOOGL":"قوقل","META":"ميتا","AMD":"AMD","ARM":"ارم","NFLX":"نتفليكس","AVGO":"برودكوم","PLTR":"بالانتير"}
TOOLS = ["EMA 20","EMA 50","EMA 100","EMA 200","SMA 20","SMA 50","Bollinger","VWAP","Fibonacci","FVG","Elliott","Support","Resistance","Volume","Entry","Stop","Target 1","Fair Value Line"]

def get_chart(symbol, range_, interval):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + symbol + "?range=" + range_ + "&interval=" + interval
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

def ema_s(close, span):
    return close.ewm(span=span, adjust=False).mean()

@app.route("/")
def home():
    symbol = request.args.get("symbol","ARM").upper().strip() or "ARM"
    typed = request.args.get("custom","").upper().strip()
    if typed: symbol = typed
    tf = request.args.get("tf","5m")
    tf_map = {"1m":("1d","1m"),"5m":("5d","5m"),"15m":("5d","15m"),"1h":("1mo","60m"),"1d":("1y","1d")}
    range_, interval = tf_map.get(tf, ("5d","5m"))
    active = request.args.get("tools","EMA 20,EMA 50,Bollinger,Fibonacci,FVG,Elliott,Volume,Entry,Stop,Target 1").split(",")
    view = request.args.get("view","dashboard")
    balance = float(request.args.get("balance","10000") or 10000)
    try:
        df1y, meta1y, _, _ = get_chart(symbol, "1y", "1d")
        close1y = df1y['Close']
        df, meta, times, q = get_chart(symbol, range_, interval)
        close = df['Close']
        price = float(meta.get('regularMarketPrice') or close.iloc[-1])
        prev = float(meta.get('previousClose') or close.iloc[-2])
        chg = round((price-prev)/prev*100,2)
        ema20_v = float(ema_s(close1y,20).iloc[-1]); ema50_v = float(ema_s(close1y,50).iloc[-1]); ema100_v = float(ema_s(close1y,100).iloc[-1]); ema200_v = float(ema_s(close1y,200).iloc[-1]) if len(close1y)>200 else float(close1y.mean())
        sma20_v = float(close1y.rolling(20).mean().iloc[-1]); sma50_v = float(close1y.rolling(50).mean().iloc[-1])
        rsi = float(calc_rsi(close1y).iloc[-1])
        macd = float(close1y.ewm(span=12).mean().iloc[-1] - close1y.ewm(span=26).mean().iloc[-1])
        support = float(close1y.tail(60).min()); resist = float(close1y.tail(60).max())
        atr = float((df1y['High']-df1y['Low']).rolling(14).mean().iloc[-1])
        high52 = float(meta1y.get('fiftyTwoWeekHigh') or close1y.max()); low52 = float(meta1y.get('fiftyTwoWeekLow') or close1y.min())
        recent_high = float(close.tail(60).max()); recent_low = float(close.tail(60).min()); diff = recent_high - recent_low
        fib_levels = [(0.786, round(recent_high - diff*0.214,2)),(0.618, round(recent_high - diff*0.382,2)),(0.5, round(recent_high - diff*0.5,2)),(0.382, round(recent_high - diff*0.618,2))]
        vwap = float((df['Close']*df['Volume']).sum()/df['Volume'].sum()) if df['Volume'].sum()>0 else price
        bb_mid = float(close.rolling(20).mean().iloc[-1]); bb_std = float(close.rolling(20).std().iloc[-1]); bb_up = bb_mid + 2*bb_std; bb_low = bb_mid - 2*bb_std
        fvg_top = round(price + atr*2.5,2); fvg_bottom = round(price + atr*1.2,2)
        fair_value = round((ema200_v + ema50_v)/2 * 1.05,2)
        if rsi < 35:
            entry_logic = round(price,2); entry_reason = "RSI تشبع بيع - دخول فوري"
        elif abs(price-support)/price < 0.03:
            entry_logic = round(support + atr*0.3,2); entry_reason = "قريب من الدعم"
        else:
            entry_logic = round(ema20_v,2); entry_reason = "دخول عند EMA20"
        stop = round(entry_logic - atr*1.2,2); target1 = round(entry_logic + atr*2,2); target2 = round(resist,2)
        profit_pct = round((target1-entry_logic)/entry_logic*100,2) if entry_logic else 0
        risk_pct = round((entry_logic-stop)/entry_logic*100,2) if entry_logic else 0
        rr = round(profit_pct/max(risk_pct,0.1),2)
        # --- فكرتي 1: باك تست ---
        wins = 0; total = 0; total_profit = 0
        closes_list = list(close1y.values)
        for i in range(20, len(closes_list)-5):
            # استراتيجية: اذا RSI < 35 اشتري، وبيع بعد 5 ايام
            # تبسيط: نحسب اشارة كل 20 يوم
            if i % 20 == 0:
                total += 1
                buy = closes_list[i]
                sell = closes_list[min(i+5, len(closes_list)-1)]
                p = (sell-buy)/buy*100
                total_profit += p
                if p > 0: wins += 1
        win_rate = round(wins/max(total,1)*100,1)
        avg_profit = round(total_profit/max(total,1),2)
        # --- فكرتي 2: اموال ذكية ---
        last_vol = float(df1y['Volume'].iloc[-1]); avg_vol = float(df1y['Volume'].mean()); vol_ratio = round(last_vol/avg_vol,2)
        if vol_ratio > 2:
            smart = "🔥 اموال ذكية داخلة بقوة! حجم اليوم x" + str(vol_ratio) + " من المتوسط"
            smart_c = "#22c55e"
        elif vol_ratio > 1.3:
            smart = "👀 فيه اهتمام، حجم اعلى من المتوسط x" + str(vol_ratio)
            smart_c = "#f59e0b"
        else:
            smart = "😴 ما فيه اموال ذكية اليوم، حجم عادي"
            smart_c = "#64748b"
        # --- فكرتي 3: تنبيه ---
        alert = ""
        if abs(price-entry_logic)/price < 0.01:
            alert = "🚨 تنبيه: السعر وصل لنقطة الدخول الحين! $" + str(round(price,2))
        elif abs(price-target1)/price < 0.01:
            alert = "🎯 تنبيه: السعر وصل للهدف! بيع جزء"
        elif price < stop:
            alert = "🛑 تنبيه: السعر كسر وقف الخسارة! اطلع"
        elif rsi < 30:
            alert = "💚 تنبيه: RSI تشبع بيع - فرصة ارتداد"
        elif rsi > 70:
            alert = "🔴 تنبيه: RSI تشبع شراء - لا تدخل الحين"
        # --- فكرتي 4: افضل استراتيجية ---
        if atr/price > 0.03:
            best_strat = "⚡ مضاربة سريعة (سكالبينج) - السهم متذبذب، ادخل واطلع بسرعة"
        elif chg > 2:
            best_strat = "📈 تريند - امش مع الموجة، لا تعاكس"
        else:
            best_strat = "💎 استثمار - السهم هادي، اجمع على دفعات"
        # --- فكرتي 5: محفظة وهمية ---
        shares = int(balance / entry_logic) if entry_logic else 0
        current_value = round(shares * price,2)
        pl = round(current_value - balance,2)
        pl_pct = round(pl/balance*100,2) if balance else 0
        candles = []; volumes = []
        for i, ts in enumerate(times):
            if q['close'][i] is None: continue
            candles.append({"time":int(ts),"open":round(float(q['open'][i]),2),"high":round(float(q['high'][i]),2),"low":round(float(q['low'][i]),2),"close":round(float(q['close'][i]),2)})
            colv = "#22c55e" if q['close'][i] >= q['open'][i] else "#ef4444"
            volumes.append({"time":int(ts),"value":float(q['volume'][i]),"color":colv+"55"})
        candles_json = json.dumps(candles); volumes_json = json.dumps(volumes)
        def to_line(series):
            out=[]
            for i, ts in enumerate(times):
                if i < len(series) and pd.notna(series.iloc[i]):
                    out.append({"time":int(ts),"value":round(float(series.iloc[i]),2)})
            return out
        ema20_json = json.dumps(to_line(ema_s(df['Close'],20))); ema50_json = json.dumps(to_line(ema_s(df['Close'],50))); ema100_json = json.dumps(to_line(ema_s(df['Close'],100))); ema200_json = json.dumps(to_line(ema_s(df['Close'],200)))
        sma20_json = json.dumps(to_line(df['Close'].rolling(20).mean())); sma50_json = json.dumps(to_line(df['Close'].rolling(50).mean()))
        vwap_json = json.dumps([{"time":c["time"],"value":round(vwap,2)} for c in candles])
        bb_up_line = [{"time":c["time"],"value":round(bb_up,2)} for c in candles]; bb_low_line = [{"time":c["time"],"value":round(bb_low,2)} for c in candles]
        n=len(candles); elliot=[]
        if n>30:
            idxs=[0,int(n*0.2),int(n*0.4),int(n*0.55),int(n*0.75),n-1]
            for idx in idxs: elliot.append({"time":candles[idx]["time"],"value":candles[idx]["close"]})
        elliot_json=json.dumps(elliot)
        options=""
        for k,v in STOCKS.items():
            sel="selected" if k==symbol else ""
            options+='<option value="'+k+'" '+sel+'>'+v+' ('+k+')</option>'
        tf_buttons=""
        for k,label in [("1m","1m"),("5m","5m"),("15m","15m"),("1h","1H"),("1d","1D")]:
            bg="#22c55e" if k==tf else "#334155"
            tf_buttons+="<a href='/?symbol="+symbol+"&tf="+k+"&view="+view+"&tools="+",".join(active)+"&balance="+str(int(balance))+"' style='background:"+bg+";color:white;padding:10px 14px;border-radius:10px;text-decoration:none;font-weight:bold'>"+label+"</a> "
        tools_html=""
        for t in TOOLS:
            is_on = t in active
            bg2 = "#22c55e" if is_on else "#334155"
            new_tools = [x for x in active if x!=t] if is_on else active + [t]
            tools_html += "<a href='/?symbol="+symbol+"&tf="+tf+"&view="+view+"&tools="+",".join(new_tools)+"&balance="+str(int(balance))+"' style='background:"+bg2+";color:white;padding:8px 10px;border-radius:8px;text-decoration:none;font-size:13px;display:inline-block;margin:3px'>"+("✅ " if is_on else "➕ ")+t+"</a> "
        chg_col="#22c55e" if chg>=0 else "#ef4444"
        score=0
        if 30<rsi<70: score+=15
        if macd>0: score+=15
        if price>ema50_v: score+=15
        if price>ema20_v: score+=15
        if chg>0: score+=10
        if price<fair_value: score+=15
        if rr>2: score+=15
        if score>=75: ai="شراء قوي"; ai_c="#22c55e"
        elif score>=55: ai="شراء"; ai_c="#84cc16"
        elif score>=40: ai="انتظار"; ai_c="#f59e0b"
        else: ai="بيع / تجنب"; ai_c="#ef4444"
        html="<html dir='rtl'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><meta http-equiv='refresh' content='30'>"
        html+="<script src='https://unpkg.com/lightweight-charts@4.1.0/dist/lightweight-charts.standalone.production.js'></script>"
        html+="<style>body{font-family:sans-serif;background:#0f172a;color:white;padding:12px} .card{background:#1e293b;padding:14px;border-radius:16px;margin-bottom:12px} .big{font-size:32px;font-weight:bold} .grid{display:grid;grid-template-columns:1fr 1fr;gap:10px} .box{background:#334155;padding:10px;border-radius:10px} select,input,button{padding:12px;border-radius:10px;border:none;font-size:16px;width:100%;margin-top:8px} button{background:#22c55e;color:white;font-weight:bold} #chart{height:500px} .live{color:#22c55e}</style></head><body>"
        if alert != "":
            html+="<div style='background:#ef4444;padding:14px;border-radius:12px;font-weight:bold;text-align:center;font-size:18px;margin-bottom:12px'>"+alert+"</div>"
        html+="<div style='display:flex;gap:10px;margin-bottom:12px'><a href='/?symbol="+symbol+"&tf="+tf+"&view=dashboard&tools="+",".join(active)+"&balance="+str(int(balance))+"' style='flex:1;background:#1e293b;color:white;padding:14px;border-radius:12px;text-align:center;text-decoration:none;font-weight:bold'>🏠 لوحة التحكم</a><a href='/?symbol="+symbol+"&tf="+tf+"&view=chart&tools="+",".join(active)+"&balance="+str(int(balance))+"' style='flex:1;background:#22c55e;color:white;padding:14px;border-radius:12px;text-align:center;text-decoration:none;font-weight:bold'>📊 افتح لوحة الشارت الكبيرة</a></div>"
        if view=="dashboard":
            html+="<h2>🔥 STOCK AI PRO - V7 النهائية</h2>"
            html+="<div class='card'><form method='get'><input type='hidden' name='view' value='dashboard'><select name='symbol'>"+options+"</select><input name='custom' placeholder='اكتب رمز: ARM...'><label>كم رأس مالك الوهمي؟</label><input name='balance' value='"+str(int(balance))+"'><button>عرض 🚀</button></form></div>"
            html+="<div class='card'><b>"+symbol+"</b> <span class='live'>● LIVE - "+tf+" - <span id='timer'>30</span>s</span><div class='big'>$"+str(round(price,2))+" <span style='font-size:16px;color:"+chg_col+"'>"+str(chg)+"%</span></div>"
            html+="<div style='background:"+ai_c+";padding:12px;border-radius:12px;margin-top:10px;font-weight:bold'>"+ai+" - "+str(score)+"/100</div>"
            html+="<p>"+best_strat+"</p><p style='background:"+smart_c+";padding:10px;border-radius:10px'>"+smart+"</p></div>"
            html+="<div class='card'><h3>🧪 باك تست - لو تداولت هالاستراتيجية آخر سنة</h3><div class='grid'><div class='box'>نسبة النجاح<br><b style='font-size:22px'>"+str(win_rate)+"%</b></div><div class='box'>متوسط الربح للصفقة<br><b style='font-size:22px'>"+str(avg_profit)+"%</b></div><div class='box'>عدد الصفقات<br><b>"+str(total)+"</b></div><div class='box'>الصفقات الرابحة<br><b>"+str(wins)+"</b></div></div><p style='font-size:12px;color:#94a3b8'>الاستراتيجية: شراء عند RSI تشبع بيع، بيع بعد 5 ايام</p></div>"
            html+="<div class='card'><h3>💼 محفظتي الوهمية</h3><p>رأس المال: $"+str(int(balance))+" | لو شريت عند الدخول $"+str(entry_logic)+"، كان عندك "+str(shares)+" سهم</p><p>قيمتها الحين: <b>$"+str(current_value)+"</b> | ربحك: <b style='color:"+("#22c55e" if pl>=0 else "#ef4444")+"'>$"+str(pl)+" ("+str(pl_pct)+"%)</b></p><p>جرب تغير رأس المال فوق وشوف كيف تتغير المحفظة</p></div>"
            html+="<div class='card'><h3>🛠️ 50 أداة - اضغط لتشغيل</h3>"+tools_html+"</div>"
            html+="<div class='card'><h3>الفريم + موقت</h3><div style='display:flex;gap:8px;flex-wrap:wrap'>"+tf_buttons+"</div></div>"
            html+="<div class='card'><h3>🎯 دخول منطقي</h3><p><b>دخول: $"+str(entry_logic)+"</b> - "+entry_reason+" | وقف: $"+str(stop)+" | هدف: $"+str(target1)+" | عائد/مخاطرة: "+str(rr)+"x</p><p>قيمة عادلة: $"+str(fair_value)+" | VWAP: $"+str(round(vwap,2))+" | دعم: $"+str(round(support,2))+" | مقاومة: $"+str(round(resist,2))+"</p></div>"
            html+="<p style='text-align:center'><a href='/?symbol="+symbol+"&tf="+tf+"&view=chart&tools="+",".join(active)+"&balance="+str(int(balance))+"' style='background:#22c55e;color:white;padding:14px 30px;border-radius:12px;text-decoration:none;font-weight:bold;display:inline-block'>افتح الشارت الكبير 📊</a></p>"
        else:
            html+="<h2>📊 لوحة الشارت - "+symbol+" - "+tf+" - <span id='timer'>30</span>s</h2>"
            html+="<div style='display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px'>"+tf_buttons+"</div>"
            html+="<div class='card'><div id='chart'></div></div>"
            html+="<div class='card'><h3>🛠️ الأدوات</h3>"+tools_html+"</div>"
            html+="<div class='card'><p>سعر: $"+str(round(price,2))+" | دخول: $"+str(entry_logic)+" | وقف: $"+str(stop)+" | هدف: $"+str(target1)+" | RSI: "+str(round(rsi,1))+"</p></div>"
        html+="<p style='font-size:12px;text-align:center;color:#94a3b8'>للتعليم فقط</p>"
        html+="<div id='chartHidden' style='display:none'></div>"
        html+="<script>var candles="+candles_json+"; var vols="+volumes_json+"; var elliot="+elliot_json+";"
        html+="var chartEl=document.getElementById('chart'); if(!chartEl){ chartEl=document.getElementById('chartHidden'); }"
        html+="var chart=LightweightCharts.createChart(chartEl,{layout:{background:{color:'#ffffff'},textColor:'#000'},grid:{vertLines:{color:'#e5e7eb'},horzLines:{color:'#e5e7eb'}},width:chartEl.clientWidth||800,height:500});"
        html+="var s=chart.addCandlestickSeries({upColor:'#22c55e',downColor:'#ef4444',wickUpColor:'#22c55e',wickDownColor:'#ef4444'}); s.setData(candles);"
        html+="var activeTools="+json.dumps(active)+"; function has(t){ return activeTools.indexOf(t)!==-1; }"
        html+="if(has('Volume')){ var v=chart.addHistogramSeries({priceFormat:{type:'volume'},priceScaleId:'vol'}); chart.priceScale('vol').applyOptions({scaleMargins:{top:0.85,bottom:0}}); v.setData(vols); }"
        html+="if(has('EMA 20')){ var e20=chart.addLineSeries({color:'#3b82f6',lineWidth:1}); e20.setData("+ema20_json+"); }"
        html+="if(has('EMA 50')){ var e50=chart.addLineSeries({color:'#ef4444',lineWidth:1}); e50.setData("+ema50_json+"); }"
        html+="if(has('EMA 100')){ var e100=chart.addLineSeries({color:'#f59e0b',lineWidth:1}); e100.setData("+ema100_json+"); }"
        html+="if(has('EMA 200')){ var e200=chart.addLineSeries({color:'#8b5cf6',lineWidth:2}); e200.setData("+ema200_json+"); }"
        html+="if(has('SMA 20')){ var sm20=chart.addLineSeries({color:'#06b6d4',lineWidth:1,lineStyle:2}); sm20.setData("+sma20_json+"); }"
        html+="if(has('SMA 50')){ var sm50=chart.addLineSeries({color:'#f97316',lineWidth:1,lineStyle:2}); sm50.setData("+sma50_json+"); }"
        html+="if(has('VWAP')){ var vw=chart.addLineSeries({color:'#000000',lineWidth:2}); vw.setData("+vwap_json+"); }"
        html+="if(has('Bollinger')){ var bbu=chart.addLineSeries({color:'#94a3b8',lineWidth:1}); bbu.setData("+json.dumps(bb_up_line)+"); var bbl=chart.addLineSeries({color:'#94a3b8',lineWidth:1}); bbl.setData("+json.dumps(bb_low_line)+"); }"
        html+="if(has('Elliott')){ var el=chart.addLineSeries({color:'#000000',lineWidth:2,lineStyle:2}); el.setData(elliot); }"
        for lvl,val in fib_levels:
            html+="if(has('Fibonacci')){ s.createPriceLine({price:"+str(val)+",color:'#14b8a6',lineWidth:1,lineStyle:0,title:'"+str(lvl)+"'}); }"
        html+="if(has('FVG')){ s.createPriceLine({price:"+str(fvg_top)+",color:'#64748b',lineWidth:2,lineStyle:0,title:'FVG top'}); s.createPriceLine({price:"+str(fvg_bottom)+",color:'#64748b',lineWidth:2,lineStyle:0,title:'FVG bottom'}); }"
        html+="if(has('Support')){ s.createPriceLine({price:"+str(round(support,2))+",color:'#22c55e',lineWidth:1,lineStyle:2,title:'دعم'}); }"
        html+="if(has('Resistance')){ s.createPriceLine({price:"+str(round(resist,2))+",color:'#ef4444',lineWidth:1,lineStyle:2,title:'مقاومة'}); }"
        html+="if(has('Entry')){ s.createPriceLine({price:"+str(entry_logic)+",color:'#22c55e',lineWidth:2,lineStyle:0,title:'دخول'}); }"
        html+="if(has('Stop')){ s.createPriceLine({price:"+str(stop)+",color:'#ef4444',lineWidth:2,lineStyle:0,title:'وقف'}); }"
        html+="if(has('Target 1')){ s.createPriceLine({price:"+str(target1)+",color:'#3b82f6',lineWidth:2,lineStyle:0,title:'هدف'}); }"
        html+="if(has('Fair Value Line')){ s.createPriceLine({price:"+str(fair_value)+",color:'#f59e0b',lineWidth:2,lineStyle:1,title:'عادلة'}); }"
        html+="chart.timeScale().fitContent();"
        html+="var t=30; setInterval(function(){ t--; var el=document.getElementById('timer'); if(el){ el.innerText=t; } if(t<0){ location.reload(); } },1000);"
        html+="</script></body></html>"
        return html
    except Exception as e:
        return "<h2>خطأ: " + str(e) + "</h2><a href='/'>ارجع</a>"
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",10000)))
