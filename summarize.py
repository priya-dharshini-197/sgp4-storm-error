import csv
from datetime import datetime
import numpy as np
from sgp4.api import Satrec, jday

special = {"2023-04-22": "grace_fo1_apr2023.txt", "2024-05-09": "grace_fo1_may2024.txt",
           "2024-01-12": "grace_fo1_calm_jan2024.txt", "2024-05-24": "grace_fo1_calm_may2024.txt",
           "2024-07-02": "grace_fo1_calm_jul2024.txt"}
known = {"2023-04-22": 1.236, "2024-05-09": 21.336, "2024-01-12": 3.212,
         "2024-05-24": 5.052, "2024-07-02": 4.329}
err = {r["start_date"]: float(r["mean_err_90_96"]) for r in csv.DictReader(open("results.csv"))}
err.update(known)
group = {r["start_date"]: r["group"] for r in csv.DictReader(open("selected_windows.csv"))}
pred = {r["start_date"]: r["prediction"].split()[0] for r in csv.DictReader(open("predictions.csv"))}

def ratio(d):
    fn = special.get(d, f"tle_{d}.txt")
    lines = [l.strip() for l in open(fn) if l.strip()]
    sats = [Satrec.twoline2rv(a, b) for a, b in zip(lines[::2], lines[1::2])]
    dt = datetime.strptime(d, "%Y-%m-%d")
    start = sum(jday(dt.year, dt.month, dt.day, 0, 0, 0))
    ep = lambda s: s.jdsatepoch + s.jdsatepochF
    before = [s for s in sats if ep(s) < start]
    day1 = [s for s in sats if start <= ep(s) <= start + 1.0]
    return float(np.mean([s.bstar for s in day1])) / max(before, key=ep).bstar

rows = [dict(date=d, group=group[d], ratio=ratio(d), err=err[d], pred=pred.get(d, ""))
        for d in sorted(err) if d in group]
