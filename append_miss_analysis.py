import csv
from datetime import datetime, timedelta
import numpy as np

omni = {}
for line in open("omni_all.dat"):
    p = line.split()
    if len(p) < 41:
        continue
    t = datetime(int(p[0]), 1, 1) + timedelta(days=int(p[1]) - 1, hours=int(p[2]))
    d = int(p[40])
    omni[t] = d if d != 99999 else None

def onset_hour(dt):
    for h in range(97):
        v = omni.get(dt + timedelta(hours=h))
        if v is not None and v <= -50:
            return h
    return None

def days_since_storm(dt):
    for h in range(1, 24 * 60):
        v = omni.get(dt - timedelta(hours=h))
        if v is not None and v < -100:
            return h / 24.0
    return None

rows = list(csv.DictReader(open("swarm_results.csv")))
L = ["", "## Miss analysis (exploratory, written after seeing the Swarm results)", "",
     "Definitions: a window is above median if its error at hours 90-96 exceeds that satellite's median error. A miss is a window predicted SMALLER that was above median. Storm onset is the first hour with Dst <= -50 nT inside the 97 h window. Recent storm means Dst < -100 nT within 30 days before the start (the OMNI file used starts on 2023-01-01, so this is truncated for early 2023 windows).", "",
     "| Satellite | windows | above median | flagged LARGER | flagged and above median | above-median windows that were flagged | misses (of windows predicted SMALLER) |",
     "|---|---|---|---|---|---|---|"]

feats = [("storm onset after 24 h", lambda d, g, on, ds: on is not None and on > 24),
         ("storm onset within first 24 h", lambda d, g, on, ds: on is not None and on <= 24),
         ("no Dst <= -50 nT in the window", lambda d, g, on, ds: on is None),
         ("Dst < -100 nT within 30 days before start", lambda d, g, on, ds: ds is not None and ds < 30),
         ("calm window", lambda d, g, on, ds: g == "calm"),
         ("start date in 2025 or later", lambda d, g, on, ds: d >= "2025-01-01")]
cells, calm_above = {}, {}
for sat in ("B", "A"):
    sub = [r for r in rows if r["sat"] == sat]
    err = np.array([float(r["mean_err_90_96"]) for r in sub])
    med = float(np.median(err))
    pr = np.array([r["prediction"] for r in sub])
    above, fl = err > med, pr == "LARGER"
    sm = pr == "SMALLER"
    L.append(f"| Swarm {sat} | {len(sub)} | {int(above.sum())} | {int(fl.sum())} | {int((fl & above).sum())} of {int(fl.sum())} | {int((fl & above).sum())} of {int(above.sum())} | {int((sm & above).sum())} of {int(sm.sum())} |")
    groups = {"miss": [], "other": []}
    for r in sub:
        if r["prediction"] != "SMALLER":
            continue
        dt = datetime.strptime(r["start_date"], "%Y-%m-%d")
        info = (r["start_date"], r["group"], onset_hour(dt), days_since_storm(dt))
        groups["miss" if float(r["mean_err_90_96"]) > med else "other"].append(info)
    for name, f in feats:
        for k in ("miss", "other"):
            cells[(sat, name, k)] = f"{sum(1 for x in groups[k] if f(*x))} of {len(groups[k])}"
    calm = [r for r in sub if r["group"] == "calm"]
    calm_above[sat] = (sum(1 for r in calm if float(r["mean_err_90_96"]) > med), len(calm))

L += ["", "Among windows predicted SMALLER (misses vs the rest):", "",
      "| Feature | Swarm B misses | Swarm B others | Swarm A misses | Swarm A others |", "|---|---|---|---|---|"]
for name, f in feats:
    L.append(f"| {name} | {cells[('B', name, 'miss')]} | {cells[('B', name, 'other')]} | {cells[('A', name, 'miss')]} | {cells[('A', name, 'other')]} |")
L += ["", f"Calm windows (Kp <= 3, Dst > -30 nT) with error above the satellite's median: Swarm B {calm_above['B'][0]} of {calm_above['B'][1]}, Swarm A {calm_above['A'][0]} of {calm_above['A'][1]}.", "",
      "Reading: two ideas (late-arriving storms, and a TLE fitted in the aftermath of an earlier storm) were checked and do not separate misses from the other windows. Many misses are calm windows, so storms do not explain them. For Swarm A, misses are concentrated in 2025 or later, when it is at its lowest altitude; this was noticed after the fact and is untested. These are small counts examined after the fact; none of this is a test."]
text = "\n".join(L) + "\n"
print(text)
if "## Miss analysis" not in open("README.md").read():
    open("README.md", "a").write(text)
    print("appended to README.md")
else:
    print("README.md already has a Miss analysis section; not appended again")
