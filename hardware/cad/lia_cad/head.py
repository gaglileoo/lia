"""Kopf: Kopfplatte (mit Tilt-Aufnahme aus einem Stück), Gesicht, Hinterkopf, Steck- und Spreizstifte.

- Kopfplatte: unterster Teil der Kopfform, Unterseite als glatte Kuppel bis zur Servo-Auflage,
  2 Schwalbenschwanz-Nuten für den Hinterkopf, Kabelauslass hinten, kopfüber stützenfrei druckbar.
- Gesicht: steht mit 2 Steckstiften auf der Platte; das Display klickt von hinten in die Tasche.
- Hinterkopf: gleitet mit 2 Zungen in die Nuten, 3 Spreizstifte ins Gesicht, 2x M3x10 von unten
  mit Sicherungsmuttern.
"""

import manifold3d as mf
import numpy as np
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

from . import head_shape
from .dome import build_dome
from .geometry import NZ, box, cylz, largest, rrc, tdx, xcyl, xpr, xprism, yprismw
from .params import ACT, AXW, BACK_CROWN, HEAD_SCALE, HEAD_WALL, HEADX, MOD, Z_SEAT, ZA, ZB0
from .tilt_mount import TILT_MOUNT, TILT_SERVO

# ---------------- Kopfform und Displayfeld ----------------
THETA = 3.5  # Neigung des Displayfelds (oben nach hinten)
FACE0 = 46.9  # Feldfläche rel. Kopfmitte auf Höhe Displaymitte, vor dem Neigen
TFR, FOAM = 1.2, 0.5  # Rahmenstärke am Fenster, Schaumstreifen
FIELD = (80.0, 54.0, 6.0)  # Displayfeld (Breite, Höhe, Radius)
DCH = 10.0  # Mulde mit 45°-Wand
ACTOFF = 2.2  # Bildbereich sitzt auf der Platine 2.2 mm Richtung +y
DDY = -ACTOFF  # Display-Halter verschoben -> Bild in Gesichtsmitte
TOUCH = (72.4, 48.0)  # Fenster: Bildfläche + ~0.5 mm rundum
CK = 0.5  # Spiel Displayplatine
# Beide Schalen verwenden dieselben Leitkurven.
O0 = head_shape.mesh(M, mf, *head_shape.surface(0.75)[:2])
HX_, HY_, HZ_ = np.array([55.7, 58.3, 53.4]) * HEAD_SCALE
ZHC = ZB0 + HZ_  # Kopfmitte z: Kopf liegt mit der flachen Unterseite auf der Platte
MCZ = ZHC + 3.25  # Displaymitte


def inner(w):
    return O0.scale((1 - w / HX_, 1 - w / HY_, 1 - w / HZ_)).translate((HEADX, 0, ZHC))


OUTER = O0.translate((HEADX, 0, ZHC))
FX = HEADX + FACE0


def loc(m):
    """Lokales Display-Koordinatensystem (Front x=0, Displaymitte y=z=0) -> Welt."""
    return m.rotate((0, -THETA, 0)).translate((FX, 0, MCZ))


def locd(m):
    """Alles, was am Display hängt (Tasche, Wände, Federarme)."""
    return loc(m.translate((0, DDY, 0)))


PX = MOD[0] / 2
XG_ = -TFR - FOAM  # Glas lokal
ZS_ = -MOD[1] / 2
_frame = (TOUCH[0] + 2 * TFR + 0.4, TOUCH[1] + 2 * TFR + 0.4)
WIN = loc(
    (
        xprism(CS.square(TOUCH, center=True), -TFR - 0.1, -TFR)
        + xprism(CS.square(_frame, center=True), 0, 0.2)
    ).hull()
    + xprism(CS.square(_frame, center=True), 0.1, 20)
)
FIELDCUT = loc(
    (
        xprism(rrc(*FIELD), 0, 0.01)
        + xprism(rrc(FIELD[0] + 2 * DCH, FIELD[1] + 2 * DCH, FIELD[2] + DCH), DCH, DCH + 0.01)
    ).hull()
)

