#!/usr/bin/env python3
"""Compare GRACE-FO 1 SGP4 error with May 2024 space weather."""

import argparse
import glob
import os
from datetime import datetime, timedelta

import matplotlib.pyplot as plt
import numpy as np
from sgp4.api import Satrec, jday


def parse_start(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise argparse.ArgumentTypeError("forecast start must be YYYY-MM-DD") from exc


def load_space_weather(omni_path, start, end):
    # Space weather from the OMNI yearly file: word 39 = Kp*10, word 41 = Dst,
    # word 51 = F10.7
    t_sw, kp, dst, f107 = [], [], [], []
    with open(omni_path) as fh:
        for line in fh:
            p = line.split()
            if len(p) < 41:
                continue
            t = datetime(int(p[0]), 1, 1) + timedelta(days=int(p[1]) - 1, hours=int(p[2]))
            if start <= t <= end:
                t_sw.append(t)
                kp.append(int(p[38]) / 10)
                dst.append(int(p[40]))
                if len(p) >= 51:
                    f107_value = float(p[50])
                    if f107_value != 999.9:
                        f107.append(f107_value)
    if not t_sw:
        raise SystemExit(f"No OMNI2 records found in {omni_path} for {start} to {end}")
    return t_sw, kp, dst, f107


def load_positions(folder):
    times, truth = [], []
    pattern = os.path.join(folder, "GNV1B_*.txt")
    names = sorted(glob.glob(pattern))
    if not names:
        raise SystemExit(f"No GNV1B position files found matching {pattern}")
    for name in names:
        data = False
        with open(name) as fh:
            for line in fh:
                if data:
                    p = line.split()
                    t = datetime(2000, 1, 1, 12) + timedelta(seconds=int(p[0]) - 18)
                    if t.second == 0:
                        times.append(t)
                        truth.append([float(v) / 1000 for v in p[3:6]])
                elif line.startswith("# End of YAML header"):
                    data = True
    if not times:
        raise SystemExit(f"No GNV1B position records found in {folder}")
    return times, truth


def sgp4_error(tle_path, folder, start):
    with open(tle_path) as fh:
        lines = [line.strip() for line in fh if line.strip()]
    if len(lines) < 2:
        raise SystemExit(f"No TLEs found in {tle_path}")
    sats = [Satrec.twoline2rv(a, b) for a, b in zip(lines[::2], lines[1::2])]

    times, truth = load_positions(folder)
    limit = sum(jday(start.year, start.month, start.day, 0, 0, 0))
    candidates = [s for s in sats if s.jdsatepoch + s.jdsatepochF < limit]
    if not candidates:
        raise SystemExit(f"No TLE epoch precedes forecast start {start:%Y-%m-%d}")
    sat = max(candidates, key=lambda s: s.jdsatepoch + s.jdsatepochF)
    jd, fr = np.array([jday(t.year, t.month, t.day, t.hour, t.minute, t.second) for t in times]).T
    jd, fr = np.ascontiguousarray(jd), np.ascontiguousarray(fr)
    e, r, v = sat.sgp4_array(jd, fr)
    T = (jd - 2451545.0 + fr) / 36525
    g = 67310.54841 + (876600 * 3600 + 8640184.812866) * T + 0.093104 * T**2 - 6.2e-6 * T**3
    g = np.radians((g % 86400) / 240)
    x = np.cos(g) * r[:, 0] + np.sin(g) * r[:, 1]
    y = -np.sin(g) * r[:, 0] + np.cos(g) * r[:, 1]
    err = np.linalg.norm(np.column_stack([x, y, r[:, 2]]) - np.array(truth), axis=1)
    return times, err, sat, truth


def tle_epoch_utc(sat):
    # Convert the SGP4 split Julian date to a naive UTC datetime.
    return datetime(1970, 1, 1) + timedelta(
        days=sat.jdsatepoch - 2440587.5,
        seconds=sat.jdsatepochF * 86400.0,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Plot Kp, Dst and GRACE-FO 1 SGP4 error for a forecast window."
    )
    parser.add_argument("tle_file", help="TLE file")
    parser.add_argument("gnv1b_folder", help="Folder containing GNV1B position files")
    parser.add_argument("forecast_start", type=parse_start, help="Forecast start date (YYYY-MM-DD)")
    parser.add_argument("omni2_dat", help="OMNI2 .dat file")
    parser.add_argument(
        "case_label",
        nargs="?",
        default=None,
        help="Optional short label for error_<label>.csv (default: positions folder name)",
    )
    args = parser.parse_args()

    start = args.forecast_start
    end = start + timedelta(days=4)

    t_sw, kp, dst, f107 = load_space_weather(args.omni2_dat, start, end)
    print("Hours of space weather loaded:", len(t_sw), "(expect 97)")
    if f107:
        print(f"Mean F10.7 over 4-day window: {np.mean(f107):.3f}")
    else:
        print("Mean F10.7 over 4-day window: n/a (no valid values)")

    times, err, sat, truth = sgp4_error(args.tle_file, args.gnv1b_folder, start)
    epoch = tle_epoch_utc(sat)
    age_hours = (start - epoch).total_seconds() / 3600.0
    print(f"TLE epoch: {epoch:%Y-%m-%d %H:%M:%S.%f} UTC")
    print(f"TLE age at forecast start: {age_hours:.3f} hours")
    mean_distance = np.linalg.norm(np.array(truth), axis=1).mean()
    print(f"Mean geocentric distance of truth positions: {mean_distance:.3f} km")

    t_dst_min = t_sw[int(np.argmin(dst))]
    print("Peak Kp:", max(kp))
    print("Lowest Dst:", min(dst), "nT at", t_dst_min)

    storm_dose = sum(-d for d in dst if d < 0)
    dst_below_100 = sum(1 for d in dst if d < -100)
    kp_ge_7 = sum(1 for k in kp if k >= 7)
    print(f"Storm dose: {storm_dose} nT*hours")
    print(f"Hours with Dst below -100 nT: {dst_below_100}")
    print(f"Hours with Kp at or above 7: {kp_ge_7}")

    hours = np.array([(t - start).total_seconds() / 3600 for t in times])
    late = (hours >= 90) & (hours <= 96)
    if np.any(late):
        print(f"Mean SGP4 error hours 90-96: {err[late].mean():.3f} km")
    else:
        print("Mean SGP4 error hours 90-96: n/a (no data in window)")

    imax = int(np.argmax(err))
    print(f"Max SGP4 error: {err[imax]:.3f} km at hour {hours[imax]:.3f}")

    if args.case_label is None:
        csv_label = os.path.basename(os.path.normpath(os.path.abspath(args.gnv1b_folder)))
    else:
        csv_label = args.case_label
    csv_path = f"error_{csv_label}.csv"
    np.savetxt(csv_path, np.column_stack([hours, err]), delimiter=",",
               header="hour,error_km", comments="", fmt="%.6f")
    print(f"Saved error time series: {csv_path}")

    exceed = np.flatnonzero(err > 3)
    if len(exceed):
        first = int(exceed[0])
        t_err3 = times[first]
        err_hour = hours[first]
        print("Error first exceeds 3 km at", t_err3)
        print(f"Error first exceeds 3 km at hour: {err_hour:.3f}")
        print("Hours from Dst minimum to that point:",
              round((t_err3 - t_dst_min).total_seconds() / 3600, 1))
    else:
        print("Error never exceeds 3 km")
        print("Error first exceeds 3 km at hour: never")

    fig, ax = plt.subplots(3, 1, sharex=True, figsize=(8, 9))
    ax[0].plot(t_sw, kp, marker="o", markersize=3)
    ax[0].set_ylabel("Kp index")
    ax[1].plot(t_sw, dst, color="green")
    ax[1].set_ylabel("Dst (nT)")
    ax[2].plot(times, err, color="orange")
    ax[2].set_ylabel("SGP4 error (km)")
    for a in ax:
        a.axvline(t_dst_min, color="red", linestyle="--", alpha=0.6)
        a.set_xlim(start, end)
    ax[0].set_title(
        f"Space weather vs SGP4 error, GRACE-FO 1 (forecast start {start:%Y-%m-%d})"
    )
    fig.autofmt_xdate()
    plt.tight_layout()
    plt.savefig("storm_timeline.png", dpi=150)
    if plt.get_backend().lower() != "agg":
        plt.show()


if __name__ == "__main__":
    main()
