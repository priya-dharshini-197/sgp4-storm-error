# SGP4 error during geomagnetic storms (GRACE-FO 1, 2024)

Question: does SGP4 orbit-prediction error for a LEO satellite grow faster during geomagnetic storms?

## Method
- Satellite: GRACE-FO 1 (NORAD 43476)
- Forecast: one TLE from before the window, propagated 96 hours with SGP4
- Truth: GRACE-FO GNV1B precise orbits (PO.DAAC, GRACEFO_L1B_ASCII_GRAV_JPL_RL04, noLRI)
- Space weather: NASA OMNI hourly Kp and Dst (omni2_2024.dat, not included)
- Script: storm.py (arguments: TLE file, positions folder, forecast start date, omni file)
- Calm window definition: Kp <= 3 and Dst > -30 nT for all 4 days

## Results (5 cases, one TLE each)
| Case | Forecast start | TLE age (h) | Peak Kp | Lowest Dst (nT) | Mean error, hours 90-96 (km) |
|---|---|---|---|---|---|
| Calm | 2024-01-12 | 2.8 | 2.7 | -24 | 3.2 |
| Calm | 2024-05-24 | 3.5 | 3.0 | -27 | 5.1 |
| Calm | 2024-07-02 | 2.0 | 3.0 | -20 | 4.3 |
| May 2024 storm | 2024-05-09 | 1.6 | 9.0 | -406 | 21.3 |
| October 2024 storm | 2024-10-09 | 3.4 | 8.7 | -333 | 4.9 |

## What this shows
- Calm windows reach 3.2-5.1 km (mean 4.2 km) at 96 h.
- The May storm run reached about 5 times the calm mean (about 4 times the highest calm window). The error began rising about 5.7 h after the Dst minimum.
- The October storm (4.9 km) is within the calm range. Its forecast started during the recovery of an earlier storm (Dst about -148 nT in the previous 48 h), so it is not a clean quiet-start test.
- The time the error first exceeds 3 km does not separate the cases.

## Corrections
- An earlier version called 2-5 May "calm". It was not (Kp peaked at 6.7, Dst -89 nT), and the figure calm_vs_storm.png uses that window.

## Limits
- One satellite, one TLE per case, five cases. This is a lead, not a general result.
- Storm strength (Dst, Kp) did not predict the error: October (-333 nT) matched the calm range.

## Next
- More storms with a quiet preceding 48 h (2024 has only one), from other years.
- More than one TLE per window, to measure the spread.
