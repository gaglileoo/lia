"""Aussenform des Torsos: Drehkörper aus dem parametrischen Profil, gemeinsam für alle Torsoteile."""

import numpy as np
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

from .geometry import NZ, box, rev, xcyl
from .params import SEAM_Z, TORSO_SCALE, TORSO_WALL, ZB0
from .profiles import torso_profile

K = TORSO_SCALE
W = TORSO_WALL
DZ = ZB0 - 98.78 * K
_pr = torso_profile()
P = np.c_[_pr[:, 0] * K, _pr[:, 1] * K + DZ]
P = P[P[:, 0] >= 48.0]
r0, z0 = P[-1]
RR = 44.5  # Halsöffnung
LIP = [
    (RR + (r0 - RR) * np.cos(t), z0 + (58.0 - z0) * np.sin(t))
    for t in np.linspace(0.15, np.pi / 2, 12)
]
OUTP = np.vstack([P, LIP])
ZBOT, ZTOP = OUTP[0, 1], OUTP[-1, 1]
ZS = 9.0  # Naht Schulter/Bauch
ZFL = 12 * K + DZ
FLOOR = ZFL + 3  # Oberseite des Bodens im Bauch


def offs(Q, w):
    """Profil um w nach innen versetzen."""
    N = np.gradient(Q, axis=0)
    N = np.c_[N[:, 1], -N[:, 0]]
    N /= np.linalg.norm(N, axis=1)[:, None]
    return Q - w * N


def rin(Q, z):
    """Radius des Profils Q auf Höhe z."""
    if Q[0, 1] < Q[-1, 1]:
        return float(np.interp(z, Q[:, 1], Q[:, 0]))
    return float(np.interp(z, Q[::-1, 1], Q[::-1, 0]))


def ringseg(r0, r1, z0, zm, z1, deg, ang):
    """Rastnoppe/Mulde: Dreiecksprofil, um deg Grad gedreht, bei Winkel ang."""
    pr = CS([[(r0, z0), (r1, zm), (r0, z1)]], NZ)
    return M.revolve(pr, 48, deg).rotate((0, 0, ang - deg / 2))


IQ = offs(P, W)
SOL = rev(np.vstack([[[0, ZBOT]], OUTP, [[0, ZTOP]]]))
CAV = rev(np.vstack([[[0, ZBOT + W]], IQ[3:], [[RR, IQ[-1, 1]], [RR, ZTOP + 5], [0, ZTOP + 5]]]))
CAVX = rev(
    np.vstack(
        [
            [[0, ZBOT + W - 0.4]],
            offs(P, W - 0.5)[3:],
            [[RR, IQ[-1, 1]], [RR, ZTOP + 5], [0, ZTOP + 5]],
        ]
    )
)  # Innenraum mit 0.5 mm Überlappung in die Wand, damit Einbauten verschmelzen
SHELL = SOL - CAV

# Rastung Schulter/Bauch: Noppen am Falz des Bauchs, Mulden in der Schulter
SNAP_ANGLES = (45, 135, 225, 315)
SNAP_Z = ZS + 3.0
SNAP_BELLY = rin(offs(P, W + 0.3), SNAP_Z)
SNAP_SHOULDER = rin(IQ, SNAP_Z)

SEAM_R = rin(OUTP, SEAM_Z)  # Aussenradius an der Bauchfuge
SEAM_SLOPE = np.tan(np.radians(50))  # Fuge 50° geneigt, druckt ohne Stützen


def seam(r, gap=0.0):
    """Höhe der schrägen Bauchfuge beim Radius r."""
    return SEAM_Z + gap + (r - SEAM_R) * SEAM_SLOPE


def smile():
    """Lautsprecherlöcher vorne in Form eines Lächelns."""
    out = M()
    for y in range(-25, 26, 5):
        for z in range(int(ZFL) + 4, int(ZFL) + 34, 4):
            oval = (y / 28) ** 2 + ((z - ZFL - 22) / 16) ** 2 < 1
            if oval and z < ZFL + 16 + 0.32 * abs(y):
                out += xcyl(1.3, 40, 90, y, z, 24)
    return out


def belly_shell():
    """Leerer Bauch in einem Stück: Wand, voller Fuss (der Slicer füllt ihn), Falz mit
    Rastnoppen für die Schulter, Lächeln."""
    cavc = rev(
        np.vstack(
            [
                [[0, ZBOT + W]],
                offs(P, W + 0.3)[3:],
                [[RR, IQ[-1, 1]], [RR, ZTOP + 5], [0, ZTOP + 5]],
            ]
        )
    )
    inner = offs(P, W + 2.5)
    inner = rev(np.c_[np.r_[0, inner[:, 0], 0], np.r_[ZBOT, inner[:, 1], ZTOP]])
    rebate = (CAVX ^ box(-200, -200, ZS - 8, 200, 200, ZS)) + (
        cavc ^ box(-200, -200, ZS - 0.01, 200, 200, ZS + 6)
    )
    body = (SHELL ^ box(-200, -200, ZBOT - 1, 200, 200, ZS)) + (rebate - inner)
    body += SOL ^ box(-200, -200, ZBOT - 1, 200, 200, FLOOR)
    for a in SNAP_ANGLES:
        body += ringseg(
            SNAP_BELLY - 0.5, SNAP_BELLY + 0.8, SNAP_Z - 1.8, SNAP_Z, SNAP_Z + 1.8, 14, a
        )
    ri = rin(IQ, 1.0)  # Schräge unter dem Falz, druckt ohne Stützen
    body += rev(np.array([[ri + 0.5, 1.05], [ri - 2.4, 1.05], [ri + 0.5, 1.05 - 2.9 * SEAM_SLOPE]]))
    return body - smile()