# ---------------- Gesicht: Hohlraum stützenfrei ----------------
DT = 6.0  # Display Glas + Platine (nachmessen)
XB = XG_ - DT  # Platinen-Rückseite (lokal)
XS, GS = 22.0, 0.2  # Trennebene Gesicht/Hinterkopf, Fuge
ZC = ZB0 + 3.0
INN = inner(HEAD_WALL)


def yl(pts, y0, y1):
    return loc(yprismw(CS([pts], NZ), y0, y1))


def yld(pts, y0, y1):
    return locd(yprismw(CS([pts], NZ), y0, y1))


FRONT = box(XS, -200, -200, 200, 200, 400)
FLB = box(-200, -200, -200, 200, 200, ZC)
CAPR = loc(box(-4, -300, -300, 300, 300, 300))  # Frontkappe massiv
WEDR = yl(
    [(-4, -ZS_ + 0.6), (-110, -ZS_ + 0.6 + 1.45 * 106), (-110, 400), (200, 400), (200, -ZS_ + 0.6)],
    -200,
    200,
)  # 55°-Keil über dem Display
_cm = [
    (XB - 0.5, -ZS_ + 1.0),
    (XB - 120.5, -ZS_ + 1.0 + 120 * np.tan(np.radians(60))),
    (XB - 120.5, 400),
    (XB - 0.5, 400),
]  # Mitte: 60° steigend (Einschubweg Display frei)
_cs = [
    (XB - 0.5, -ZS_ + 1.0),
    (XB - 120.5, -ZS_ + 1.0 - 120 * np.tan(np.radians(50))),
    (XB - 120.5, 400),
    (XB - 0.5, 400),
]  # neben dem Display: 50° fallend
CEIL = yld(_cm, -PX - 0.63, PX + 0.63) + yld(_cs, PX + 0.37, 200) + yld(_cs, -200, -PX - 0.37)
_k = np.tan(np.radians(50))
for s_ in (1, -1):  # Ecken über dem Display: Keil, der zur Seite 50° abfällt
    tri = CS(
        [
            [
                (s_ * (PX + 0.6), -ZS_ + 0.5),
                (s_ * (PX + 0.6 - 60), -ZS_ + 0.5 + 60 * _k),
                (s_ * (PX + 0.6), -ZS_ + 0.5 + 60 * _k),
            ]
        ],
        NZ,
    )
    CEIL += locd(
        tri.extrude(XB - 0.45 + 40).transform(
            np.array([[0, 0, 1, -40], [1, 0, 0, 0], [0, 1, 0, 0]], np.float32)
        )
    )
HOLLOW = (INN - CAPR - WEDR - CEIL - FLB) ^ FRONT

ZP = 88.0  # Oberkante Kopfplatte = Unterkante Gesicht/Hinterkopf
YR = 25.0  # Nuten/Zungen bei y = ±25
DY = 14.0  # Steckstifte Gesicht -> Platte bei y = ±14
DX = 31.0
FACE = (OUTER ^ FRONT ^ box(-200, -200, ZP, 200, 200, 400)) - HOLLOW

