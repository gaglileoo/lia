"""Wer sitzt wo im Torso?

Pi und ESP32 tauschen: LOWER_DECK und UPPER_DECK vertauschen, die Halterungen wandern mit.
Danach mit `--pruefen` kontrollieren, denn Kabeldurchlässe und Wartungsklappe richten sich
nach den Anschlüssen und bleiben, wo sie sind.
"""

from .features import Place, screw_posts, sliding_nut_sockets
from .params import (
    DECK_DEPTH,
    DECK_THICKNESS,
    ESP32,
    ESP32_HOLDER,
    RASPBERRY_PI,
    RASPBERRY_PI_HOLDER,
    SEAM_Z,
)
from .shell import FLOOR

LOWER_DECK = "esp32"
UPPER_DECK = "raspberry_pi"

LOWER_Z = FLOOR  # Boden im Bauch unten
UPPER_Z = SEAM_Z - DECK_DEPTH + DECK_THICKNESS  # Oberseite des Zwischenbodens

# Name: (Platine, Halterung, Funktion für die Halterung, Lage)
DECK_BOARDS = {
    "esp32": (ESP32, ESP32_HOLDER, sliding_nut_sockets, Place(-3, 0, -90)),
    "raspberry_pi": (RASPBERRY_PI, RASPBERRY_PI_HOLDER, screw_posts, Place(3, 12.5, -90)),
}

# Bauch unten
AMPLIFIER_AT = Place(-51, 0, 90)
FUSE_BOARD_AT = Place(0, 52.5)
SPEAKER_AT = Place(61, 0)  # x = Vorderseite, direkt hinter dem Lächeln
TIES_LOW = [Place(-44, -26), Place(16, -51, 90)]  # Kabelbinder am Boden
TIES_HIGH = [Place(41, 26), Place(41, -26), Place(-47, 24)]  # auf Höhe der Schraubklemmen
CLIPS_BOTTOM = {"Strom": 225, "USB": 283, "Mikrofon": 25}  # Kabelclips an der Wand, Winkel

# Bauch oben
MICROPHONE_AT = Place(63.2, 0)
MICROPHONE_Z = -21.0  # Mitte, darüber und darunter die Schalllöcher
TIES_TOP = [Place(-36.5, -25.5), Place(-36.5, 25.5), Place(49, 17), Place(-25, -40, 90)]
CLIPS_TOP = {"USB": 324}
MAINS_X = -15.0  # Netzkabel läuft hier durch die Wartungsklappe nach aussen

# Kabeldurchlässe im Zwischenboden: (Breite x, Breite y, Mitte x, Mitte y, Eckenradius)
PASSAGES = {
    "Strom und Servos": (14, 28, -53, 0, 5),
    "USB": (26, 16, 10, -52, 5),
    "Mikrofon": (10, 16, 51, 0, 4),
}

# Lochfeld hinten, {Höhe: äusserste Spalte}
VENTS_BOTTOM = {-56: 10, -61.4: 9, -66.8: 8, -72.2: 7, -77.6: 4}
VENTS_TOP = {-30: 12, -24.6: 11, -19.2: 10, -13.8: 9, -8.4: 6}

# Verschraubungen
BELLY_SCREWS = (146, 214)  # Winkel, Bauch unten an oben
COVER_SCREW = 243.5  # Winkel, Wartungsklappe


def deck_mount(name, z):
    """Halterung für die Platine `name` auf einem Boden mit Oberseite z."""
    board, holder, mount, place = DECK_BOARDS[name]
    return place(mount(board, holder), z)
