"""Lokale Montageansicht mit eingebettetem Three.js-Viewer.

Aus hardware/cad mit uv run --extra cad python -m lia_cad.preview starten.
"""

import argparse
import webbrowser

import numpy as np
import trimesh
from trimesh.viewer.notebook import scene_to_html

from .build import OUT, parts
from .geometry import tm


def assembly():
    from . import head
    from .components import electronics

    # Die Druckvorlagen enthalten jeweils nur ein Stück im Ursprung.
    mounted = {
        "88_steckstift_2x": head.STECKSTIFTE,
        "89_spreizstift_3x": head.SPREIZSTIFTE,
        "91_mutternschieber_4x": electronics()["mutternschieber"],
    }
    colors = {
        "80": "fbf8f1",  # Kopfplatte
        "81": "9ccdf0",  # Gesicht
        "82": "fbf8f1",  # Hinterkopf
        "84": "d3e9f8",  # Hals links
        "84b": "d3e9f8",  # Hals rechts
        "85": "9ccdf0",  # Schulter
        "86": "fbf8f1",  # Bauch unten
        "86b": "fbf8f1",  # Bauch oben
        "87": "9ccdf0",  # Wartungsklappe
        "88": "9ccdf0",  # Steckstifte
        "89": "9ccdf0",  # Spreizstifte
        "90": "d3e9f8",  # Schutzdach
        "91": "9ccdf0",  # Mutternschieber
    }
    scene = trimesh.Scene()
    for name, (solid, _) in parts().items():
        mesh = tm(mounted.get(name, solid).simplify(0.003))
        color = colors.get(name.split("_")[0], "c4d6e5")
        mesh.visual.vertex_colors = list(bytes.fromhex(color)) + [255]
        scene.add_geometry(mesh, node_name=name, geom_name=name)

    # Montagekoordinaten (+X vorne, +Z oben) in die Ansicht (+Z vorne, +Y oben) drehen.
    scene.apply_translation(-scene.bounds.mean(axis=0))
    scene.apply_transform(np.eye(4)[[1, 2, 0, 3]])
    scene.set_camera(angles=np.radians([-10, 28, 0]))
    return scene


PANEL = """
<style>
details {position:fixed;top:16px;left:16px;background:#fffffff0;color:#183748;
  padding:14px 18px;border:1px solid #dbe5eb;border-radius:12px;
  font:14px/1.8 system-ui;max-height:85vh;overflow:auto;box-shadow:0 6px 22px #1232}
summary {font-weight:650;cursor:pointer}
label {display:block;cursor:pointer;accent-color:#137c79}
button {margin:10px 0;border:0;background:#145c60;color:white;padding:8px 12px;
  border-radius:6px;cursor:pointer}
</style>
<details open>
  <summary>LIA · Montageansicht</summary>
  <div id="parts">Modell wird geladen …</div>
  <button onclick="location.reload()">Ansicht zurücksetzen</button><br>
  <small>Ziehen zum Drehen · Mausrad zum Zoomen</small>
</details>
<script>
// Der eingebettete Viewer lädt die Geometrie asynchron.
function showParts() {
  if (!controls) return requestAnimationFrame(showParts);
  scene.background = new THREE.Color(0xf1f5f8);
  scene.add(new THREE.HemisphereLight(0xffffff, 0xb1c5dd, 0.65));
  const panel = document.getElementById('parts');
  panel.replaceChildren();
  scene.traverse(part => {
    if (!part.isMesh) return;
    const label = document.createElement('label');
    const toggle = document.createElement('input');
    toggle.type = 'checkbox';
    toggle.checked = true;
    toggle.onchange = () => { part.visible = toggle.checked; render(); };
    label.append(toggle, ' ' + part.name.replaceAll('_', ' '));
    panel.append(label);
  });
  render();
}
showParts();
</script>
"""


def main():
    parser = argparse.ArgumentParser(description="LIA in Montagelage anzeigen")
    parser.add_argument("--ohne-browser", action="store_true", help="nur HTML erzeugen")
    args = parser.parse_args()
    print("Berechne Montageansicht …", flush=True)
    html = scene_to_html(assembly()).replace("trimesh: threejs viewer", "LIA · Montageansicht")
    path = OUT / "preview.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html.replace("</body>", PANEL + "</body>"), encoding="utf-8")
    print(path)
    if not args.ohne_browser:
        webbrowser.open(path.as_uri())


if __name__ == "__main__":
    main()