# Seitenwände neben dem Display + Federarme mit Rasthaken (Display klickt von hinten ein)
SPX0, SPX1 = XB - 8.0, -3.9
SPY0, SPY1 = PX + 0.45, PX + 5.8
ARX0, ARX1 = XB - 4.0, XB
ARY0, ARY1 = PX + 0.5, PX + 1.9
ARZ0, ARZ1 = -30.0, 20.0
HOOKZ = (-14.0, 15.0)  # frei von Stiftleiste, Buchse und Ecken
SIDEW, SLOTW, ARMS = M(), M(), M()
for s_ in (1, -1):

    def yb(y0, y1, s=s_):
        return (min(s * y0, s * y1), max(s * y0, s * y1))

    a, b = yb(SPY0, SPY1)
    SIDEW += locd(box(SPX0, a, -70, SPX1, b, 33.07))
    a, b = yb(ARY0 - 0.4, ARY1 + 1.7)
    SLOTW += locd(
        M.hull(
            box(ARX0 - 0.7, a, ARZ0, ARX1 + 2.0, b, ARZ1 + 0.8)
            + box(
                ARX0 - 0.7,
                (a + b) / 2 - 0.05,
                ARZ0,
                ARX1 + 2.0,
                (a + b) / 2 + 0.05,
                ARZ1 + 0.8 + (b - a) / 2 * 1.2,
            )
        )
    )  # Schlitz oben mit Spitzdach
    a, b = yb(ARY0, ARY1)
    ARMS += locd(box(ARX0, a, ARZ0 - 1, ARX1, b, ARZ1))
    for zc in HOOKZ:  # Rastfläche 39° drückt die Platine nach vorn, Unterseite 45°
        tri = CS(
            [
                [
                    (XB - 0.6, s_ * (PX - 1.6)),
                    (XB - 0.6 + 2.4 * 0.8, s_ * (ARY0 + 0.3)),
                    (XB - 3.2, s_ * (ARY0 + 0.3)),
                ]
            ],
            NZ,
        )
        foot = CS(
            [
                [
                    (XB - 3.2, s_ * (ARY0 + 0.3)),
                    (XB - 0.6 + 2.4 * 0.8, s_ * (ARY0 + 0.3)),
                    (XB - 0.6 + 2.4 * 0.8, s_ * (ARY0 + 0.35)),
                    (XB - 3.2, s_ * (ARY0 + 0.35)),
                ]
            ],
            NZ,
        )
        ARMS += locd(
            M.hull(
                tri.extrude(4.0).translate((0, 0, zc - 2.0))
                + foot.extrude(0.1).translate((0, 0, zc - 2.0 - 2.6))
            )
        )
SIDEW = ((SIDEW - SLOTW) ^ inner(2.6)) ^ box(XS + 0.5, -200, ZC - 0.5, 200, 200, 400)
FACE += SIDEW
FACE -= FIELDCUT + WIN
POCKET = locd(
    box(-70, -PX - 0.3, ZS_ - 0.3, XG_ + FOAM, PX + 0.3, -ZS_ + 0.3)
)  # Displaytasche, hinten offen
POCKET += yld(
    [
        (XG_ + FOAM - 0.03, -ZS_ + 0.23),
        (-4.63, -ZS_ + 0.23 + (XG_ + FOAM + 4.6) * np.tan(np.radians(50))),
        (-4.63, -ZS_ + 0.23),
    ],
    -PX - 0.27,
    PX + 0.27,
)  # Taschendecke im Rahmen 50°
FACE -= POCKET
FACE += ARMS ^ INN
FACE ^= box(-200, -200, ZP, 200, 200, 400)

# ---------------- Kopfplatte ----------------
# Nut (Schwalbenschwanz mit 50°-Spitzdach) und Zunge des Hinterkopfs
GH, GD, GN, GW = 0.8, 2.2, 2.5, 3.8
TD = 2.0
TN = GN - 0.3
TW = TN + (GW - GN) * (TD - GH) / (GD - GH)
NSP = 0.3  # Nut je Seite breiter als die Zunge
EF, EH = 0.4, 0.5  # Fase an der Nut-Öffnung (Elefantenfuss)
GNP, GWP = GN + NSP, GW + NSP
PZ = ZP + 4.0  # Höhe der Spreizstifte unten

