import json
import os
HERE=os.path.dirname(os.path.abspath(__file__))
d=json.load(open(os.path.join(HERE,"_data.json")))
DATA=json.dumps(d,separators=(',',':'))
meta=d.get("meta",{}); REAL=meta.get("real",False); SRC=meta.get("source","")
if REAL:
    STATUS='<span class="range" style="border-color:#34d3c6;color:#bff7f0">Data: <b>Real</b> &middot; EIA + Open-Meteo</span>'
    NOTE='<b>Data note:</b> Demand is <b>real ERCOT hourly data</b> from the U.S. EIA API. Temperature is <b>real</b>, from Open-Meteo, load-weighted across major Texas metros. Wholesale price is modeled from the real demand, since EIA does not publish ERCOT prices. Source window: '+SRC.split(", ",1)[-1]+'. Built with vanilla JavaScript and Chart.js.'
else:
    STATUS='<span class="range" style="border-color:#f5c451;color:#f7e6b0">Data: <b>Modeled</b> &middot; run fetch_real_data.py for live data</span>'
    NOTE="<b>Data note:</b> This dashboard currently uses a representative one year dataset modeled on ERCOT's published characteristics (seasonal load, daily profiles, temperature sensitivity, scarcity pricing) so it runs fully static with no API key. To wire in <b>real</b> ERCOT demand and temperature, run <code>fetch_real_data.py</code> with a free EIA key, then <code>build_html.py</code>. Built with vanilla JavaScript and Chart.js."
