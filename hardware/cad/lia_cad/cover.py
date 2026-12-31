"""Wartungsklappe hinter den Buchsen des Pi und Schutzdach über dem Pi."""

from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

from . import layout as at
from .belly import MAINS_Z, cover_outline
from .features import extrude, plate, polar, radial_hole, sector, slot
from .geometry import cylz, rev, xcyl, yp
from .params import (
    COVER_GAP,
    COVER_Z,
    M3_HEAD,
    M3_HOLE,
    MAINS_CABLE,
    ROOF_CABLE,
    ROOF_CLEARANCE,
    ROOF_RIM,
    ROOF_THICKNESS,
)
from .shell import belly_shell


def service_cover():
    """Ausschnitt aus der Torsowand, dadurch bündig. Vorne greift eine Zunge hinter die Auflage,
    hinten hält eine Schraube M3 x 10."""
    skin = belly_shell() ^ yp(cover_outline(COVER_GAP), -100, 0)
    inner = [(0, -40), (68.85, -40), (68.93, -33), (69.37, -14.5), (69.61, 1.9), (70.55, 3), (70.55, 20), (0, 20)]  # fmt: skip
    body = skin - rev(inner)

    # Rippen hinter der Haut folgen dem Giebel der Öffnung: (Höhe, Dicke, Winkel, Mitte)
    for z, h, width, deg in (
        (-29.6, 3.4, 43.8, 273.3),
        (-25.0, 6.2, 49.4, 276.1),
        (-18.5, 7.2, 31.5, 275.75),
        (-11.5, 7.2, 14.2, 275.5),
    ):
        rib = [(67.2, z - h / 2), (70, z - h / 2), (70, z + h / 2), (67.2, z + h / 2)]
        body += sector(rib, width, deg)

    deg = at.COVER_SCREW
    body += polar(xcyl(5.7, 63.9, 70.4, 0, COVER_Z, 64), deg)

    ring = CS.circle(69.8, 360) - CS.circle(63.5, 360)
    hook = CS.circle(65.95, 360) - CS.circle(63.5, 360)
    tongue = (ring ^ plate(4.3, 30, 32.1, -60)) + (hook ^ plate(10.5, 30, 35.75, -60))
    body += extrude(tongue, -27.4, -20.8)

    # Bogen für das Netzkabel, Kanten beidseitig gebrochen
    x, d = at.MAINS_X, MAINS_CABLE
    ends = (x, -50), (x, MAINS_Z + d / 2)
    narrow, wide = slot(*ends, d + 0.6), slot(*ends, d + 8.6)
    body -= yp(narrow, -75, -55)
    for y0, y1 in ((-67.4, -71.4), (-66.6, -62.6)):
        body -= M.hull(yp(narrow, y0, y0 + 0.01) + yp(wide, y1, y1 + 0.01))

    body -= radial_hole(M3_HOLE, 61.9, 67, COVER_Z, deg)
    return body - radial_hole(M3_HEAD, 66.9, 72, COVER_Z, deg)


def roof():
    """Hält Münzen, Finger und Tropfen aus der Halsöffnung vom Pi fern. Drei Füsse unter der
    Nabe der Schulter verhindern, dass es hochkommt."""
    r, z = 65.5 - ROOF_CLEARANCE, 0.6
    top, rim = z + ROOF_THICKNESS, z + ROOF_THICKNESS + ROOF_RIM
    cable = plate(*ROOF_CABLE, 56, 0, corner=4).rotate(221)  # neben der Kerbe der Schulter
    disc = CS.circle(r, 360)
    body = extrude(disc - cable - CS.circle(1.9, 32).translate((61.5, 0)), z, top)
    body += extrude(disc - CS.circle(r - 1.8, 360), top - 0.2, rim)
    body += extrude((cable.offset(1.8, circular_segments=48) ^ disc) - cable, top - 0.2, rim)
    for deg in (60, 180, 300):
        body += polar(cylz(4, top - 0.2, 8.7, 29), deg)
    return body


SERVICE_COVER = service_cover()
ROOF = roof()