# Funktionsfläche unter der Platte (Tilt-Servo + Tilt-Aufnahme), Ecken gerundet
_sh = sum((TILT_MOUNT.slice(z) for z in np.arange(55.5, ZA - 1.75, 0.25)), CS()) + sum(
    (TILT_SERVO.slice(z) for z in np.arange(56.0, 68.1, 0.5)), CS()
)
_F = _sh.offset(1.5, mf.JoinType.Round, circular_segments=48)
for d in (4, -4, -2, 2):
    _F = _F.offset(d, mf.JoinType.Round, circular_segments=48)
FOOTPRINT = max(_F.to_polygons(), key=lambda p: abs(CS([p]).area()))


def _sector(th, a, b, w=50, e=25):
    """Rücksektor (um 180°) -> a, sonst b, weich überblendet."""
    d = np.abs(((th - 180 + 180) % 360) - 180)
    t = np.clip((d - w) / e, 0, 1)
    t = t * t * (3 - 2 * t)
    return a * (1 - t) + b * t


DOME = build_dome(
    OUTER, Z_SEAT, ZP, [FOOTPRINT], (HEADX, 1.5), M, mf,
    S0=lambda th: _sector(th, 0.3, 0.2), Z1=lambda th: _sector(th, 82.5, 85.5),
    base_sigma=40.0, FR=12.0, W=2.0,
)[0]  # fmt: skip
MOUNT_BELOW = (TILT_MOUNT ^ box(-200, -200, 0, 200, 200, ZA - 1.6)) ^ CS([FOOTPRINT], NZ).offset(
    -0.3, mf.JoinType.Round
).extrude(100)
PLATE = DOME + (OUTER ^ box(-200, -200, ZP - 0.3, 200, 200, ZP)) + MOUNT_BELOW

CABLE = M.hull(
    box(-40, -6, Z_SEAT - 3, -28.2, 6, ZP + 1) + box(-50, -9, Z_SEAT - 3, -36, 9, ZP + 1)
)  # Kabelauslass
SX, SY = -40.0, 34.0  # 2x M3x10 Kopfplatte -> Hinterkopf
ZSEAT = 84.5  # Auflage Schraubenkopf
ZIN0 = ZP + 1.5  # Unterkante Sicherungsmutter
BOSSH = 6.0  # Domhöhe
for s_ in (1, -1):  # kopfüber gedruckt: Senkung zeigt nach oben, stützenfrei
    PLATE -= cylz(1.7, ZSEAT - 0.1, ZP + 0.1, SX, s_ * SY, 32) + cylz(
        3.1, 40, ZSEAT, SX, s_ * SY, 48
    )
PLATE -= CABLE
for s_ in (1, -1):
    y = s_ * YR
    _t50 = np.tan(np.radians(50))
    groove = [
        (y - GNP - EF, ZP + 1), (y + GNP + EF, ZP + 1), (y + GNP + EF, ZP), (y + GNP, ZP - EH), (y + GNP, ZP - GH),
        (y + GWP, ZP - GD), (y, ZP - GD - GWP * _t50), (y - GWP, ZP - GD), (y - GNP, ZP - GH), (y - GNP, ZP - EH),
        (y - GNP - EF, ZP),
    ]  # fmt: skip
    PLATE -= xpr(groove, -80, XS - GS - 0.1)  # hinten offen, vorne Anschlag
    funnel = [
        (y - GNP - 0.6, ZP + 1), (y + GNP + 0.6, ZP + 1), (y + GNP + 0.6, ZP - GH), (y + GWP + 0.6, ZP - GD),
        (y, ZP - GD - GWP * _t50 - 0.6), (y - GWP - 0.6, ZP - GD), (y - GNP - 0.6, ZP - GH),
    ]  # fmt: skip
    PLATE -= xpr(funnel, -80, -41)  # Einführtrichter hinten
    PLATE -= cylz(2.2, ZP - 6.0, ZP + 1, DX, s_ * DY, 32) + M.cylinder(
        2.2 * _t50, 0.05, 2.2, 32
    ).translate((DX, s_ * DY, ZP - 6.0 - 2.2 * _t50 + 0.01))  # Steckstift-Sackloch Ø4.4, Spitze 50°

