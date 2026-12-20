# SGP4 error during the May 2024 geomagnetic storm

Question: does SGP4 orbit-prediction error for LEO satellites grow faster during geomagnetic storms?

## Method
- Satellite: GRACE-FO 1 (NORAD 43476)
- Forecast: one TLE from before the window, propagated 96 hours with SGP4
- Truth: GRACE-FO GNV1B precise orbits (PO.DAAC, GRACEFO_L1B_ASCII_GRAV_JPL_RL04, noLRI)
- Calm window: 2-5 May 2024. Storm window: 9-12 May 2024

## Result (one satellite, one storm)
Both runs stay near 1 km for about 54 hours. After that the calm run ends near 3 km and the storm run reaches about 21 km.

## Files
- grace_fo1_may2024.txt: TLEs from Space-Track
- plot.py: B* drag term over time
- compare2.py: calm vs storm error comparison
- bstar.png, calm_vs_storm.png: figures

## Not included
The GNV1B position files are about 22 MB each. Download them from PO.DAAC.

## Limits
Single satellite and single storm. Not yet tested on other cases.

## Timeline result (May 2024 storm)
- Space weather: OMNI hourly data (Kp, Dst). Kp reached 9 and Dst bottomed out at -406 nT on 11 May 02:00 UTC.
- SGP4 error stayed near 1 km until the Dst minimum, then first exceeded 3 km at 07:44 UTC on 11 May, about 5.7 hours later.
- In the calm window (2-5 May) the error stayed near 3 km even after 96 hours.
- The 3 km threshold is arbitrary; the contrast between the two runs is the result.
- Figure: storm_timeline.png. Script: space_weather.py. Space-weather data: OMNI yearly file omni2_2024.dat (not included).

## Second storm: October 2024 (did not replicate the May pattern)
- Forecast start 2024-10-09 (TLE age 3.4 h). Kp peaked at 8.7, Dst minimum -333 nT on 11 Oct 01:00 UTC.
- Unlike May, the window started disturbed (Dst about -70 nT, Kp about 4), and the SGP4 error exceeded 3 km at 2024-10-10 13:44, about 11.3 h before the Dst minimum.
- Conclusion: the May delay of 5.7 h is not a general result. Starting conditions matter, and October is not a clean quiet-start test.
- Next: choose storms whose preceding 48 h were quiet, and add calm control windows for each.
