"""Vereinfachte Modelle der Elektronik, nur für Prüfungen, Vorschau und Animation.

Platinen liegen wie ihre Halterungen mit der Mitte im Ursprung, die lange Seite zeigt nach x.
`electronics()` setzt alles an den Platz aus layout.py.
"""

import numpy as np
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

from . import layout as at
from .features import extrude, hole_pattern, nut_slider, plate, pocket_center
from .geometry import box, cylz, xcyl
from .params import (
    AMPLIFIER,
    AMPLIFIER_HOLDER,
    ESP32,
    ESP32_HOLDER,
    FUSE_BOARD,
    FUSE_BOARD_HOLDER,
    MICROPHONE,
    MICROPHONE_HOLDER,
    RASPBERRY_PI,
    SPEAKER,
    SPEAKER_HOLDER,
    Board,
)

USB_PLUG = 20.0  # gerader USB-Stecker, Länge ab Buchse
USB_BEND = 13.5  # Platz, den ein dünnes USB-Kabel dahinter zum Abbiegen braucht


def pcb(board: Board, hole_d=0.0):
    solid = extrude(plate(board.length, board.width, corner=1), 0, board.thickness)
    if board.holes:
        for x, y in hole_pattern(board):
            solid -= cylz(hole_d / 2, -1, 5, x, y, 32)
    return solid


def raspberry_pi():
    """Pi 5 mit Active Cooler. USB und LAN zeigen nach +x, USB-C und HDMI nach -y."""
    t = RASPBERRY_PI.thickness
    parts = box(28, -5.45, t, 45.5, 7.65, t + 15.6) + box(28, 12.45, t, 45.5, 25.55, t + 15.6)
    parts += box(24.15, -25.8, t, 45.45, -9.8, t + 13.5)  # LAN
    for x, w in ((-31.3, 9), (-16.7, 7), (-3.3, 7)):  # USB-C, 2x Micro-HDMI
        parts += box(x - w / 2, -29.3, t, x + w / 2, -21.5, t + 3.2)
    parts += box(-35.4, 22, t, 15.4, 27, t + 8.5)  # GPIO
    cooler = box(-36.5, -18, t, 23.5, 20, t + 11) - cylz(4.5, 0, 20, 19, -24.5)
    return pcb(RASPBERRY_PI, 2.7) + parts + cooler


def esp32_board():
    """Erweiterungsplatine mit zwei Schraubklemmen, Drahtöffnungen nach aussen."""
    t, w = ESP32.thickness, ESP32.width / 2
    solid = pcb(ESP32, 3.2)
    for s in (1, -1):
        y0, y1 = sorted((s * (w - 6.3), s * (w - 13.8)))
        solid += box(-38.5, y0, t, 38.5, y1, t + 10)
    return solid


def esp32_module():
    """ESP32-S3-DevKitC-1 auf Buchsenleisten, USB-Buchsen bei +x."""
    z = ESP32.thickness + 11
    solid = box(-27.75, -12.7, z, 29.75, 12.7, z + 1.6)
    solid += box(-33, -9, z + 1.6, -7.5, 9, z + 4)  # Funkmodul
    for y in (-6.2, 6.2):
        solid += box(23.25, y - 4.5, z + 1.6, 30.75, y + 4.5, z + 4.8)
    return solid


def esp32_headers():
    z = ESP32.thickness
    return sum((box(-28, y - 1.25, z, 28, y + 1.25, z + 11) for y in (-11.43, 11.43)), M())


def esp32_plug(length=USB_PLUG):
    """USB-Kabel zum Pi, steckt in der Buchse unter dem Kabeldurchlass."""
    z = ESP32.thickness + 14.1
    return box(30.75, 0.2, z - 3.25, 30.75 + length, 12.2, z + 3.25)


def pi_plug(length=USB_PLUG):
    """USB-Kabel zum ESP32 in der mittleren Buchse."""
    z = 5.8
    return box(45.5, -6.4, z - 3.75, 45.5 + length, 8.6, z + 3.75)