# ---------------- Gesicht: Blöcke für Steckstifte und Spreizstifte ----------------
ZT = 171.0  # obere Verbindung Gesicht -> Hinterkopf
SPR, SPF, SPH = 2.0, 5.7, 7.0  # Spreizstift: Radius, Länge Gesicht, Länge Hinterkopf
SFL = 1.7  # Abflachung oben/unten (liegend drucken)
SBL, SBR, SBW = XS - SPH + 1.8, 2.35, 0.6  # Wulst: Mitte (Welt x), Radius, halbe Breite
FHR, HHR, HGR = 2.1, 2.15, 2.45  # Loch Gesicht, Loch Hinterkopf, Ringnut
OI5 = inner(0.5)


def facehole(y, z):
    """Klemmsitz im Gesicht: Tropfenloch mit Fase und 4 Quetschrippen."""
    h = tdx(FHR, XS - 0.5, XS + SPF + 0.6, y, z) + M.cylinder(
        1.15, FHR + 1.1, FHR - 0.05, 40
    ).rotate((0, 90, 0)).translate((XS - 0.5, y, z))
    for k in (30, 150, 210, 330):
        a = np.radians(k)
        h -= xcyl(
            0.37,
            XS + 1.2,
            XS + SPF + 0.73,
            y + (SPR + 0.27) * np.cos(a),
            z + (SPR + 0.27) * np.sin(a),
            12,
        )
    return h


def hoodhole(y, z):
    """Loch im Hinterkopf mit Ringnut: der Wulst des Spreizstifts rastet ein."""
    x0, xb = XS - GS, SBL
    h = xcyl(HHR, XS - SPH - 1.0, x0 + 0.1, y, z, 40) + M.cylinder(0.5, HHR, HHR + 0.5, 40).rotate(
        (0, 90, 0)
    ).translate((x0 - 0.5, y, z))
    h += xcyl(HGR, xb - SBW, xb + SBW, y, z, 40)
    h += M.cylinder(HGR - HHR, HGR, HHR, 40).rotate((0, 90, 0)).translate(
        (xb + SBW, y, z)
    ) + M.cylinder(HGR - HHR, HHR, HGR, 40).rotate((0, 90, 0)).translate(
        (xb - SBW - (HGR - HHR), y, z)
    )
    h += M.cylinder(HHR, HHR, 0.05, 40).rotate((0, -90, 0)).translate((XS - SPH - 1.0 + 0.01, y, z))
    return h


def spread_pin():
    """Spreizstift: Gesichtsseite Klemmsitz, Hinterkopfseite geschlitzt mit Wulst. x=0: Hinterkopf-Spitze."""
    length = SPH + GS + SPF
    prof = [
        (0, 0),
        (0, SPR - 0.5),
        (0.5, SPR),
        (length - 0.5, SPR),
        (length, SPR - 0.5),
        (length, 0),
    ]
    c = SBL - (XS - SPH)
    bead = [
        (c - SBW - (SBR - SPR) / np.tan(np.radians(30)), SPR), (c - SBW, SBR), (c + SBW, SBR), (c + SBW + (SBR - SPR), SPR),
    ]  # fmt: skip
    pr = sorted(prof + [(max(0.5, u), v) for u, v in bead], key=lambda q: q[0])
    body = CS([[(v, u) for u, v in pr]], NZ).revolve(64).rotate((0, 90, 0))
    body = body ^ box(-1, -5, -SFL, length + 1, 5, SFL)
    body -= M.hull(
        box(-1, -0.55, -5, 7.0, 0.55, 5) + xcyl(0.55, 7.0, 7.6, 0, 0, 16).scale((1, 1, 10))
    )  # Schlitz
    return body


