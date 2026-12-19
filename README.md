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
