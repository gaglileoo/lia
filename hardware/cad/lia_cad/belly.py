"""Bauch: unten ESP32, Verstärker, Sicherungen und Lautsprecher, oben Raspberry Pi und Mikrofon.

Die Teile werden mit zwei Schrauben M3 x 10 von hinten verbunden, vier Noppen am Steckring
halten sie schon beim Zusammenstecken. Masse der Halterungen: params.py, Lage: layout.py.
"""

from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

from . import layout as at
from .features import (
    ROUND,
    board_tray,
    disc_pocket,
    extrude,
    nut_pocket,
    nut_slider,
    plate,
    polar,
    radial,
    radial_hole,
    sector,
    slot,
    tie_anchor,
    vent_field,
    wall_clip,
)
from .geometry import NZ, box, cylz, rev, xcyl, yp
from .params import (
    AMPLIFIER,
    AMPLIFIER_HOLDER,
    COLLAR,
    COVER_H,
    COVER_W,
    COVER_Z,
    DECK_DEPTH,
    DECK_THICKNESS,
    ESP32,
    ESP32_HOLDER,
    FUSE_BOARD,
    FUSE_BOARD_HOLDER,
    M3_HEAD,
    M3_HOLE,
    MAINS_CABLE,
    MICROPHONE,
    MICROPHONE_HOLDER,
    RING_CLEARANCE,
    SEAM_GAP,
    SEAM_Z,
    SPEAKER,
    SPEAKER_HOLDER,
    VENT_D,
    WALL_CABLE,
)
from .shell import SOL, belly_shell, seam

RING_R = 67.15 - RING_CLEARANCE  # Steckring: führt das Oberteil im Unterteil
RING_IN = 64.75
RING_Z = SEAM_Z - DECK_DEPTH  # Unterkante Ring und Zwischenboden
SNAP_Z = RING_Z + 4.0
SNAPS = (0, 90, 180, 270)
SCREW_Z = RING_Z + 4.5
MAINS_Z = COVER_Z - COVER_H / 2 + 1.1  # Unterkante des Netzkabels


# ---------------- Bauch unten ----------------


def belly_bottom():
    body = belly_shell() - rev([[0, 60], [120, 60], [120, seam(120)], [64.68, seam(64.68)], [64.68, -48], [0, -48]])  # fmt: skip
    body -= vent_field(at.VENTS_BOTTOM, VENT_D)

    z = at.LOWER_Z
    body += at.deck_mount(at.LOWER_DECK, z)
    body += at.AMPLIFIER_AT(board_tray(AMPLIFIER, AMPLIFIER_HOLDER), z)
    body += at.FUSE_BOARD_AT(board_tray(FUSE_BOARD, FUSE_BOARD_HOLDER), z)
    body += at.SPEAKER_AT(disc_pocket(SPEAKER, SPEAKER_HOLDER), z)

    for place in at.TIES_LOW:
        body += place(tie_anchor(5), z)
    for place in at.TIES_HIGH:
        body += place(tie_anchor(15), z)
    for deg in at.CLIPS_BOTTOM.values():
        body += wall_clip(WALL_CABLE, -62, deg)
    body += extrude(slot((-57, -20), (-42, -20), 1.8), z - 0.5, z + 10)  # trennt Strom und USB

    for deg in at.BELLY_SCREWS:
        eye = [
            (63.9, SEAM_Z - 4.6),
            (68.6, SEAM_Z - 4.6),
            (68.6, SCREW_Z - 9.4),
            (63.9, SCREW_Z - 4),
        ]
        body += radial(eye, 12, deg)
        body -= radial_hole(M3_HOLE, 61.9, 67, SCREW_Z, deg)
        body -= radial_hole(M3_HEAD, 66.9, 72, SCREW_Z, deg)

    for deg in SNAPS:
        dimple = [(66, SNAP_Z - 2.1), (66.65, SNAP_Z - 2.1), (68.05, SNAP_Z), (66.65, SNAP_Z + 2.1), (66, SNAP_Z + 2.1)]  # fmt: skip
        body -= sector(dimple, 18, deg)
    return body ^ SOL


# ---------------- Bauch oben ----------------


def belly_top():
    z = at.UPPER_Z
    edge = seam(60, SEAM_GAP)
    body = belly_shell() - rev([[0, -200], [120, -200], [120, seam(120, SEAM_GAP)], [60, edge], [0, edge]])  # fmt: skip
    body = _cover_opening(body)
    body += rev(
        [
            [RING_IN, RING_Z],
            [RING_R, RING_Z],
            [RING_R, seam(RING_R, SEAM_GAP)],
            [69, seam(69, SEAM_GAP)],
            [69, SEAM_Z + 3],
            [RING_IN, SEAM_Z + 3],
        ]
    )
    body += _deck()
    body += at.deck_mount(at.UPPER_DECK, z)
    body -= vent_field(at.VENTS_TOP, VENT_D)

    for place in at.TIES_TOP:
        body += place(tie_anchor(5), z)
    for deg in at.CLIPS_TOP.values():
        body += wall_clip(WALL_CABLE, -20, deg, r_in=61.6, r_out=68.6)
    body += extrude(
        slot((-61, -18.5), (-27, -18.5), 1.8), z - 0.5, z + 8
    )  # trennt Strom und Signale

    # Mikrofon hinter einer Rosette von Schalllöchern
    pocket = disc_pocket(MICROPHONE, MICROPHONE_HOLDER, center=at.MICROPHONE_Z - z)
    body += at.MICROPHONE_AT(pocket, z) ^ cylz(RING_R, -200, 200, n=360)
    body -= xcyl(0.9, 64, 74, 0, at.MICROPHONE_Z, 24)
    for deg in range(0, 360, 60):
        body -= xcyl(0.9, 64, 74, 0, 3.6, 24).rotate((deg, 0, 0)).translate((0, 0, at.MICROPHONE_Z))

    body = _mains_cable(body, z)
    body = _screws_top(body, z)

    # Auflagen und Stift für das Schutzdach, unten schräg für den Druck
    body += sector([(59.5, 0.5), (68.5, 0.5), (68.5, -11.5), (59.5, -0.7)], 12, 0)
    for deg in (115, 224):
        body += sector([(61.5, 0.5), (68.5, 0.5), (68.5, -9), (61.5, -0.7)], 12, deg)
    body += cylz(1.4, 0, 2.6, 61.5, 0, 32)

    for deg in SNAPS:
        bump = [
            (RING_R - 1, SNAP_Z - 2.3),
            (RING_R, SNAP_Z - 1.8),
            (RING_R + 0.8, SNAP_Z),
            (RING_R, SNAP_Z + 1.8),
            (RING_R - 1, SNAP_Z + 2.3),
        ]
        body += sector(bump, 14, deg)
    return body ^ SOL


