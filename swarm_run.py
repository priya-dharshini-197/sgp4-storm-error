import csv, os, re, subprocess, sys, zipfile
from datetime import datetime, timedelta
import numpy as np
from sgp4.api import Satrec, jday

os.chdir(os.path.expanduser("~/satellite"))
limit = int(sys.argv[1]) if len(sys.argv) > 1 else 10**6

if input("Are predictions_swarm.csv and swarm_protocol.txt already committed to GitHub? Type yes to continue: ").strip().lower() != "yes":
    raise SystemExit("Commit them first, then run this again.")

index = {}
for line in open("swarm_pod_index.txt"):
    m = re.match(r"POD/KIN/Sat_([ABC])/(SW_OPER_SP3[ABC]KIN_2__(\d{8})T235942_(\d{8})T235942_(\d{4}))\.ZIP", line.strip())
    if m:
        sat, stem, a, b, ver = m.groups()
        if (sat, a) not in index or ver > index[(sat, a)][1]:
            index[(sat, a)] = (stem + ".ZIP", ver)

preds = [r for r in csv.DictReader(open("predictions_swarm.csv")) if r["prediction"] != "NO_DATA"]
done = set()
if os.path.exists("swarm_results.csv"):
    done = {(r["start_date"], r["sat"]) for r in csv.DictReader(open("swarm_results.csv"))}
todo = [r for r in preds if (r["start_date"], r["sat"]) not in done][:limit]
print(len(todo), "windows to run")
os.makedirs("swarm_tmp", exist_ok=True)
os.makedirs("swarm_series", exist_ok=True)
BASE = datetime(2000, 1, 1)

def read_sp3(zpath):
    with zipfile.ZipFile(zpath) as z:
        name = [n for n in z.namelist() if n.lower().endswith(".sp3")][0]
        text = z.read(name).decode("ascii", "ignore").splitlines()
    t, p, cur = [], [], None
    for ln in text:
        if ln.startswith("*"):
            a = ln.split()
            cur = (datetime(int(a[1]), int(a[2]), int(a[3]), int(a[4]), int(a[5])) - BASE).total_seconds() + round(float(a[6]), 3)
        elif ln.startswith("P") and cur is not None:
            a = ln.split()
            xyz = [float(v) for v in a[1:4]]
            if any(abs(v) > 1e-9 for v in xyz) and abs(xyz[0]) < 9e5:
                t.append(cur); p.append(xyz)
            cur = None
    return np.array(t), np.array(p)

def download(sat, fname):
    zp = "swarm_tmp/" + fname
    url = ("https://swarm-diss.eo.esa.int/?do=download&file=swarm%2FLevel2daily%2FLatest_baselines"
           f"%2FPOD%2FKIN%2FSat_{sat}%2F{fname}")
    for _ in range(3):
        subprocess.run(["curl", "-L", "-s", "-f", "-o", zp, url])
        if os.path.exists(zp) and os.path.getsize(zp) > 500000:
            return zp
        if os.path.exists(zp):
            os.remove(zp)
    return None

def process(sat, d):
    dt = datetime.strptime(d, "%Y-%m-%d")
    tl, pl = [], []
    for k in range(4):
        a = (dt - timedelta(days=1) + timedelta(days=k)).strftime("%Y%m%d")
        if (sat, a) not in index:
            return None, "no Swarm file listed for " + a
        zp = download(sat, index[(sat, a)][0])
        if not zp:
            return None, "download failed for " + a
        t, p = read_sp3(zp)
        os.remove(zp)
        tl.append(t); pl.append(p)
    t = np.concatenate(tl); p = np.vstack(pl)
    t, u = np.unique(t, return_index=True); p = p[u]

    n = 5760
    k = np.arange(n)
    t0 = (dt - BASE).total_seconds()
    tg = t0 + 60.0 * k + 18.0
    i = np.clip(np.searchsorted(t, tg), 1, len(t) - 1)
    ta, tb = t[i - 1], t[i]
    ok = (tg >= ta) & (tg <= tb) & ((tb - ta) <= 5.0)
    w = np.where(tb > ta, (tg - ta) / np.where(tb > ta, tb - ta, 1.0), 0.0)
    truth = p[i - 1] + (p[i] - p[i - 1]) * w[:, None]

    fn = f"tle_swarm{sat}_{d}.txt"
    lines = [l.strip() for l in open(fn) if l.strip()]
    sats = [Satrec.twoline2rv(x, y) for x, y in zip(lines[::2], lines[1::2])]
    jd0, fr0 = jday(dt.year, dt.month, dt.day, 0, 0, 0)
    ep = lambda s: s.jdsatepoch + s.jdsatepochF
    before = [s for s in sats if ep(s) < jd0 + fr0]
    if not before:
        return None, "no TLE before the start"
    s0 = max(before, key=ep)
    age = (jd0 + fr0 - ep(s0)) * 24
    jd = np.ascontiguousarray(np.full(n, jd0))
    fr = np.ascontiguousarray(fr0 + k / 1440.0)
    e, r, v = s0.sgp4_array(jd, fr)
    T = (jd - 2451545.0 + fr) / 36525.0
    g = 67310.54841 + (876600 * 3600 + 8640184.812866) * T + 0.093104 * T**2 - 6.2e-6 * T**3
    g = np.radians((g % 86400) / 240)
    x = np.cos(g) * r[:, 0] + np.sin(g) * r[:, 1]
    y = -np.sin(g) * r[:, 0] + np.cos(g) * r[:, 1]
    err = np.linalg.norm(np.column_stack([x, y, r[:, 2]]) - truth, axis=1)
    good = ok & (e == 0)
    hrs = k / 60.0
    m90 = good & (hrs >= 90)
    m6 = good & (hrs < 6)
    if m90.sum() < 120 or m6.sum() < 60:
        return None, f"too few usable samples ({m90.sum()} late, {m6.sum()} early)"
    np.savetxt(f"swarm_series/{sat}_{d}.csv", np.column_stack([hrs[good], err[good]]),
               delimiter=",", header="hour,error_km", comments="", fmt="%.4f")
    return dict(age=age, alt=float(np.mean(np.linalg.norm(truth[good], axis=1)) - 6371.0),
                early=float(np.median(err[m6])), n90=int(m90.sum()), late=float(np.mean(err[m90]))), ""

for r in todo:
    d, sat = r["start_date"], r["sat"]
    res, why = process(sat, d)
    if res is None:
        print(d, sat, "SKIPPED:", why)
        continue
    new = not os.path.exists("swarm_results.csv")
    with open("swarm_results.csv", "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["start_date", "sat", "group", "ratio", "prediction", "tle_age_h", "alt_km",
                        "err_first6h", "n_90_96", "mean_err_90_96"])
        w.writerow([d, sat, r["group"], r["ratio"], r["prediction"], round(res["age"], 2), round(res["alt"], 1),
                    round(res["early"], 2), res["n90"], round(res["late"], 3)])
    print(f"{d} Swarm {sat}: error at 90-96 h = {res['late']:.1f} km | median error in first 6 h = {res['early']:.2f} km | altitude {res['alt']:.0f} km")
print("finished; rerun the same command to retry any SKIPPED windows")
