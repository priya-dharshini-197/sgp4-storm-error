import csv, math, os
import numpy as np

rows = list(csv.DictReader(open("swarm_results.csv")))
pred = list(csv.DictReader(open("predictions_swarm.csv")))
rng = np.random.default_rng(1)

def rank(x):
    x = np.asarray(x, dtype=float)
    o = np.argsort(x, kind="mergesort")
    r = np.empty(len(x)); r[o] = np.arange(1, len(x) + 1)
    for v in np.unique(x):
        m = x == v
        r[m] = r[m].mean()
    return r

def spearman(a, b):
    return float(np.corrcoef(rank(a), rank(b))[0, 1])

def perm_p(g, e, n=20000):
    r_ = rank(e)
    stat = r_[g].mean() - r_[~g].mean()
    cnt = sum(abs(r_[gg].mean() - r_[~gg].mean()) >= abs(stat) - 1e-12
              for gg in (rng.permutation(g) for _ in range(n)))
    return (cnt + 1) / (n + 1)

def fp(p):
    return "< 0.0001" if p < 1e-4 else f"{p:.4f}"

meas = {(r["start_date"], r["sat"]) for r in rows}
unmeasured = [(p["start_date"], p["sat"], p["prediction"]) for p in pred if (p["start_date"], p["sat"]) not in meas]

L = ["", "## Swarm replication (protocol and predictions committed before any Swarm position data were downloaded)", "",
     "Files: swarm_protocol.txt, predictions_swarm.csv (predictions), swarm_results.csv (measured), swarm_run.py, score_swarm.py, summarize_swarm.py.",
     "Same rule and thresholds as for GRACE-FO (ratio >= 1.10 LARGER, < 1.06 SMALLER, otherwise UNSURE). Outcome: mean error at hours 90-96 of a 96 h SGP4 forecast.", "",
     "| Satellite | Altitude range (km) | LARGER windows | median error | SMALLER windows | median error | LARGER above median | SMALLER above median | rank test p | Spearman |",
     "|---|---|---|---|---|---|---|---|---|---|"]

for sat in ("B", "A"):
    sub = [r for r in rows if r["sat"] == sat]
    ratio = np.array([float(r["ratio"]) for r in sub]); err = np.array([float(r["mean_err_90_96"]) for r in sub])
    alt = np.array([float(r["alt_km"]) for r in sub]); pr = np.array([r["prediction"] for r in sub])
    dates = np.array([r["start_date"] for r in sub])
    sel = (pr == "LARGER") | (pr == "SMALLER")
    g = pr[sel] == "LARGER"; e = err[sel]; med = float(np.median(err))
    p = perm_p(g, e); rho = spearman(ratio, err)
    L.append(f"| Swarm {sat} | {alt.min():.0f}-{alt.max():.0f} | {int(g.sum())} | {np.median(e[g]):.1f} km | {int((~g).sum())} | {np.median(e[~g]):.1f} km | "
             f"{int((e[g] > med).sum())} of {int(g.sum())} | {int((e[~g] > med).sum())} of {int((~g).sum())} | {fp(p)} | {rho:.2f} |")
    print(f"\n=== Swarm {sat} === LARGER {int(g.sum())}, SMALLER {int((~g).sum())}, UNSURE {int((pr == 'UNSURE').sum())}; p {fp(p)}; Spearman {rho:.2f}")
    miss = [(dates[i], float(ratio[i]), float(err[i])) for i in np.where((pr == "SMALLER") & (err > med))[0]]
    fa = [(dates[i], float(ratio[i]), float(err[i])) for i in np.where((pr == "LARGER") & (err <= med))[0]]
    print(f"median error {med:.1f} km. SMALLER windows with error above the median ({len(miss)}):")
    for d, r_, x in sorted(miss, key=lambda t: -t[2]):
        print(f"   {d}  ratio {r_:.3f}  error {x:.1f} km")
    print(f"LARGER windows with error at or below the median ({len(fa)}):")
    for d, r_, x in fa:
        print(f"   {d}  ratio {r_:.3f}  error {x:.1f} km")

by = {(r["start_date"], r["sat"]): r for r in rows}
pairs = sorted({d for d, s in by if (d, "A") in by and (d, "B") in by})
ea = np.array([float(by[(d, "A")]["mean_err_90_96"]) for d in pairs])
eb = np.array([float(by[(d, "B")]["mean_err_90_96"]) for d in pairs])
gap = np.array([float(by[(d, "B")]["alt_km"]) - float(by[(d, "A")]["alt_km"]) for d in pairs])
a_gt, b_gt, ties = int((ea > eb).sum()), int((eb > ea).sum()), int((ea == eb).sum())
n = a_gt + b_gt; k = max(a_gt, b_gt)
sign_p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n)
rho_gap = spearman(gap, np.log((ea + 0.5) / (eb + 0.5)))
print(f"\nPaired by date ({len(pairs)} dates): Swarm A larger on {a_gt}, Swarm B larger on {b_gt}, ties {ties}; sign test p = {fp(sign_p)}")
print(f"Altitude gap (B minus A) vs log(error A / error B): Spearman {rho_gap:.2f}")
print("\nPredicted but not measured:", unmeasured)

L += ["", "Predicted but not measured (reported, not replaced): " + (", ".join(f"{d} Swarm {s} ({p})" for d, s, p in unmeasured) or "none") + ".", "",
      f"Exploratory (chosen after seeing the data): on the {len(pairs)} dates with both satellites, the lower satellite (A) had the larger error on {a_gt}, B on {b_gt}, ties {ties} (sign test p {fp(sign_p)}). "
      f"Spearman between altitude gap and log error ratio: {rho_gap:.2f}.", "",
      "Cautions:",
      "- Swarm A, Swarm B and GRACE-FO windows share the same dates, so they are not independent; the independent events are about 15 storms. The p-values overstate the evidence.",
      "- The ratio uses TLEs fitted during the first 24 h of the window, after the forecast start. It indicates that the TLE used for the forecast has become stale. It does not forecast a storm.",
      "- Many windows predicted SMALLER still had errors above the median (listed by summarize_swarm.py), so the rule has many misses.",
      "- Swarm A's altitude rises from about 465 km (2023-04-22) to about 494 km (2023-06-05), which may be an orbit manoeuvre. Not investigated; drag-error assumptions do not hold across a manoeuvre."]

if "## Swarm replication" not in open("README.md").read():
    open("README.md", "a").write("\n".join(L) + "\n")
    print("\nSwarm section appended to README.md")
else:
    print("\nREADME.md already has a Swarm section; not appended again")
