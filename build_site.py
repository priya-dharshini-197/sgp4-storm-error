import csv, json, os
from datetime import datetime, timedelta
import numpy as np

os.chdir(os.path.expanduser("~/satellite"))
special = {"2023-04-22": "error_apr2023.csv", "2024-05-09": "error_may2024.csv",
           "2024-01-12": "error_calm_jan.csv", "2024-05-24": "error_calm_may.csv",
           "2024-07-02": "error_calm_jul.csv"}

omni = {}
for line in open("omni_all.dat"):
    p = line.split()
    if len(p) < 41:
        continue
    t = datetime(int(p[0]), 1, 1) + timedelta(days=int(p[1]) - 1, hours=int(p[2]))
    kp, dst = int(p[38]), int(p[40])
    omni[t] = (kp / 10 if kp != 99 else None, dst if dst != 99999 else None)

def hourly(fn):
    bins = {}
    for r in csv.DictReader(open(fn)):
        bins.setdefault(int(float(r["hour"])), []).append(float(r["error_km"]))
    return [round(float(np.mean(bins[h])), 2) if h in bins else None for h in range(97)]

windows, missing = [], []
for r in csv.DictReader(open("all_windows.csv")):
    d = r["start_date"]
    fn = special.get(d, f"error_w_{d}.csv")
    if not os.path.exists(fn):
        missing.append(fn)
        continue
    t0 = datetime.strptime(d, "%Y-%m-%d")
    kp = [omni.get(t0 + timedelta(hours=h), (None, None))[0] for h in range(97)]
    dst = [omni.get(t0 + timedelta(hours=h), (None, None))[1] for h in range(97)]
    kv = [v for v in kp if v is not None]
    dv = [v for v in dst if v is not None]
    windows.append(dict(date=d, group=r["group"], set=r["set"], ratio=float(r["ratio"]),
                        predicted=r["predicted"], error=float(r["error_km"]),
                        peak_kp=max(kv), min_dst=min(dv), err=hourly(fn), dst=dst))

