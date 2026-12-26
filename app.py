from flask import Flask, request
import os, requests
import pandas as pd

app = Flask(__name__)

# قائمة مشهورة للسرعة، والباقي يجي من البحث
POPULAR = {
"NASDAQ:NVDA":"NVIDIA Corporation - انفيديا",
"NASDAQ:AAPL":"Apple Inc - ابل",
"NASDAQ:MSFT":"Microsoft - مايكروسوفت",
"NASDAQ:TSLA":"Tesla - تسلا",
"NASDAQ:AMZN":"Amazon - امازون",
"NASDAQ:GOOGL":"Alphabet Google - قوقل",
"NASDAQ:META":"Meta - ميتا فيسبوك",
"NASDAQ:AMD":"AMD - ايه ام دي",
"NASDAQ:ARM":"Arm Holdings - ارم",
"NASDAQ:NFLX":"Netflix - نتفليكس",
}

# نجيب كل اسهم S&P 500 من ويكيبيديا - 500 سهم
def get_all_sp500():
    try:
        url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
        tables = pd.read_html(url)
        df = tables[0]
        out = {}
        for _, row in df.iterrows():
            sym = str(row['Symbol']).replace(".","-").strip()
            name = str(row['Security']).strip()
            # نحدد السوق: اغلبها NYSE او NASDAQ، نحط NASDAQ افتراضي، وياهو يصححه
            out["NASDAQ:"+sym] = name + " - " + sym
            # نحفظ الاسم للبحث
        return out
    except:
        return POPULAR

ALL_STOCKS = get_all_sp500()
# ندمج المشهورة مع الكل
for k,v in POPULAR.items():
    ALL_STOCKS[k] = v

def get_df(symbol_clean):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + symbol_clean + "?range=1y&interval=1d"
    r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, timeout=10)
    j = r.json()
    res = j['chart']['result'][0]
    q = res['indicators']['quote'][0]
    df = pd.DataFrame({"Close":q['close'],"High":q['high'],"Low":q['low'],"Volume":q['volume']})
    df = df.dropna()
    return df, res['meta']

def supertrend(df, period=10, mult=3):
    hl2 = (df['High'] + df['Low']) / 2
    atr = (df['High'] - df['Low']).rolling(period).mean()
    upper = hl2 + (mult * atr)
    lower = hl2 - (mult * atr)
    st = [0]*len(df)
    trend = [1]*len(df)
    for i in range(1, len(df)):
        if df['Close'].iloc[i] > upper.iloc[i-1]:
            trend[i] = 1
        elif df['Close'].iloc[i] < lower.iloc[i-1]:
            trend[i] = -1
        else:
            trend[i] = trend[i-1]
        if trend[i] == 1:
            st[i] = float(lower.iloc[i])
        else:
            st[i] = float(upper.iloc[i])
    return st[-1], trend[-1]

