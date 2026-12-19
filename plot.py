from datetime import datetime, timedelta
import matplotlib.pyplot as plt
from sgp4.api import Satrec

lines = [l.strip() for l in open("grace_fo1_may2024.txt") if l.strip()]
times, bstar = [], []

for l1, l2 in zip(lines[::2], lines[1::2]):
    sat = Satrec.twoline2rv(l1, l2)
    days = sat.jdsatepoch - 2451544.5 + sat.jdsatepochF
    times.append(datetime(2000, 1, 1) + timedelta(days=days))
    bstar.append(sat.bstar)

plt.plot(times, bstar, marker="o")
plt.axvline(datetime(2024, 5, 10, 17), color="red", linestyle="--", label="Storm onset")
plt.ylabel("B* drag term")
plt.title("GRACE-FO 1, May 2024")
plt.legend()
plt.gcf().autofmt_xdate()
plt.savefig("bstar.png", dpi=150)
plt.show()
