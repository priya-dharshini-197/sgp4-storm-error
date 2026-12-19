from datetime import datetime, timedelta
import glob
import numpy as np
import matplotlib.pyplot as plt
from sgp4.api import Satrec, jday

# space weather from the OMNI yearly file: word 39 = Kp*10, word 41 = Dst
t_sw, kp, dst = [], [], []
for line in open("omni2_2024.dat"):
    p = line.split()
    if len(p) < 41:
        continue
    t = datetime(int(p[0]), 1, 1) + timedelta(days=int(p[1]) - 1, hours=int(p[2]))
    if datetime(2024, 5, 9) <= t <= datetime(2024, 5, 13):
        t_sw.append(t)
        kp.append(int(p[38]) / 10)
        dst.append(int(p[40]))
print("Hours of space weather loaded:", len(t_sw), "(expect 97)")

# SGP4 error for the storm run (same method as compare2.py)
lines = [l.strip() for l in open("grace_fo1_may2024.txt") if l.strip()]
sats = [Satrec.twoline2rv(a, b) for a, b in zip(lines[::2], lines[1::2])]
times, truth = [], []
for name in sorted(glob.glob("GNV1B_2024-05-*_C_04.txt")):
    data = False
    for line in open(name):
        if data:
            p = line.split()
            t = datetime(2000, 1, 1, 12) + timedelta(seconds=int(p[0]) - 18)
            if t.second == 0:
                times.append(t)
                truth.append([float(v) / 1000 for v in p[3:6]])
        elif line.startswith("# End of YAML header"):
            data = True
limit = sum(jday(2024, 5, 9, 0, 0, 0))
sat = max((s for s in sats if s.jdsatepoch + s.jdsatepochF < limit),
          key=lambda s: s.jdsatepoch + s.jdsatepochF)
jd, fr = np.array([jday(t.year, t.month, t.day, t.hour, t.minute, t.second) for t in times]).T
jd, fr = np.ascontiguousarray(jd), np.ascontiguousarray(fr)
e, r, v = sat.sgp4_array(jd, fr)
T = (jd - 2451545.0 + fr) / 36525
g = 67310.54841 + (876600 * 3600 + 8640184.812866) * T + 0.093104 * T**2 - 6.2e-6 * T**3
g = np.radians((g % 86400) / 240)
x = np.cos(g) * r[:, 0] + np.sin(g) * r[:, 1]
y = -np.sin(g) * r[:, 0] + np.cos(g) * r[:, 1]
err = np.linalg.norm(np.column_stack([x, y, r[:, 2]]) - np.array(truth), axis=1)

t_dst_min = t_sw[int(np.argmin(dst))]
t_err3 = times[int(np.argmax(err > 3))]
print("Peak Kp:", max(kp))
print("Lowest Dst:", min(dst), "nT at", t_dst_min)
print("Error first exceeds 3 km at", t_err3)
print("Hours from Dst minimum to that point:", round((t_err3 - t_dst_min).total_seconds() / 3600, 1))

fig, ax = plt.subplots(3, 1, sharex=True, figsize=(8, 9))
ax[0].plot(t_sw, kp, marker="o", markersize=3)
ax[0].set_ylabel("Kp index")
ax[1].plot(t_sw, dst, color="green")
ax[1].set_ylabel("Dst (nT)")
ax[2].plot(times, err, color="orange")
ax[2].set_ylabel("SGP4 error (km)")
for a in ax:
    a.axvline(t_dst_min, color="red", linestyle="--", alpha=0.6)
    a.set_xlim(datetime(2024, 5, 9), datetime(2024, 5, 13))
ax[0].set_title("May 2024 storm: space weather vs SGP4 error, GRACE-FO 1")
fig.autofmt_xdate()
plt.tight_layout()
plt.savefig("storm_timeline.png", dpi=150)
plt.show()
