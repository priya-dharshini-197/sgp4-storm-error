import csv, json, math, os, re
import numpy as np

os.chdir(os.path.expanduser("~/satellite"))
rows = list(csv.DictReader(open("swarm_results.csv")))
rng = np.random.default_rng(1)

def rank(x):
    x = np.asarray(x, dtype=float)
    o = np.argsort(x, kind="mergesort")
    r = np.empty(len(x)); r[o] = np.arange(1, len(x) + 1)
    for v in np.unique(x):
        m = x == v
        r[m] = r[m].mean()
    return r

def spearman(a, b):
    return float(np.corrcoef(rank(a), rank(b))[0, 1])

def perm_p(g, e, n=20000):
    r_ = rank(e)
    stat = r_[g].mean() - r_[~g].mean()
    cnt = sum(abs(r_[gg].mean() - r_[~gg].mean()) >= abs(stat) - 1e-12
              for gg in (rng.permutation(g) for _ in range(n)))
    return (cnt + 1) / (n + 1)

def fp(p):
    return "&lt; 0.0001" if p < 1e-4 else f"{p:.4f}"

trs, flag_text = [], []
for sat in ("B", "A"):
    sub = [r for r in rows if r["sat"] == sat]
    ratio = np.array([float(r["ratio"]) for r in sub]); err = np.array([float(r["mean_err_90_96"]) for r in sub])
    alt = np.array([float(r["alt_km"]) for r in sub]); pr = np.array([r["prediction"] for r in sub])
    med = float(np.median(err)); above = err > med; fl = pr == "LARGER"
    sel = (pr == "LARGER") | (pr == "SMALLER")
    g = pr[sel] == "LARGER"; e = err[sel]
    p = perm_p(g, e); rho = spearman(ratio, err)
    trs.append(f"<tr><td>Swarm {sat}</td><td>{alt.min():.0f}-{alt.max():.0f}</td><td>{int(g.sum())}</td><td>{np.median(e[g]):.1f}</td>"
               f"<td>{int((~g).sum())}</td><td>{np.median(e[~g]):.1f}</td><td>{int((e[g] > med).sum())} of {int(g.sum())}</td>"
               f"<td>{int((e[~g] > med).sum())} of {int((~g).sum())}</td><td>{fp(p)}</td><td>{rho:.2f}</td></tr>")
    flag_text.append(f"Swarm {sat}: {int((fl & above).sum())} of the {int(above.sum())} windows with above-median error were flagged LARGER, so {int(above.sum() - (fl & above).sum())} were missed")
    print(f"Swarm {sat}: LARGER {int(g.sum())}, SMALLER {int((~g).sum())}, p {fp(p).replace('&lt;', '<')}, Spearman {rho:.2f}")

by = {(r["start_date"], r["sat"]): r for r in rows}
pairs = sorted({d for d, s in by if (d, "A") in by and (d, "B") in by})
ea = np.array([float(by[(d, "A")]["mean_err_90_96"]) for d in pairs])
eb = np.array([float(by[(d, "B")]["mean_err_90_96"]) for d in pairs])
a_gt, b_gt = int((ea > eb).sum()), int((eb > ea).sum())
print("pairs", len(pairs), "A larger", a_gt, "B larger", b_gt)

data = [dict(sat=r["sat"], date=r["start_date"], group=r["group"], ratio=float(r["ratio"]),
             err=float(r["mean_err_90_96"]), pred=r["prediction"]) for r in rows]

