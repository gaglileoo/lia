"""Wiederverwendbare Konstruktionselemente.

Jede Funktion beschreibt ein Element ohne festen Ort. Halterungen für Platinen liegen mit
ihrer Mitte im Ursprung auf dem Boden (z = 0), die lange Seite zeigt nach x. `Place` setzt sie
an ihren Platz.
Winkel in Grad um die Hochachse: 0 vorne, 90 links, 180 hinten, 270 rechts.
"""

from dataclasses import dataclass

import manifold3d as mf
import numpy as np
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

from .geometry import NZ, box, cylz, rrc, xcyl, xprism, yp
from .params import (
    M3_HOLE,
    M3_NUT,
    Board,
    Disc,
    PocketHolder,
    ScrewPosts,
    SlidingNuts,
    TrayHolder,
)

ROUND = mf.JoinType.Round
SINK = 0.5  # so tief steckt jedes Element im Boden, damit es sicher verschmilzt


@dataclass(frozen=True)
class Place:
    """Lage auf einem Boden: Mitte (x, y) und Drehung."""

    x: float
    y: float
    deg: float = 0.0

    def __call__(self, solid, z=0.0):
        return solid.rotate((0, 0, self.deg)).translate((self.x, self.y, z))


# ---------------- Formen ----------------


def plate(w, h, x=0.0, y=0.0, corner=0.0):
    """Rechteck mit Mitte (x, y), auf Wunsch mit runden Ecken."""
    shape = rrc(w, h, corner) if corner else CS.square((w, h), center=True)
    return shape.translate((x, y))


def slot(p0, p1, width):
    """Langloch zwischen zwei Punkten."""
    dot = CS.circle(width / 2, 64)
    return CS.batch_hull([dot.translate(p0), dot.translate(p1)])


def extrude(shape, z0, z1):
    return shape.extrude(z1 - z0).translate((0, 0, z0))


def polar(solid, deg):
    return solid.rotate((0, 0, deg))


def radial(profile, width, deg, corner=0.0):
    """Profil (Radius, z) als Rippe der Breite `width` in Richtung `deg`."""
    shape = CS([profile], NZ)
    if corner:
        shape = shape.offset(-corner, ROUND, circular_segments=32).offset(
            corner, ROUND, circular_segments=32
        )
    return polar(yp(shape, -width / 2, width / 2), deg)


def sector(profile, width_deg, deg, n=360):
    """Profil (Radius, z) über `width_deg` Grad um die Hochachse gedreht, Mitte bei `deg`."""
    return polar(M.revolve(CS([profile], NZ), n, width_deg), deg - width_deg / 2)


# ---------------- Schrauben ----------------


def radial_hole(d, r0, r1, z, deg):
    """Bohrung von aussen zur Hochachse hin."""
    return polar(xcyl(d / 2, r0, r1, 0, z), deg)


def nut_pocket(r_out, z, deg, sw=M3_NUT, depth=4.3, up=12.0):
    """Sechskanttasche hinter einer radialen Schraube, Mutter von oben einlegen."""
    pts = [(-sw / 2, -0.2887 * sw), (0, -0.577 * sw), (sw / 2, -0.2887 * sw), (sw / 2, up), (-sw / 2, up)]  # fmt: skip
    return polar(xprism(CS([pts], NZ), r_out - depth, r_out).translate((0, 0, z)), deg)


# ---------------- Kabel ----------------


def tie_anchor(height=5.0):
    """Öse für Kabelbinder: Block 5 x 11 mm, der Tunnel liegt 2,4 mm unter der Oberkante."""
    block = extrude(plate(5, 11, corner=1), -SINK, height)
    return block - box(-4.5, -2.5, height - 5, 4.5, 2.5, height - 2.4)


def wall_clip(d, z, deg, r_in=61.4, r_out=68.0, width=10.0, height=8.0):
    """Clip an der Innenwand: senkrechtes Kabel von innen eindrücken, unten schräg für den Druck."""
    profile = [
        (r_in, z - height),
        (r_out, z - height - (r_out - r_in) * 1.1),
        (r_out, z),
        (r_in, z),
    ]
    groove = CS.circle(d / 2, 48).translate((64.4, 0)) + plate(6, d - 1.4, 61.4, 0)
    return radial(profile, width, deg, corner=0.8) - polar(extrude(groove, z - 16, z + 1), deg)


# ---------------- Halterungen ----------------


