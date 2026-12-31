"""Alle Druckteile erzeugen, prüfen und als STL in Drucklage exportieren.

uv run --extra cad python -m lia_cad.build                # alle Teile nach hardware/stl/
uv run --extra cad python -m lia_cad.build --teil 81      # nur ein Teil (Nummer oder Namensteil)
uv run --extra cad python -m lia_cad.build --pruefen      # zusätzlich Montage- und Kollisionsprüfungen
"""

import argparse
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import trimesh

from .geometry import islands, tm
from .params import EXCLUDE_PARTS

OUT = Path(__file__).resolve().parents[2] / "stl"


def parts(filter_text=""):
    from importlib import import_module

    rx180 = trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0])
    ry90 = trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])
    rxm90 = trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0])
    rx90 = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
    eye = np.eye(4)
    # Name: (Modul, Bauteil, Drehung in die Drucklage)
    registry = {
        "80_kopfplatte": ("head", "PLATE", rx180),
        "81_gesicht": ("head", "FACE", eye),
        "82_hinterkopf": ("head", "HOOD_BACK", ry90),
        "84_seitenteil_links": ("neck", "SIDE_LEFT", rxm90),
        "84b_seitenteil_rechts": ("neck", "SIDE_RIGHT", rx90),
        "85_schulter": ("shoulder", "HOOD", eye),
        "86_bauch_unten": ("belly", "BELLY_BOTTOM", eye),
        "86b_bauch_oben": ("belly", "BELLY_TOP", eye),
        "87_wartungsklappe": ("cover", "SERVICE_COVER", eye),
        "88_steckstift_2x": ("head", "STECKSTIFT", eye),
        "89_spreizstift_3x": ("head", "SPREIZSTIFT", eye),
        "90_schutzdach": ("cover", "ROOF", eye),
        "91_mutternschieber_4x": ("belly", "NUT_SLIDER", rx180),
    }
    unknown = set(EXCLUDE_PARTS) - registry.keys()
    if unknown:
        raise ValueError(f"Unbekannte Teile in EXCLUDE_PARTS: {sorted(unknown)}")
    result = {}
    for name, (module, obj, rotation) in registry.items():
        if name in EXCLUDE_PARTS or filter_text not in name:
            continue
        source = import_module(f".{module}", __package__)
        result[name] = (getattr(source, obj), rotation)
    if not result:
        raise ValueError(f"Kein aktives Teil für {filter_text!r}")
    return result


def export(name, m, rot, out=OUT):
    """Ins Druckbett legen (zentriert, z = 0) und als STL speichern. Gibt eine Kurzinfo zurück."""
    t = tm(m.simplify(0.003))  # Mikro-Splitter vor dem float32-Export entfernen
    t.apply_transform(rot)
    b = t.bounds
    t.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]])
    path = out / f"{name}.stl"
    t.export(path)
    r = trimesh.load(path)
    if (
        not r.is_watertight
    ):  # Splitter ohne Volumen (float32-Rundung) verwerfen, wenn der Rest dicht ist
        ps = r.split(only_watertight=False)
        main = max(ps, key=lambda p: len(p.faces))
        # Bei Nullvolumen ist der von trimesh mitberechnete Schwerpunkt undefiniert.
        with np.errstate(invalid="ignore", divide="ignore"):
            debris = all(abs(p.volume) < 0.01 for p in ps if p is not main)
        if main.is_watertight and debris:
            main.export(path)
            r = trimesh.load(path)
    if not r.is_volume:
        raise ValueError(f"{name}: STL ist kein geschlossener Volumenkörper.")
    t = r
    down = -t.face_normals[:, 2]
    overhang = t.area_faces[(down > 0.72) & (t.triangles_center[:, 2] > 0.4)].sum()
    return {
        "teil": name,
        "mm": np.round(t.extents, 1).tolist(),
        "dicht": bool(r.is_watertight),
        "gramm": round(t.volume / 1000 * 1.24, 0),  # PLA, massiv gerechnet
        "ueberhang_mm2": round(float(overhang)),
        "inseln": len(islands(t)),
    }


def main():
    ap = argparse.ArgumentParser(description="LIA-Druckteile erzeugen")
    ap.add_argument("--teil", help="nur Teile, deren Name dies enthält (z. B. 81 oder gesicht)")
    ap.add_argument(
        "--pruefen", action="store_true", help="Montage- und Kollisionsprüfungen ausführen"
    )
    ap.add_argument("--ziel", type=Path, default=OUT, help="Ausgabeordner")
    args = ap.parse_args()
    t0 = time.time()
    args.ziel.mkdir(parents=True, exist_ok=True)
    selected = parts(args.teil or "")
    # Erst nach vollständiger Geometrieprüfung bestehende Dateien ersetzen.
    with TemporaryDirectory(dir=args.ziel, prefix=".lia-") as tmp:
        folder = Path(tmp)
        for name, (m, rot) in selected.items():
            info = export(name, m, rot, folder)
            print(
                f"{name:24s} {info['mm']} mm · dicht={info['dicht']} · "
                f"Inseln {info['inseln']} · Überhang {info['ueberhang_mm2']} mm²"
            )
        if args.pruefen:
            from .checks import run

            print("Montageprüfung des Gesamtentwurfs")
            checks = run()
            for label, value, ok in checks:
                print(f"  {'ok' if ok else 'FEHLER'} {label:48s} {value:8.3f}")
            if not all(ok for _, _, ok in checks):
                raise SystemExit(
                    "Montageprüfung fehlgeschlagen. Bisherige STL-Dateien bleiben erhalten."
                )
        for name in selected:
            (folder / f"{name}.stl").replace(args.ziel / f"{name}.stl")
    print(f"{len(selected)} Teile in {args.ziel} · {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
