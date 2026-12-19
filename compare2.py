import glob
from datetime import datetime, timedelta
import numpy as np
import matplotlib.pyplot as plt
from sgp4.api import Satrec, jday

lines = [l.strip() for l in open("grace_fo1_may2024.txt") if l.strip()]
sats = [Satrec.twoline2rv(a, b) for a, b in zip(lines[::2], lines[1::2])]

def run(folder, day):
    times, truth = [], []
    for name in sorted(glob.glob(f"{folder}/GNV1B_2024-05-*_C_04.txt")):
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
    limit = sum(jday(2024, 5, day, 0, 0, 0))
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
    hours = np.array([(t - datetime(2024, 5, day)).total_seconds() / 3600 for t in times])
    return hours, err

h1, e1 = run("calm", 2)
h2, e2 = run(".", 9)

print("hours after start | calm (km) | storm (km)")
for h in (24, 48, 72, 95):
    print(f"{h:>17} | {e1[np.abs(h1 - h).argmin()]:9.1f} | {e2[np.abs(h2 - h).argmin()]:10.1f}")

plt.plot(h1, e1, label="Calm: 2-5 May")
plt.plot(h2, e2, label="Storm: 9-12 May")
plt.xlabel("Hours after start of forecast")
plt.ylabel("SGP4 position error (km)")
plt.title("GRACE-FO 1: calm vs storm, same method")
plt.legend()
plt.savefig("calm_vs_storm.png", dpi=150)
plt.show()