FBK, FHOL = M(), M()
for s_ in (1, -1):
    y = s_ * YR
    a, b = (8.0, YR + 6) if s_ > 0 else (-YR - 6, -8.0)
    FBK += box(XS, a, ZP, XS + 40, b, ZP + 10) ^ OI5
    FHOL += cylz(2.05, ZP - 0.01, ZP + 6.5, DX, s_ * DY, 32) + M.cylinder(
        2.05 * np.tan(np.radians(50)), 2.05, 0.05, 32
    ).translate((DX, s_ * DY, ZP + 6.49))  # Steckstift Ø4.1, Spitze 50°
    FHOL += facehole(y, PZ)
FBK += box(XS, -YR, ZP, XS + 40, YR, ZP + 3.0) ^ OI5  # Bodenplatte verbindet beide Blöcke
FBK -= FIELDCUT + WIN
FBK += (
    M.hull(
        box(XS, -6, ZT - 3.5, XS + SPF + 3.0, 6, 200)
        + box(XS, -0.3, ZT - 3.5 - 6 * _k, XS + SPF + 3.0, 0.3, 200)
    )
    ^ OI5
) - POCKET
FHOL += facehole(0.0, ZT)
FACE = largest((FACE + (FBK - POCKET)) - FHOL)

# ---------------- Hinterkopf ----------------
ON0, _, _ = head_shape.build(
    M, mf, HEADX=HEADX, ZHC=ZHC, XS=XS, ZP=ZP,
    SIG=12.0, CROWN=BACK_CROWN, zb=(88.0, 118.0), xb=(21.0, -14.0), ear=(-7.0, 124.6, 25.0, 8.0),
)  # fmt: skip
ON = ON0.translate((HEADX, 0, ZHC))
CAVH = ON0.scale((1 - HEAD_WALL / HX_, 1 - HEAD_WALL / HY_, 1 - HEAD_WALL / HZ_)).translate((HEADX, 0, ZHC))
HOOD_BACK = (ON - CAVH) ^ box(-200, -200, ZP, XS - GS, 200, 400)
BEAMS, HOLES = M(), M()
for s_ in (1, -1):
    y = s_ * YR
    BEAMS += box(-60, y - 5, ZP, XS - GS, y + 5, ZP + 6) ^ ON
    BEAMS += (
        box(XS - GS - 12, y - 5, ZP, XS - GS, y + 5, ZP + 10) ^ ON
    )  # vorne hoch: Loch für den Spreizstift

    def neck(c, y=y):
        return [
            (y - TN + c, ZP + 0.5),
            (y + TN - c, ZP + 0.5),
            (y + TN - c, ZP - GH - 0.01),
            (y - TN + c, ZP - GH - 0.01),
        ]

    def foot(c, y=y):
        return [
            (y - TN + c, ZP - GH),
            (y + TN - c, ZP - GH),
            (y + TW - c, ZP - TD + c),
            (y - TW + c, ZP - TD + c),
        ]

    tongue = M()
    for pr in (neck, foot):  # Schwalbenschwanz ist nicht konvex -> Hals und Fuss getrennt hüllen
        tongue += M.hull(xpr(pr(0), -42, XS - GS - 2.3) + xpr(pr(0.4), -42, XS - GS - 0.3))
    nn = np.array([TD - GH, TW - TN]) / np.hypot(TD - GH, TW - TN)
    for sg in (1, -1):  # kleine Rippen an der Zunge (straffer Sitz)
        cy = y + sg * ((TN + TW) / 2 + nn[0] * 0.05)
        cz = ZP - (GH + TD) / 2 + nn[1] * 0.05
        tongue += xcyl(0.35, XS - GS - 14, XS - GS - 2.5, cy, cz, 12)
    BEAMS += tongue
    HOLES += hoodhole(y, PZ)
BEAMS += box(XS - SPH - 5.0, -7, ZT - 6, XS - GS, 7, 200) ^ ON  # Dom oben
HOLES += hoodhole(0.0, ZT)