@app.route("/")
def home():
    symbol_tv = request.args.get("symbol","NASDAQ:ARM")
    symbol_clean = symbol_tv.split(":")[-1]
    typed = request.args.get("custom","").upper().strip()
    if typed:
        symbol_clean = typed
        symbol_tv = "NASDAQ:" + typed
        for k in ALL_STOCKS:
            if k.split(":")[-1] == typed:
                symbol_tv = k
                break
    tf = request.args.get("tf","5")
    view = request.args.get("view","home")
    analyze = request.args.get("analyze","0") == "1"
    search = request.args.get("search","").lower()
    try:
        df, meta = get_df(symbol_clean)
        close = df['Close']
        price = float(meta.get('regularMarketPrice') or close.iloc[-1])
        prev = float(meta.get('previousClose') or close.iloc[-2])
        chg = round((price-prev)/prev*100,2)
        ema20 = close.ewm(span=20).mean(); ema50 = close.ewm(span=50).mean()
        ema20_v = float(ema20.iloc[-1]); ema50_v = float(ema50.iloc[-1])
        d = close.diff(); g = d.where(d>0,0).rolling(14).mean(); l = -d.where(d<0,0).rolling(14).mean()
        rsi = float(100 - (100/(1+(g/l))).iloc[-1])
        support = float(close.tail(60).min()); resist = float(close.tail(60).max())
        atr = float((df['High']-df['Low']).rolling(14).mean().iloc[-1])
        st_val, st_trend = supertrend(df)
        if st_trend == 1:
            st_text = "🟢 Supertrend: شراء"; st_color = "#22c55e"
        else:
            st_text = "🔴 Supertrend: بيع"; st_color = "#ef4444"
        last_vol = float(df['Volume'].iloc[-1]); avg_vol = float(df['Volume'].mean()); vol_ratio = round(last_vol/avg_vol,2)
        money_flow = 1 if price > prev and last_vol > avg_vol else -1 if price < prev and last_vol > avg_vol else 0
        if vol_ratio > 2 and money_flow == 1:
            sm_text = "🔥 أموال ذكية داخلة بقوة! x" + str(vol_ratio); sm_color = "#22c55e"
        elif vol_ratio > 1.5 and money_flow == 1:
            sm_text = "👀 أموال ذكية تدخل x" + str(vol_ratio); sm_color = "#84cc16"
        elif vol_ratio > 2 and money_flow == -1:
            sm_text = "⚠️ أموال ذكية تخرج! x" + str(vol_ratio); sm_color = "#ef4444"
        else:
            sm_text = "😐 أموال عادية x" + str(vol_ratio); sm_color = "#f59e0b"
        score = 0; reasons = []
        if price > ema20_v: score += 15; reasons.append("فوق EMA20")
        else: reasons.append("تحت EMA20")
        if price > ema50_v: score += 15; reasons.append("فوق EMA50")
        else: reasons.append("تحت EMA50")
        if rsi < 30: score += 15; reasons.append("RSI تشبع بيع "+str(round(rsi,1)))
        elif rsi > 70: reasons.append("RSI تشبع شراء "+str(round(rsi,1)))
        else: score += 10; reasons.append("RSI متوازن "+str(round(rsi,1)))
        if chg > 0: score += 5; reasons.append("اليوم صاعد")
        else: reasons.append("اليوم هابط")
        if st_trend == 1: score += 20; reasons.append("Supertrend شراء")
        else: reasons.append("Supertrend بيع")
        if money_flow == 1 and vol_ratio > 1.5: score += 20; reasons.append("أموال ذكية داخلة")
        elif money_flow == -1 and vol_ratio > 1.5: score -= 10; reasons.append("أموال ذكية خارجة")
        else: reasons.append("أموال عادية")
        if score >= 75: decision = "شراء قوي"; col = "#22c55e"; entry = round(price,2); stop = round(entry - atr*1.2,2); target = round(entry + atr*2.5,2)
        elif score >= 55: decision = "شراء"; col = "#84cc16"; entry = round(ema20_v,2); stop = round(entry - atr*1.2,2); target = round(entry + atr*2,2)
        elif score >= 35: decision = "انتظار"; col = "#f59e0b"; entry = round(ema20_v,2); stop = round(entry - atr*1,2); target = round(resist,2)
        else: decision = "تجنب / بيع"; col = "#ef4444"; entry = round(price,2); stop = round(entry + atr*1.2,2); target = round(support,2)
        reasons_html = "".join(["<li>"+r+"</li>" for r in reasons])
        # بحث في كل الاسهم
        if search:
            filtered = {k:v for k,v in ALL_STOCKS.items() if search in v.lower() or search in k.lower()}
        else:
            filtered = ALL_STOCKS
        # القائمة في السيليكت - نعرض 100 بس عشان ما يعلق، والبحث يعرض الكل
        options = ""
        count_opt = 0
        for k,v in filtered.items():
            if count_opt > 200 and view != "screener":
                break
            sel = "selected" if k==symbol_tv else ""
            options += '<option value="'+k+'" '+sel+'>'+v+' ('+k+')</option>'
            count_opt += 1
        tf_btns = ""
        for k,label in [("1","1m"),("5","5m"),("15","15m"),("60","1H"),("D","1D")]:
            bg = "#2962ff" if k==tf else "#1e293b"
            tf_btns += "<a href='/?symbol="+symbol_tv+"&tf="+k+"&view="+view+"&analyze="+("1" if analyze else "0")+"' style='background:"+bg+";color:white;padding:9px 14px;border-radius:8px;text-decoration:none;font-weight:600;font-size:13px'>"+label+"</a> "
        chg_col = "#22c55e" if chg>=0 else "#ef4444"
        full_name = ALL_STOCKS.get(symbol_tv, symbol_clean + " - سهم امريكي - " + symbol_clean)
        html = "<html dir='rtl' lang='ar'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><title>STOCK AI PRO - كل الأسهم</title>"
        html += "<style>*{box-sizing:border-box} body{font-family:'Segoe UI',Tahoma,sans-serif;background:#0b0e11;color:#eaecef;margin:0;padding:0} a{text-decoration:none} .header{background:#12161c;border-bottom:1px solid #2b3139;padding:0 20px;display:flex;align-items:center;justify-content:space-between;height:64px;position:sticky;top:0;z-index:1000} .logo{font-size:22px;font-weight:800;color:white} .logo span{color:#2962ff} .nav{display:flex;gap:20px} .nav a{color:#b7bdc6;font-size:14px;font-weight:600} .nav a.active{color:white} .header-btn{background:#2962ff;color:white;padding:9px 16px;border-radius:8px;font-size:14px;font-weight:700} .container{max-width:1200px;margin:0 auto;padding:20px} .hero{background:linear-gradient(135deg,#12161c,#1e293b);padding:28px;border-radius:16px;margin-bottom:20px} .card{background:#12161c;border:1px solid #2b3139;border-radius:14px;padding:18px;margin-bottom:16px} .grid3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px} .grid2{display:grid;grid-template-columns:1fr 1fr;gap:12px} .stat{background:#1e293b;padding:14px;border-radius:12px} .stat small{color:#b7bdc6} .stat b{font-size:20px;display:block;margin-top:4px} select,input{padding:12px;border-radius:10px;border:1px solid #2b3139;background:#1e293b;color:white;width:100%;margin-top:8px;font-size:15px} .btn-primary{background:#2962ff;color:white;padding:14px;border-radius:10px;display:block;text-align:center;font-weight:700;margin-top:10px} .btn-green{background:#22c55e;color:white;padding:14px;border-radius:10px;display:block;text-align:center;font-weight:700;margin-top:10px} .footer{background:#12161c;border-top:1px solid #2b3139;padding:24px;text-align:center;color:#848e9c;font-size:13px;line-height:1.8;margin-top:30px} .ticker{background:#1e293b;padding:10px 16px;border-radius:10px;display:flex;gap:20px;overflow-x:auto;white-space:nowrap;font-size:13px;margin-bottom:16px} @media(max-width:700px){.grid3,.grid2{grid-template-columns:1fr} .nav{display:none}}</style></head><body>"
        html += "<div class='header'><div class='logo'>STOCK <span>AI PRO</span></div><div class='nav'><a href='/?view=home' class='"+("active" if view=="home" else "")+"'>الرئيسية</a><a href='/?view=dashboard&symbol="+symbol_tv+"&tf="+tf+"' class='"+("active" if view=="dashboard" else "")+"'>لوحة التحليل</a><a href='/?view=chart&symbol="+symbol_tv+"&tf="+tf+"' class='"+("active" if view=="chart" else "")+"'>الشارت</a><a href='/?view=screener'>كل الأسهم</a></div><a href='/?view=chart&symbol="+symbol_tv+"&tf="+tf+"' class='header-btn'>افتح الشارت 📊</a></div>"
        html += "<div class='container'><div class='ticker'><span>📈 كل الأسهم الأمريكية - "+str(len(ALL_STOCKS))+" سهم - S&P 500 كاملة</span><span>اكتب أي رمز، بيحلله لك حتى لو مو بالقائمة</span></div>"
        if view == "home":
            html += "<div class='hero'><h1>كل الأسهم الأمريكية - "+str(len(ALL_STOCKS))+" سهم</h1><p>الحين عندك كل أسهم S&P 500، 500 شركة أمريكية كاملة. ابحث بالاسم أو بالرمز، وبيطلع لك تحليله.</p><form method='get'><input type='hidden' name='view' value='screener'><input name='search' placeholder='ابحث: Apple, Tesla, Microsoft, او اكتب رمز: AAPL...'><button style='width:100%;padding:12px;border:none;border-radius:10px;background:#2962ff;color:white;font-weight:700;margin-top:8px'>ابحث في كل الأسهم 🔍</button></form></div>"
            html += "<div class='card'><h3>السهم المختار: "+full_name+"</h3><div class='grid2'><div class='stat'><small>السعر</small><b>$"+str(round(price,2))+" <span style='font-size:14px;color:"+chg_col+"'>"+str(chg)+"%</span></b></div><div class='stat'><small>القرار</small><b style='color:"+col+"'>"+decision+" - "+str(score)+"/100</b></div></div><p style='background:"+st_color+";padding:10px;border-radius:10px'>"+st_text+"</p><p style='background:"+sm_color+";padding:10px;border-radius:10px'>"+sm_text+"</p><a href='/?view=dashboard&symbol="+symbol_tv+"&tf="+tf+"' class='btn-primary'>حلل "+symbol_clean+" الآن 🤖</a></div>"
            html += "<div class='card'><h3>💡 معلومة مهمة</h3><p>ما يحتاج تحط كل سهم بيدك. إذا سهمك مو موجود بالقائمة، اكتب رمزه في لوحة التحليل، مثلاً: <b>MSFT, NVDA, PLTR, COIN</b>، والموقع بيجيب بياناته من ياهو وبيحلله لك فوراً. القائمة بس عشان تختار بسرعة.</p></div>"
        elif view == "dashboard":
            html += "<h2>لوحة التحليل</h2><p style='color:#b7bdc6'>"+full_name+"</p>"
            html += "<div class='card'><form method='get'><input type='hidden' name='view' value='dashboard'><label>🔍 ابحث في كل الأسهم - "+str(len(ALL_STOCKS))+" سهم</label><input name='search' placeholder='اكتب اسم الشركة او رمزها...'><label>اختر السهم</label><select name='symbol'>"+options+"</select><label>⚡ أو اكتب رمز أي سهم أمريكي - حتى لو مو بالقائمة - وبيحلله لك</label><input name='custom' placeholder='مثال: AAPL, NVDA, TSLA, او أي رمز...'><button style='width:100%;padding:12px;border:none;border-radius:10px;background:#2962ff;color:white;font-weight:700;margin-top:10px'>عرض التحليل</button></form></div>"
            html += "<div class='card'><div style='display:flex;justify-content:space-between;align-items:center'><div><h2 style='margin:0'>"+symbol_clean+"</h2><small style='color:#b7bdc6'>"+full_name+"</small></div><div style='text-align:left'><div style='font-size:28px;font-weight:800'>$"+str(round(price,2))+"</div><div style='color:"+chg_col+"'>"+str(chg)+"%</div></div></div><div style='display:flex;gap:8px;flex-wrap:wrap;margin-top:14px'>"+tf_btns+"</div></div>"
            html += "<div class='card'><h3>📈 Supertrend</h3><div style='background:"+st_color+";padding:14px;border-radius:10px;font-weight:700;text-align:center'>"+st_text+"</div><p>قيمة: <b>$"+str(round(st_val,2))+"</b></p></div>"
            html += "<div class='card'><h3>💰 Smart Money</h3><div style='background:"+sm_color+";padding:14px;border-radius:10px;font-weight:700;text-align:center'>"+sm_text+"</div><p>حجم اليوم: <b>"+str(int(last_vol))+"</b> | متوسط: <b>"+str(int(avg_vol))+"</b> | النسبة: <b>x"+str(vol_ratio)+"</b></p></div>"
            html += "<div class='grid3'><div class='stat'><small>RSI</small><b>"+str(round(rsi,1))+"</b></div><div class='stat'><small>EMA 20</small><b>$"+str(round(ema20_v,2))+"</b></div><div class='stat'><small>EMA 50</small><b>$"+str(round(ema50_v,2))+"</b></div></div><br>"
            html += "<div class='card'><h3>🤖 قرار الروبوت</h3><div style='background:"+col+";padding:14px;border-radius:10px;text-align:center;font-weight:800;font-size:18px'>"+decision+" - "+str(score)+"/100</div><ul style='line-height:2'>"+reasons_html+"</ul><div class='grid3'><div class='stat'><small>دخول</small><b style='color:#22c55e'>$"+str(entry)+"</b></div><div class='stat'><small>وقف</small><b style='color:#ef4444'>$"+str(stop)+"</b></div><div class='stat'><small>هدف</small><b style='color:#2962ff'>$"+str(target)+"</b></div></div><p>دعم: $"+str(round(support,2))+" | مقاومة: $"+str(round(resist,2))+"</p></div>"
            html += "<a href='/?view=chart&symbol="+symbol_tv+"&tf="+tf+"' class='btn-green'>📊 ادخل الشارت الكبير ➡️</a>"
        elif view == "screener":
            html += "<h2>كل الأسهم - "+str(len(filtered))+" سهم</h2><form method='get'><input type='hidden' name='view' value='screener'><input name='search' value='"+search+"' placeholder='ابحث: Apple, Tesla, بنك, نفط...'><button style='width:100%;padding:12px;border:none;border-radius:10px;background:#2962ff;color:white;font-weight:700;margin-top:8px'>بحث في كل الأسهم 🔍</button></form><p style='color:#b7bdc6'>كل أسهم S&P 500 - اذا سهمك مو هنا، اكتب رمزه في لوحة التحليل وبيحلله لك</p>"
            shown = 0
            for k,v in filtered.items():
                if shown > 100:
                    html += "<p>... وفيه "+str(len(filtered)-100)+" سهم بعد، ضيق البحث عشان تشوفهم، او اكتب الرمز مباشرة</p>"
                    break
                html += "<div class='card' style='display:flex;justify-content:space-between;align-items:center'><div><b>"+v+"</b><br><small style='color:#b7bdc6'>"+k+"</small></div><a href='/?view=dashboard&symbol="+k+"&tf=5' style='background:#2962ff;color:white;padding:9px 16px;border-radius:8px;font-size:13px;font-weight:700;white-space:nowrap'>حلل ➡️</a></div>"
                shown += 1
            if not filtered:
                html += "<p>ما لقينا سهم بهالاسم، جرب تكتب رمزه في لوحة التحليل، مثلاً: AAPL</p>"
        else:
            html += "<h2>الشارت - "+full_name+"</h2><div style='display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px'>"+tf_btns+"</div>"
            html += "<div class='card' style='padding:8px;position:relative'>"
            if not analyze:
                html += "<a href='/?view=chart&symbol="+symbol_tv+"&tf="+tf+"&analyze=1' style='position:absolute;top:14px;right:14px;z-index:100;background:#2962ff;color:white;padding:9px 14px;border-radius:10px;font-size:13px;font-weight:700;box-shadow:0 2px 10px rgba(0,0,0,0.5)'>🤖 حلل هالسهم</a>"
            else:
                html += "<div style='background:#0b0e11;border:2px solid #2962ff;border-radius:12px;padding:14px;margin-bottom:10px'><a href='/?view=chart&symbol="+symbol_tv+"&tf="+tf+"&analyze=0' style='float:left;background:#ef4444;color:white;padding:6px 10px;border-radius:8px;font-size:12px'>✕ اقفل</a><h3 style='margin-top:0'>🤖 تحليل "+full_name+" داخل الشارت</h3><div style='background:"+col+";padding:10px;border-radius:10px;text-align:center;font-weight:800'>"+decision+" - "+str(score)+"/100</div><p style='background:"+st_color+";padding:8px;border-radius:8px'>"+st_text+"</p><p style='background:"+sm_color+";padding:8px;border-radius:8px'>"+sm_text+"</p><ul style='line-height:1.9'>"+reasons_html+"</ul><p>دخول: <b>$"+str(entry)+"</b> | وقف: <b>$"+str(stop)+"</b> | هدف: <b>$"+str(target)+"</b></p></div>"
            html += "<div class='tradingview-widget-container' style='height:620px'><div id='tradingview_123' style='height:620px'></div><script type='text/javascript' src='https://s3.tradingview.com/tv.js'></script><script type='text/javascript'> new TradingView.widget({\"width\":\"100%\",\"height\":620,\"symbol\":\""+symbol_tv+"\",\"interval\":\""+tf+"\",\"timezone\":\"Asia/Kuwait\",\"theme\":\"dark\",\"style\":\"1\",\"locale\":\"ar\",\"toolbar_bg\":\"#f1f3f6\",\"enable_publishing\":false,\"allow_symbol_change\":true,\"container_id\":\"tradingview_123\",\"studies\":[\"MASimple@tv-basicstudies\",\"RSI@tv-basicstudies\",\"MACD@tv-basicstudies\",\"SuperTrend@tv-basicstudies\"]}); </script></div></div>"
            html += "<a href='/?view=dashboard&symbol="+symbol_tv+"&tf="+tf+"' style='display:block;text-align:center;background:#1e293b;color:white;padding:12px;border-radius:10px;font-weight:700'>⬅️ ارجع للوحة التحليل</a>"
        html += "</div>"
        html += "<div class='footer'><b>STOCK AI PRO</b><br>كل الأسهم الأمريكية - "+str(len(ALL_STOCKS))+" سهم - S&P 500<br>للتعليم فقط، وليست نصيحة مالية<br>© 2026 STOCK AI PRO</div>"
        html += "</body></html>"
        return html
    except Exception as e:
        return "<h2>خطأ: " + str(e) + "</h2><p>تأكد ان الرمز صحيح، مثال: AAPL, NVDA, MSFT</p><a href='/'>ارجع</a>"
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",10000)))
