import json
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Literal, Optional
import numpy as np
import pandas as pd
import yfinance as yf
from flask import Flask, jsonify, request

app = Flask(__name__)

# ============ نفس HTML اللي عندك بالضبط، بس الداتا حقيقية ============
HTML = """<!DOCTYPE html>
<html lang="ar" dir="rtl" class="dark">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>منصة تحليل الأسهم الاحترافية | ProChart AR</title>
<script src="https://cdn.tailwindcss.com"></script>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<script>
tailwind.config={darkMode:'class',theme:{extend:{fontFamily:{sans:['Cairo','Inter','sans-serif'],mono:['Inter','monospace']},colors:{tvBg:'#0b0e14',tvPanel:'#131722',tvPanelAlt:'#1e222d',tvBorder:'#2a2e39',tvText:'#d1d4dc',tvMuted:'#787b86',tvGreen:'#089981',tvRed:'#f23645',tvBlue:'#2962ff',tvGold:'#f59e0b'}}}}
</script>
<style>
*{box-sizing:border-box} body{background:#0b0e14;color:#d1d4dc;font-family:'Cairo','Inter',sans-serif;overflow-x:hidden}
.num-font{font-family:'Inter',monospace;direction:ltr;display:inline-block}
::-webkit-scrollbar{width:6px;height:6px} ::-webkit-scrollbar-track{background:#131722} ::-webkit-scrollbar-thumb{background:#2a2e39;border-radius:4px}
canvas{display:block;width:100%;height:100%;touch-action:none}
.toggle-btn.active{background:rgba(41,98,255,.2);border
