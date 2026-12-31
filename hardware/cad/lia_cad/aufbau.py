"""Schematische Montage der LIA-Baugruppen als GIF für die README.

In hardware/cad starten:
uv run --extra cad --with vtk==9.7.3 python -m lia_cad.aufbau
"""

import argparse
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import vtkmodules.vtkRenderingOpenGL2  # noqa: F401  registriert das OpenGL-Backend
from PIL import Image, ImageDraw, ImageFont
from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
from vtkmodules.vtkFiltersCore import vtkPolyDataNormals
from vtkmodules.vtkRenderingCore import (
    vtkActor,
    vtkLightKit,
    vtkPolyDataMapper,
    vtkRenderer,
    vtkRenderWindow,
    vtkWindowToImageFilter,
)

from .geometry import box, tm, xcyl
from .preview import assembly

TARGET = Path(__file__).resolve().parents[3] / "docs/media/aufbau.gif"
WIDTH, HEIGHT = 480, 464
BG = "#f2f6f8"
INK = "#163449"
TEAL = "#087970"

# Titel, neue Teile, schematischer Montageweg (mm), Blickwinkel und Bildhöhe (mm)
TORSO = [
    ("Bauch unten", ["86"], (0, 0, 0), 32, 26, 184),
    ("Lautsprecher einstecken", ["speaker"], (0, 0, 50), 140, 48, 170),
    ("Verstärker und Sicherungen", ["amp", "fuse"], (0, 0, 45), 32, 52, 180),
    ("ESP32 verschrauben", ["91", "board", "esp", "pins"], (0, 0, 55), 32, 48, 190),
    ("Bauch oben", ["86b"], (0, 0, 55), 32, 30, 225),
    ("Mikrofon einstecken", ["mic"], (-25, 0, 10), 150, 48, 200),
    ("Raspberry Pi verschrauben", ["pi"], (0, 0, 60), 32, 50, 215),
    ("Schutzdach auflegen", ["90"], (0, 0, 45), 32, 40, 215),
    ("Wartungsklappe", ["87"], (0, -40, 0), -58, 14, 205),
    ("Schulter aufsetzen", ["85"], (0, 0, 40), 36, 19, 246),
]
NECK = [
    ("Pan-Servo", ["pan"], (0, 0, 0), 32, 18, 87),
    ("Kopfplatte mit Tilt-Servo", ["80", "tilt"], (0, 0, 26), 32, 12, 164),
    ("Rechtes Seitenteil", ["84b"], (0, -36, 0), -44, -14, 160),
    ("Linkes Seitenteil", ["84"], (0, 36, 0), 44, -14, 160),
]
HEAD = [
    ("Hals aufsetzen", [], (0, 0, 40), 33, 12, 302),
    ("Steckstifte einsetzen", ["88"], (0, 0, 20), 33, 30, 155),
    ("Gesicht aufsetzen", ["81"], (0, 0, 32), 33, 14, 245),
    ("Display einsetzen", ["display", "screen", "eyes"], (-58, 0, 0), 139, 20, 231),
    ("Spreizstifte einsetzen", ["89"], (-35, 0, 0), 139, 20, 217),
    ("Hinterkopf aufschieben", ["82"], (-62, 0, 0), 139, 15, 246),
]
STEPS = TORSO + NECK + HEAD
TOTAL = len(STEPS)


def models():
    from . import head, neck
    from .components import electronics

    # Die untransformierten Meshes der Vorschau liegen in CAD-Koordinaten.
    scene = assembly()
    for name, mesh in scene.geometry.items():
        yield name.split("_")[0], mesh, mesh.visual.vertex_colors[0, :3] / 255

    # Vereinfachte Elektronik aus den Montageprüfungen, mit symbolischer Anzeige.
    x = head.XG_ + 0.1
    eyes = xcyl(4, x, x + 0.1, -14, 4) + xcyl(4, x, x + 0.1, 14, 4)
    eyes += box(x, -5, -10, x + 0.1, 5, -8)
    elec = electronics()
    for key, solid, color in [
        ("speaker", elec["lautsprecher"], "273747"),
        ("amp", elec["verstaerker"], "7a5bb0"),
        ("fuse", elec["sicherungen"], "d9973a"),
        ("mic", elec["mikrofon"], "7a5bb0"),
        ("pi", elec["pi"], "328b76"),
        ("board", elec["esp32_platine"], "399889"),
        ("esp", elec["esp32_modul"], "263f58"),
        ("pins", elec["esp32_leisten"], "dfa34b"),
        ("pan", neck.PAN_SERVO, "254663"),
        ("tilt", head.TILT_SERVO, "254663"),
        ("display", head.DISPLAY + head.HEADER, "273747"),
        ("screen", head.SCREEN, "123850"),
        ("eyes", head.loc(eyes), "acf9ec"),
    ]:
        yield key, tm(solid), np.array(list(bytes.fromhex(color))) / 255


def actor(mesh, color):
    points = vtkPoints()
    points.SetData(numpy_to_vtk(np.asarray(mesh.vertices), deep=True))
    faces = vtkCellArray()
    faces.SetData(3, numpy_to_vtkIdTypeArray(mesh.faces.ravel(), deep=True))
    data = vtkPolyData()
    data.SetPoints(points)
    data.SetPolys(faces)
    normals = vtkPolyDataNormals()
    normals.SetInputData(data)
    normals.SetFeatureAngle(40)
    mapper = vtkPolyDataMapper()
    mapper.SetInputConnection(normals.GetOutputPort())
    obj = vtkActor()
    obj.SetMapper(mapper)
    prop = obj.GetProperty()
    prop.SetColor(*color)
    prop.SetAmbient(0.45)
    prop.SetDiffuse(0.68)
    prop.SetSpecular(0.06)
    prop.SetSpecularPower(28)
    return obj