with open("all_windows.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["start_date", "group", "set", "ratio", "predicted", "error_km"])
    for r in rows:
        w.writerow([r["date"], r["group"], "B" if r["pred"] else "A", round(r["ratio"], 3), r["pred"], r["err"]])

b = np.array([r["err"] for r in rows]); a = np.array([r["ratio"] for r in rows])
st = np.array([r["group"] == "storm" for r in rows])
def rank(x):
    o = np.argsort(x); q = np.empty(len(x)); q[o] = np.arange(1, len(x) + 1); return q
def U(g):
    return rank(b)[g].sum() - g.sum() * (g.sum() + 1) / 2
rng = np.random.default_rng(0)
mean = st.sum() * (~st).sum() / 2
perm = np.array([U(rng.permutation(st)) for _ in range(20000)])
p = float(np.mean(np.abs(perm - mean) >= abs(U(st) - mean)))
rho = float(np.corrcoef(rank(a), rank(b))[0, 1])

hi = [r for r in rows if r["ratio"] >= 1.10]
hi_large = sum(r["err"] >= 8 for r in hi)
hi_calm = sum(r["group"] == "calm" for r in hi)
large_total = int(np.sum(b >= 8))
scored = [r for r in rows if r["pred"] in ("LARGE", "SMALL")]
def actual(r): return "LARGE" if r["err"] >= 8 else "SMALL"
sh = [r for r in scored if r["group"] == "storm"]
ch = [r for r in scored if r["group"] == "calm"]
shit = sum(r["pred"] == actual(r) for r in sh)
chit = sum(r["pred"] == actual(r) for r in ch)
wrong = [r for r in scored if r["pred"] != actual(r)]

L = ["# SGP4 error during geomagnetic storms (GRACE-FO 1, 2023-2026)", "",
"Question: does SGP4 orbit-prediction error for a LEO satellite grow during geomagnetic storms, and can it be anticipated?", "",
"## Method",
"- Satellite: GRACE-FO 1 (NORAD 43476). TLEs from Space-Track; truth = GRACE-FO GNV1B precise orbits (PO.DAAC, RL04, noLRI).",
"- Forecast: one TLE from before the window, propagated 96 h with SGP4. Outcome = mean position error over hours 90-96.",
"- Space weather: NASA OMNI hourly Kp, Dst, F10.7 (not included).",
"- Storm windows: start one day before a UTC day with Dst < -100 nT. Calm windows: 4 days with Kp <= 3 and Dst > -30 nT, selected by fixed rules from windows_calm.csv.",
"- B* ratio: mean B* of the TLEs with epochs in the first 24 h of the window, divided by B* of the TLE used for the forecast.",
"- Scripts: storm.py (one window), fetch_windows.py (download and run), predict_ratio.py, summarize.py.", "",
"## Results",
f"- {len(rows)} windows: {int(st.sum())} storm, {int((~st).sum())} calm.",
f"- Storm errors: {b[st].min():.1f} to {b[st].max():.1f} km (median {np.median(b[st]):.1f}). Calm errors: {b[~st].min():.1f} to {b[~st].max():.1f} km (median {np.median(b[~st]):.1f}).",
f"- Storm vs calm rank test: p = {p:.3f} (exploratory, one of several tests run on this data).",
f"- Spearman correlation between B* ratio and error: {rho:.2f} (exploratory).",
f"- {len(hi)} windows have a B* ratio >= 1.10. Of these, {hi_large} had error >= 8 km and {hi_calm} were calm windows. {large_total} windows in total had error >= 8 km, so this rule found {hi_large} of them.", "",
"## Prediction test (rule fixed before measuring)",
"After the first 26 windows, a rule was fixed: ratio >= 1.10 predicts LARGE (error >= 8 km), ratio < 1.06 predicts SMALL, in between is UNSURE. Predictions for 18 new windows were written to predictions.csv (timestamped in the file) before any position data for them were downloaded.",
f"- Storms with a definite prediction: {shit} of {len(sh)} correct. Calm windows: {chit} of {len(ch)} correct.",
"- Wrong predictions: " + "; ".join(f"{r['date']} ({r['group']}, ratio {r['ratio']:.3f}, predicted {r['pred']}, actual {r['err']:.1f} km)" for r in wrong) + ".", "",
"## Ideas tested and not supported",
"On the first 26 windows: solar flux (F10.7), a quiet preceding 48 h, orbit altitude, and a timing-weighted storm exposure did not predict the error. |ln(ratio)| (mismatch in either direction) was tested on all windows and correlated less well than the ratio.", "",
"## Limits",
"- One satellite, one TLE per window. The 8 km boundary is arbitrary (2024-09-16 counted as correct at 7.9 km).",
"- The 1.10 threshold was chosen after the first 26 windows and confirmed on only 3 new storms.",
"- Why B* rises is not established. A calm window (2025-11-18) reached 10.2 km with a ratio below 1.",
"- Several statistics were examined; p-values are not corrected for that.", "",
"## Files",
"all_windows.csv (all windows, set A = first 26, set B = 18 predicted before measuring), predictions.csv, results.csv, selected_windows.csv.", "",
"## All windows", "",
"| Start | Group | Set | B* ratio | Predicted | Error (km) |", "|---|---|---|---|---|---|"]
for r in rows:
    L.append(f"| {r['date']} | {r['group']} | {'B' if r['pred'] else 'A'} | {r['ratio']:.3f} | {r['pred'] or '-'} | {r['err']:.1f} |")
open("README.md", "w").write("\n".join(L) + "\n")

print("windows", len(rows), "| storm", int(st.sum()), "| calm", int((~st).sum()))
print(f"ratio>=1.10: {len(hi)} windows, {hi_large} large, {hi_calm} calm | large windows overall: {large_total}")
print(f"scored: storms {shit}/{len(sh)}, calm {chit}/{len(ch)} | rank test p {p:.3f} | Spearman {rho:.2f}")
