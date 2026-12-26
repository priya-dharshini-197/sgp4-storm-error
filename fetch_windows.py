import csv, glob, os, re, subprocess, sys, time, getpass
from datetime import datetime, timedelta
from urllib.parse import quote

os.chdir(os.path.expanduser("~/satellite"))
limit = int(sys.argv[1]) if len(sys.argv) > 1 else 999

def col(fname):
    return {r["start_date"] for r in csv.DictReader(open(fname))} if os.path.exists(fname) else set()
rows = list(csv.DictReader(open("selected_windows.csv")))
done = col("results.csv")
skipped = {l.split(",")[0] for l in open("skipped.txt")} if os.path.exists("skipped.txt") else set()
todo = [r for r in rows if r["status"] == "todo" and r["start_date"] not in done
        and r["start_date"] not in skipped][:limit]
print(len(todo), "windows to run")
if not todo:
    sys.exit()

user = os.environ.get("ST_USER") or input("Space-Track username (email): ")
pw = os.environ.get("ST_PASS") or getpass.getpass("Space-Track password: ")
token = os.environ.get("ED_TOKEN") or getpass.getpass("Earthdata token: ")

cookie, hdr = "/tmp/st_cookies.txt", "/tmp/ed_header.txt"
with open(hdr, "w") as fh:
    fh.write(f"Authorization: Bearer {token}\n")
os.chmod(hdr, 0o600)

def login():
    r = subprocess.run(["curl", "-s", "-c", cookie, "-d", "@-", "https://www.space-track.org/ajaxauth/login"],
                       input=f"identity={quote(user, safe='')}&password={quote(pw, safe='')}",
                       text=True, capture_output=True)
    if "Failed" in r.stdout:
        print("Space-Track login failed:", r.stdout[:200])
        return False
    return True

def get_tle(url):
    for attempt in range(3):
        out = subprocess.run(["curl", "-s", "-b", cookie, url], capture_output=True, text=True).stdout
        time.sleep(5)
        if out.lstrip().startswith("1 43476"):
            return out
        print("  TLE attempt", attempt + 1, "returned:", repr(out[:80]))
        time.sleep(15)
        if attempt == 1:
            login()
    return ""

def download(url, path):
    code = ""
    for attempt in range(3):
        r = subprocess.run(["curl", "-L", "-s", "-H", "@" + hdr, "-o", path, "-w", "%{http_code}", url],
                           capture_output=True, text=True)
        code = r.stdout.strip()
        if code == "200":
            return code
        if os.path.exists(path):
            os.remove(path)
        if code == "404":
            return code
        print("  attempt", attempt + 1, "gave HTTP", code)
        time.sleep(10)
    return code

try:
    if not login():
        sys.exit()
    B = "https://archive.podaac.earthdata.nasa.gov/podaac-ops-cumulus-protected/GRACEFO_L1B_ASCII_GRAV_JPL_RL04"
    env = dict(os.environ, MPLBACKEND="Agg")

    for r in todo:
        start = r["start_date"]
        d0 = datetime.strptime(start, "%Y-%m-%d")
        label, folder, tle = "w_" + start, "win_" + start, "tle_" + start + ".txt"
        print("\n=== window", start, r["group"], "===")

        if not os.path.exists(tle):
            a = (d0 - timedelta(days=5)).strftime("%Y-%m-%d")
            b = (d0 + timedelta(days=1)).strftime("%Y-%m-%d")
            url = ("https://www.space-track.org/basicspacedata/query/class/gp_history/"
                   f"NORAD_CAT_ID/43476/EPOCH/{a}--{b}/orderby/EPOCH%20asc/format/tle")
            out = get_tle(url)
            if not out:
                print("  no TLEs, skipping for now")
                continue
            open(tle, "w").write(out)

        os.makedirs(folder, exist_ok=True)
        ok = True
        for k in range(4):
            d = d0 + timedelta(days=k)
            if os.path.exists(f"{folder}/GNV1B_{d:%Y-%m-%d}_C_04.txt"):
                continue
            name = f"gracefo_1B_{d:%Y-%m-%d}_RL04.ascii.noLRI.tgz"
            path = f"{folder}/{name}"
            print("  downloading", name)
            code = download(f"{B}/{name}", path)
            if code != "200":
                print("  FAILED: HTTP", code, "for", name)
                if code == "404":
                    open("skipped.txt", "a").write(f"{start},no data file for {d:%Y-%m-%d}\n")
                    print("  this day does not exist on the server; window dropped for good")
                ok = False
                break
            if subprocess.run(["gzip", "-t", path], capture_output=True).returncode != 0:
                print("  incomplete download, will retry next run:", name)
                os.remove(path)
                ok = False
                break
            subprocess.run(["tar", "-xzf", path, "-C", folder, "--include", "*GNV1B*_C_04.txt"])
            gn = f"{folder}/GNV1B_{d:%Y-%m-%d}_C_04.txt"
            if (not os.path.exists(gn)) or os.path.getsize(gn) < 15000000:
                print("  position file missing or too small, will retry next run:", gn)
                if os.path.exists(gn):
                    os.remove(gn)
                ok = False
                break
            os.remove(path)
        if not ok or len(glob.glob(folder + "/GNV1B*_C_04.txt")) != 4:
            print("  window not complete, skipping for now")
            continue

        p = subprocess.run(["./venv/bin/python", "storm.py", tle, folder, start, "omni_all.dat", label],
                           capture_output=True, text=True, env=env)
        log = p.stdout + p.stderr
        open(f"log_{label}.txt", "w").write(log)

        def grab(pat):
            m = re.search(pat, log)
            return m.group(1) if m else ""
        res = [start, r["group"], grab(r"loaded: (\d+)"), grab(r"TLE age at forecast start: ([\d.]+)"),
               grab(r"Peak Kp: ([\d.]+)"), grab(r"Mean SGP4 error hours 90-96: ([\d.]+)")]
        new = not os.path.exists("results.csv")
        with open("results.csv", "a", newline="") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(["start_date", "group", "hours_loaded", "tle_age_h", "peak_kp", "mean_err_90_96"])
            w.writerow(res)
        print("  result:", res)
finally:
    for f in (cookie, hdr):
        if os.path.exists(f):
            os.remove(f)