TEMPLATE = r'''<!--SWARM-START-->
<style>
:root{--swA:#c2570c;--swB:#0f8a82}
@media (prefers-color-scheme:dark){:root{--swA:#ff9d4d;--swB:#4fd1c5}}
</style>
<h2>Replication on Swarm A and Swarm B</h2>
<p>The same rule was tested on two other satellites. The test plan and the predictions for every window were saved and committed to GitHub before any Swarm position data were downloaded. Thresholds were not changed (ratio &ge; 1.10 predicts LARGER, below 1.06 predicts SMALLER). The outcome is the mean error at hours 90 to 96 of a 96-hour forecast.</p>
<div class="wrap"><table>
<tr><th>Satellite</th><th>Altitude (km)</th><th>LARGER windows</th><th>median error (km)</th><th>SMALLER windows</th><th>median error (km)</th><th>LARGER above median</th><th>SMALLER above median</th><th>rank test p</th><th>Spearman</th></tr>
__TABLE__
</table></div>
<p class="mut">Each dot is one window and one satellite. Filled dots are storm windows, outlined dots are calm windows. Dashed lines mark the 1.06 and 1.10 thresholds.</p>
<svg id="sw_scatter" role="img" aria-label="Scatter of drag ratio against error for Swarm A and Swarm B"></svg>
<p class="mut"><span style="color:var(--swB)">&#9679; Swarm B</span> &nbsp; <span style="color:var(--swA)">&#9679; Swarm A</span></p>
<div class="card"><ul>
<li>__FLAG__.</li>
<li>Exploratory, chosen after seeing the data: on the __NP__ dates where both satellites were measured, the lower satellite (A) had the larger error on __AGT__ and B on __BGT__.</li>
<li>The windows share the same dates across all three satellites, so they are not independent. The independent events are roughly the 15 storms. The p-values overstate the evidence.</li>
<li>The ratio uses TLEs fitted during the first day of the window, after the forecast start. It shows that the TLE used for the forecast has become stale. It does not predict a storm.</li>
<li>The rule misses many large errors, including calm windows. Two ideas for the misses (late storms, aftermath of an earlier storm) were checked and did not explain them.</li>
</ul></div>
<script>
(function(){
const S = __DATA__;
const svg = document.getElementById("sw_scatter");
const NS2 = "http://www.w3.org/2000/svg";
function mk(t,a,p){const e=document.createElementNS(NS2,t);for(const k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
const w=640,h=380,m={l:50,r:15,t:15,b:45},x0=0.8,x1=1.3,y0=0,y1=55;
const X=v=>m.l+(v-x0)/(x1-x0)*(w-m.l-m.r), Y=v=>h-m.b-(v-y0)/(y1-y0)*(h-m.t-m.b);
svg.setAttribute("viewBox","0 0 "+w+" "+h);
for(let v=0;v<=50;v+=10){mk("line",{x1:m.l,x2:w-m.r,y1:Y(v),y2:Y(v),class:"grid"},svg);mk("text",{x:m.l-6,y:Y(v)+4,"text-anchor":"end",class:"tick"},svg).textContent=v;}
for(let v=0.8;v<=1.301;v+=0.1){mk("text",{x:X(v),y:h-m.b+16,"text-anchor":"middle",class:"tick"},svg).textContent=v.toFixed(1);}
[1.06,1.10].forEach(v=>mk("line",{x1:X(v),x2:X(v),y1:m.t,y2:h-m.b,class:"ref"},svg));
mk("text",{x:w/2,y:h-8,"text-anchor":"middle",class:"axis"},svg).textContent="B* ratio (first day / forecast TLE)";
mk("text",{x:14,y:h/2,"text-anchor":"middle",class:"axis",transform:"rotate(-90 14 "+h/2+")"},svg).textContent="Error at hours 90-96 (km)";
S.forEach(d=>{
  const col=d.sat==="A"?"var(--swA)":"var(--swB)";
  const c=mk("circle",{cx:X(Math.min(Math.max(d.ratio,x0),x1)),cy:Y(d.err),r:5,fill:d.group==="storm"?col:"none","fill-opacity":.75,stroke:col,"stroke-width":1.5},svg);
  mk("title",{},c).textContent=d.date+" Swarm "+d.sat+" ("+d.group+"): ratio "+d.ratio.toFixed(3)+", error "+d.err.toFixed(1)+" km, predicted "+d.pred;
});
})();
</script>
<!--SWARM-END-->
'''
section = (TEMPLATE.replace("__TABLE__", "\n".join(trs)).replace("__FLAG__", "; ".join(flag_text))
           .replace("__NP__", str(len(pairs))).replace("__AGT__", f"{a_gt} dates").replace("__BGT__", f"{b_gt} dates")
           .replace("__DATA__", json.dumps(data)))

html = open("docs/index.html", encoding="utf-8").read()
html = re.sub(r"<!--SWARM-START-->.*?<!--SWARM-END-->\n?", "", html, flags=re.S)
anchor = "<h2>All windows</h2>"
if anchor not in html:
    raise SystemExit("anchor not found; docs/index.html was not changed")
html = html.replace(anchor, section + anchor, 1)
open("docs/index.html", "w", encoding="utf-8").write(html)
print("Swarm points on page:", len(data), "| page size KB:", round(os.path.getsize("docs/index.html") / 1024))