TEMPLATE = r'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Do geomagnetic storms break SGP4? GRACE-FO 1, 2023-2026</title>
<style>
:root{--bg:#fff;--fg:#1a1a1a;--mut:#666;--grid:#ddd;--card:#f5f5f7;--storm:#d33;--calm:#2a6fdb}
@media (prefers-color-scheme:dark){:root{--bg:#141517;--fg:#eee;--mut:#9aa0a6;--grid:#333;--card:#1d1f22;--storm:#ff6b6b;--calm:#6aa8ff}}
body{margin:0;font:16px/1.55 system-ui,-apple-system,sans-serif;background:var(--bg);color:var(--fg)}
main{max-width:780px;margin:0 auto;padding:20px 16px 60px}
h1{font-size:1.5rem;margin:.2em 0}h2{font-size:1.15rem;margin-top:2em}
.card{background:var(--card);border-radius:10px;padding:12px 14px;margin:12px 0}
.mut{color:var(--mut);font-size:.9rem}
svg{width:100%;height:auto;display:block}.grid{stroke:var(--grid)}.tick{fill:var(--mut);font-size:11px}
.axis{fill:var(--mut);font-size:12px}.ref{stroke:var(--mut);stroke-dasharray:4 3}
select,input{font:inherit;padding:6px 8px;border-radius:6px;border:1px solid var(--grid);background:var(--bg);color:var(--fg)}
table{border-collapse:collapse;width:100%;font-size:.88rem}th,td{padding:4px 6px;border-bottom:1px solid var(--grid);text-align:left}
.pill{display:inline-block;padding:1px 8px;border-radius:10px;font-size:.8rem;color:#fff}
.s{background:var(--storm)}.c{background:var(--calm)}
.wrap{overflow-x:auto}
</style></head><body><main>
<h1>Do geomagnetic storms break SGP4?</h1>
<p class="mut">GRACE-FO 1 (NORAD 43476), 44 four-day windows, 2023-2026. An exploratory study, one satellite.</p>
<div class="card" id="summary"></div>

<h2>Drag ratio against error</h2>
<p class="mut">Each dot is one window. X: mean B* of the TLEs fitted in the first day divided by B* of the TLE used for the forecast. Y: position error at hours 90-96. Dashed lines mark 1.06, 1.10 and 8 km. Click a dot.</p>
<svg id="scatter" role="img" aria-label="Scatter of drag ratio against SGP4 error"></svg>
<p class="mut"><span class="pill s">storm</span> <span class="pill c">calm</span></p>

<h2>One window</h2>
<p><select id="pick"></select></p>
<div class="card" id="detail"></div>
<p class="mut">SGP4 error (km) over the 96-hour forecast:</p><svg id="c_err"></svg>
<p class="mut">Dst (nT), storm intensity:</p><svg id="c_dst"></svg>

<h2>Try the rule</h2>
<p>Ratio: <input id="r" type="number" step="0.01" value="1.12" style="width:90px"></p>
<div class="card" id="rule"></div>

<h2>What this does and does not show</h2>
<div class="card">
<ul>
<li>Storms as a group had larger errors than calm windows (rank test p = <span id="pval">?</span>, exploratory).</li>
<li>The rule (ratio &ge; 1.10 predicts error &ge; 8 km, ratio &lt; 1.06 predicts smaller) was written down before 18 of the windows were measured (set B). On those, 7 of 8 storm predictions were correct and one calm window was missed.</li>
<li>The 8 km line is arbitrary, the 1.10 threshold was chosen after seeing set A, and why the ratio rises is unknown. A calm window reached 10.2 km with a ratio below 1.</li>
<li>One satellite, one TLE per window. This is a lead, not a validated method. Do not use it for operational decisions.</li>
</ul></div>

<h2>All windows</h2>
<div class="wrap"><table id="tbl"></table></div>
<p class="mut" style="margin-top:2em">Data: Space-Track (TLEs), NASA PO.DAAC GRACE-FO Level-1B (precise orbits), NASA OMNIWeb (Kp, Dst). Code and README: github.com/priya-dharshini-197/sgp4-storm-error</p>
</main>
<script>
const W = __DATA__;
const $ = id => document.getElementById(id);
const NS = "http://www.w3.org/2000/svg";
function el(tag, a, parent){const e=document.createElementNS(NS,tag);for(const k in a)e.setAttribute(k,a[k]);if(parent)parent.appendChild(e);return e;}
function median(a){const s=[...a].sort((x,y)=>x-y),m=s.length>>1;return s.length%2?s[m]:(s[m-1]+s[m])/2;}
const storms=W.filter(w=>w.group==="storm"), calms=W.filter(w=>w.group==="calm");
let sel=0;

$("summary").innerHTML = `<b>${W.length} windows</b> (${storms.length} storm, ${calms.length} calm).<br>
Storm errors ${Math.min(...storms.map(w=>w.error)).toFixed(1)} to ${Math.max(...storms.map(w=>w.error)).toFixed(1)} km (median ${median(storms.map(w=>w.error)).toFixed(1)}).
Calm errors ${Math.min(...calms.map(w=>w.error)).toFixed(1)} to ${Math.max(...calms.map(w=>w.error)).toFixed(1)} km (median ${median(calms.map(w=>w.error)).toFixed(1)}).`;

function permP(){
  const y=W.map(w=>w.error), g=W.map(w=>w.group==="storm");
  const idx=y.map((v,i)=>i).sort((a,b)=>y[a]-y[b]); const rk=new Array(y.length);
  idx.forEach((i,k)=>rk[i]=k+1);
  const n1=g.filter(Boolean).length, n2=g.length-n1, mean=n1*n2/2;
  const U=gg=>{let s=0,c=0;gg.forEach((v,i)=>{if(v){s+=rk[i];c++;}});return s-c*(c+1)/2;};
  const obs=Math.abs(U(g)-mean); let seed=12345; const rnd=()=>{seed=(seed*1664525+1013904223)%4294967296;return seed/4294967296;};
  let cnt=0; const N=5000; const a=g.slice();
  for(let t=0;t<N;t++){for(let i=a.length-1;i>0;i--){const j=Math.floor(rnd()*(i+1));[a[i],a[j]]=[a[j],a[i]];} if(Math.abs(U(a)-mean)>=obs)cnt++;}
  return cnt/N;
}
$("pval").textContent = permP().toFixed(3);

function scatter(){
  const svg=$("scatter"); svg.innerHTML="";
  const w=640,h=380,m={l:50,r:15,t:15,b:45};
  const x0=0.8,x1=1.3,y0=0,y1=26;
  const X=v=>m.l+(v-x0)/(x1-x0)*(w-m.l-m.r), Y=v=>h-m.b-(v-y0)/(y1-y0)*(h-m.t-m.b);
  svg.setAttribute("viewBox",`0 0 ${w} ${h}`);
  for(let v=0;v<=25;v+=5){el("line",{x1:m.l,x2:w-m.r,y1:Y(v),y2:Y(v),class:"grid"},svg);el("text",{x:m.l-6,y:Y(v)+4,"text-anchor":"end",class:"tick"},svg).textContent=v;}
  for(let v=0.8;v<=1.301;v+=0.1){el("text",{x:X(v),y:h-m.b+16,"text-anchor":"middle",class:"tick"},svg).textContent=v.toFixed(1);}
  [1.06,1.10].forEach(v=>el("line",{x1:X(v),x2:X(v),y1:m.t,y2:h-m.b,class:"ref"},svg));
  el("line",{x1:m.l,x2:w-m.r,y1:Y(8),y2:Y(8),class:"ref"},svg);
  el("text",{x:w/2,y:h-8,"text-anchor":"middle",class:"axis"},svg).textContent="B* ratio (first day / forecast TLE)";
  el("text",{x:14,y:h/2,"text-anchor":"middle",class:"axis",transform:`rotate(-90 14 ${h/2})`},svg).textContent="Error at hours 90-96 (km)";
  W.forEach((d,i)=>{
    const c=el("circle",{cx:X(Math.min(Math.max(d.ratio,x0),x1)),cy:Y(d.error),r:i===sel?8:5,
      fill:d.group==="storm"?"var(--storm)":"var(--calm)","fill-opacity":.8,stroke:i===sel?"var(--fg)":"none","stroke-width":2,style:"cursor:pointer"},svg);
    el("title",{},c).textContent=`${d.date} ${d.group}: ratio ${d.ratio.toFixed(3)}, error ${d.error.toFixed(1)} km`;
    c.addEventListener("click",()=>show(i));
  });
}

function line(id,ys,color,unit){
  const svg=$(id); svg.innerHTML="";
  const w=640,h=170,m={l:50,r:15,t:10,b:26};
  svg.setAttribute("viewBox",`0 0 ${w} ${h}`);
  const vals=ys.filter(v=>v!==null);
  let lo=Math.min(0,...vals), hi=Math.max(0,...vals); if(hi===lo)hi=lo+1;
  const X=v=>m.l+v/96*(w-m.l-m.r), Y=v=>h-m.b-(v-lo)/(hi-lo)*(h-m.t-m.b);
  [lo,(lo+hi)/2,hi].forEach(v=>{el("line",{x1:m.l,x2:w-m.r,y1:Y(v),y2:Y(v),class:"grid"},svg);el("text",{x:m.l-6,y:Y(v)+4,"text-anchor":"end",class:"tick"},svg).textContent=Math.round(v);});
  [0,24,48,72,96].forEach(v=>el("text",{x:X(v),y:h-8,"text-anchor":"middle",class:"tick"},svg).textContent=v+" h");
  let d="",pen=false;
  ys.forEach((v,i)=>{if(v===null){pen=false;return;}d+=(pen?"L":"M")+X(i).toFixed(1)+" "+Y(v).toFixed(1);pen=true;});
  el("path",{d,fill:"none",stroke:color,"stroke-width":2},svg);
}

function show(i){
  sel=i; const d=W[i]; $("pick").value=i;
  $("detail").innerHTML=`<b>${d.date}</b> <span class="pill ${d.group==="storm"?"s":"c"}">${d.group}</span>
   <span class="mut"> (set ${d.set}${d.predicted?`, predicted ${d.predicted} before measuring`:""})</span><br>
   Measured error at hours 90-96: <b>${d.error.toFixed(1)} km</b> &middot; B* ratio ${d.ratio.toFixed(3)}<br>
   Peak Kp ${d.peak_kp.toFixed(1)} &middot; lowest Dst ${d.min_dst} nT`;
  line("c_err",d.err,"var(--storm)"); line("c_dst",d.dst,"var(--calm)"); scatter();
}

const order=W.map((d,i)=>i).sort((a,b)=>W[a].date.localeCompare(W[b].date));
order.forEach(i=>{const o=document.createElement("option");o.value=i;o.textContent=`${W[i].date} (${W[i].group}, ${W[i].error.toFixed(1)} km)`;$("pick").appendChild(o);});
$("pick").addEventListener("change",e=>show(+e.target.value));

function rule(){
  const r=parseFloat($("r").value); if(isNaN(r)){return;}
  const p=r>=1.10?"LARGE (error of 8 km or more)":r<1.06?"SMALL (under 8 km)":"UNSURE";
  const near=W.filter(w=>Math.abs(w.ratio-r)<=0.03), big=near.filter(w=>w.error>=8).length;
  $("rule").innerHTML=`Rule says: <b>${p}</b><br><span class="mut">Windows with a ratio within 0.03 of ${r.toFixed(2)}: ${near.length}; ${big} of them had an error of 8 km or more.${near.length<5?" Very few windows, so treat this as anecdotal.":""}</span>`;
}
$("r").addEventListener("input",rule);

const t=$("tbl"); t.innerHTML="<tr><th>Start</th><th>Group</th><th>Set</th><th>Ratio</th><th>Predicted</th><th>Error km</th></tr>";
[...W].sort((a,b)=>b.error-a.error).forEach(d=>{const r=t.insertRow();r.innerHTML=`<td>${d.date}</td><td>${d.group}</td><td>${d.set}</td><td>${d.ratio.toFixed(3)}</td><td>${d.predicted||"-"}</td><td>${d.error.toFixed(1)}</td>`;});

rule(); show(order[0]);
</script></body></html>'''

os.makedirs("docs", exist_ok=True)
open("docs/index.html", "w").write(TEMPLATE.replace("__DATA__", json.dumps(windows)))
print("windows on page:", len(windows), "| missing files:", missing)
print("size KB:", round(os.path.getsize("docs/index.html") / 1024))
