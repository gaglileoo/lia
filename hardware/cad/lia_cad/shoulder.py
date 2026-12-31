"""Schulter mit integrierter Pan-Nabe und Kabelschlitz zum Hals."""

import numpy as np

from .geometry import box, cylz, rev
from .params import PAN_BORE
from .profiles import pan_hub
from .shell import (
    CAVX,
    RR,
    SHELL,
    SNAP_ANGLES,
    SNAP_SHOULDER,
    SNAP_Z,
    ZBOT,
    ZS,
    ZTOP,
    P,
    W,
    offs,
    ringseg,
)

ZH0 = 9.0  # Unterkante Nabe
HUB = (pan_hub() ^ box(-200, -200, ZH0, 200, 200, 40)) + cylz(33, ZH0, 15.01)
CONE = (
    rev(np.array([[33, ZH0], [37.2, ZH0], [90, ZH0 + 52.8], [85.8, ZH0 + 52.8]])) ^ CAVX
)  # 3-mm-Trichter, 45°
FUN = HUB + CONE - cylz(PAN_BORE, ZH0 - 1, 30)
FUN -= rev(np.array([[36, ZH0 + 6], [60, ZH0 + 6], [60, ZH0 + 30], [36, ZH0 + 30]]), 90) ^ box(
    -200, -12, -100, -20, 12, 100
)
HOOD = (SHELL ^ box(-200, -200, ZS, 200, 200, 200)) + FUN

# Kabelschlitz hinten (Displaykabel + Servokabel), nur im Trichter
_Q = offs(P, W + 0.8)
CAVIN = rev(
    np.vstack(
        [
            [[0, ZBOT + W + 0.8]],
            _Q[3:],
            [[RR - 0.8, _Q[-1, 1]], [RR - 0.8, ZTOP + 5], [0, ZTOP + 5]],
        ]
    )
)
HOOD -= (
    rev(np.array([[34, ZH0 + 3], [72, ZH0 + 3], [72, ZH0 + 40], [34, ZH0 + 40]]), 90)
    ^ box(-200, -20, -100, -20, 20, 100)
) ^ CAVIN
FUN -= cylz(24, 21.0, 45)
HOOD -= cylz(24, 21.0, 45)
# Nabe bündig: ein flacher Boden auf Höhe der Horntasche bis an den Trichter
VOIDH = (cylz(20.9, 8, 21.0) - FUN) + cylz(PAN_BORE, 0, 30)
FILLH = rev(np.array([[0, 9], [33.5, 9], [45.5, 21], [0, 21]]), 96)
HOOD = (HOOD + FILLH) - VOIDH
CORN = rev(np.array([[37.4, 8.0], [52, 8.0], [52, 22.6]]), 96)  # Ecken unter dem Trichter
HOOD -= CORN

# Mulden für die Rastnoppen des Bauchs
for a in SNAP_ANGLES:
    HOOD -= ringseg(
        SNAP_SHOULDER - 0.5, SNAP_SHOULDER + 0.9, SNAP_Z - 2.1, SNAP_Z, SNAP_Z + 2.1, 18, a
    )

# Schulter innen stützenfrei: alle nach unten zeigenden Innenflächen >= 50°
ZCOL = 45.85
KS = np.tan(np.radians(50))
BT = 1 / np.tan(np.radians(55))
CHAM = (
    rev(
        np.array(
            [
                [RR + 0.15, ZCOL],
                [RR + 80, ZCOL - 79.85 * KS],
                [RR + 80, ZCOL + 11],
                [RR + 0.15, ZCOL + 11],
            ]
        )
    )
    ^ CAVX
)
FUNIN = rev(np.array([[0, ZS - 1], [28.9 + ZS - 1, ZS - 1], [28.9 + 140, 140], [0, 140]]), 96)
SLOTZ = box(-200, -20.2, -100, -20, 20.2, 200)
HOOD += (CHAM ^ FUNIN) + (CHAM ^ SLOTZ)
WEDGE = (
    rev(np.array([[30, ZS], [64.2 - 25.6 * BT, ZS], [64.2, ZS + 25.6], [61.55, ZS + 24.85]]), 96)
    ^ CAVX
)  # 55°
STUB = rev(
    np.array([[33.0, ZS], [40.5, ZS], [45.45, 20.9], [45.0, 20.9]]), 96
)  # Nabenkante hinten 67°
HOOD += (WEDGE - box(-200, -19.9, -100, -20, 19.9, 200)) + STUB
HOOD -= cylz(PAN_BORE, 0, 30)