# 2x M3x10 von unten durch die Kopfplatte in Sicherungsmuttern M3 (SW 5.5) im Hinterkopf
NUT_SW, CHAMF = (
    6.0,
    0.5,
)  # Tasche SW 6.0: Mutter geht von Hand hinein, dreht nicht mit (Eckmass 6.35)


def _nut_pocket(sw):
    r, h = sw / np.sqrt(3), sw / 2
    return CS.circle(r, 6).rotate(30) + CS(
        [[(-h, -r / 2), (-h - r / 2, 0), (-h, r / 2)]], NZ
    )  # 45°-Spitzdach (-x)


def _tear(r):
    return CS.circle(r, 40) + CS(
        [[(-r * 0.7071, -r * 0.7071), (-r * 1.4142, 0), (-r * 0.7071, r * 0.7071), (0, 0)]], NZ
    )


for s_ in (1, -1):
    pr = CS(
        [
            [
                (SX - 5.5, s_ * 29.5),
                (SX - 5.5, s_ * (SY + 6.0)),
                (SX + 5.5, s_ * (SY + 6.0)),
                (SX + 5.5 + SY + 6.0 - 29.5, s_ * 29.5),
            ]
        ],
        NZ,
    )
    BEAMS += pr.extrude(BOSSH).translate((0, 0, ZP)) ^ ON
    BEAMS += box(
        -48.0, s_ * SY - 3.5, ZP, -44.0, s_ * SY + 3.5, ZP + BOSSH
    )  # Verstärkung hinter der Muttertasche
    HOLES += (
        _tear(1.7).extrude(ZP + BOSSH + 1 - (ZP - 0.1)).translate((SX, s_ * SY, ZP - 0.1))
    )  # Schraube ganz durch
    HOLES += _nut_pocket(NUT_SW).extrude(ZP + BOSSH + 1 - ZIN0).translate((SX, s_ * SY, ZIN0))
    r0 = NUT_SW / np.sqrt(3)
    k = 2 * CHAMF / np.sqrt(3) / CHAMF
    HOLES += (
        M.cylinder(CHAMF + 1.0, r0, r0 + k * (CHAMF + 1.0), 6)
        .rotate((0, 0, 30))
        .translate((SX, s_ * SY, ZP + BOSSH - CHAMF))
    )
HOOD_BACK = largest((HOOD_BACK + BEAMS) - HOLES)

# ---------------- Stifte ----------------
STECKSTIFT = M.cylinder(12.0, 2.0, 2.0, 32).rotate((0, 90, 0)) - box(
    -1, -5, -5, 13, 5, -1.6
)  # D-Form, liegend drucken
SPREIZSTIFT = spread_pin()
SPREIZSTIFTE = sum(
    (SPREIZSTIFT.translate((XS - SPH, y, z)) for y, z in ((YR, PZ), (-YR, PZ), (0.0, ZT))), M()
)
STECKSTIFTE = sum(
    (STECKSTIFT.rotate((0, -90, 0)).translate((DX, s * DY, ZP - 6.0)) for s in (1, -1)), M()
)  # eingebaut

# ---------------- Display (nur Prüfung und Animation) ----------------
DISPLAY = locd(box(XB, -PX, ZS_, XG_, PX, -ZS_))
HEADER = locd(
    box(XB - 24, 5.5, ZS_ + 1.5, XB, 40.7, ZS_ + 7)
)  # 26-pol. Stiftleiste unten + Dupont-Stecker
SCREEN = loc(box(XG_ - 0.05, -ACT[0] / 2, -ACT[1] / 2, XG_ + 0.05, ACT[0] / 2, ACT[1] / 2))


def tilt(m, a):
    """Teil um die Kippachse drehen (Prüfungen)."""
    return m.translate((0, 0, -AXW)).rotate((0, a, 0)).translate((0, 0, AXW))
