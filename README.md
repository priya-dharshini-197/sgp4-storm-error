# SGP4 error during geomagnetic storms (GRACE-FO 1, 2024)

Question: does SGP4 orbit-prediction error for a LEO satellite grow faster during geomagnetic storms?

## Method
- Satellite: GRACE-FO 1 (NORAD 43476)
- Forecast: one TLE from before the window, propagated 96 hours with SGP4
- Truth: GRACE-FO GNV1B precise orbits (PO.DAAC, GRACEFO_L1B_ASCII_GRAV_JPL_RL04, noLRI)
- Space weather: NASA OMNI hourly Kp and Dst (omni2_2024.dat, not included)
- Script: storm.py (arguments: TLE file, positions folder, forecast start date, omni file)

## Results (4 cases, one TLE each)
| Case | Forecast start | TLE age (h) | Peak Kp | Lowest Dst (nT) | Mean error, hours 90-96 (km) |
|---|---|---|---|---|---|
| May 2024 storm | 2024-05-09 | 1.6 | 9.0 | -406 | 21.3 |
| October 2024 storm | 2024-10-09 | 3.4 | 8.7 | -333 | 4.9 |
| Calm window | 2024-05-24 | 3.5 | 3.0 | -27 | 5.1 |
| 2-5 May window (moderate activity) | 2024-05-02 | 1.7 | 6.7 | -89 | 1.6 |

## What this shows
- The May storm run ended with about 4 times the error of the calm window at the same horizon, and the error began rising about 5.7 h after the Dst minimum.
- The October storm did not exceed the calm window (4.9 vs 5.1 km). Its forecast started during the recovery of an earlier storm, so it is not a clean quiet-start test.
- A calm window alone can reach about 5 km at 96 h, so one calm window is a weak baseline.
- The time the error first exceeds 3 km does not separate the cases (calm 72 h, October 38 h, May 56 h).

## Corrections
- An earlier version of this README called 2-5 May "calm". It was not (Kp peaked at 6.7). The figure calm_vs_storm.png uses that window and is mislabelled.

## Limits
- One satellite, one TLE per case, four cases. This is a lead, not a general result.
- Storm strength (Dst, Kp) did not predict the error: October (-333 nT) matched a calm window.

## Next
- More calm windows to build a baseline distribution.
- More storms with a quiet preceding 48 h, from other years.
