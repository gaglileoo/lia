"""Tilt-Aufnahme: hält den Tilt-Servo unter der Kopfplatte und bildet die Kippachse (y-Richtung).

Die Aufnahme ist ein einziger Körper, der mit einer Hohlkehle aus der Kopfplatte wächst
und mit ihr gedruckt wird (kopfüber, stützenfrei):
- Raum für den Servo, von unten einschiebbar; die Wellenseite (-y) bleibt offen,
- Schlitze für die Servolaschen mit je einer Querbohrung Ø2.6 auf Höhe der Kippachse,
- links (+y) rund um die Kippachse auslaufend, mit Lagerzapfen Ø6.6 für die Lagertasche
  des linken Seitenteils; rechts (-y) sitzt die Servowelle mit Horn im rechten Seitenteil.
Das Servokabel tritt unten am Servoende (x < 0, nahe +y) frei aus.
"""

import manifold3d as mf
import numpy as np
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

from .geometry import box, ycyl, yp
from .params import AXW, SERVO, Y_TILT_SHAFT, ZA

# Tilt-Servo (Modell für Prüfungen und Animation): Welle auf der Kippachse bei x = 0, Richtung -y
SERVO_X0, SERVO_X1 = -(SERVO["L"] - SERVO["SPL"]) + 0.3, SERVO["SPL"] + 0.3  # -16.6 .. 6.2
SERVO_Z0, SERVO_Z1 = AXW - 5.6, AXW + 6.6
SERVO_Y1 = Y_TILT_SHAFT + SERVO["H"]
TILT_SERVO = box(SERVO_X0, Y_TILT_SHAFT, SERVO_Z0, SERVO_X1, SERVO_Y1, SERVO_Z1)

# Servoaufnahme: ein Körper, der aus der Kopfplatte herauswächst
POST_Y0, POST_Y1 = -7.96, 0.84  # Bereich der Laschen (y)
SLOT_Y0, SLOT_Y1 = -5.66, -2.46  # Laschenschlitz (Lasche 2.5 mm)
Z0 = AXW - 6.25  # Unterkante (Montagelage)
TOP = ZA - 1.0  # reicht in die Kopfplatte hinein
Z_PLATE = ZA - 1.6  # Unterseite der Kopfplatte über der Aufnahme
X0, X1 = -23.7, 13.3  # Aussenkanten bei den Laschen
TAB_HALF = SERVO["TAB"] / 2
TAB_X = (
    SERVO_X0 + SERVO["L"] / 2 - TAB_HALF,
    SERVO_X0 + SERVO["L"] / 2 + TAB_HALF,
)  # -21.35 .. 10.95
SCREW_X = (-19.7, 9.45)  # Laschenschrauben (Lochabstand Servo)
SCREW_R = 1.3
R_EDGE = 1.5  # Verrundung der Kanten im Grundriss
R_FOOT = 2.5  # Verrundung unten
FLARE, FLARE_H = 4.0, 5.0  # Hohlkehle zur Platte: Breite und Höhe

# Lagerscheibe und Lagerzapfen (+y)
DISC_Y0, DISC_Y1 = 14.15, 16.7
DISC_R = 6.4
PIN_R, PIN_Y1 = 3.3, 18.5


def _rounded_rect(x0, x1, y0, y1, r):
    r = min(r, (x1 - x0) / 2 - 0.05, (y1 - y0) / 2 - 0.05)
    return (
        CS.square((x1 - x0 - 2 * r, y1 - y0 - 2 * r))
        .translate((x0 + r, y0 + r))
        .offset(r, mf.JoinType.Round, circular_segments=32)
    )


def _layer(plan, d, z, h=0.01):
    return plan.offset(d, mf.JoinType.Round, circular_segments=32).extrude(h).translate((0, 0, z))


def _loft(plan, profile):
    """Stapelt Kegelstümpfe zwischen (Offset, z)-Paaren -> glatte Übergänge, auch konkav."""
    out = M()
    for (d0, z0), (d1, z1) in zip(profile, profile[1:], strict=False):
        out += M.hull(_layer(plan, d0, z0) + _layer(plan, d1, z1))
    return out


def _mount():
    # Grundriss: beide Laschenbereiche und die Lagerscheibe als eine gemeinsame Fläche
    plan = CS.hull(
        _rounded_rect(X0, X1, POST_Y0, POST_Y1, R_EDGE)
        + _rounded_rect(-DISC_R, DISC_R, DISC_Y0, DISC_Y1, R_EDGE)
    )
    a = np.linspace(0, np.pi / 2, 7)
    bottom = [
        (-R_FOOT * (1 - np.sin(t)), Z0 + R_FOOT * (1 - np.cos(t))) for t in a
    ]  # konvex verrundet
    zf = Z_PLATE - FLARE_H
    flare = [(FLARE * (1 - np.cos(t)), zf + FLARE_H * np.sin(t)) for t in a]  # konkav in die Platte
    body = _loft(plan, bottom + [(0, zf)]) + _loft(plan, flare + [(FLARE, TOP)])
    # +y: um die Kippachse rund (Freigang beim Kippen), nicht über die Scheibe hinaus
    disc = CS.hull(
        CS.circle(DISC_R, 64).translate((0, AXW))
        + CS.square((2 * DISC_R, TOP - AXW)).translate((-DISC_R, AXW))
    )
    disc += disc.offset(FLARE, mf.JoinType.Round) ^ CS.square((99, 99)).translate(
        (-49.5, Z_PLATE - FLARE_H)
    )
    body ^= box(-99, -99, 0, 99, SERVO_Y1 + 0.3, 99) + yp(disc, SERVO_Y1 + 0.2, DISC_Y1)
    # Servo: Raum zum Einschieben von unten, Wellenseite (-y) offen
    body -= box(SERVO_X0 - 0.1, -99, -99, SERVO_X1 + 0.1, SERVO_Y1 + 0.2, SERVO_Z1 + 0.2)
    # Laschenschlitze: zum Servo hin und unten offen, aussen 0.85 mm Steg
    for x0, x1 in ((TAB_X[0] - 0.85, SERVO_X0), (SERVO_X1, TAB_X[1] + 0.85)):
        body -= box(x0, SLOT_Y0, -99, x1, SLOT_Y1, SERVO_Z1 + 0.2)
    for sx in SCREW_X:
        body -= ycyl(SCREW_R, -30, POST_Y1 + 1, sx, AXW, 32)  # von -y her zugänglich
    pin = ycyl(PIN_R, DISC_Y1 - 0.01, PIN_Y1 - 0.4, 0, AXW, 64)
    pin += (
        M.cylinder(0.4, PIN_R, PIN_R - 0.4, 64)
        .rotate((-90, 0, 0))
        .translate((0, PIN_Y1 - 0.4, AXW))
    )  # Fase
    return body + pin


TILT_MOUNT = _mount()
