"""Glatte Unterseite der Kopfplatte: eine durchgehende Kuppel von der flachen Servo-Auflage bis zur Kopfform."""

import numpy as np
import shapely
import shapely.geometry as SHG
from scipy.ndimage import gaussian_filter1d, maximum_filter1d


def radial(poly_list, c, dirs, R=200.0):
    """Grösster Abstand von c entlang jeder Richtung bis zum Rand der Polygone (0 = kein Treffer)."""
    out = np.zeros(len(dirs))
    if not poly_list:
        return out
    geom = shapely.union_all([SHG.Polygon(p).buffer(0) for p in poly_list])
    lines = shapely.linestrings([[[c[0], c[1]], [c[0] + R * d[0], c[1] + R * d[1]]] for d in dirs])
    inter = shapely.intersection(lines, geom.boundary)
    for i, g in enumerate(inter):
        if g.is_empty:
            continue
        if g.geom_type == "Point":
            pts = np.array([g.coords[0]])
        elif g.geom_type in ("LineString", "MultiLineString", "GeometryCollection"):
            pts = np.array([q for gg in getattr(g, "geoms", [g]) for q in gg.coords])
        else:
            pts = np.array(
                [p.coords[0] for p in getattr(g, "geoms", [g]) if p.geom_type == "Point"]
            )
        if len(pts):
            out[i] = np.max(np.hypot(pts[:, 0] - c[0], pts[:, 1] - c[1]))
    return out


def build_dome(
    outer,
    ZB,
    ZP,
    base_polys,
    c,
    M,
    mf,
    J=720,
    dz=0.25,
    S0=0.0,
    Z1=84.0,
    top_keep=3.0,
    base_sigma=0,
    FR=6.0,
    W=1.2,
):
    """Pro Strahl eine kubische Hermite-Kurve z(r) von der Auflagekante (Steigung S0) bis zur Kopfform auf Höhe Z1
    (tangential zur Kopfform), darüber exakt die Kopfform. Ecken der Auflage: Hohlkehle FR, dann 45°."""
    th = np.linspace(0, 2 * np.pi, J, endpoint=False)
    dirs = np.c_[np.cos(th), np.sin(th)]
    zs = np.arange(ZB, ZP - 1e-6, dz)
    zs = np.r_[zs, ZP]
    rB0 = radial(base_polys, c, dirs)
    rB = gaussian_filter1d(
        maximum_filter1d(rB0, size=41, mode="wrap"), 10, mode="wrap"
    )  # Auflage-Umriss rund
    rB = np.maximum(rB, rB0 + 0.05)
    if (
        base_sigma > 0
    ):  # Kuppel startet an einem glatten Grundkreis (keine Dellen von den Auflage-Ecken)
        rB = gaussian_filter1d(rB0, base_sigma, mode="wrap")
    zO = np.arange(ZB, ZP + 1e-6, 0.25)
    rO = np.array([radial(outer.slice(min(z, ZP - 0.01)).to_polygons(), c, dirs) for z in zO])  # (K, J)
    rOs = gaussian_filter1d(rO, 3, axis=1, mode="wrap")
    S0 = np.broadcast_to(np.asarray(S0(np.degrees(th)) if callable(S0) else S0, float), (J,)).copy()
    Z1 = np.broadcast_to(np.asarray(Z1(np.degrees(th)) if callable(Z1) else Z1, float), (J,)).copy()
    k1 = np.argmin(abs(zO[:, None] - Z1[None, :]), axis=0)
    jj = np.arange(J)
    Z1 = zO[k1]
    r1 = gaussian_filter1d(rOs[k1, jj], 4, mode="wrap")
    drdz = (rOs[k1 + 4, jj] - rOs[k1 - 4, jj]) / (zO[k1 + 4] - zO[k1 - 4])
    drdz = gaussian_filter1d(drdz, 8, mode="wrap")
    s1 = 1.0 / np.maximum(drdz, 1e-3)  # Steigung dz/dr der Kopfform bei Z1
    L = r1 - rB
    u = np.linspace(0, 1, 400)[:, None]
    h00, h10, h01, h11 = (
        2 * u**3 - 3 * u**2 + 1,
        u**3 - 2 * u**2 + u,
        -2 * u**3 + 3 * u**2,
        u**3 - u**2,
    )
    Zc = np.maximum.accumulate(ZB * h00 + S0 * L * h10 + Z1 * h01 + s1 * L * h11, axis=0)
    Rc = rB + L * u
    r = np.zeros((len(zs), J))
    for j in range(J):
        rd = np.interp(zs, Zc[:, j] + np.arange(400) * 1e-9, Rc[:, j])  # Kuppel r(z)
        ro = np.interp(zs, zO, rO[:, j])
        r[:, j] = np.where(zs <= Z1[j], rd, ro)
    # weicher Übergang und Glättung über die Strahlen, oberste top_keep mm exakt
    wt = np.clip((ZP - zs) / top_keep, 0, 1)[:, None]
    rs = gaussian_filter1d(gaussian_filter1d(r, 6, axis=1, mode="wrap"), 3, axis=0, mode="nearest")
    roT = np.array([np.interp(zs, zO, rO[:, j]) for j in range(J)]).T
    r = wt * rs + (1 - wt) * roT
    if base_sigma > 0:
        h = (zs - ZB)[:, None]
        t1 = np.radians(45)
        h1, d1 = FR * np.sin(t1), FR * (1 - np.cos(t1))
        dF = np.where(h < h1, FR - np.sqrt(np.maximum(0, FR * FR - h * h)), d1 + (h - h1))
        rF = (rB0 + 0.05)[None, :] + dF
        r = W * np.logaddexp(r / W, rF / W)
        r[0] = np.maximum(r[0], rB0 + 0.05)
    r[0] = np.maximum(r[0], rB)  # Auflagefläche bleibt vollständig
    r = np.maximum.accumulate(r, axis=0)  # nach oben nie schmaler (kopfüber druckbar)

    K = len(zs)
    V = [
        [c[0] + r[k, j] * dirs[j, 0], c[1] + r[k, j] * dirs[j, 1], zs[k]]
        for k in range(K)
        for j in range(J)
    ]
    V += [[c[0], c[1], zs[0]], [c[0], c[1], zs[-1]]]
    b0, t0 = K * J, K * J + 1
    F = []
    for k in range(K - 1):
        for j in range(J):
            a, b, c2, d = k * J + j, k * J + (j + 1) % J, (k + 1) * J + j, (k + 1) * J + (j + 1) % J
            F += [[a, b, d], [a, d, c2]]
    for j in range(J):
        F += [[b0, (j + 1) % J, j], [t0, (K - 1) * J + j, (K - 1) * J + (j + 1) % J]]
    mesh = mf.Mesh(vert_properties=np.asarray(V, np.float32), tri_verts=np.asarray(F, np.uint32))
    return M(mesh), r, zs, rO, rB
