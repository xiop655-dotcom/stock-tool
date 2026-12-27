import json
from dataclasses import asdict, dataclass
from typing import Literal, Optional
import numpy as np
import pandas as pd
import yfinance as yf
from flask import Flask, jsonify, request

app = Flask(__name__)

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
.toggle-btn.active{background:rgba(41,98,255,.2);border-color:#2962ff;color:#60a5fa}
.tf-btn.active{background:#2962ff;color:#fff}
</style>
</head>
<body class="min-h-screen flex flex-col">
<header class="bg-tvPanel border-b border-tvBorder sticky top-0 z-30">
<div class="max-w-[1920px] mx-auto px-3 py-2 flex flex-wrap items-center justify-between gap-2">
<div class="flex items-center gap-3 flex-wrap">
<div class="flex items-center gap-2 pl-2 border-l border-tvBorder">
<div class="w-8 h-8 rounded-lg bg-gradient-to-br from-tvBlue to-blue-700 flex items-center justify-center"><svg class="w-5 h-5 text-white" fill="none" stroke="currentColor" stroke-width="2.2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M3 17l6-6 4 4 8-8M14 7h7v7"/></svg></div>
<div class="leading-tight"><div class="font-bold text-sm text-white">ProChart <span class="text-tvBlue">AR</span></div><div class="text-[10px] text-tvMuted">تحليل فني وموجي متقدم - بيانات حقيقية</div></div>
</div>
<select id="symbolSelect" class="bg-tvPanelAlt text-white font-bold text-sm rounded-lg border border-tvBorder px-3 py-1.5 cursor-pointer"><option value="NVDA">NVDA — إنفيديا</option><option value="AAPL">AAPL — أبل</option><option value="MSFT">MSFT — مايكروسوفت</option><option value="TSLA">TSLA — تسلا</option><option value="2222.SR">2222.SR — أرامكو السعودية</option></select>
<div class="flex items-center gap-3 bg-tvBg/60 border border-tvBorder rounded-lg px-3 py-1"><span id="headerPrice" class="num-font font-bold text-base text-white">--</span><span id="headerChange" class="num-font text-xs font-semibold px-1.5 py-0.5 rounded bg-tvGreen/20 text-tvGreen">--</span></div>
</div>
<div class="flex items-center gap-1 bg-tvBg p-1 rounded-lg border border-tvBorder">
<button data-tf="1D" class="tf-btn text-xs font-semibold px-2.5 py-1 rounded-md text-tvMuted">1D</button>
<button data-tf="1W" class="tf-btn text-xs font-semibold px-2.5 py-1 rounded-md text-tvMuted">1W</button>
<button data-tf="1M" class="tf-btn text-xs font-semibold px-2.5 py-1 rounded-md text-tvMuted">1M</button>
<button data-tf="3M" class="tf-btn text-xs font-semibold px-2.5 py-1 rounded-md text-tvMuted">3M</button>
<button data-tf="1Y" class="tf-btn active text-xs font-semibold px-2.5 py-1 rounded-md">1Y</button>
</div>
</div>
<div class="bg-tvPanel/90 border-t border-tvBorder/70 px-3 py-1.5 overflow-x-auto"><div class="max-w-[1920px] mx-auto flex items-center gap-1.5 min-w-max">
<span class="text-[11px] text-tvMuted ml-2">المؤشرات:</span>
<button data-ind="ema20" class="toggle-btn active text-xs px-2.5 py-1 rounded-md border border-tvBorder">EMA 20</button>
<button data-ind="ema50" class="toggle-btn active text-xs px-2.5 py-1 rounded-md border border-tvBorder">EMA 50</button>
<button data-ind="ema200" class="toggle-btn text-xs px-2.5 py-1 rounded-md border border-tvBorder">EMA 200</button>
<button data-ind="sr" class="toggle-btn active text-xs px-2.5 py-1 rounded-md border border-tvBorder">الدعم والمقاومة</button>
<button data-ind="signals" class="toggle-btn active text-xs px-2.5 py-1 rounded-md border border-tvBorder">إشارات الدخول/الخروج</button>
<button data-ind="fib" class="toggle-btn active text-xs px-2.5 py-1 rounded-md border border-tvBorder">فيبوناتشي الموجي</button>
</div></div>
</header>
<main class="flex-1 max-w-[1920px] w-full mx-auto p-3 grid grid-cols-1 lg:grid-cols-12 gap-3">
<section class="lg:col-span-8 xl:col-span-9 flex flex-col gap-3">
<div class="bg-tvPanel border border-tvBorder rounded-xl overflow-hidden flex flex-col shadow-xl">
<div class="flex flex-wrap items-center justify-between gap-2 px-3 py-2 border-b border-tvBorder bg-tvPanelAlt/40 text-xs">
<div class="flex flex-wrap items-center gap-3"><span id="ohlcSymbol" class="font-bold text-white">--</span><span>افتتاح: <b id="ohlcO" class="num-font text-white">--</b></span><span>أعلى: <b id="ohlcH" class="num-font text-tvGreen">--</b></span><span>أدنى: <b id="ohlcL" class="num-font text-tvRed">--</b></span><span>إغلاق: <b id="ohlcC" class="num-font text-white">--</b></span><span>الحجم: <b id="ohlcV" class="num-font text-blue-400">--</b></span></div>
<div id="ohlcDate" class="num-font text-tvMuted text-[11px]">--</div></div>
<div class="flex flex-wrap items-center gap-3 px-3 py-1 text-[11px] bg-tvBg/40 border-b border-tvBorder/50"><span>EMA 20</span><span>EMA 50</span><span>EMA 200</span><span>شراء (Buy)</span><span>خروج (Exit)</span></div>
<div class="relative w-full h-[380px] sm:h-[440px] bg-tvPanel"><canvas id="mainChart"></canvas></div>
</div>
<div class="bg-tvPanel border border-tvBorder rounded-xl overflow-hidden shadow-lg"><div class="flex items-center justify-between px-3 py-1.5 border-b border-tvBorder bg-tvPanelAlt/40 text-xs"><div class="flex items-center gap-2"><span class="font-bold text-white">مؤشر القوة النسبية RSI (14)</span><span id="rsiBadge" class="num-font font-bold px-2 py-0.5 rounded bg-tvBlue/20 text-blue-400">--</span></div><div class="flex items-center gap-3 text-[11px] text-tvMuted"><span class="text-tvRed">تشبع شرائي 70</span><span class="text-tvGreen">تشبع بيعي 30</span></div></div><div class="relative w-full h-[145px] bg-tvPanel"><canvas id="rsiChart"></canvas></div></div>
<div class="bg-amber-500/10 border border-amber-500/30 rounded-xl p-3 text-xs text-amber-200/90"><strong>تنويه:</strong> بيانات حقيقية من Yahoo Finance، وليست توصية استثمارية.</div>
</section>
<aside class="lg:col-span-4 xl:col-span-3 flex flex-col gap-3">
<div class="bg-tvPanel border border-tvBorder rounded-xl p-4 shadow-lg"><div class="flex items-center justify-between mb-3"><h2 class="text-sm font-bold text-white">التقييم الفني والأساسي</h2><span id="ratingBadge" class="text-xs font-bold px-2.5 py-0.5 rounded-full">--</span></div>
<div class="flex items-center gap-4 mb-4"><div class="relative w-20 h-20 shrink-0"><svg class="w-20 h-20 -rotate-90" viewBox="0 0 80 80"><circle cx="40" cy="40" r="32" stroke="#2a2e39" stroke-width="7" fill="none"/><circle id="scoreArc" cx="40" cy="40" r="32" stroke="#089981" stroke-width="7" fill="none" stroke-linecap="round" stroke-dasharray="201" stroke-dashoffset="50"/></svg><div class="absolute inset-0 flex flex-col items-center justify-center"><span id="scoreValue" class="num-font text-xl font-extrabold text-white">--</span><span class="text-[10px] text-tvMuted">/ 100</span></div></div>
<div class="flex-1 text-xs space-y-1.5"><div class="flex justify-between"><span class="text-tvMuted">مكرر الربحية P/E</span><b id="metricPE" class="num-font text-white">--</b></div><div class="flex justify-between"><span class="text-tvMuted">العائد ROE</span><b id="metricROE" class="num-font text-tvGreen">--</b></div><div class="flex justify-between"><span class="text-tvMuted">الديون/الحقوق</span><b id="metricDE" class="num-font text-white">--</b></div><div class="flex justify-between"><span class="text-tvMuted">ATR (14)</span><b id="metricATR" class="num-font text-amber-400">--</b></div></div></div></div>
<div class="bg-tvPanel border border-tvBorder rounded-xl p-4 shadow-lg"><div class="flex items-center justify-between mb-2.5"><h2 class="text-sm font-bold text-white">التحليل الموجي (Elliott)</h2><span id="waveBadge" class="num-font text-[11px] font-bold px-2 py-0.5 rounded bg-tvBlue/20 text-blue-400">--</span></div><p id="waveDesc" class="text-xs text-tvMuted leading-relaxed mb-3">--</p><div class="flex items-center justify-between text-xs mb-1"><span class="text-tvMuted">درجة الثقة</span><b id="waveConf" class="num-font text-white">--</b></div><div class="w-full h-1.5 bg-tvBg rounded-full overflow-hidden mb-3"><div id="waveConfBar" class="h-full bg-tvBlue rounded-full" style="width:70%"></div></div><div class="grid grid-cols-3 gap-1.5 text-center"><div class="bg-tvBg border border-tvBorder rounded-lg p-2"><div class="text-[10px] text-tvMuted">Fib 38.2%</div><div id="fib382" class="num-font text-xs font-bold text-amber-400 mt-0.5">--</div></div><div class="bg-tvBg border border-tvBorder rounded-lg p-2"><div class="text-[10px] text-tvMuted">Fib 50.0%</div><div id="fib500" class="num-font text-xs font-bold text-blue-400 mt-0.5">--</div></div><div class="bg-tvBg border border-tvBorder rounded-lg p-2"><div class="text-[10px] text-tvMuted">Fib 61.8%</div><div id="fib618" class="num-font text-xs font-bold text-tvGreen mt-0.5">--</div></div></div></div>
<div class="bg-tvPanel border border-tvBorder rounded-xl p-4 shadow-lg"><h2 class="text-sm font-bold text-white mb-3">حاسبة إدارة المخاطر وحجم الصفقة</h2><div class="grid grid-cols-2 gap-2.5 text-xs mb-3"><label class="block"><span class="text-tvMuted block mb-1">رأس المال ($)</span><input id="calcCapital" type="number" value="10000" class="num-font w-full bg-tvBg border border-tvBorder rounded-lg px-2.5 py-1.5 text-white"/></label><label class="block"><span class="text-tvMuted block mb-1">المخاطرة (%)</span><input id="calcRiskPct" type="number" value="1.5" class="num-font w-full bg-tvBg border border-tvBorder rounded-lg px-2.5 py-1.5 text-white"/></label><label class="block"><span class="text-tvMuted block mb-1">سعر الدخول</span><input id="calcEntry" type="number" value="135" class="num-font w-full bg-tvBg border border-tvBorder rounded-lg px-2.5 py-1.5 text-white"/></label><label class="block"><span class="text-tvMuted block mb-1">مضاعف ATR</span><input id="calcAtrMult" type="number" value="2.0" class="num-font w-full bg-tvBg border border-tvBorder rounded-lg px-2.5 py-1.5 text-white"/></label></div><div class="bg-tvBg border border-tvBorder rounded-lg p-3 space-y-2 text-xs"><div class="flex justify-between"><span class="text-tvMuted">مبلغ المخاطرة المسموح</span><b id="outRiskAmt" class="num-font text-tvRed">--</b></div><div class="flex justify-between"><span class="text-tvMuted">وقف الخسارة المقترح</span><b id="outStopLoss" class="num-font text-amber-400">--</b></div><div class="flex justify-between border-t border-tvBorder pt-2"><span class="text-white font-semibold">عدد الأسهم المقترح</span><b id="outShares" class="num-font text-tvGreen text-sm">--</b></div></div></div>
<div class="bg-tvPanel border border-tvBorder rounded-xl p-4 shadow-lg"><div class="flex items-center justify-between mb-3"><h2 class="text-sm font-bold text-white">نتائج الاختبار الرجعي (Backtest)</h2><span class="text-[10px] text-tvMuted">EMA20/50 + RSI</span></div><div class="grid grid-cols-2 gap-2 text-xs"><div class="bg-tvBg border border-tvBorder rounded-lg p-2.5"><div class="text-[10px] text-tvMuted">إجمالي الصفقات</div><div id="btTrades" class="num-font text-sm font-bold text-white mt-0.5">--</div></div><div class="bg-tvBg border border-tvBorder rounded-lg p-2.5"><div class="text-[10px] text-tvMuted">نسبة النجاح</div><div id="btWinRate" class="num-font text-sm font-bold text-tvGreen mt-0.5">--</div></div><div class="bg-tvBg border border-tvBorder rounded-lg p-2.5"><div class="text-[10px] text-tvMuted">عائد الاستراتيجية</div><div id="btStratRet" class="num-font text-sm font-bold text-tvGreen mt-0.5">--</div></div><div class="bg-tvBg border border-tvBorder rounded-lg p-2.5"><div class="text-[10px] text-tvMuted">شراء واحتفاظ</div><div id="btBuyHold" class="num-font text-sm font-bold text-blue-400 mt-0.5">--</div></div><div class="col-span-2 bg-tvBg border border-tvBorder rounded-lg p-2.5 flex items-center justify-between"><span class="text-[11px] text-tvMuted">أقصى تراجع (Max Drawdown)</span><span id="btMaxDD" class="num-font text-sm font-bold text-tvRed">--</span></div></div></div>
</aside>
</main>
<script>
const state={symbol:'NVDA',tf:'1Y',indicators:{ema20:true,ema50:true,ema200:false,sr:true,signals:true,fib:true},data:null,hoverIdx:null};
async function generateDataset(symbol,tf){
  const period = tf==='1Y' ? '1y' : tf==='3M' ? '6mo' : tf==='1M' ? '3mo' : tf==='1W' ? '1mo' : '5d';
  const res=await fetch(`/api/analyze?symbol=${symbol}&period=${period}`);
  const json=await res.json(); const d=json.results[0];
  return {profile:{pe:d.pe_ratio,roe:d.roe,de:d.debt_to_equity},candles:d.candles,ema20:d.ema20_series,ema50:d.ema50_series,ema200:d.ema200_series,rsi:d.rsi_series,atr:d.atr_14,support:d.wave.last_swing_low,resistance:d.wave.last_swing_high,fib:{f382:d.wave.fib_382,f500:d.wave.fib_500,f618:d.wave.fib_618},signals:d.signals,score:d.score,wave:{structure:d.wave.structure,confidence:d.wave.confidence,desc:d.wave.summary},backtest:{trades:d.backtest.trades,winRate:d.backtest.win_rate_pct,stratRet:d.backtest.strategy_return_pct,buyHold:d.backtest.buy_hold_return_pct,maxDD:d.backtest.max_drawdown_pct}};
}
function updateSidebarAndHeader(){const d=state.data;const last=d.candles[d.candles.length-1];const prev=d.candles[d.candles.length-2]||last;const chg=((last.close-prev.close)/prev.close)*100;document.getElementById('headerPrice').textContent=`$${last.close.toFixed(2)}`;const chgEl=document.getElementById('headerChange');chgEl.textContent=`${chg>=0?'+':''}${chg.toFixed(2)}%`;chgEl.className=`num-font text-xs font-semibold px-1.5 py-0.5 rounded ${chg>=0?'bg-tvGreen/20 text-tvGreen':'bg-tvRed/20 text-tvRed'}`;setOHLCBar(last);const lastRSI=d.rsi[d.rsi.length-1]??50;document.getElementById('rsiBadge').textContent=lastRSI.toFixed(1);document.getElementById('scoreValue').textContent=d.score;const arc=document.getElementById('scoreArc');arc.setAttribute('stroke-dashoffset',201-(201*d.score/100));const badge=document.getElementById('ratingBadge');if(d.score>=70){arc.setAttribute('stroke','#089981');badge.textContent='قوي (Strong)';badge.className='text-xs font-bold px-2.5 py-0.5 rounded-full bg-tvGreen/20 text-tvGreen'}else if(d.score>=45){arc.setAttribute('stroke','#f59e0b');badge.textContent='مراقبة (Watch)';badge.className='text-xs font-bold px-2.5 py-0.5 rounded-full bg-amber-500/20 text-amber-400'}else{arc.setAttribute('stroke','#f23645');badge.textContent='تجنب (Avoid)';badge.className='text-xs font-bold px-2.5 py-0.5 rounded-full bg-tvRed/20 text-tvRed'}document.getElementById('metricPE').textContent=(d.profile.pe??'--');document.getElementById('metricROE').textContent=d.profile.roe!=null?`${d.profile.roe.toFixed(1)}%`:'--';document.getElementById('metricDE').textContent=d.profile.de!=null?`${d.profile.de.toFixed(1)}%`:'--';document.getElementById('metricATR').textContent=d.atr?.toFixed(2)??'--';document.getElementById('waveBadge').textContent=d.wave.structure;document.getElementById('waveDesc').textContent=d.wave.desc;document.getElementById('waveConf').textContent=`${d.wave.confidence}%`;document.getElementById('waveConfBar').style.width=`${d.wave.confidence}%`;document.getElementById('fib382').textContent=d.fib.f382?.toFixed(2)??'--';document.getElementById('fib500').textContent=d.fib.f500?.toFixed(2)??'--';document.getElementById('fib618').textContent=d.fib.f618?.toFixed(2)??'--';document.getElementById('btTrades').textContent=d.backtest.trades;document.getElementById('btWinRate').textContent=`${d.backtest.winRate}%`;document.getElementById('btStratRet').textContent=`${d.backtest.stratRet>=0?'+':''}${d.backtest.stratRet}%`;document.getElementById('btBuyHold').textContent=`${d.backtest.buyHold>=0?'+':''}${d.backtest.buyHold}%`;document.getElementById('btMaxDD').textContent=`-${d.backtest.maxDD}%`;document.getElementById('calcEntry').value=last.close.toFixed(2);updateRiskCalc();}
function setOHLCBar(c){document.getElementById('ohlcSymbol').textContent=state.symbol;document.getElementById('ohlcO').textContent=c.open.toFixed(2);document.getElementById('ohlcH').textContent=c.high.toFixed(2);document.getElementById('ohlcL').textContent=c.low.toFixed(2);document.getElementById('ohlcC').textContent=c.close.toFixed(2);document.getElementById('ohlcV').textContent=`${(c.volume/1_000_000).toFixed(2)}M`;document.getElementById('ohlcDate').textContent=c.date;}
function updateRiskCalc(){const cap=parseFloat(document.getElementById('calcCapital').value)||0;const riskPct=parseFloat(document.getElementById('calcRiskPct').value)||0;const entry=parseFloat(document.getElementById('calcEntry').value)||0;const mult=parseFloat(document.getElementById('calcAtrMult').value)||1;const atr=state.data?state.data.atr:1;const riskAmt=cap*(riskPct/100);const stopDist=atr*mult;const stopLoss=Math.max(0.01,entry-stopDist);const shares=stopDist>0?Math.floor(riskAmt/stopDist):0;document.getElementById('outRiskAmt').textContent=`$${riskAmt.toFixed(2)}`;document.getElementById('outStopLoss').textContent=`$${stopLoss.toFixed(2)}`;document.getElementById('outShares').textContent=`${shares} سهم`;}
function setupCanvas(canvas){const rect=canvas.parentElement.getBoundingClientRect();const dpr=window.devicePixelRatio||1;canvas.width=Math.max(1,Math.floor(rect.width*dpr));canvas.height=Math.max(1,Math.floor(rect.height*dpr));const ctx=canvas.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);return{ctx,w:rect.width,h:rect.height}}
function drawMainChart(){const canvas=document.getElementById('mainChart');const{ctx,w,h}=setupCanvas(canvas);const d=state.data;if(!d)return;const pad={top:20,right:62,bottom:26,left:10};const plotW=w-pad.left-pad.right;const plotH=h-pad.top-pad.bottom;ctx.clearRect(0,0,w,h);let minP=Infinity,maxP=-Infinity,maxVol=0;d.candles.forEach(c=>{if(c.low<minP)minP=c.low;if(c.high>maxP)maxP=c.high;if(c.volume>maxVol)maxVol=c.volume});const pPad=(maxP-minP)*0.08;minP-=pPad;maxP+=pPad;const xAt=i=>pad.left+(i+0.5)*(plotW/d.candles.length);const yAt=p=>pad.top+((maxP-p)/(maxP-minP))*plotH;ctx.strokeStyle='#1e222d';ctx.fillStyle='#787b86';ctx.font='11px Inter,monospace';ctx.textAlign='left';for(let g=0;g<=5;g++){const val=minP+((maxP-minP)*g)/5;const y=yAt(val);ctx.beginPath();ctx.moveTo(pad.left,y);ctx.lineTo(w-pad.right,y);ctx.stroke();ctx.fillText(val.toFixed(2),w-pad.right+6,y+4)}if(state.indicators.fib){const fibs=[{label:'Fib 38.2%',val:d.fib.f382,color:'rgba(245,158,11,0.5)'},{label:'Fib 50.0%',val:d.fib.f500,color:'rgba(59,130,246,0.5)'},{label:'Fib 61.8%',val:d.fib.f618,color:'rgba(8,153,129,0.55)'}];ctx.save();ctx.setLineDash([3,4]);fibs.forEach(f=>{if(f.val==null)return;const y=yAt(f.val);ctx.strokeStyle=f.color;ctx.beginPath();ctx.moveTo(pad.left,y);ctx.lineTo(w-pad.right,y);ctx.stroke();ctx.fillStyle=f.color;ctx.fillText(`${f.label} (${f.val})`,pad.left+8,y-4)});ctx.restore()}if(state.indicators.sr&&d.support&&d.resistance){ctx.save();ctx.setLineDash([6,4]);const yR=yAt(d.resistance);ctx.strokeStyle='rgba(242,54,69,0.75)';ctx.beginPath();ctx.moveTo(pad.left,yR);ctx.lineTo(w-pad.right,yR);ctx.stroke();ctx.fillStyle='#f23645';ctx.fillText(`R ${d.resistance}`,pad.left+8,yR-4);const yS=yAt(d.support);ctx.strokeStyle='rgba(8,153,129,0.75)';ctx.beginPath();ctx.moveTo(pad.left,yS);ctx.lineTo(w-pad.right,yS);ctx.stroke();ctx.fillStyle='#089981';ctx.fillText(`S ${d.support}`,pad.left+8,yS+12);ctx.restore()}const barW=Math.max(1.5,(plotW/d.candles.length)*0.65);const volH=plotH*0.22;d.candles.forEach((c,i)=>{const x=xAt(i);const vh=(c.volume/maxVol)*volH;ctx.fillStyle=c.close>=c.open?'rgba(8,153,129,0.22)':'rgba(242,54,69,0.22)';ctx.fillRect(x-barW/2,pad.top+plotH-vh,barW,vh)});d.candles.forEach((c,i)=>{const x=xAt(i);const isUp=c.close>=c.open;ctx.strokeStyle=isUp?'#089981':'#f23645';ctx.fillStyle=isUp?'#089981':'#f23645';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(x,yAt(c.high));ctx.lineTo(x,yAt(c.low));ctx.stroke();const yOpen=yAt(c.open);const yClose=yAt(c.close);const bodyTop=Math.min(yOpen,yClose);const bodyH=Math.max(1.5,Math.abs(yClose-yOpen));ctx.fillRect(x-barW/2,bodyTop,barW,bodyH)});const drawLine=(arr,color,lw=1.5)=>{ctx.strokeStyle=color;ctx.lineWidth=lw;ctx.beginPath();arr.forEach((v,i)=>{const x=xAt(i);const y=yAt(v);if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y)});ctx.stroke()};if(state.indicators.ema20)drawLine(d.ema20,'#f59e0b',1.4);if(state.indicators.ema50)drawLine(d.ema50,'#3b82f6',1.4);if(state.indicators.ema200)drawLine(d.ema200,'#a855f7',1.7);if(state.indicators.signals){d.signals.forEach(s=>{const x=xAt(s.idx);const y=yAt(s.price)+(s.type==='BUY'?14:-14);ctx.fillStyle=s.type==='BUY'?'#089981':'#f23645';ctx.beginPath();if(s.type==='BUY'){ctx.moveTo(x,y-6);ctx.lineTo(x-5,y+3);ctx.lineTo(x+5,y+3)}else{ctx.moveTo(x,y+6);ctx.lineTo(x-5,y-3);ctx.lineTo(x+5,y-3)}ctx.closePath();ctx.fill()})}if(state.hoverIdx!==null&&d.candles[state.hoverIdx]){const i=state.hoverIdx;const c=d.candles[i];const x=xAt(i);const y=yAt(c.close);ctx.save();ctx.setLineDash([3,3]);ctx.strokeStyle='rgba(209,212,220,0.45)';ctx.beginPath();ctx.moveTo(x,pad.top);ctx.lineTo(x,pad.top+plotH);ctx.moveTo(pad.left,y);ctx.lineTo(w-pad.right,y);ctx.stroke();ctx.restore();ctx.fillStyle='#2962ff';ctx.fillRect(w-pad.right+2,y-9,56,18);ctx.fillStyle='#fff';ctx.fillText(c.close.toFixed(2),w-pad.right+6,y+4);ctx.fillStyle='#2962ff';ctx.fillRect(x-36,pad.top+plotH+4,72,18);ctx.fillStyle='#fff';ctx.textAlign='center';ctx.fillText(c.date,x,pad.top+plotH+17)}}
function drawRSIChart(){const canvas=document.getElementById('rsiChart');const{ctx,w,h}=setupCanvas(canvas);const d=state.data;if(!d)return;const pad={top:12,right:62,bottom:16,left:10};const plotW=w-pad.left-pad.right;const plotH=h-pad.top-pad.bottom;ctx.clearRect(0,0,w,h);const xAt=i=>pad.left+(i+0.5)*(plotW/d.candles.length);const yAt=v=>pad.top+((100-v)/100)*plotH;ctx.fillStyle='rgba(41,98,255,0.06)';ctx.fillRect(pad.left,yAt(70),plotW,yAt(30)-yAt(70));ctx.setLineDash([4,4]);ctx.font='10px Inter,monospace';ctx.textAlign='left';[70,50,30].forEach(lvl=>{const y=yAt(lvl);ctx.strokeStyle=lvl===70?'rgba(242,54,69,0.5)':(lvl===30?'rgba(8,153,129,0.5)':'#2a2e39');ctx.beginPath();ctx.moveTo(pad.left,y);ctx.lineTo(w-pad.right,y);ctx.stroke();ctx.fillStyle='#787b86';ctx.fillText(lvl.toString(),w-pad.right+6,y+3)});ctx.setLineDash([]);ctx.strokeStyle='#60a5fa';ctx.lineWidth=1.6;ctx.beginPath();let started=false;d.rsi.forEach((v,i)=>{if(v==null)return;const x=xAt(i);const y=yAt(v);if(!started){ctx.moveTo(x,y);started=true}else ctx.lineTo(x,y)});ctx.stroke();}
function renderAll(){drawMainChart();drawRSIChart()}
async function loadSymbolAndTF(){state.data=await generateDataset(state.symbol,state.tf);state.hoverIdx=null;updateSidebarAndHeader();renderAll()}
document.getElementById('symbolSelect').addEventListener('change',e=>{state.symbol=e.target.value;loadSymbolAndTF()});
document.querySelectorAll('.tf-btn').forEach(btn=>{btn.addEventListener('click',()=>{document.querySelectorAll('.tf-btn').forEach(b=>b.classList.remove('active'));btn.classList.add('active');state.tf=btn.dataset.tf;loadSymbolAndTF()})});
document.querySelectorAll('.toggle-btn').forEach(btn=>{btn.addEventListener('click',()=>{const ind=btn.dataset.ind;state.indicators[ind]=!state.indicators[ind];btn.classList.toggle('active',state.indicators[ind]);drawMainChart()})});
['calcCapital','calcRiskPct','calcEntry','calcAtrMult'].forEach(id=>{document.getElementById(id).addEventListener('input',updateRiskCalc)});
const mainCanvas=document.getElementById('mainChart');function handlePointer(clientX){if(!state.data)return;const rect=mainCanvas.getBoundingClientRect();const x=clientX-rect.left-10;const plotW=rect.width-72;if(x<0||x>plotW)return;const idx=Math.max(0,Math.min(state.data.candles.length-1,Math.floor((x/plotW)*state.data.candles.length)));state.hoverIdx=idx;setOHLCBar(state.data.candles[idx]);drawMainChart()}
mainCanvas.addEventListener('mousemove',e=>handlePointer(e.clientX));
mainCanvas.addEventListener('mouseleave',()=>{state.hoverIdx=null;if(state.data)setOHLCBar(state.data.candles[state.data.candles.length-1]);drawMainChart()});
window.addEventListener('resize',renderAll);window.onload=loadSymbolAndTF;
</script>
</body></html>
"""
# ============ الباك اند - داتا حقيقية من Yahoo ============
WaveType = Literal["IMPULSE_UP", "IMPULSE_DOWN", "CORRECTION", "UNCLEAR"]
@dataclass
class WaveAnalysis:
    structure: WaveType; confidence: int; last_swing_high: Optional[float]; last_swing_low: Optional[float]
    fib_382: Optional[float]; fib_500: Optional[float]; fib_618: Optional[float]; pivots_count: int; pivots: list[dict]; summary: str
@dataclass
class BacktestResult:
    trades: int; win_rate_pct: float; strategy_return_pct: float; buy_hold_return_pct: float; max_drawdown_pct: float
@dataclass
class AnalysisResult:
    symbol: str; price: float; date: str; score: int; rating: str; rsi: Optional[float]; ema_20: Optional[float]; ema_50: Optional[float]; ema_200: Optional[float]
    atr_14: Optional[float]; pe_ratio: Optional[float]; roe: Optional[float]; debt_to_equity: Optional[float]; stop_loss: Optional[float]
    suggested_shares: int; risk_amount: float; wave: WaveAnalysis; backtest: BacktestResult; notes: list[str]
    candles: list[dict]; ema20_series: list[float]; ema50_series: list[float]; ema200_series: list[float]; rsi_series: list[float]; signals: list[dict]

def safe_float(v):
    try:
        if v is None or (isinstance(v,float) and np.isnan(v)): return None
        return round(float(v),2)
    except: return None

def compute_rsi(s, period=14):
    d=s.diff(); g=d.clip(lower=0); l=-d.clip(upper=0)
    ag=g.ewm(alpha=1/period,min_periods=period).mean(); al=l.ewm(alpha=1/period,min_periods=period).mean()
    rs=ag/al.replace(0,np.nan); return 100-(100/(1+rs))

def compute_atr(df, period=14):
    tr=pd.concat([df["High"]-df["Low"],(df["High"]-df["Close"].shift(1)).abs(),(df["Low"]-df["Close"].shift(1)).abs()],axis=1).max(axis=1)
    return tr.ewm(alpha=1/period,min_periods=period).mean()

def find_pivots(df, window=5):
    highs=df["High"].to_numpy(); lows=df["Low"].to_numpy(); raw=[]
    for i in range(window,len(df)-window):
        if highs[i]==np.max(highs[i-window:i+window+1]): raw.append((i,"H",float(highs[i])))
        if lows[i]==np.min(lows[i-window:i+window+1]): raw.append((i,"L",float(lows[i])))
    filt=[]
    for idx,kind,val in raw:
        if not filt: filt.append((idx,kind,val)); continue
        pi,pk,pv=filt[-1]
        if kind==pk:
            if (kind=="H" and val>pv) or (kind=="L" and val<pv): filt[-1]=(idx,kind,val)
        else: filt.append((idx,kind,val))
    return filt

def analyze_waves(df, window=5):
    pivots=find_pivots(df,window)
    if len(pivots)<4: return WaveAnalysis("UNCLEAR",20,None,None,
           None,None,None,len(pivots),[],"عدد القمم والقيعان غير كافٍ.")
    last_4=pivots[-4:]; vals=[p[2] for p in last_4]; kinds=[p[1] for p in last_4]
    sh=[p[2] for p in pivots if p[1]=="H"]; sl=[p[2] for p in pivots if p[1]=="L"]
    lh=sh[-1] if sh else None; ll=sl[-1] if sl else None; f382=f500=f618=None
    if lh is not None and ll is not None and lh>ll:
        diff=lh-ll; f382=round(lh-diff*0.382,2); f500=round(lh-diff*0.5,2); f618=round(lh-diff*0.618,2)
    structure="UNCLEAR"; conf=40; summ="هيكل موجي مختلط يحتاج مراجعة يدوية."
    if kinds==["L","H","L","H"] and vals[2]>vals[0] and vals[3]>vals[1]: structure="IMPULSE_UP"; conf=72; summ="سلسلة قمم وقيعان صاعدة (HH/HL) تدعم موجة دافعة صاعدة."
    elif kinds==["H","L","H","L"] and vals[2]<vals[0] and vals[3]<vals[1]: structure="IMPULSE_DOWN"; conf=72; summ="سلسلة قمم وقيعان هابطة (LH/LL) تدعم موجة دافعة هابطة."
    elif len(sh)>=2 and len(sl)>=2:
        hr=abs(sh[-1]-sh[-2])/max(sh[-2],1e-9); lr=abs(sl[-1]-sl[-2])/max(sl[-2],1e-9)
        if hr<0.05 and lr<0.05: structure="CORRECTION"; conf=60; summ="تداخل وتقارب في القمم والقيعان يشير إلى مسار تصحيحي/عرضي."
    plist=[{"index":int(i),"type":k,"price":round(float(v),2),"date":str(df.index[i].date())} for i,k,v in pivots]
    return WaveAnalysis(structure,conf,safe_float(lh),safe_float(ll),f382,f500,f618,len(pivots),plist,summ)    
def run_backtest(df):
    close=df["Close"].copy(); ema20=close.ewm(span=20,adjust=False).mean(); ema50=close.ewm(span=50,adjust=False).mean(); rsi=compute_rsi(close,14)
    signal=((ema20>ema50)&(rsi<70)).shift(1).fillna(False); daily=close.pct_change().fillna(0.0); cost=15/10000.0
    pos=signal.astype(float); ch=pos.diff().abs().fillna(0.0); strat=pos*daily-(ch*cost); eq=(1+strat).cumprod(); peak=eq.cummax(); dd=(eq-peak)/peak
    entries=list(close.index[pos.diff()==1.0]); exits=list(close.index[pos.diff()==-1.0]); pnls=[]
    for e in entries:
        later=[d for d in exits if d>e]; ex=later[0] if later else close.index[-1]; pnls.append(float(close.loc[ex]/close.loc[e]-1-2*cost))
    wins=sum(1 for p in pnls if p>0); wr=(wins/len(pnls)*100) if pnls else 0
    return BacktestResult(len(pnls),round(wr,2),round((eq.iloc[-1]-1)*100,2),round(((close.iloc[-1]/close.iloc[0])-1)*100,2),round(abs(float(dd.min()))*100,2))
  def analyze_stock(symbol, period="2y", capital=1000.0, risk_pct=1.0, atr_mult=2.0):
    t=yf.Ticker(symbol); df=t.history(period=period, auto_adjust=True)
    if df.empty or len(df)<60: raise ValueError(f"لا توجد بيانات كافية: {symbol}")
    df["EMA20"]=df["Close"].ewm(span=20,adjust=False).mean(); df["EMA50"]=df["Close"].ewm(span=50,adjust=False).mean(); df["EMA200"]=df["Close"].ewm(span=200,adjust=False).mean()
    df["RSI"]=compute_rsi(df["Close"],14); df["ATR"]=compute_atr(df,14)
    last=df.iloc[-1]; price=float(last["Close"]); rsi=safe_float(last["RSI"]); ema20=safe_float(last["EMA20"]); ema50=safe_float(last["EMA50"]); ema200=safe_float(last["EMA200"]) if len(df)>=200 else None; atr=safe_float(last["ATR"])
    info=t.info or {}; pe=safe_float(info.get("trailingPE") or info.get("forwardPE")); roe_raw=info.get("returnOnEquity"); roe=safe_float(roe_raw*100) if roe_raw is not None else None; de=safe_float(info.get("debtToEquity"))
    wave=analyze_waves(df,5); bt=run_backtest(df); score=50; notes=[]
    if ema20 and ema50:
        if price>ema20>ema50: score+=15; notes.append("اتجاه صاعد")
        elif price<ema20<ema50: score-=15; notes.append("اتجاه هابط")
    if ema200:
        if price>ema200: score+=10
        else: score-=10
    if rsi is not None:
        if 40<=rsi<=65: score+=10
        elif rsi>75: score-=10
        elif rsi<30: score+=5
    if wave.structure=="IMPULSE_UP": score+=8
    elif wave.structure=="IMPULSE_DOWN": score-=8
    notes.append(f"الموجات: {wave.summary}")
    if pe is not None:
        if 0<pe<=25: score+=7
        elif pe>40: score-=7
    if roe is not None:
        if roe>=15: score+=5
        elif roe<5: score-=5
    score=max(0,min(100,score)); rating="Strong" if score>=70 else ("Watch" if score>=45 else "Avoid")
        risk_amt=round(capital*(risk_pct/100),2); sl=None; shares=0
    if atr and atr>0:
        dist=atr*atr_mult; sl=round(max(0.01,price-dist),2); shares=int(risk_amt//dist)
    candles=[{"date":str(dt.date()),"open":round(float(r["Open"]),2),"high":round(float(r["High"]),2),"low":round(float(r["Low"]),2),"close":round(float(r["Close"]),2),"volume":int(r["Volume"]) if not pd.isna(r["Volume"]) else 0} for dt,r in df.iterrows()]
    e20=[round(float(x),2) for x in df["EMA20"].bfill().tolist()]; e50=[round(float(x),2) for x in df["EMA50"].bfill().tolist()]; e200=[round(float(x),2) for x in df["EMA200"].bfill().tolist()]
    rsi_s=[round(float(x),2) if not pd.isna(x) else 50 for x in df["RSI"].tolist()]
    sig=[]
    for i in range(1,len(df)):
        if df["EMA20"].iloc[i-1]<=df["EMA50"].iloc[i-1] and df["EMA20"].iloc[i]>df["EMA50"].iloc[i]: sig.append({"idx":i,"type":"BUY","price":float(df["Low"].iloc[i])})
        elif df["EMA20"].iloc[i-1]>=df["EMA50"].iloc[i-1] and df["EMA20"].iloc[i]<df["EMA50"].iloc[i]: sig.append({"idx":i,"type":"EXIT","price":float(df["High"].iloc[i])})
    return AnalysisResult(symbol.upper(),round(price,2),str(df.index[-1].date()),score,rating,rsi,ema20,ema50,ema200,atr,pe,roe,de,sl,shares,risk_amt,wave,bt,notes,candles,e20,e50,e200,rsi_s,sig)

@app.route("/")
def index(): return HTML

@app.route("/api/analyze")
def api():
    sym=request.args.get("symbol","AAPL"); per=request.args.get("period","2y")
    try:
        r=analyze_stock(sym,period=per); return jsonify({"results":[asdict(r)]})
    except Exception as e: return jsonify({"error":str(e)}),400

import os
if __name__=="__main__":
    port=int(os.environ.get("PORT",5000))
    app.run(host="0.0.0.0",port=port)