def font(size, bold=False):
    for family in (
        ("segoeuib.ttf", "DejaVuSans-Bold.ttf") if bold else ("segoeui.ttf", "DejaVuSans.ttf")
    ):
        try:
            return ImageFont.truetype(family, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def render():
    renderer = vtkRenderer()
    lights = vtkLightKit()
    lights.SetKeyLightIntensity(0.82)
    lights.AddLightsToRenderer(renderer)
    renderer.SetBackground(*(int(BG[i : i + 2], 16) / 255 for i in (1, 3, 5)))
    window = vtkRenderWindow()
    window.SetOffScreenRendering(True)
    window.SetSize(WIDTH * 2, HEIGHT * 2)
    window.SetMultiSamples(0)
    window.AddRenderer(renderer)
    camera = renderer.GetActiveCamera()
    camera.ParallelProjectionOn()
    capture = vtkWindowToImageFilter()
    capture.SetInput(window)
    capture.ReadFrontBufferOff()
    capture.ShouldRerenderOff()
    objects = {}
    for key, mesh, color in models():
        objects[key] = actor(mesh, color)
        renderer.AddActor(objects[key])
    title, small = font(23, True), font(13, True)
    frames, times = [], []

    def frame(text, step, view, duration):
        az, el, height, z = view
        a, e = np.radians([az, el])
        camera.SetFocalPoint(0, 0, z)
        camera.SetPosition(
            600 * np.cos(a) * np.cos(e), 600 * np.sin(a) * np.cos(e), z + 600 * np.sin(e)
        )
        camera.SetViewUp(0, 0, 1)
        camera.SetParallelScale(height / 2)
        renderer.ResetCameraClippingRange()
        window.Render()
        capture.Modified()
        capture.Update()
        pixels = vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars())
        model = Image.fromarray(pixels.reshape(2 * HEIGHT, 2 * WIDTH, 3)[::-1])
        card = Image.new("RGB", (WIDTH, HEIGHT + 88), BG)
        card.paste(model.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS), (0, 88))
        draw = ImageDraw.Draw(card)
        draw.text((22, 12), "LIA   /   MONTAGE", font=small, fill=TEAL)
        draw.text(
            (WIDTH - 22, 12),
            f"{step:02}  /  {TOTAL}" if step else "GESAMTANSICHT",
            font=small,
            fill=TEAL,
            anchor="ra",
        )
        draw.text((21, 32), text, font=title, fill=INK)
        width = (WIDTH - 44) / TOTAL
        for i in range(TOTAL):
            x = 22 + i * width
            draw.rounded_rectangle(
                (x, 75, x + width - 5, 79), 2, fill=TEAL if i < (step or TOTAL) else "#d2dfe5"
            )
        frames.append(card)
        times.append(duration)

    body, neck = set(), set()
    for step, (text, keys, offset, az, el, height) in enumerate(STEPS, 1):
        print(step, text, flush=True)
        in_neck = len(TORSO) < step <= len(TORSO) + len(NECK)
        join = step == len(TORSO) + len(NECK) + 1  # der fertige Hals kommt auf die Schulter
        if in_neck:
            neck.update(keys)
        else:
            body.update(neck if join else keys)
        visible = neck if in_neck else body
        moving = neck if join else keys
        for key, obj in objects.items():
            obj.SetVisibility(key in visible)
        bounds = np.array([objects[k].GetBounds()[4:] for k in visible])
        z = (bounds[:, 0].min() + bounds[:, 1].max()) / 2
        if step > TOTAL - len(HEAD) + 1:  # Nahaufnahme Kopf
            z = objects["80"].GetBounds()[5] + (0 if "88" in keys else 36)
        view = np.array([az, el, height, z])
        for t in np.linspace(0, 1, 11) if any(offset) else [1]:
            for k in moving:
                objects[k].SetPosition(*(np.array(offset) * (1 - t * t * (3 - 2 * t))))
            frame(text, step, view, 760 if t == 1 else 70)

    bounds = np.array([obj.GetBounds()[4:] for obj in objects.values()])
    low, high = bounds[:, 0].min(), bounds[:, 1].max()
    for t in np.linspace(0, 1, 64):
        angle = 139 + 198 * t * t * (3 - 2 * t)
        frame(
            "LIA in der Gesamtansicht",
            0,
            (angle, 9, (high - low) * 1.17, (low + high) / 2),
            60,
        )
    window.Finalize()
    # Die Gesamtansicht ist zugleich das Titelbild beim Laden auf GitHub.
    frames.insert(0, frames.pop())
    times.pop()
    times.insert(0, 1800)
    times[1] = 850
    # Eine gemeinsame Palette hält die Farben während der Drehung stabil.
    sample = Image.new("RGB", (120, 138 * len(frames[::4])))
    for i, image in enumerate(frames[::4]):
        sample.paste(image.resize((120, 138)), (0, 138 * i))
    palette = sample.quantize(256)
    for i, image in enumerate(frames):
        frames[i] = image.quantize(palette=palette, dither=Image.Dither.NONE)
    return frames, times


def main():
    parser = argparse.ArgumentParser(description="Montageanimation erzeugen")
    parser.add_argument("--ziel", type=Path, default=TARGET)
    path = parser.parse_args().ziel
    frames, times = render()
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, suffix=".gif", delete_on_close=False) as tmp:
        output = Path(tmp.name)
        tmp.close()
        frames[0].save(
            output, save_all=True, append_images=frames[1:], duration=times, loop=0, optimize=False
        )
        with Image.open(output) as check:
            check.seek(check.n_frames - 1)
            check.load()
        output.replace(path)
    print(path)


if __name__ == "__main__":
    main()
