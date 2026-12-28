import csv, os, subprocess, time, getpass
from datetime import datetime, timedelta
from urllib.parse import quote
import numpy as np
from sgp4.api import Satrec, jday

os.chdir(os.path.expanduser("~/satellite"))
SATS = {"A": 39452, "B": 39451}
LAST_OK = datetime(2026, 10, 3)
wins = [r for r in csv.DictReader(open("all_windows.csv"))
        if datetime.strptime(r["start_date"], "%Y-%m-%d") <= LAST_OK]

if not os.path.exists("swarm_protocol.txt"):
    open("swarm_protocol.txt", "w").write(
        "SWARM TEST PROTOCOL, written " + datetime.now().isoformat(timespec="minutes") + "\n"
        "Written BEFORE any Swarm position data are downloaded.\n"
        "Satellites: Swarm B (NORAD 39451) and Swarm A (NORAD 39452). Altitude changes over 2023-2026 and will be computed per window from the position files.\n"
        "Windows: the existing start dates in all_windows.csv up to 2026-10-03, chosen from space-weather data alone.\n"
        "Ratio: mean B* of TLEs with epochs in the first 24 h of the window divided by B* of the last TLE before the start.\n"
        "Prediction: ratio >= 1.10 -> LARGER; ratio < 1.06 -> SMALLER; otherwise UNSURE. Thresholds are not changed.\n"
        "Outcome: mean position error at hours 90-96 of a 96 h SGP4 forecast from the last TLE before the start.\n"
        "Scoring, per satellite: Spearman correlation of ratio with error, and a rank test (LARGER vs SMALLER windows). No fixed km boundary.\n"
        "Windows with missing data are reported and not replaced.\n")

done = set()
if os.path.exists("predictions_swarm.csv"):
    done = {(r["start_date"], r["sat"]) for r in csv.DictReader(open("predictions_swarm.csv"))}

user = os.environ.get("ST_USER") or input("Space-Track email: ")
pw = os.environ.get("ST_PASS") or getpass.getpass("Space-Track password: ")
cookie = "/tmp/st_swarm_cookies.txt"

def login():
    r = subprocess.run(["curl", "-s", "-c", cookie, "-d", "@-", "https://www.space-track.org/ajaxauth/login"],
                       input=f"identity={quote(user, safe='')}&password={quote(pw, safe='')}",
                       text=True, capture_output=True)
    if "Failed" in r.stdout:
        raise SystemExit("Space-Track login failed: " + r.stdout[:100])

def get_tle(norad, d):
    dt = datetime.strptime(d, "%Y-%m-%d")
    a = (dt - timedelta(days=5)).strftime("%Y-%m-%d")
    b = (dt + timedelta(days=1)).strftime("%Y-%m-%d")
    url = ("https://www.space-track.org/basicspacedata/query/class/gp_history/"
           f"NORAD_CAT_ID/{norad}/EPOCH/{a}--{b}/orderby/EPOCH%20asc/format/tle")
    for attempt in range(3):
        out = subprocess.run(["curl", "-s", "-b", cookie, url], capture_output=True, text=True).stdout
        time.sleep(5)
        if out.lstrip().startswith(f"1 {norad}"):
            return out
        time.sleep(15)
        if attempt == 1:
            login()
    return ""

def ratio(fn, d):
    lines = [l.strip() for l in open(fn) if l.strip()]
    sats = [Satrec.twoline2rv(x, y) for x, y in zip(lines[::2], lines[1::2])]
    dt = datetime.strptime(d, "%Y-%m-%d")
    start = sum(jday(dt.year, dt.month, dt.day, 0, 0, 0))
    ep = lambda s: s.jdsatepoch + s.jdsatepochF
    before = [s for s in sats if ep(s) < start]
    day1 = [s for s in sats if start <= ep(s) <= start + 1.0]
    if not before or not day1:
        return float("nan")
    b0 = max(before, key=ep).bstar
    return float(np.mean([s.bstar for s in day1])) / b0 if b0 else float("nan")

def predict(r):
    if r != r:
        return "NO_DATA"
    return "LARGER" if r >= 1.10 else ("SMALLER" if r < 1.06 else "UNSURE")

login()
rows = []
try:
    for w in wins:
        d = w["start_date"]
        for s, norad in SATS.items():
            if (d, s) in done:
                continue
            fn = f"tle_swarm{s}_{d}.txt"
            if not os.path.exists(fn):
                out = get_tle(norad, d)
                if not out:
                    print(d, s, "TLE download problem, skipping")
                    continue
                open(fn, "w").write(out)
            r = ratio(fn, d)
            rows.append([d, w["group"], s, round(r, 3), predict(r), datetime.now().isoformat(timespec="minutes")])
        print(d, "done")
finally:
    if os.path.exists(cookie):
        os.remove(cookie)

if rows:
    new = not os.path.exists("predictions_swarm.csv")
    with open("predictions_swarm.csv", "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["start_date", "group", "sat", "ratio", "prediction", "written_at"])
        w.writerows(rows)

allr = list(csv.DictReader(open("predictions_swarm.csv")))
for s in SATS:
    sub = [r for r in allr if r["sat"] == s]
    c = {k: sum(r["prediction"] == k for r in sub) for k in ("LARGER", "UNSURE", "SMALLER", "NO_DATA")}
    print(f"Swarm {s}: {len(sub)} windows, {c}")