html=r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>ERCOT Texas Power Market Dashboard, Colin Whetstone</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/chartjs-plugin-annotation/3.0.1/chartjs-plugin-annotation.min.js"></script>
<style>
:root{--bg:#0f1623;--panel:#172132;--panel2:#1d2940;--line:#2a3a55;--txt:#e6edf6;--mut:#8da3c0;--accent:#34d3c6;--accent2:#5b8cff;--warn:#ff6b6b;--gold:#f5c451;}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--txt);font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;line-height:1.5;padding:28px 20px 60px}
.wrap{max-width:1180px;margin:0 auto}
header{margin-bottom:22px}
.eyebrow{color:var(--accent);font-weight:700;letter-spacing:.12em;text-transform:uppercase;font-size:12px}
h1{font-size:30px;margin:6px 0 4px}
.sub{color:var(--mut);font-size:15px;max-width:780px}
.range{display:inline-block;margin-top:10px;background:var(--panel2);border:1px solid var(--line);border-radius:20px;padding:4px 13px;font-size:12.5px;color:var(--txt)}
.range b{color:var(--accent)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:22px 0}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.kpi .v{font-size:24px;font-weight:700}
.kpi .l{color:var(--mut);font-size:12px;text-transform:uppercase;letter-spacing:.06em;margin-top:2px}
.kpi .v.a{color:var(--accent)} .kpi .v.g{color:var(--gold)} .kpi .v.w{color:var(--warn)}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px 16px 10px}
.card.full{grid-column:1/-1}
.card h3{font-size:15px;margin-bottom:2px}
.card p.cap{color:var(--mut);font-size:12.5px;margin-bottom:10px}
.cv{position:relative;height:300px}
.btns{display:flex;gap:6px;flex-wrap:wrap;margin:2px 0 12px}
.btns button{background:var(--panel2);color:var(--mut);border:1px solid var(--line);border-radius:20px;padding:5px 13px;font-size:12.5px;cursor:pointer}
.btns button.on{background:var(--accent);color:#06221f;border-color:var(--accent);font-weight:700}
.insights{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin-top:16px}
.insights h3{margin-bottom:10px;font-size:16px}
.insights li{margin:8px 0;color:#d2deee}
.insights b{color:var(--accent)}
footer{color:var(--mut);font-size:12.5px;margin-top:26px;border-top:1px solid var(--line);padding-top:14px}
footer a{color:var(--accent2);text-decoration:none}
.note{background:#1a2535;border-left:3px solid var(--gold);padding:9px 13px;border-radius:6px;color:#c9d6e8;font-size:12.5px;margin-top:14px}
@media(max-width:760px){.grid{grid-template-columns:1fr}.cv{height:260px}}
</style>
</head>
<body><div class="wrap">
<header>
<div class="eyebrow">Energy Markets &middot; Project</div>
<h1>ERCOT Texas Power Market Dashboard</h1>
<p class="sub">An interactive view of the Texas grid. See how weather drives electricity demand, how demand drives wholesale price, and why power prices are so heavily skewed.</p>
<span class="range">Time period: <b>one full year</b> of hourly data, aggregated to daily</span> __STATUS__
</header>
<div class="kpis" id="kpis"></div>
<div class="grid">
  <div class="card full"><h3>Demand and Temperature Through the Year</h3><p class="cap">Daily peak demand (GW) and average temperature (&deg;F), shown across all twelve months. Summer cooling load is the system driver.</p><div class="cv"><canvas id="c1"></canvas></div></div>
  <div class="card"><h3>Average Daily Load Profile</h3><p class="cap">Average demand by hour of the day, from midnight to midnight. Pick a season.</p><div class="btns" id="seasonBtns"></div><div class="cv"><canvas id="c2"></canvas></div></div>
  <div class="card"><h3>Demand vs. Temperature</h3><p class="cap">Each dot is one day. Demand barely moves in mild weather, then rises steeply once it gets hot enough that everyone runs air conditioning. That steep upward bend is the "hockey stick."</p><div class="cv"><canvas id="c3"></canvas></div></div>
  <div class="card"><h3>Wholesale Price Through the Year</h3><p class="cap">Daily average price ($/MWh) over the year, on a log scale so the scarcity spikes are visible.</p><div class="cv"><canvas id="c4"></canvas></div></div>
  <div class="card"><h3>Price Duration Curve</h3><p class="cap">Every hour of the year sorted from most to least expensive. The steep left edge is where most of the cost and risk sits.</p><div class="cv"><canvas id="c5"></canvas></div></div>
</div>
<div class="insights"><h3>What the data shows</h3><ul>
<li><b>Demand is a weather bet.</b> Peak load tracks temperature almost mechanically. Texas is cooling dominated, so summer afternoons set the annual peak near <span id="i_peak"></span> GW.</li>
<li><b>The "hockey stick."</b> In mild weather (below about 72&deg;F) demand barely changes, but above that point every extra degree adds cooling load quickly. On the Demand vs. Temperature chart this looks like a flat handle that bends sharply upward, like a hockey stick. It is why a single hot week can strain the grid.</li>
<li><b>Price is convex in demand.</b> Most hours clear cheap (the median sits well below the <span id="i_avg"></span> dollar average), but as the grid nears capacity, price explodes. Only <span id="i_hrs"></span> hours all year cleared above $1,000, yet they drive a large share of total cost and trader profit.</li>
<li><b>That fat tail is the whole game.</b> The price duration curve shows why energy traders and hedgers focus on a handful of scarcity hours rather than the average.</li>
</ul></div>
<div class="note">__NOTE__</div>
<footer>Colin Whetstone &middot; <a href="https://colinwhetstone.com">colinwhetstone.com</a> &middot; <a href="https://github.com/">GitHub repo</a> &middot; Methodology and code in the README.</footer>
</div>
<script>
const DATA=__DATA__;
const fmt=n=>n.toLocaleString();
const MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const kpis=[["Peak Demand",DATA.kpi.peak+" GW","a"],["Avg Demand",DATA.kpi.avgDemand+" GW",""],["Avg Price","$"+DATA.kpi.avgPrice,"a"],["Max Price","$"+fmt(DATA.kpi.maxPrice),"w"],["Annual Energy",DATA.kpi.twh+" TWh",""],["Hours over $1,000",DATA.kpi.hrsAbove1000,"g"]];
document.getElementById('kpis').innerHTML=kpis.map(k=>`<div class="kpi"><div class="v ${k[2]}">${k[1]}</div><div class="l">${k[0]}</div></div>`).join('');
i_peak.textContent=DATA.kpi.peak; i_avg.textContent=DATA.kpi.avgPrice; i_hrs.textContent=DATA.kpi.hrsAbove1000;
Chart.defaults.color='#8da3c0';Chart.defaults.font.family="-apple-system,Segoe UI,Roboto,sans-serif";Chart.defaults.borderColor='#2a3a55';
try{Chart.register(window['chartjs-plugin-annotation']);}catch(e){}
const _cs=DATA.scatter.filter(p=>p.t<35).reduce((a,b)=>b.d>a.d?b:a,{d:-1});
const G=(id)=>document.getElementById(id).getContext('2d');
const idx=DATA.daily.date.map((_,i)=>i).filter(i=>i%2===0);
const lab=idx.map(i=>DATA.daily.date[i]);
function monthTick(i){const dt=DATA.daily.date[idx[i]];return dt.slice(8,10)==='01'?MON[parseInt(dt.slice(5,7))-1]:'';}
const monthAxis={autoSkip:false,maxRotation:0,callback:(v,i)=>monthTick(i)};
const tipTitle={callbacks:{title:(t)=>{const dt=t[0].label;return MON[parseInt(dt.slice(5,7))-1]+' '+dt.slice(8,10);}}};
// C1 demand+temp
new Chart(G('c1'),{type:'line',data:{labels:lab,datasets:[
 {label:'Peak Demand (GW)',data:idx.map(i=>DATA.daily.peakDemand[i]),borderColor:'#34d3c6',backgroundColor:'#34d3c633',yAxisID:'y',pointRadius:0,borderWidth:2,fill:true,tension:.3},
 {label:'Avg Temp (F)',data:idx.map(i=>DATA.daily.avgTemp[i]),borderColor:'#f5c451',yAxisID:'y1',pointRadius:0,borderWidth:1.5,tension:.3}]},
 options:{maintainAspectRatio:false,interaction:{mode:'index',intersect:false},scales:{x:{ticks:monthAxis},y:{position:'left',title:{display:true,text:'GW'}},y1:{position:'right',grid:{drawOnChartArea:false},title:{display:true,text:'F'}}},plugins:{legend:{labels:{boxWidth:12}},tooltip:tipTitle}}});
// C2 load profile w/ season toggle
const seasons=["Summer","Winter","Spring","Fall"];const sc={Summer:'#ff6b6b',Winter:'#5b8cff',Spring:'#34d3c6',Fall:'#f5c451'};
let curSeason="Summer";
const c2=new Chart(G('c2'),{type:'line',data:{labels:[...Array(24).keys()].map(h=>h+":00"),datasets:[{label:'Demand (GW)',data:DATA.profile[curSeason],borderColor:sc[curSeason],backgroundColor:sc[curSeason]+'22',pointRadius:0,borderWidth:2.5,fill:true,tension:.35}]},options:{maintainAspectRatio:false,scales:{x:{ticks:{maxTicksLimit:12}},y:{title:{display:true,text:'GW'}}},plugins:{legend:{display:false}}}});
const sb=document.getElementById('seasonBtns');
seasons.forEach(s=>{const b=document.createElement('button');b.textContent=s;b.className=s===curSeason?'on':'';b.onclick=()=>{curSeason=s;[...sb.children].forEach(x=>x.className=x.textContent===s?'on':'');c2.data.datasets[0].data=DATA.profile[s];c2.data.datasets[0].borderColor=sc[s];c2.data.datasets[0].backgroundColor=sc[s]+'22';c2.update();};sb.appendChild(b);});
// C3 scatter
new Chart(G('c3'),{type:'scatter',data:{datasets:seasons.map(s=>({label:s,data:DATA.scatter.filter(p=>p.s===s).map(p=>({x:p.t,y:p.d})),backgroundColor:sc[s]+'cc',pointRadius:3}))},options:{maintainAspectRatio:false,scales:{x:{title:{display:true,text:'Avg Temp (F)'}},y:{title:{display:true,text:'Peak Demand (GW)'}}},plugins:{legend:{labels:{boxWidth:10}},annotation:{annotations:{ring:{type:'point',xValue:_cs.t,yValue:_cs.d,radius:11,borderColor:'#ff6b6b',borderWidth:2,backgroundColor:'rgba(0,0,0,0)'},lbl:{type:'label',xValue:_cs.t,yValue:_cs.d,xAdjust:78,yAdjust:-30,content:['Winter cold snap','heating demand spike'],color:'#ffd9d9',backgroundColor:'rgba(255,107,107,0.14)',borderColor:'#ff6b6b',borderWidth:1,borderRadius:6,padding:6,font:{size:11},callout:{display:true,borderColor:'#ff6b6b',borderWidth:1.5,margin:6}}}}}}});
// C4 price over time log
new Chart(G('c4'),{type:'line',data:{labels:lab,datasets:[{label:'Avg Price ($/MWh)',data:idx.map(i=>DATA.daily.avgPrice[i]),borderColor:'#5b8cff',backgroundColor:'#5b8cff22',pointRadius:0,borderWidth:1.6,fill:true,tension:.25}]},options:{maintainAspectRatio:false,scales:{x:{ticks:monthAxis},y:{type:'logarithmic',title:{display:true,text:'$/MWh (log)'}}},plugins:{legend:{display:false},tooltip:tipTitle}}});
// C5 duration curve
new Chart(G('c5'),{type:'line',data:{labels:DATA.duration.map(p=>p.pct),datasets:[{label:'Price ($/MWh)',data:DATA.duration.map(p=>p.price),borderColor:'#ff6b6b',backgroundColor:'#ff6b6b22',pointRadius:0,borderWidth:2,fill:true}]},options:{maintainAspectRatio:false,scales:{x:{title:{display:true,text:'% of hours at or above this price'},ticks:{maxTicksLimit:11,callback:(v,i)=>DATA.duration[i]?DATA.duration[i].pct+'%':''}},y:{type:'logarithmic',title:{display:true,text:'$/MWh (log)'}}},plugins:{legend:{display:false}}}});
</script>
</body></html>'''
open(os.path.join(HERE,"index.html"),"w").write(html.replace("__DATA__",DATA).replace("__STATUS__",STATUS).replace("__NOTE__",NOTE))
print("ok, dashes:", html.count("—")+html.count(" - "))