def amplifier():
    t = AMPLIFIER.thickness
    return pcb(AMPLIFIER) + box(-3.5, 2.5, t, 3.5, 8, t + 8) + box(-1.5, -3.5, t, 1.5, -0.5, t + 1)


def fuse_board():
    t = FUSE_BOARD.thickness
    return pcb(FUSE_BOARD) + cylz(4, t, t + 12, -6, 0, 32) + box(2, -3, t, 10, 3, t + 8)


def disc_part(disc, holder, center=None):
    """Rundes Bauteil in seiner Tasche, Vorderseite bei x = 0."""
    z = pocket_center(disc, holder) if center is None else center
    return xcyl(disc.diameter / 2, -disc.depth - holder.clearance, -holder.clearance, 0, z, 64)


def nut_sliders():
    """Die vier Mutternschieber unter der ESP32-Platine."""
    slider = nut_slider(ESP32, ESP32_HOLDER)
    z = ESP32_HOLDER.standoff - ESP32_HOLDER.deck
    return sum(
        (
            slider.rotate((0, 0, 90 * np.sign(y))).translate((x, y, z))
            for x, y in hole_pattern(ESP32)
        ),
        M(),
    )


def nuts_and_screws():
    """Schrauben M3 x 10 mit Sicherungsmuttern an der ESP32-Platine."""
    z = ESP32_HOLDER.standoff
    nut = CS.circle(5.5 / np.sqrt(3), 6).rotate(30)
    one = cylz(1.45, z - 8.4, z + 1.6, n=24) + cylz(2.75, z + 1.6, z + 4.6, n=32)
    one += extrude(nut, z - 7.4, z - 3.45)
    return sum((one.translate((x, y, 0)) for x, y in hole_pattern(ESP32)), M())


def electronics():
    """Alle Bauteile in Einbaulage: {Name: Körper}."""
    level = {at.LOWER_DECK: at.LOWER_Z, at.UPPER_DECK: at.UPPER_Z}

    def on_deck(name, solid, on_posts=True):
        _, holder, _, place = at.DECK_BOARDS[name]
        return place(solid, level[name] + (holder.standoff if on_posts else 0))

    esp, pi, low, up = "esp32", "raspberry_pi", at.LOWER_Z, at.UPPER_Z
    return {
        "esp32_platine": on_deck(esp, esp32_board()),
        "esp32_modul": on_deck(esp, esp32_module()),
        "esp32_leisten": on_deck(esp, esp32_headers()),
        "esp32_stecker": on_deck(esp, esp32_plug()),
        "mutternschieber": on_deck(esp, nut_sliders(), False),
        "esp32_schrauben": on_deck(esp, nuts_and_screws(), False),
        "pi": on_deck(pi, raspberry_pi()),
        "pi_stecker": on_deck(pi, pi_plug()),
        "verstaerker": at.AMPLIFIER_AT(amplifier(), low + AMPLIFIER_HOLDER.standoff),
        "sicherungen": at.FUSE_BOARD_AT(fuse_board(), low + FUSE_BOARD_HOLDER.standoff),
        "lautsprecher": at.SPEAKER_AT(disc_part(SPEAKER, SPEAKER_HOLDER), low),
        "mikrofon": at.MICROPHONE_AT(
            disc_part(MICROPHONE, MICROPHONE_HOLDER, at.MICROPHONE_Z - up), up
        ),
    }


def bend_space():
    """Kabelbogen hinter den beiden USB-Steckern, für die Platzprüfung."""
    level = {at.LOWER_DECK: at.LOWER_Z, at.UPPER_DECK: at.UPPER_Z}
    out = M()
    for name, plug in (("esp32", esp32_plug), ("raspberry_pi", pi_plug)):
        _, holder, _, place = at.DECK_BOARDS[name]
        room = plug(USB_PLUG + USB_BEND) - plug(USB_PLUG)
        x0, y0, z0, x1, y1, z1 = room.bounding_box()
        y, z = (y0 + y1) / 2, (z0 + z1) / 2
        out += place(box(x0, y - 2, z - 2, x1, y + 2, z + 2), level[name] + holder.standoff)
    return out
