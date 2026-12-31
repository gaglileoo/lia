"""Hals: Pan-Servo (Modell) und die beiden Seitenteile.

Die Seitenteile tragen den Pan-Servo an seinen Laschen und lagern den Tilt-Aufnahme:
rechts sitzt das Tilt-Servohorn aussen in einer Tasche, links eine geschlossene Lagertasche
auf dem Lagerzapfen des Tilt-Aufnahmes. Links und rechts werden wie Lego zusammengesteckt
(Zapfen mit Quetschrippen), ohne Schrauben.
"""

import numpy as np
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

from .geometry import box, tm, ycyl, yp
from .params import AXW, SERVO, TILT_ARM, YH, ZPB, ZPC, ZT0, ZT1
from .profiles import horn_pocket

L, W, TAB, SPL = SERVO["L"], SERVO["W"], SERVO["TAB"], SERVO["SPL"]

# Pan-Servo (kopfüber, Welle unten im Horn der Nabe) – nur für Prüfungen und Animation
PAN_SERVO = box(-(L - SPL), -W / 2, ZPC, SPL, W / 2, ZPB) + box(
    -(L - SPL) - (TAB - L) / 2, -W / 2, ZT0, SPL + (TAB - L) / 2, W / 2, ZT1
)

YRo, YRi = YH, YH + 3.0  # rechte Platte (3.5 mm Luft zum Tilt-Servo)
YLi, YLo = 16.9, 20.9  # linke Platte: 0.2 vor dem Lagerzapfen-Kragen
PZ0, PZ1 = ZT0 - 4.8, ZT1 + 6.7  # Pfosten z
_pb = tm(PAN_SERVO).bounds
TABX = ((_pb[0][0], -16.9), (5.9, _pb[1][0]))  # Pan-Servo-Laschen x: hinten / vorne
POSTX = ((-25.4, -17.2), (6.2, 14.4))  # Pfosten x (0.3 Luft zum Servokörper)
PINX = tuple((x0 + x1) / 2 for x0, x1 in POSTX)
ZPZ = ZT1 + 3.6  # Steckzapfen über der Lasche


def _plate(y0, y1):
    rect = CS.square((POSTX[1][1] - POSTX[0][0], PZ1 - PZ0), center=False).translate(
        (POSTX[0][0], PZ0)
    )
    return M.hull(yp(rect, y0, y1) + yp(CS.circle(6.5, 48).translate((0, AXW)), y0, y1))


def _posts(y0, y1):
    return sum((box(x0, y0, PZ0, x1, y1, PZ1) for x0, x1 in POSTX), M())


# Laschenschlitze, zum Servo hin offen
NOTCH = box(TABX[0][0] - 0.3, -6.45, ZT0 - 0.15, TABX[0][1] + 1.2, 6.45, ZT1 + 0.15) + box(
    TABX[1][0] - 1.2, -6.45, ZT0 - 0.15, TABX[1][1] + 0.3, 6.45, ZT1 + 0.15
)
SIDE_RIGHT = _plate(YRo, YRi) + _posts(YRi - 0.01, -0.1) - NOTCH
SIDE_LEFT = _plate(YLi, YLo) + _posts(0.1, YLi + 0.01) - NOTCH

# Steckverbindung: je Pfosten ein Zapfen rechts (3 Quetschrippen) in ein Loch links
for xc in PINX:
    peg = ycyl(2.35, -0.11, 7.0, xc, ZPZ, 32)
    for k in range(3):
        a = np.radians(90 + 120 * k)
        peg += ycyl(0.45, -0.11, 6.2, xc + 2.15 * np.cos(a), ZPZ + 2.15 * np.sin(a), 12)
    peg -= M.hull(ycyl(2.6, 6.0, 7.1, xc, ZPZ, 32) ^ box(-99, 6.0, -99, 99, 7.1, 99)) - M.hull(
        ycyl(2.35, 6.0, 6.01, xc, ZPZ, 32) + ycyl(1.8, 7.0, 7.01, xc, ZPZ, 32)
    )  # Fase an der Spitze
    SIDE_RIGHT += peg
    SIDE_LEFT -= ycyl(2.5, 0.0, 7.6, xc, ZPZ, 32)

_horn = horn_pocket()
SIDE_RIGHT -= yp(
    _horn.rotate(180).translate((0, AXW)), YRo - 1, YH + 2.0
)  # Tilt-Horn aussen, 2.0 tief
SIDE_RIGHT -= yp(CS.circle(3.8, 48).translate((0, AXW)), YRo - 1, YRi + 1)  # Mittelloch
SIDE_RIGHT -= yp(
    CS.circle(1.15, 16).translate((0, AXW - TILT_ARM)), YRo - 1, YRi + 1
)  # Hornarm-Schraube
SIDE_LEFT -= yp(
    CS.circle(3.5, 48).translate((0, AXW)), YLi - 1, 18.8
)  # Lagertasche Ø7.0, aussen zu
