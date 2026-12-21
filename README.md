# SGP4 error during geomagnetic storms (GRACE-FO 1)

Question: does SGP4 orbit-prediction error for a LEO satellite grow faster during geomagnetic storms?

## Method
- Satellite: GRACE-FO 1 (NORAD 43476)
- Forecast: one TLE from before the window, propagated 96 hours with SGP4
- Truth: GRACE-FO GNV1B precise orbits (PO.DAAC, GRACEFO_L1B_ASCII_GRAV_JPL_RL04, noLRI)
- Space weather: NASA OMNI hourly Kp, Dst, F10.7 (not included)
- Script: storm.py (arguments: TLE file, positions folder, forecast start date, omni file, optional case label)
- Calm window definition: Kp <= 3 and Dst > -30 nT for all 4 days
- Storm dose: sum of (-Dst) over hours with Dst < 0 in the 97-hour window, in nT*hours

## Results (6 cases, one TLE each)
| Case | Start | TLE age (h) | Peak Kp | Lowest Dst (nT) | Storm dose | Hours Dst < -100 | Hours Kp >= 7 | Mean F10.7 | Mean error, hours 90-96 (km) |
|---|---|---|---|---|---|---|---|---|---|
| Calm | 2024-01-12 | 2.8 | 2.7 | -24 | 545 | 0 | 0 | 179 | 3.2 |
| Calm | 2024-05-24 | 3.5 | 3.0 | -27 | 1174 | 0 | 0 | 164 | 5.1 |
| Calm | 2024-07-02 | 2.0 | 3.0 | -20 | 669 | 0 | 0 | 173 | 4.3 |
| April 2023 storm | 2023-04-22 | 1.2 | 8.3 | -213 | 5868 | 20 | 12 | 137 | 1.2 |
| October 2024 storm | 2024-10-09 | 3.4 | 8.7 | -333 | 9118 | 26 | 21 | 215 | 4.9 |
| May 2024 storm | 2024-05-09 | 1.6 | 9.0 | -406 | 10852 | 44 | 36 | 227 | 21.3 |

Figure: compare_all.png (all six error curves).

## What this shows
- Calm windows reach 3.2-5.1 km at 96 h.
- Only the May 2024 storm clearly exceeds that range (21.3 km, about 4 times the highest calm window).
- October 2024 (4.9 km) is inside the calm range, and April 2023 (1.2 km) is below it, so differences of a few km are within run-to-run variation.
- Among the three storms the error follows storm exposure (hours with Dst < -100 and Kp >= 7: May > October > April). Mean F10.7 follows the same order, so storm exposure and solar flux cannot be separated with three storms.
- Orbit altitude does not explain the May result: May storm and calm May windows have nearly the same mean geocentric distance.
- The time the error first exceeds 3 km does not separate the cases.

## Corrections
- An earlier version called 2-5 May "calm". It was not (Kp peaked at 6.7, Dst -89 nT). That window and the figure calm_vs_storm.png are not used as a control.

## Limits
- One satellite, one TLE per case, six cases. This is a lead, not a general result.
- Only one storm in 2023-2026 had a quiet preceding 48 h (May 2024); the other storms started in already disturbed conditions.

## Next
- More storms, more than one TLE per window, and a second satellite.
- Test whether storm exposure or solar flux matters more.
