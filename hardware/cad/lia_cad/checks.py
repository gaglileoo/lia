"""Montage- und Kollisionsprüfungen. Werte in mm³; 0.000 heisst: keine Überschneidung."""

from itertools import combinations

import numpy as np
from manifold3d import Manifold as M

from . import head as h
from . import neck as n
from . import tilt_mount as tc
from .belly import BELLY_BOTTOM, BELLY_TOP
from .components import bend_space, electronics
from .cover import ROOF, SERVICE_COVER
from .geometry import box, rev
from .params import MICROPHONE
from .shell import FLOOR
from .shoulder import HOOD


def iv(a, b):
    return (a ^ b).volume()


def run():
    """Gibt eine Liste (Prüfung, Wert, ok) zurück."""
    res = []

    def add(name, value, ok):
        res.append((name, value, bool(ok)))

    # Tilt-Aufnahme und Servo
    add("Tilt-Servo ∩ Kopfplatte", iv(tc.TILT_SERVO, h.PLATE), iv(tc.TILT_SERVO, h.PLATE) < 0.01)
    yc = (tc.SLOT_Y0 + tc.SLOT_Y1) / 2
    tabs = (
        box(tc.TAB_X[0], yc - 1.25, tc.SERVO_Z0, tc.TAB_X[1], yc + 1.25, tc.SERVO_Z1)
        - tc.TILT_SERVO
    )
    add("Servolaschen ∩ Kopfplatte", iv(tabs, h.PLATE), iv(tabs, h.PLATE) < 0.01)
    worst = max(iv(tc.TILT_SERVO.translate((0, 0, -d)), h.PLATE) for d in np.arange(0, 20, 0.5))
    add("Tilt-Servo von unten einschieben (max)", worst, worst < 0.01)
    pin_in_pocket = iv(h.PLATE, n.SIDE_LEFT)
    add("Kopfplatte ∩ linkes Seitenteil (Lagerzapfen)", pin_in_pocket, pin_in_pocket < 0.01)
    add(
        "Kopfplatte ∩ rechtes Seitenteil",
        iv(h.PLATE, n.SIDE_RIGHT),
        iv(h.PLATE, n.SIDE_RIGHT) < 0.01,
    )
    add(
        "Kabelauslass ∩ Tilt-Aufnahme",
        iv(h.CABLE, tc.TILT_MOUNT),
        iv(h.CABLE, tc.TILT_MOUNT) < 0.01,
    )

    # Kopf
    add("Platte ∩ Gesicht", iv(h.PLATE, h.FACE), iv(h.PLATE, h.FACE) < 0.01)
    add("Platte ∩ Hinterkopf", iv(h.PLATE, h.HOOD_BACK), iv(h.PLATE, h.HOOD_BACK) < 0.01)
    v = max(iv(h.HOOD_BACK.translate((-d, 0, 0)), h.FACE + h.PLATE) for d in range(0, 100, 3))
    add("Hinterkopf abziehen (max)", v, v < 0.01)
    v = max(iv(h.FACE.translate((0, 0, d)), h.PLATE) for d in range(0, 30, 2))
    add("Gesicht abheben (max)", v, v < 0.01)
    th = np.radians(h.THETA)
    dv = np.array([np.cos(th), 0, np.sin(th)])
    v = max(
        iv((h.DISPLAY + h.HEADER).translate(tuple(-d * dv)), h.FACE - h.ARMS)
        for d in range(0, 60, 3)
    )
    add("Display von hinten einsetzen (ohne Rasthaken)", v, v < 0.01)
    head = (
        (h.PLATE ^ M.cube((400, 400, 400)).translate((-200, -200, h.Z_SEAT + 0.3)))
        + h.FACE
        + h.HOOD_BACK
    )
    for a in (-20, -15, 15, 20):
        v = iv(h.tilt(head, a), HOOD + n.SIDE_LEFT + n.SIDE_RIGHT)
        add(f"Kippen {a:+d}°: Kopf ∩ Schulter/Seitenteile", v, v < 0.01)
    for a in (-20, 20):
        v = iv(h.tilt(tc.TILT_MOUNT + tc.TILT_SERVO, a), n.SIDE_LEFT + n.SIDE_RIGHT + n.PAN_SERVO)
        add(f"Kippen {a:+d}°: Tilt-Aufnahme ∩ Hals", v, v < 0.01)

    # Torso: Druckteile untereinander
    parts = {
        "Bauch unten": BELLY_BOTTOM,
        "Bauch oben": BELLY_TOP,
        "Wartungsklappe": SERVICE_COVER,
        "Schutzdach": ROOF,
        "Schulter": HOOD,
    }
    for (na, a), (nb, b) in combinations(parts.items(), 2):
        v = iv(a, b)
        add(f"{na} ∩ {nb}", v, v < 0.5)  # Berührung an Auflagen ergibt Rundungsreste

    # Elektronik gegen Druckteile und untereinander
    elec = electronics()
    printed = sum(parts.values(), M())
    for name, solid in elec.items():
        v = iv(solid, printed)
        add(f"{name} ∩ Druckteile", v, v < 0.01)
    pairs = [
        (f"{na} ∩ {nb}", iv(a, b))
        for (na, a), (nb, b) in combinations(elec.items(), 2)
        if {na, nb}
        not in ({"esp32_leisten", "esp32_modul"}, {"esp32_schrauben", "mutternschieber"})
    ]
    name, v = max(pairs, key=lambda p: p[1])
    add(f"Elektronik untereinander (max: {name})", v, v < 0.01)
    v = iv(bend_space(), printed + sum(elec.values(), M()))
    add("Kabelbogen hinter den USB-Steckern", v, v < 0.01)

    # Torso: Einbau von oben
    lower = [k for k, s in elec.items() if s.bounding_box()[2] < BELLY_TOP.bounding_box()[2] - 10]
    for name, solid in elec.items():
        if name in ("mutternschieber", "esp32_schrauben", "mikrofon") or "stecker" in name:
            continue  # werden seitlich, von innen oder nach der Platine eingesetzt
        body = BELLY_BOTTOM if name in lower else BELLY_TOP
        v = max(iv(solid.translate((0, 0, d)), body) for d in range(0, 80, 4))
        add(f"{name} von oben einsetzen (max)", v, v < 0.01)
    mic, lift = elec["mikrofon"], MICROPHONE.diameter / 2 + 0.5
    path = [(0, d) for d in np.linspace(0, lift, 6)] + [(-d, lift) for d in range(0, 20, 2)]
    v = max(iv(mic.translate((x, 0, z)), BELLY_TOP) for x, z in path)
    add("mikrofon von innen einsetzen (max)", v, v < 0.01)
    snaps = BELLY_TOP ^ rev(
        [[0, FLOOR], [66.7, FLOOR], [66.7, -38], [120, -38], [120, 60], [0, 60]]
    )
    v = max(iv(snaps.translate((0, 0, d)), BELLY_BOTTOM) for d in range(0, 20, 2))
    add("Bauch oben abheben (ohne Noppen)", v, v < 0.5)
    v = max(iv(ROOF.translate((0, 0, d)), BELLY_TOP) for d in range(0, 30, 3))
    add("Schutzdach abheben (max)", v, v < 0.5)
    return res
