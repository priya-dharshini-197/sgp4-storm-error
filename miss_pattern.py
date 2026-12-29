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
for sat in ("B", "A"):
    sub = [r for r in rows if r["sat"] == sat]
    med = float(np.median([float(r["mean_err_90_96"]) for r in sub]))
    small = [r for r in sub if r["prediction"] == "SMALLER"]
    print(f"\n=== Swarm {sat}: windows predicted SMALLER (median error of all windows {med:.1f} km) ===")
    print("class  date        group  ratio  error  storm-onset-hour  days-since-last-storm")
    stats = {"MISS": [], "ok": []}
    for r in sorted(small, key=lambda r: -float(r["mean_err_90_96"])):
        e = float(r["mean_err_90_96"])
        cls = "MISS" if e > med else "ok"
        dt = datetime.strptime(r["start_date"], "%Y-%m-%d")
        on, ds = onset_hour(dt), days_since_storm(dt)
        stats[cls].append((on, ds))
        print(f"{cls:5}  {r['start_date']}  {r['group']:5}  {float(r['ratio']):.3f}  {e:5.1f}  "
              f"{'none' if on is None else on:>16}  {'none' if ds is None else f'{ds:.1f}':>21}")
    for cls in ("MISS", "ok"):
        s = stats[cls]; n = len(s)
        if not n:
            continue
        none = sum(1 for on, ds in s if on is None)
        early = sum(1 for on, ds in s if on is not None and on <= 24)
        late = sum(1 for on, ds in s if on is not None and on > 24)
        recent = sum(1 for on, ds in s if ds is not None and ds < 30)
        print(f"{cls:5} ({n} windows): no Dst <= -50 in window {none}, storm onset in first 24 h {early}, onset after 24 h {late}, last storm less than 30 days before start {recent}")
