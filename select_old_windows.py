import csv, os
from datetime import datetime, timedelta
import numpy as np

os.chdir(os.path.expanduser("~/satellite"))
if os.path.exists("swarm_protocol_2014_2022.txt") or os.path.exists("windows_old.csv"):
    raise SystemExit("protocol or window list already exists; not overwriting")

omni = {}
for line in open("omni_2014_2022.dat"):
    p = line.split()
    if len(p) < 51:
        continue
    t = datetime(int(p[0]), 1, 1) + timedelta(days=int(p[1]) - 1, hours=int(p[2]))
    kp, dst, f = int(p[38]), int(p[40]), float(p[50])
    omni[t] = (kp / 10 if kp != 99 else None, dst if dst != 99999 else None, f if f < 999 else None)

def series(t0, hours, i):
    return [omni.get(t0 + timedelta(hours=h), (None, None, None))[i] for h in range(hours)]

def valid(v):
    return [x for x in v if x is not None]

FIRST, LAST = datetime(2014, 1, 8), datetime(2022, 12, 27)
days = []
d = FIRST
while d <= LAST:
    days.append(d); d += timedelta(days=1)

# storm windows: start one day before a UTC day with Dst < -100 nT, 96 h window, no overlap
storm = []
for D in days:
    dd = valid(series(D, 24, 1))
    if not dd or min(dd) >= -100:
        continue
    s = D - timedelta(days=1)
    if s < FIRST or s > LAST:
        continue
    if len(valid(series(s, 96, 1))) < 90:
        continue
    if storm and (s - storm[-1]).days < 4:
        continue
    storm.append(s)
overlap = lambda s, lst: any(abs((s - x).days) < 4 for x in lst)

# calm windows: all 96 hours valid, Kp <= 3 and Dst > -30; not overlapping storm windows; thinned greedily
pool = []
for s in days:
    kp, dst = series(s, 96, 0), series(s, 96, 1)
    if len(valid(kp)) < 96 or len(valid(dst)) < 96:
        continue
    if max(kp) > 3 or min(dst) <= -30:
        continue
    if overlap(s, storm) or (pool and (s - pool[-1]).days < 4):
        continue
    pool.append(s)
n = len(storm)
calm = [pool[int(i * len(pool) / n)] for i in range(n)] if n and len(pool) >= n else pool

def stats(s):
    kp, dst, f = series(s, 96, 0), series(s, 96, 1), series(s, 96, 2)
    pk, pdst = valid(series(s - timedelta(hours=48), 48, 0)), valid(series(s - timedelta(hours=48), 48, 1))
    return [min(valid(dst)), max(valid(kp)), round(float(np.mean(valid(f))), 1) if valid(f) else "",
            max(pk) if pk else "", min(pdst) if pdst else ""]

rows = sorted([(s, "storm") for s in storm] + [(s, "calm") for s in calm])
with open("windows_old.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["start_date", "group", "lowest_dst", "peak_kp", "mean_f107", "prior48_max_kp", "prior48_min_dst"])
    for s, g in rows:
        w.writerow([s.strftime("%Y-%m-%d"), g] + stats(s))

open("swarm_protocol_2014_2022.txt", "w").write(
    "OUT-OF-TIME TEST PROTOCOL (2014-2022), written " + datetime.now().isoformat(timespec="minutes") + "\n"
    "Written BEFORE any Swarm position data for 2014-2022 are downloaded and before any error is computed for these windows.\n"
    "Rule under test: unchanged from swarm_protocol.txt. Ratio = mean B* of TLEs with epochs in the first 24 h of the window divided by B* of the last TLE before the start. Ratio >= 1.10 -> LARGER; < 1.06 -> SMALLER; otherwise UNSURE.\n"
    "Satellites: Swarm A (NORAD 39452) and Swarm B (NORAD 39451). Outcome: mean position error at hours 90-96 of a 96 h SGP4 forecast from the last TLE before the start.\n"
    "Windows: chosen from OMNI Kp and Dst only (file windows_old.csv).\n"
    "  Storm windows: 96 h windows starting one day before every UTC day in 2014-01-09..2022-12-28 with minimum Dst < -100 nT; at least 90 valid hourly Dst values; windows that would overlap an earlier one are skipped.\n"
    "  Calm windows: 96 h windows with all hourly Kp <= 3 and Dst > -30 nT, not overlapping storm windows and non-overlapping with each other; as many calm windows as storm windows, taken evenly spaced in date from that pool.\n"
    "  Windows with missing data are reported and not replaced.\n"
    "Scoring, per satellite: Spearman correlation of ratio with error, and a rank test (LARGER vs SMALLER windows). No fixed km boundary.\n"
    "Success criterion (fixed now): for both satellites the Spearman correlation is positive and the rank-test p < 0.05.\n"
    "Failure criterion: p > 0.2 for either satellite. Anything between is reported as inconclusive.\n"
    "Exploratory analyses (altitude, solar cycle, F10.7) will be labelled as exploratory.\n"
    "Windows from the same dates and from Swarm A and B are not independent; the independent events are roughly the number of storms.\n")

print("storm windows:", len(storm), "| calm windows:", len(calm), "| calm pool size:", len(pool))
print("storm windows per year:", {y: sum(1 for s in storm if s.year == y) for y in range(2014, 2023)})
for c in ("2015-03-16", "2017-09-07", "2018-08-25"):
    print("CHECK storm window starting", c, ":", "present" if datetime.strptime(c, "%Y-%m-%d") in storm else "MISSING")
print("first storm windows:", [s.strftime("%Y-%m-%d") for s in storm[:6]])
