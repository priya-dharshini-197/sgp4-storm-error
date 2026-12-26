import csv, os, subprocess, time, getpass
from datetime import datetime
from urllib.parse import quote
import numpy as np
from sgp4.api import Satrec, jday

os.chdir(os.path.expanduser("~/satellite"))
used = {r["start_date"] for r in csv.DictReader(open("selected_windows.csv"))}
storm_all = [r["start_date"] for r in csv.DictReader(open("windows_storm.csv"))]
calm_all = sorted(r["start_date"] for r in csv.DictReader(open("windows_calm.csv")))
new = [(d, "storm") for d in storm_all if d not in used]
new += [(d, "calm") for d in [d for d in calm_all if d not in used][1::4][:8]]
print(len(new), "new windows")

already = set()
if os.path.exists("predictions.csv"):
    already = {r["start_date"] for r in csv.DictReader(open("predictions.csv"))}

user = os.environ.get("ST_USER") or input("Space-Track email: ")
pw = os.environ.get("ST_PASS") or getpass.getpass("Space-Track password: ")
cookie = "/tmp/st_pred_cookies.txt"

def login():
    r = subprocess.run(["curl", "-s", "-c", cookie, "-d", "@-", "https://www.space-track.org/ajaxauth/login"],
                       input=f"identity={quote(user, safe='')}&password={quote(pw, safe='')}",
                       text=True, capture_output=True)
    if "Failed" in r.stdout:
        raise SystemExit("Space-Track login failed")

def get_tle(d):
    dt = datetime.strptime(d, "%Y-%m-%d")
    a = (dt - __import__("datetime").timedelta(days=5)).strftime("%Y-%m-%d")
    b = (dt + __import__("datetime").timedelta(days=1)).strftime("%Y-%m-%d")
    url = ("https://www.space-track.org/basicspacedata/query/class/gp_history/"
           f"NORAD_CAT_ID/43476/EPOCH/{a}--{b}/orderby/EPOCH%20asc/format/tle")
    for attempt in range(3):
        out = subprocess.run(["curl", "-s", "-b", cookie, url], capture_output=True, text=True).stdout
        time.sleep(5)
        if out.lstrip().startswith("1 43476"):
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
        return "NO DATA"
    if r >= 1.10:
        return "LARGE (expect error >= 8 km)"
    if r < 1.06:
        return "SMALL (expect error < 8 km)"
    return "UNSURE"

login()
rows = []
try:
    for d, g in new:
        if d in already:
            continue
        fn = "tle_" + d + ".txt"
        if not os.path.exists(fn):
            out = get_tle(d)
            if not out:
                print(d, "TLE download problem, skipping")
                continue
            open(fn, "w").write(out)
        r = ratio(fn, d)
        rows.append([d, g, round(r, 3), predict(r), datetime.now().isoformat(timespec="minutes")])
finally:
    if os.path.exists(cookie):
        os.remove(cookie)

if rows:
    newfile = not os.path.exists("predictions.csv")
    with open("predictions.csv", "a", newline="") as fh:
        w = csv.writer(fh)
        if newfile:
            w.writerow(["start_date", "group", "ratio", "prediction", "written_at"])
        w.writerows(rows)

print("\nstart_date  group  ratio   prediction")
for r in sorted(csv.DictReader(open("predictions.csv")), key=lambda r: r["start_date"]):
    print(f"{r['start_date']}  {r['group']:5}  {r['ratio']:>6}  {r['prediction']}")
