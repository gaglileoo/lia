"""Kleine Geometrie-Helfer auf Basis von manifold3d. Masse in mm, x vorne, y seitlich, z oben."""

import manifold3d as mf
import numpy as np
import trimesh
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

NZ = mf.FillRule.NonZero
# Profil (u, v) -> Welt, Extrusion entlang der dritten Achse
_ALONG_X = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], np.float32)  # (u=y, v=z) entlang x


def box(x0, y0, z0, x1, y1, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cylz(r, z0, z1, x=0, y=0, n=64):
    return M.cylinder(z1 - z0, r, r, n).translate((x, y, z0))


def xcyl(r, x0, x1, y, z, n=48):
    return M.cylinder(x1 - x0, r, r, n).rotate((0, 90, 0)).translate((x0, y, z))


def ycyl(r, y0, y1, x, z, n=48):
    return M.cylinder(y1 - y0, r, r, n).rotate((-90, 0, 0)).translate((x, y0, z))


def yp(cs, y0, y1):
    """Profil (u=x, v=z) von y0 bis y1 extrudieren."""
    return cs.extrude(y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))


def xprism(cs, x0, x1):
    """Profil (u=y, v=z) von x0 bis x1 extrudieren."""
    t = _ALONG_X.copy()
    t[0, 3] = x0
    return cs.extrude(x1 - x0).transform(t)


def xpr(pts, x0, x1):
    return xprism(CS([pts], NZ), x0, x1)


def yprismw(cs, y0, y1):
    """Profil (u=x, v=z) entlang y (Variante mit Matrix, numerisch identisch zu yp)."""
    return cs.extrude(y1 - y0).transform(
        np.array([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]], np.float32)
    )


def rrc(w, h, r):
    """Rechteck mit runden Ecken, zentriert."""
    return CS.square((w - 2 * r, h - 2 * r), center=True).offset(
        r, mf.JoinType.Round, circular_segments=48
    )


def rev(profile, n=180):
    """Profil (r, z) um die z-Achse drehen."""
    return M.revolve(CS([np.asarray(profile).tolist()], NZ), n)


def tdx(r, x0, x1, y, z):
    """Tropfenloch entlang x, Spitze oben (45°) – druckt ohne Stützen."""
    cs = CS.circle(r, 48) + CS(
        [[(-r * 0.7071, r * 0.7071), (0, r * 1.4142), (r * 0.7071, r * 0.7071), (0, 0)]], NZ
    )
    return cs.extrude(x1 - x0).transform(
        np.array([[0, 0, 1, x0], [1, 0, 0, y], [0, 1, 0, z]], np.float32)
    )


def tm(m):
    me = m.to_mesh()
    return trimesh.Trimesh(me.vert_properties[:, :3], me.tri_verts, process=False)


def largest(m):
    """Grösster zusammenhängender Körper (entfernt Splitter)."""
    return max(m.decompose(), key=lambda k: k.volume())


def islands(t, dz=0.2):
    """Schwebende Inseln beim Druck finden (Schicht ohne Auflage auf der Schicht darunter)."""
    m = M(
        mf.Mesh(
            vert_properties=np.asarray(t.vertices, np.float32),
            tri_verts=np.asarray(t.faces, np.uint32),
        )
    )
    prev, bad = None, []
    for z in np.arange(dz / 2, t.bounds[1][2], dz):
        cs = m.slice(z)
        if prev is not None:
            for k in cs.decompose():
                if k.area() > 0.3 and (k ^ prev.offset(0.05, mf.JoinType.Miter)).area() < 0.02:
                    bad.append((round(z, 1), round(k.area(), 1)))
        prev = cs
    return bad