def board_tray(board: Board, holder: TrayHolder):
    """Vier feste Ecken mit Auflage. In der Mitte ein Steg mit Tunnel: Der Kabelbinder läuft
    längs unter der Platine durch und hält sie von oben fest."""
    c, w, h = holder.clearance, holder.wall, holder.standoff
    lx, ly = board.length + 2 * c, board.width + 2 * c
    outer = plate(lx + 2 * w, ly + 2 * w, corner=0.8)
    gaps = plate(lx - 2 * holder.leg, 200) + plate(200, ly - 2 * holder.leg)
    top = h + board.thickness + holder.lip
    corners = extrude(outer - gaps, -SINK, top) - extrude(plate(lx, ly), h, top + 1)
    bridge = extrude(plate(6, 7), -SINK, h - 0.6) - box(-4, -2, 0, 4, 2, h - 2)
    return corners + bridge


def screw_posts(board: Board, holder: ScrewPosts):
    """Säulen im Lochbild. Sacklöcher, damit keine Schraube durch den Boden reicht."""
    solid = M()
    for x, y in hole_pattern(board):
        solid += cylz(holder.diameter / 2, -SINK, holder.standoff, x, y, 48)
        solid -= cylz(holder.core / 2, 0, holder.standoff + 1, x, y, 32)
    return solid


def sliding_nut_sockets(board: Board, holder: SlidingNuts):
    """Vier Sockel, seitlich offen für die Mutternschieber."""
    h, deck, ch = holder.standoff, holder.standoff - holder.deck, holder.channel
    solid = M()
    for x, y in hole_pattern(board):
        s = np.sign(y)
        socket = extrude(plate(ch + 4, 14.2, x, y - s * 1.6, corner=1), -SINK, h)
        socket -= extrude(plate(ch, 14.2, x, y + s * 0.4), 0, deck)
        socket -= extrude(plate(ch, holder.window, x, y), 0, deck + 0.3)  # druckt ohne Stützen
        solid += socket - extrude(plate(holder.window, holder.window, x, y), deck, h + 1)
    return solid


def nut_slider(board: Board, holder: SlidingNuts):
    """Hält die Mutter und lässt sich unter der Platine verschieben. Oberkante bei z = 0."""
    height = holder.standoff - 2.6
    grip = (board.width - board.holes[1]) / 2 + 0.5
    shape = plate(10, holder.slider, corner=0.8) + plate(grip, 6, grip / 2, corner=0.8)
    nut = CS.circle(5.7 / np.sqrt(3), 6).rotate(30)
    return extrude(shape, -height, 0) - extrude(nut, -height - 1, -1.2) - cylz(M3_HOLE / 2, -2, 1)


def disc_pocket(disc: Disc, holder: PocketHolder, center=None):
    """Senkrechte Tasche für ein rundes Bauteil, von oben einstecken. Die Vorderseite des
    Bauteils zeigt nach +x und liegt bei x = 0. `center`: Höhe der Mitte über dem Boden,
    ohne Angabe so tief wie möglich."""
    r = disc.diameter / 2 + holder.clearance
    back = -disc.depth - 2 * holder.clearance
    z = pocket_center(disc, holder) if center is None else center
    top = z + holder.rise
    body = box(back - holder.face, -r - holder.wall, -SINK, holder.face, r + holder.wall, top)
    seat = xprism(slot((0, z), (0, top + r), 2 * r), back, 0)
    opening = slot((0, z), (0, top + r), disc.diameter - 2 * holder.lip)
    return body - seat - xprism(opening, back - holder.face - 1, holder.face + 1)


def pocket_center(disc: Disc, holder: PocketHolder):
    return holder.wall + disc.diameter / 2 + holder.clearance


def hole_pattern(board: Board):
    dx, dy = board.holes
    return [(board.hole_shift + sx * dx / 2, sy * dy / 2) for sx in (1, -1) for sy in (1, -1)]


# ---------------- Lüftung ----------------


def vent_field(rows, d, r=70.3, pitch=3.1):
    """Versetztes Lochfeld hinten in der Wand. rows: {Höhe: äusserste Spalte}.
    Die Löcher folgen der Rundung und wirken von hinten gleichmässig."""
    out = M()
    for z, last in rows.items():
        for k in range(-last, last + 1, 2):
            a = k * pitch / r
            hole = CS.circle(d / 2, 32).scale((np.cos(a), 1)).translate((r * np.sin(a), z))
            out += xprism(hole, -90, -45)
    return out
