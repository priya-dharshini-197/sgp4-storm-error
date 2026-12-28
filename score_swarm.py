import csv
import numpy as np

rows = list(csv.DictReader(open("swarm_results.csv")))
rng = np.random.default_rng(0)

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

for sat in ("B", "A"):
    sub = [r for r in rows if r["sat"] == sat]
    if not sub:
        continue
    ratio = np.array([float(r["ratio"]) for r in sub])
    err = np.array([float(r["mean_err_90_96"]) for r in sub])
    alt = np.array([float(r["alt_km"]) for r in sub])
    pred = np.array([r["prediction"] for r in sub])
    storm = np.array([r["group"] == "storm" for r in sub])
    print(f"\n=== Swarm {sat}: {len(sub)} windows, altitude {alt.min():.0f}-{alt.max():.0f} km ===")
    print(f"Spearman ratio vs error (all windows): {spearman(ratio, err):.2f}")
    sel = (pred == "LARGER") | (pred == "SMALLER")
    g = (pred[sel] == "LARGER")
    e = err[sel]
    if g.sum() >= 2 and (~g).sum() >= 2:
        r_ = rank(e)
        stat = r_[g].mean() - r_[~g].mean()
        perm = np.array([(lambda gg: r_[gg].mean() - r_[~gg].mean())(rng.permutation(g)) for _ in range(20000)])
        p = float(np.mean(np.abs(perm) >= abs(stat)))
        med = float(np.median(err))
        print(f"LARGER windows: {int(g.sum())}, median error {np.median(e[g]):.1f} km | SMALLER windows: {int((~g).sum())}, median error {np.median(e[~g]):.1f} km")
        print(f"Above this satellite's median error: LARGER {int((e[g] > med).sum())} of {int(g.sum())}, SMALLER {int((e[~g] > med).sum())} of {int((~g).sum())}")
        print(f"Rank test, LARGER vs SMALLER: p = {p:.3f}   (PROTOCOL RESULT)")
    print("Exploratory, not in the protocol:")
    print(f"  altitude vs error Spearman: {spearman(alt, err):.2f}")
    print(f"  storm vs calm median error: {np.median(err[storm]):.1f} vs {np.median(err[~storm]):.1f} km")
