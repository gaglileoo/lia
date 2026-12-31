"""Parametrische Bauteilkonturen in Millimetern."""

import numpy as np
from manifold3d import CrossSection as CS
from scipy.interpolate import PchipInterpolator

from .geometry import NZ, box, cylz, rrc
from .params import HUB_FLOOR, HUB_RIM, PAN_ROOT, PAN_RX, PAN_RY, PAN_X, PAN_Y, TILT_ARM, TILT_RADII

# Stützstellen (Höhe, Radius) des Entwurfs vor der Skalierung.
TORSO_CURVE = (
    (0.05, 21.812301),
    (3.05, 24.8123),
    (7.05, 28.8123),
    (7.55, 29.30858),
    (8.55, 30.07739),
    (9.05, 30.228073),
    (10.05, 30.515205),
    (12.05, 31.090031),
    (13.05, 31.358669),
    (15.05, 31.82762),
    (17.05, 32.198929),
    (18.05, 32.365994),
    (20.05, 32.625873),
    (20.55, 32.677522),
    (21.55, 32.79077),
    (23.55, 32.976099),
    (27.05, 33.211353),
    (31.05, 33.374817),
    (33.55, 33.460126),
    (40.55, 33.608541),
    (47.05, 33.701923),
    (51.55, 33.811784),
    (53.55, 33.855114),
    (57.05, 33.939365),
    (59.05, 33.979759),
    (60.05, 34.010567),
    (61.55, 34.04047),
    (63.55, 34.067684),
    (65.55, 34.07066),
    (66.05, 34.0735),
    (66.55, 34.084303),
    (67.05, 34.084133),
    (68.05, 34.050795),
    (69.55, 34.029654),
    (70.55, 33.985385),
    (71.55, 33.936913),
    (72.55, 33.852615),
    (73.55, 33.759703),
    (74.55, 33.622288),
    (75.05, 33.556459),
    (75.55, 33.473573),
    (76.05, 33.367017),
    (76.55, 33.251834),
    (77.55, 32.970591),
    (78.55, 32.60781),
    (79.05, 32.41916),
    (79.55, 32.1954),
    (80.05, 31.931271),
    (81.05, 31.354897),
    (81.55, 31.004621),
    (82.55, 30.195095),
    (84.05, 28.836503),
    (84.55, 28.161091),
    (85.05, 27.503478),
    (85.55, 26.727058),
    (86.05, 25.791015),
    (86.55, 24.678454),
    (87.05, 23.479081),
    (87.55, 22.061652),
)


def torso_profile():
    z, r = np.array(TORSO_CURVE).T
    heights = np.linspace(z[0], z[-1], 176)
    return np.column_stack([PchipInterpolator(z, r)(heights), heights])


def horn_pocket():
    """Tangential verbundene Kreisenden der Einarm-Tasche."""
    base, tip = TILT_RADII
    return (CS.circle(base, 64) + CS.circle(tip, 64).translate((0, TILT_ARM))).hull()


def cross_pocket():
    """Kreuzhorn mit verjüngten Längsarmen und runden Enden."""
    across = CS.square((2 * PAN_X, 2 * PAN_RX), center=True)
    for side in (-1, 1):
        across += CS.circle(PAN_RX, 40).translate((side * PAN_X, 0))
    # Tangente vom Ansatz an den Kreis am Ende des Längsarms
    length = PAN_Y - PAN_RX
    angle = np.arccos(PAN_RY / np.hypot(PAN_ROOT, length)) - np.arctan2(length, PAN_ROOT)
    x, y = PAN_RY * np.cos(angle), PAN_Y + PAN_RY * np.sin(angle)
    arm = CS([[(-PAN_ROOT, PAN_RX), (PAN_ROOT, PAN_RX), (x, y), (-x, y)]], NZ)
    arm += CS.circle(PAN_RY, 40).translate((0, PAN_Y))
    return across + arm + arm.rotate(180)


def pan_hub():
    """Abgestufte Aufnahme mit Boden, vier Schraublöchern und Horntasche."""
    floor = HUB_FLOOR
    base = rrc(51.2, 62.3, 3.6).extrude(floor - 2.8 - 9).translate((0, -0.55, 9))
    base += rrc(50, 61.1, 3).extrude(3.8).translate((0, -0.55, floor - 2.8))
    base += cylz(21, floor + 1, HUB_RIM, n=110)
    base -= cylz(19, floor + 3, HUB_RIM + 1, n=104)
    for x in (-20.71, 20.71):
        for y in (-24.85, 24.85):
            base -= cylz(1.4, floor - 2.8, floor + 2, x, y, 28)
    for x, y in ((PAN_X, 0), (-PAN_X, 0), (0, PAN_Y), (0, -PAN_Y)):
        base -= cylz(0.8, 8, floor, x, y, 24)
        base -= cylz(1, floor - 2.8, floor + 0.1, x, y, 24)
    pocket = cross_pocket().extrude(HUB_RIM - floor + 2).translate((0, 0, floor - 0.5))
    relief = box(-PAN_ROOT - 0.18, -5.75, floor - 1, PAN_ROOT + 0.18, 5.75, floor + 0.1)
    return base - (pocket ^ relief) - (pocket ^ box(-22, -22, floor, 22, 22, HUB_RIM + 1))
