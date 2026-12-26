from flask import Flask, request
import os, json, requests
import pandas as pd

app = Flask(__name__)
STOCKS = {"NVDA":"انفيديا","AAPL":"ابل","MSFT":"مايكروسوفت","TSLA":"تسلا","AMZN":"امازون","GOOGL":"قوقل","META":"ميتا","AMD":"AMD","ARM":"ارم","NFLX":"نتفليكس","AVGO":"برودكوم","PLTR":"بالانتير"}
MOMENTUM_LIST = ["SOFI","PLTR","NIO","LCID","RIVN","GME","AMC","BB","NOK","SNDL","MARA","RIOT","SOUN","BBAI","JOBY","OPEN","CVNA","UPST","AI","DNA"]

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

def ema_series(close, span):
    return close.ewm(span=span, adjust=False).mean()

@app.route("/")
def home():
    symbol = request.args.get("symbol","ARM").upper().strip() or "ARM"
    typed = request.args.get("custom","").upper().strip()
    if typed:
        symbol = typed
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
        ema20_v = float(ema_series(close1y,20).iloc[-1])
        ema50_v = float(ema_series(close1y,50).iloc[-1])
        ema100_v = float(ema_series(close1y,100).iloc[-1])
        ema200_v = float(ema_series(close1y,200).iloc[-1]) if len(close1y)>200 else float(close1y.mean())
        rsi = float(calc_rsi(close1y).iloc[-1])
        macd = float(close1y.ewm(span=12).mean().iloc[-1] - close1y.ewm(span=26).mean().iloc[-1])
        support = float(close1y.tail(60).min())
        resist = float(close1y.tail(60).max())
        atr = float((df1y['High']-df1y['Low']).rolling(14).mean().iloc[-1])
        high52 = float(meta1y.get('fiftyTwoWeekHigh') or close1y.max())
        low52 = float(meta1y.get('fiftyTwoWeekLow') or close1y.min())
        recent_high = float(close.tail(60).max())
        recent_low = float(close.tail(60).min())
        diff = recent_high - recent_low
        fib_levels = []
        fib_levels.append((0.786, round(recent_high - diff*0.214,2), "#38bdf8"))
        fib_levels.append((0.705, round(recent_high - diff*0.295,2), "#ef4444"))
        fib_levels.append((0.618, round(recent_high - diff*0.382,2), "#14b8a6"))
        fib_levels.append((0.5, round(recent_high - diff*0.5,2), "#22c55e"))
        fib_levels.append((0.382, round(recent_high - diff*0.618,2), "#a3e635"))
        fvg_top = round(price + atr*2.5,2)
        fvg_bottom = round(price + atr*1.2,2)
        if chg >= 0:
            fvg_top = round(price + atr*0.8,2)
            fvg_bottom = round(price + atr*0.2,2)
        fair_value = round((ema200_v + ema50_v)/2 * 1.05,2)
        upside = round(((fair_value-price)/price)*100,1)
        if rsi < 35:
            entry_logic = round(price,2)
            entry_reason = "RSI تشبع بيع - دخول فوري"
        elif abs(price-support)/price < 0.03:
            entry_logic = round(support + atr*0.3,2)
            entry_reason = "قريب من الدعم - دخول عند الدعم"
        else:
            entry_logic = round(ema20_v,2)
            entry_reason = "دخول عند EMA20"
        stop = round(entry_logic - atr*1.2,2)
        target1 = round(entry_logic + atr*2,2)
        target2 = round(resist,2)
        profit_pct = round((target1-entry_logic)/entry_logic*100,2) if entry_logic else 0
        risk_pct = round((entry_logic-stop)/entry_logic*100,2) if entry_logic else 0
        rr = round(profit_pct/max(risk_pct,0.1),2)
        candles = []
        volumes = []
        for i, ts in enumerate(times):
            if q['close'][i] is None:
                continue
            candles.append({"time":int(ts),"open":round(float(q['open'][i]),2),"high":round(float(q['high'][i]),2),"low":round(float(q['low'][i]),2),"close":round(float(q['close'][i]),2)})
            colv = "#22c55e" if q['close'][i] >= q['open'][i] else "#ef4444"
            volumes.append({"time":int(ts),"value":float(q['volume'][i]),"color":colv+"55"})
        candles_json = json.dumps(candles)
        volumes_json = json.dumps(volumes)
        def to_line(series):
            out = []
            for i, ts in enumerate(times):
                if i < len(series) and pd.notna(series.iloc[i]):
                    out.append({"time":int(ts),"value":round(float(series.iloc[i]),2)})
            return out
        ema20_json = json.dumps(to_line(ema_series(df['Close'],20)))
        ema50_json = json.dumps(to_line(ema_series(df['Close'],50)))
        ema100_json = json.dumps(to_line(ema_series(df['Close'],100)))
        ema200_json = json.dumps(to_line(ema_series(df['Close'],200)))
        n = len(candles)
        elliot = []
        if n > 30:
            idxs = [0, int(n*0.2), int(n*0.4), int(n*0.55), int(n*0.75), n-1]
            labels = ["1","2","3","4","5","A"]
            for j, idx in enumerate(idxs):
                elliot.append({"time":candles[idx]["time"],"value":candles[idx]["close"]})
        elliot_json = json.dumps(elliot)
        mom_html = ""
        for sym in MOMENTUM_LIST[:12]:
            try:
                d2,m2,_,_ = get_chart(sym,"5d","1d")
                p2 = float(d2['Close'].iloc[-1])
                pr2 = float(d2['Close'].iloc[-2])
                ch2 = round((p2-pr2)/pr2*100,2)
                if p2 < 10:
                    col2 = "#22c55e" if ch2>=0 else "#ef4444"
                    mom_html += "<div class='box'><b>" + sym + "</b> $" + str(p2) + " <span style='color:" + col2 + "'>" + str(ch2) + "%</span></div>"
            except:
                continue
        if mom_html == "":
            mom_html = "<p>ما فيه زخم اليوم</p>"
        score = 0
        if 30<rsi<70: score+=15
        if macd>0: score+=15
        if price>ema50_v: score+=15
        if price>ema20_v: score+=15
        if chg>0: score+=10
        if price<fair_value: score+=15
        if rr>2: score+=15
        if score>=75:
            ai="شراء قوي"; ai_c="#22c55e"
        elif score>=55:
            ai="شراء"; ai_c="#84cc16"
        elif score>=40:
            ai="انتظار"; ai_c="#f59e0b"
        else:
            ai="بيع / تجنب"; ai_c="#ef4444"
        options = ""
        for k,v in STOCKS.items():
            sel = "selected" if k==symbol else ""
            options += '<option value="'+k+'" '+sel+'>'+v+' ('+k+')</option>'
        tf_options = ""
        for k,label in [("1m","1 دقيقة"),("5m","5 دقايق"),("15m","15 دقيقة"),("1h","ساعة"),("1d","يوم")]:
            sel2 = "selected" if k==tf else ""
            tf_options += '<option value="'+k+'" '+sel2+'>'+label+'</option>'
        fib_html = ""
        for lvl, val, col in fib_levels:
            fib_html += "<div class='box' style='border-left:3px solid " + col + "'>فيبو " + str(lvl) + "<br><b>$" + str(val) + "</b></div>"
        chg_col = "#22c55e" if chg>=0 else "#ef4444"
        html = "<html dir='rtl'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><meta http-equiv='refresh' content='30'>"
        html += "<script src='https://unpkg.com/lightweight-charts@4.1.0/dist/lightweight-charts.standalone.production.js'></script>"
        html += "<style>body{font-family:sans-serif;background:#0f172a;color:white;padding:12px} .card{background:#1e293b;padding:14px;border-radius:16px;margin-bottom:12px} .big{font-size:32px;font-weight:bold} .grid{display:grid;grid-template-columns:1fr 1fr;gap:10px} .box{background:#334155;padding:10px;border-radius:10px} select,input,button{padding:12px;border-radius:10px;border:none;font-size:16px;width:100%;margin-top:8px} button{background:#22c55e;color:white;font-weight:bold} #chart{height:480px} .live{color:#22c55e}</style></head><body>"
        html += "<h2>STOCK AI PRO - مثل TradingView</h2>"
        html += "<div class='card'><h3>زخم تحت 10$</h3><div class='grid'>" + mom_html + "</div></div>"
        html += "<div class='card'><form method='get'><select name='symbol'>" + options + "</select><input name='custom' placeholder='اكتب رمز: ARM...'><select name='tf'>" + tf_options + "</select><button>عرض</button></form></div>"
        html += "<div class='card'><b>" + symbol + "</b> <span class='live'>LIVE - " + tf + "</span><div class='big'>$" + str(round(price,2)) + " <span style='font-size:16px;color:" + chg_col + "'>" + str(chg) + "%</span></div>"
        html += "<div style='background:" + ai_c + ";padding:12px;border-radius:12px;margin-top:10px;font-weight:bold'>" + ai + " - " + str(score) + "/100</div>"
        html += "<p>EMA 20: $" + str(round(ema20_v,2)) + " | EMA 50: $" + str(round(ema50_v,2)) + " | EMA 100: $" + str(round(ema100_v,2)) + " | EMA 200: $" + str(round(ema200_v,2)) + "</p><p>RSI: " + str(round(rsi,1)) + " | MACD: " + str(round(macd,2)) + "</p></div>"
        html += "<div class='card'><h3>شارت TradingView - شموع + EMA + فيبو + FVG + اليوت + حجم</h3><div id='chart'></div>"
        html += "<div style='background:#64748b;padding:10px;border-radius:10px;margin-top:8px;text-align:center'>FVG منطقة: $" + str(fvg_bottom) + " - $" + str(fvg_top) + "</div></div>"
        html += "<div class='card'><h3>فيبوناتشي</h3><div class='grid'>" + fib_html + "</div><p>القمة: $" + str(recent_high) + " | القاع: $" + str(recent_low) + "</p></div>"
        html += "<div class='card'><h3>دخول منطقي</h3><div style='border:2px solid #22c55e;padding:12px;border-radius:12px'><b style='font-size:22px;color:#22c55e'>دخول: $" + str(entry_logic) + "</b><p>" + entry_reason + "</p><p>وقف: $" + str(stop) + " | هدف 1: $" + str(target1) + " | هدف 2: $" + str(target2) + " | عائد/مخاطرة: " + str(rr) + "x</p></div></div>"
        html += "<div class='card'><h3>القيمة العادلة</h3><div style='font-size:26px;font-weight:bold'>$" + str(fair_value) + " (" + str(upside) + "%)</div></div>"
        html += "<p style='font-size:12px;text-align:center;color:#94a3b8'>للتعليم فقط</p>"
        html += "<script>var candles=" + candles_json + "; var vols=" + volumes_json + "; var elliot=" + elliot_json + ";"
        html += "var chart=LightweightCharts.createChart(document.getElementById('chart'),{layout:{background:{color:'#ffffff'},textColor:'#000'},grid:{vertLines:{color:'#e5e7eb'},horzLines:{color:'#e5e7eb'}},width:document.getElementById('chart').clientWidth,height:480});"
        html += "var s=chart.addCandlestickSeries({upColor:'#22c55e',downColor:'#ef4444',wickUpColor:'#22c55e',wickDownColor:'#ef4444'}); s.setData(candles);"
        html += "var v=chart.addHistogramSeries({priceFormat:{type:'volume'},priceScaleId:'vol'}); chart.priceScale('vol').applyOptions({scaleMargins:{top:0.85,bottom:0}}); v.setData(vols);"
        html += "var e20=chart.addLineSeries({color:'#3b82f6',lineWidth:1}); e20.setData(" + ema20_json + ");"
        html += "var e50=chart.addLineSeries({color:'#ef4444',lineWidth:1}); e50.setData(" + ema50_json + ");"
        html += "var e100=chart.addLineSeries({color:'#f59e0b',lineWidth:1}); e100.setData(" + ema100_json + ");"
        html += "var e200=chart.addLineSeries({color:'#8b5cf6',lineWidth:2}); e200.setData(" + ema200_json + ");"
        html += "var el=chart.addLineSeries({color:'#000000',lineWidth:2,lineStyle:2}); el.setData(elliot);"
        for lvl,val,col in fib_levels:
            html += "s.createPriceLine({price:" + str(val) + ",color:'" + col + "',lineWidth:1,lineStyle:0,title:'" + str(lvl) + "'});"
        html += "s.createPriceLine({price:" + str(fvg_top) + ",color:'#64748b',lineWidth:2,lineStyle:0,title:'FVG top'});"
        html += "s.createPriceLine({price:" + str(fvg_bottom) + ",color:'#64748b',lineWidth:2,lineStyle:0,title:'FVG bottom'});"
        html += "s.createPriceLine({price:" + str(entry_logic) + ",color:'#22c55e',lineWidth:2,lineStyle:0,title:'دخول'});"
        html += "s.createPriceLine({price:" + str(stop) + ",color:'#ef4444',lineWidth:2,lineStyle:0,title:'وقف'});"
        html += "s.createPriceLine({price:" + str(target1) + ",color:'#3b82f6',lineWidth:2,lineStyle:0,title:'هدف'});"
        html += "chart.timeScale().fitContent();</script></body></html>"
        return html
    except Exception as e:
        return "<h2>خطأ: " + str(e) + "</h2><a href='/'>ارجع</a>"
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",10000)))
