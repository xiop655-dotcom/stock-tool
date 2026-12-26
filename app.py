from flask import Flask
import yfinance as yf
import os

app = Flask(__name__)

@app.route("/")
def home():
    symbol = "NVDA"
    try:
        tk = yf.Ticker(symbol)
        info = tk.info
        price = info.get('currentPrice', 'غير متوفر')
        pe = info.get('trailingPE', 'غير متوفر')
        return f"<h1>تحليل {symbol}</h1><p>السعر: ${price}</p><p>P/E: {pe}</p><p>شغال ✅</p>"
    except Exception as e:
        return f"خطأ: {e}"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
