# SGP4 error during geomagnetic storms (GRACE-FO 1, 2023-2026)

Question: does SGP4 orbit-prediction error for a LEO satellite grow during geomagnetic storms, and can it be anticipated?

## Method
- Satellite: GRACE-FO 1 (NORAD 43476). TLEs from Space-Track; truth = GRACE-FO GNV1B precise orbits (PO.DAAC, RL04, noLRI).
- Forecast: one TLE from before the window, propagated 96 h with SGP4. Outcome = mean position error over hours 90-96.
- Space weather: NASA OMNI hourly Kp, Dst, F10.7 (not included).
- Storm windows: start one day before a UTC day with Dst < -100 nT. Calm windows: 4 days with Kp <= 3 and Dst > -30 nT, selected by fixed rules from windows_calm.csv.
- B* ratio: mean B* of the TLEs with epochs in the first 24 h of the window, divided by B* of the TLE used for the forecast.
- Scripts: storm.py (one window), fetch_windows.py (download and run), predict_ratio.py, summarize.py.

## Results
- 44 windows: 25 storm, 19 calm.
- Storm errors: 1.1 to 24.0 km (median 7.9). Calm errors: 0.8 to 10.2 km (median 4.3).
- Storm vs calm rank test: p = 0.018 (exploratory, one of several tests run on this data).
- Spearman correlation between B* ratio and error: 0.44 (exploratory).
- 8 windows have a B* ratio >= 1.10. Of these, 8 had error >= 8 km and 0 were calm windows. 13 windows in total had error >= 8 km, so this rule found 8 of them.

## Prediction test (rule fixed before measuring)
After the first 26 windows, a rule was fixed: ratio >= 1.10 predicts LARGE (error >= 8 km), ratio < 1.06 predicts SMALL, in between is UNSURE. Predictions for 18 new windows were written to predictions.csv (timestamped in the file) before any position data for them were downloaded.
- Storms with a definite prediction: 7 of 8 correct. Calm windows: 7 of 8 correct.
- Wrong predictions: 2025-09-29 (storm, ratio 1.038, predicted SMALL, actual 14.1 km); 2025-11-18 (calm, ratio 0.847, predicted SMALL, actual 10.2 km).

## Ideas tested and not supported
On the first 26 windows: solar flux (F10.7), a quiet preceding 48 h, orbit altitude, and a timing-weighted storm exposure did not predict the error. |ln(ratio)| (mismatch in either direction) was tested on all windows and correlated less well than the ratio.

## Limits
- One satellite, one TLE per window. The 8 km boundary is arbitrary (2024-09-16 counted as correct at 7.9 km).
- The 1.10 threshold was chosen after the first 26 windows and confirmed on only 3 new storms.
- Why B* rises is not established. A calm window (2025-11-18) reached 10.2 km with a ratio below 1.
- Several statistics were examined; p-values are not corrected for that.

## Files
all_windows.csv (all windows, set A = first 26, set B = 18 predicted before measuring), predictions.csv, results.csv, selected_windows.csv.

## All windows

| Start | Group | Set | B* ratio | Predicted | Error (km) |
|---|---|---|---|---|---|
| 2023-02-26 | storm | B | 1.002 | SMALL | 5.5 |
| 2023-03-22 | storm | A | 1.044 | - | 8.4 |
| 2023-04-11 | calm | B | 1.034 | SMALL | 0.8 |
| 2023-04-22 | storm | A | 0.882 | - | 1.2 |
| 2023-06-05 | calm | A | 1.011 | - | 2.0 |
| 2023-09-07 | calm | B | 0.938 | SMALL | 4.9 |
| 2023-11-04 | storm | A | 1.168 | - | 14.4 |
| 2023-11-30 | storm | B | 1.024 | SMALL | 1.3 |
| 2023-12-06 | calm | A | 0.932 | - | 3.6 |
| 2024-01-12 | calm | A | 1.043 | - | 3.2 |
| 2024-02-01 | calm | B | 0.928 | SMALL | 4.6 |
| 2024-03-02 | storm | B | 1.092 | UNSURE | 5.5 |
| 2024-03-23 | storm | A | 1.267 | - | 17.8 |
| 2024-04-10 | calm | A | 0.940 | - | 1.1 |
| 2024-04-18 | storm | A | 0.947 | - | 4.4 |
| 2024-05-09 | storm | A | 1.240 | - | 21.3 |
| 2024-05-24 | calm | A | 0.992 | - | 5.1 |
| 2024-06-27 | storm | B | 1.062 | UNSURE | 6.8 |
| 2024-07-02 | calm | A | 0.909 | - | 4.3 |
| 2024-08-11 | storm | A | 1.193 | - | 20.5 |
| 2024-09-11 | storm | A | 0.921 | - | 1.5 |
| 2024-09-16 | storm | B | 0.936 | SMALL | 7.9 |
| 2024-10-01 | calm | B | 0.997 | SMALL | 7.3 |
| 2024-10-07 | storm | A | 1.054 | - | 1.2 |
| 2024-11-08 | storm | A | 0.940 | - | 4.1 |
| 2024-11-26 | calm | A | 0.971 | - | 2.2 |
| 2024-12-31 | storm | A | 1.031 | - | 9.0 |
| 2025-04-15 | storm | A | 1.006 | - | 1.1 |
| 2025-04-25 | calm | B | 0.972 | SMALL | 1.4 |
| 2025-05-31 | storm | B | 0.945 | SMALL | 6.3 |
| 2025-06-12 | storm | B | 1.150 | LARGE | 11.8 |
| 2025-07-27 | calm | A | 0.930 | - | 2.5 |
| 2025-09-29 | storm | B | 1.038 | SMALL | 14.1 |
| 2025-11-05 | storm | B | 1.112 | LARGE | 14.5 |
| 2025-11-11 | storm | A | 1.104 | - | 24.0 |
| 2025-11-18 | calm | B | 0.847 | SMALL | 10.2 |
| 2025-12-27 | calm | A | 0.988 | - | 5.8 |
| 2026-01-18 | storm | A | 1.004 | - | 15.0 |
| 2026-03-21 | storm | B | 1.207 | LARGE | 9.6 |
| 2026-04-12 | calm | B | 0.879 | SMALL | 7.2 |
| 2026-05-09 | calm | A | 0.872 | - | 6.2 |
| 2026-07-03 | storm | A | 0.897 | - | 3.3 |
| 2026-09-01 | calm | B | 0.943 | SMALL | 1.7 |
| 2026-10-24 | calm | A | 0.942 | - | 6.3 |