def _deck():
    """Geschlossener Zwischenboden, Kragen um jeden Durchlass halten lose Teile oben."""
    openings = sum((plate(*p) for p in at.PASSAGES.values()), CS())
    disc = cylz(RING_R, RING_Z, RING_Z + DECK_THICKNESS, n=360)
    z = RING_Z + DECK_THICKNESS
    collar = extrude(openings.offset(2, ROUND, circular_segments=48), z - 0.5, z + COLLAR)
    collar ^= cylz(65.5, -200, 200, n=360)
    return disc + collar - extrude(openings, RING_Z - 1, z + COLLAR + 1)


def cover_outline(gap=0.0):
    """Umriss der Wartungsklappe (x, z)."""
    half = (COVER_W - COVER_H) / 2
    return slot((-half, COVER_Z), (half, COVER_Z), COVER_H - 2 * gap)


def _cover_opening(body):
    """Vertiefung und Auflage für die Klappe, Öffnung vor den Buchsen des Pi."""
    body -= yp(cover_outline(), -75, -40)
    ledge = [
        (66.3, -35.5), (68.62, -35.5), (68.68, -33), (69.12, -14.5), (69.36, 2.2),
        (70.3, 3.4), (70.3, 4.7), (65.6, 4.7), (65.6, 1.6), (66.3, 0.4),
    ]  # fmt: skip
    body += sector(ledge, 86, 270)
    # Giebel statt Rechteck: druckt ohne Stützen
    gable = [(-24, -34), (36, -34), (36, -21.4), (10.5, -3.5), (1.5, -3.5), (-24, -21.4)]
    gable = CS([gable], NZ).offset(-2, ROUND, circular_segments=32)
    gable = gable.offset(2, ROUND, circular_segments=32)
    half = (COVER_W - COVER_H) / 2
    opening = gable ^ slot((-half, COVER_Z), (half, COVER_Z), COVER_H - 2.2)
    opening += CS.circle(6.7, 48).translate((-29.6, COVER_Z))  # Schraube der Klappe
    return body - yp(opening, -75, -40)


def _mains_cable(body, z):
    """Netzkabel: Bock und Führung zum Festbinden, schräger Auslauf unter der Klappe."""
    x, d = at.MAINS_X, MAINS_CABLE
    top = (x, MAINS_Z + 9)
    inner = yp(slot((x, MAINS_Z + d / 2 + 0.3), top, d + 0.6), -66.21, -66.2)
    outer = yp(slot((x, MAINS_Z + d / 2 - 1.7), top, d + 5.6), -70.2, -70.19)
    body -= M.hull(inner + outer)
    block = extrude(plate(8, 9, x, -55.5, corner=1), z - 0.5, MAINS_Z - 0.2)
    body += block - box(x - 9, -57.8, MAINS_Z - 6.1, x + 9, -53.2, MAINS_Z - 3.5)
    guide = extrude(plate(9, 8, -33.5, -4, corner=1), z - 0.5, -21)
    return body + guide - box(-35.8, -9, -26.9, -31.2, 1, -24.3)


def _screws_top(body, z):
    """Dome mit Sicherungsmuttern: zwei für den Bauch, einer für die Wartungsklappe."""
    for deg in at.BELLY_SCREWS:
        body += polar(extrude(plate(12.6, 13, 57.3), RING_Z, RING_Z + 9), deg)
        body -= polar(extrude(plate(8, 12.8, 67.6), SEAM_Z - 18.2, SEAM_Z - 4.2), deg)
        body -= radial_hole(M3_HOLE, 54.6, 63.6, SCREW_Z, deg)
        body -= nut_pocket(62.1, SCREW_Z, deg)
    deg = at.COVER_SCREW
    body += polar(extrude(plate(8.6, 9.4, 59.3), z - 0.5, COVER_Z + 5), deg)
    body -= radial_hole(M3_HOLE, 54.6, 63.6, COVER_Z, deg)
    return body - nut_pocket(62.1, COVER_Z, deg)


BELLY_BOTTOM = belly_bottom()
BELLY_TOP = belly_top()
NUT_SLIDER = nut_slider(ESP32, ESP32_HOLDER)
