"""Kopfschalen aus periodischen Leitkurven und einer geglätteten Rückseite."""

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

from .head_profiles import RINGS
from .params import EAR_OFFSET, HEAD_SCALE

D = 0.5  # Rasterweite in Grad


def _ss(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def surface(step):
    """In Umfangsrichtung periodisch, in der Höhe formtreu interpolieren."""
    lon = np.arange(0, 360, step)
    lat = np.arange(step / 2, 180, step)
    profiles = []
    for _, controls in RINGS:
        angles, radii = np.array(controls).T
        # Nachbarringe über 0° hinweg fortsetzen. PCHIP vermeidet Überschwinger
        # am Übergang von der vertieften Front zum Displayrahmen.
        curve = PchipInterpolator(
            np.r_[angles[-2:] - 360, angles, angles[:2] + 360],
            np.r_[radii[-2:], radii, radii[:2]],
        )
        profiles.append(curve(lon))
    radius = PchipInterpolator([angle for angle, _ in RINGS], profiles)(lat)
    th = np.radians(lat)
    TH, PH = np.meshgrid(th, np.radians(lon), indexing="ij")
    d = np.stack([np.sin(TH) * np.cos(PH), np.sin(TH) * np.sin(PH), np.cos(TH)], -1)
    points = d * radius[..., None]
    # Ebene Unterseite und maximale Fronttiefe des ursprünglichen Entwurfs.
    points[..., 2] = np.maximum(points[..., 2], -53.448)
    points[..., 0] = np.minimum(points[..., 0], 55.688)
    points *= HEAD_SCALE
    points[..., 1] += EAR_OFFSET * np.sign(d[..., 1]) * _ss((abs(d[..., 1]) - 0.87) / 0.10)
    radius = np.linalg.norm(points, axis=-1)
    return points / radius[..., None], radius, th


def build(M, mf, HEADX=-6.7, ZHC=126.5, XS=22.0, ZP=88.0, xb=(19.0, -6.0), zb=(90.0, 106.0),
          ear=(-7.0, 124.6, 34.0, 12.0), SIG=8.0, CROWN=2.0, CA=45.0):  # fmt: skip
    """Gibt die Kopfform (lokal, Mitte im Ursprung), die Überblendgewichte und die Radiusänderung zurück."""
    d, rm, th = surface(D)

    # Geglättete Grundform: Gauss auf der Kugel (Breite in phi ~ 1/sin(theta))
    rs = gaussian_filter1d(rm, SIG / D, axis=0, mode="nearest")
    out = np.empty_like(rs)
    for i in range(rs.shape[0]):
        sg = min(SIG / D / max(np.sin(th[i]), 1e-3), rs.shape[1] / 4)
        out[i] = gaussian_filter1d(rs[i], sg, mode="wrap")
    al = np.degrees(np.arccos(np.clip(-d[..., 0], -1, 1)))  # Winkel zur Rückseiten-Mitte
    sw = 0.5
    rs = -sw * np.logaddexp(
        -rm / sw, -out / sw
    )  # nur abrunden (weiches Minimum), nie Beulen nach aussen
    rsup = rs + CROWN * _ss((CA - al) / CA)  # sanfte Wölbung hinten

    p = d * rm[..., None]
    X = p[..., 0] + HEADX
    Y = p[..., 1]
    Z = p[..., 2] + ZHC
    wx = _ss((xb[0] - X) / (xb[0] - xb[1]))
    wz = _ss((Z - zb[0]) / (zb[1] - zb[0]))
    rho = np.hypot(X - ear[0], Z - ear[1])
    earf = 1 - _ss((np.abs(Y) - 35) / 10) * (
        1 - _ss((rho - ear[2]) / ear[3])
    )  # Ohrscheiben bleiben erhalten
    w = wx * wz * earf
    r = rm + w * (rsup - rm)

    return mesh(M, mf, d, r), w, r - rm


def mesh(M, mf, d, r):
    V = (d * r[..., None]).reshape(-1, 3)
    rows, J = r.shape
    top = np.array([[0, 0, r[0].mean()]])
    bot = np.array([[0, 0, -r[-1].mean()]])
    V = np.vstack([V, top, bot])
    it, ib = rows * J, rows * J + 1

    def idx(i, j):
        return i * J + (j % J)

    F = []
    for i in range(rows - 1):
        for j in range(J):
            a0, b0, c0, d0 = idx(i, j), idx(i, j + 1), idx(i + 1, j), idx(i + 1, j + 1)
            F += [[a0, c0, d0], [a0, d0, b0]]
    for j in range(J):
        F += [[it, idx(0, j), idx(0, j + 1)], [ib, idx(rows - 1, j + 1), idx(rows - 1, j)]]
    F = np.array(F, np.uint32)
    m = M(mf.Mesh(vert_properties=np.ascontiguousarray(V, np.float32), tri_verts=F))
    if m.volume() < 0:
        m = M(
            mf.Mesh(
                vert_properties=np.ascontiguousarray(V, np.float32),
                tri_verts=np.ascontiguousarray(F[:, ::-1]),
            )
        )
    return m