## Swarm replication (protocol and predictions committed before any Swarm position data were downloaded)

Files: swarm_protocol.txt, predictions_swarm.csv (predictions), swarm_results.csv (measured), swarm_run.py, score_swarm.py, summarize_swarm.py.
Same rule and thresholds as for GRACE-FO (ratio >= 1.10 LARGER, < 1.06 SMALLER, otherwise UNSURE). Outcome: mean error at hours 90-96 of a 96 h SGP4 forecast.

| Satellite | Altitude range (km) | LARGER windows | median error | SMALLER windows | median error | LARGER above median | SMALLER above median | rank test p | Spearman |
|---|---|---|---|---|---|---|---|---|---|
| Swarm B | 488-520 | 8 | 17.2 km | 29 | 4.6 km | 8 of 8 | 11 of 29 | < 0.0001 | 0.44 |
| Swarm A | 422-494 | 10 | 25.2 km | 29 | 6.9 km | 9 of 10 | 10 of 29 | 0.0005 | 0.45 |

Predicted but not measured (reported, not replaced): 2023-11-30 Swarm A (NO_DATA).

Exploratory (chosen after seeing the data): on the 41 dates with both satellites, the lower satellite (A) had the larger error on 34, B on 7, ties 0 (sign test p < 0.0001). Spearman between altitude gap and log error ratio: 0.63.

Cautions:
- Swarm A, Swarm B and GRACE-FO windows share the same dates, so they are not independent; the independent events are about 15 storms. The p-values overstate the evidence.
- The ratio uses TLEs fitted during the first 24 h of the window, after the forecast start. It indicates that the TLE used for the forecast has become stale. It does not forecast a storm.
- Many windows predicted SMALLER still had errors above the median (listed by summarize_swarm.py), so the rule has many misses.
- Swarm A's altitude rises from about 465 km (2023-04-22) to about 494 km (2023-06-05), which may be an orbit manoeuvre. Not investigated; drag-error assumptions do not hold across a manoeuvre.

## Miss analysis (exploratory, written after seeing the Swarm results)

Definitions: a window is above median if its error at hours 90-96 exceeds that satellite's median error. A miss is a window predicted SMALLER that was above median. Storm onset is the first hour with Dst <= -50 nT inside the 97 h window. Recent storm means Dst < -100 nT within 30 days before the start (the OMNI file used starts on 2023-01-01, so this is truncated for early 2023 windows).

| Satellite | windows | above median | flagged LARGER | flagged and above median | above-median windows that were flagged | misses (of windows predicted SMALLER) |
|---|---|---|---|---|---|---|
| Swarm B | 42 | 21 | 8 | 8 of 8 | 8 of 21 | 11 of 29 |
| Swarm A | 42 | 21 | 10 | 9 of 10 | 9 of 21 | 10 of 29 |

Among windows predicted SMALLER (misses vs the rest):

| Feature | Swarm B misses | Swarm B others | Swarm A misses | Swarm A others |
|---|---|---|---|---|
| storm onset after 24 h | 5 of 11 | 6 of 18 | 4 of 10 | 7 of 19 |
| storm onset within first 24 h | 2 of 11 | 1 of 18 | 1 of 10 | 0 of 19 |
| no Dst <= -50 nT in the window | 4 of 11 | 11 of 18 | 5 of 10 | 12 of 19 |
| Dst < -100 nT within 30 days before start | 6 of 11 | 11 of 18 | 4 of 10 | 11 of 19 |
| calm window | 4 of 11 | 11 of 18 | 5 of 10 | 12 of 19 |
| start date in 2025 or later | 4 of 11 | 6 of 18 | 6 of 10 | 5 of 19 |

Calm windows (Kp <= 3, Dst > -30 nT) with error above the satellite's median: Swarm B 4 of 17, Swarm A 5 of 18.

Reading: two ideas (late-arriving storms, and a TLE fitted in the aftermath of an earlier storm) were checked and do not separate misses from the other windows. Many misses are calm windows, so storms do not explain them. For Swarm A, misses are concentrated in 2025 or later, when it is at its lowest altitude; this was noticed after the fact and is untested. These are small counts examined after the fact; none of this is a test.
