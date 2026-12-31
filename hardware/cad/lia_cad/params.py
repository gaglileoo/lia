"""Gemeinsame Masse (mm). Koordinaten: x vorne, y seitlich (Kippachse), z oben.
Ursprung: Pan-Achse auf Höhe der Torso-Unterkante der Schulter (Naht bei z = 9).

Wo steht was?
- Platinen und ihre Lochbilder: ESP32, RASPBERRY_PI, AMPLIFIER, FUSE_BOARD, MICROPHONE, SPEAKER
- Halterungen (Wandstärken, Spiel, Höhen): die ..._HOLDER direkt darunter
- Lage der Bauteile im Torso: layout.py
"""

from dataclasses import dataclass

# Micro-Servo MG90S/SG90: Körper L x W x H, Laschen (Gesamtlänge, Dicke, Höhe ab Boden), Wellenabstand zum Ende
SERVO = dict(L=22.8, W=12.2, H=22.7, TAB=32.3, TAB_T=2.5, TAB_Z=15.9, SPL=5.9)
HORN_GAP = 6.5  # Servo-Gehäuseoberkante -> Aussenfläche Horn
HORN_DEPTH = 2.15  # Tiefe der Horntasche

# Pan: Nabe in der Schulter (gemessen), Servo hängt kopfüber mit der Welle im Horn
HUB_FLOOR, HUB_RIM = 18.0, 26.0
ZPC = HUB_FLOOR + HORN_GAP  # Wellenseite Pan-Servo
ZPB = ZPC + SERVO["H"]  # Boden Pan-Servo
ZT0, ZT1 = ZPB - SERVO["TAB_Z"] - SERVO["TAB_T"], ZPB - SERVO["TAB_Z"]  # Laschen Pan-Servo
AXW = ZPB + 0.3 + 1.5 + 12.5  # Kippachse (Tilt)

# Tilt: Servo liegt quer im Tilt-Aufnahme, Welle Richtung -y auf der Kippachse
Y_TILT_SHAFT = -9.6  # Wellenseite des Tilt-Servos
YH = Y_TILT_SHAFT - HORN_GAP  # Aussenfläche Tilt-Horn = Taschenboden im rechten Seitenteil

# Kopf
HEADX = -6.7  # Kopfmitte x (Schwerpunkt über der Kippachse)
ZA = AXW + 9.0  # Oberkante Tilt-Aufnahme
ADP = 2.5
ZB0 = AXW + 9.1 + ADP  # Unterkante Kopfform
Z_SEAT = ZA - 1.7  # flache Unterseite der Kopfplatte (liegt auf dem Tilt-Servo)

# Display-Modul (3.5"-Display mit Pi-Platine): Platine, Stapelhöhe, Bildfläche
MOD = (85.6, 56.0)
STACK, PIN, FOAM = 24.0, 2.6, 1.0
ACT = (73.44, 48.96)

# Kopfform relativ zum ersten Entwurf, x Tiefe, y Breite, z Höhe.
HEAD_SCALE = (1.0, 1.0, 1.0)
HEAD_WALL = 2.8
BACK_CROWN = 2.5
EAR_OFFSET = 0.0  # zusätzliche seitliche Ausladung je Ohr in mm
# Profilskala und Wand des Torsos
TORSO_SCALE = 2.087
TORSO_WALL = 3.0
# Einarmhorn am Tilt-Servo: Achsabstand, Radien der beiden Enden
TILT_ARM = 15.49
TILT_RADII = (3.95, 3.06)
# Kreuzhorn am Pan-Servo: halbe Achsabstände, Endradien, Breite an der Wurzel
PAN_X, PAN_Y = 7.6, 16.0
PAN_RX, PAN_RY = 2.55, 2.65
PAN_ROOT = 4.14
PAN_BORE = 3.75  # Radius der zentralen Bohrung

# ---------------- Bauteile im Torso ----------------


@dataclass(frozen=True)
class Board:
    """Rechteckige Platine. Lochabstände von Mitte zu Mitte, längs und quer."""

    length: float
    width: float
    thickness: float = 1.6
    holes: tuple[float, float] | None = None
    hole_shift: float = 0.0  # Lochbild gegenüber der Platinenmitte, längs


@dataclass(frozen=True)
class Disc:
    """Rundes Bauteil."""

    diameter: float
    depth: float


ESP32 = Board(79, 69, holes=(72.5, 35.5))  # Erweiterungsplatine mit Schraubklemmen
RASPBERRY_PI = Board(85, 56, holes=(58, 49), hole_shift=-10)
AMPLIFIER = Board(19, 18)  # MAX98357A
FUSE_BOARD = Board(30, 14)  # Lochrasterplatine mit Servo-Sicherungen und Kondensator
MICROPHONE = Disc(14, 1.6)  # INMP441
SPEAKER = Disc(27, 4.0)

# ---------------- Halterungen ----------------


@dataclass(frozen=True)
class TrayHolder:
    """Vier feste Ecken für kleine Platinen, dazwischen Platz für einen Kabelbinder."""

    wall: float = 2.4  # Dicke der Anschläge
    leg: float = 4.0  # Länge der Anschläge ab der Ecke
    clearance: float = 0.2
    standoff: float = 4.0  # Luft unter der Platine
    lip: float = 1.2  # Anschlag über der Platinenoberseite


@dataclass(frozen=True)
class PocketHolder:
    """Senkrechte Tasche für runde Bauteile, von oben einstecken."""

    wall: float = 2.4  # seitlich und unten
    face: float = 2.0  # vor und hinter dem Bauteil
    lip: float = 1.5  # so weit greifen Vorder- und Rückwand über den Rand
    clearance: float = 0.3
    rise: float = 6.0  # Wände über der Mitte des Bauteils


@dataclass(frozen=True)
class ScrewPosts:
    """Säulen im Lochbild der Platine, Schrauben schneiden sich in den Kunststoff."""

    diameter: float = 6.4
    core: float = 2.2  # Kernloch für M2,5
    standoff: float = 15.0


@dataclass(frozen=True)
class SlidingNuts:
    """Sockel mit Kanälen für Mutternschieber, gleicht Abweichungen im Lochbild aus."""

    standoff: float = 10.0
    channel: float = 12.0  # Breite des Kanals
    deck: float = 2.2  # Steg über dem Kanal
    window: float = 6.6  # Fenster für die Schraube
    slider: float = 8.6  # Breite des Schiebers


AMPLIFIER_HOLDER = TrayHolder()
FUSE_BOARD_HOLDER = TrayHolder()
SPEAKER_HOLDER = PocketHolder()
MICROPHONE_HOLDER = PocketHolder(wall=2.0, lip=1.0, clearance=0.25, rise=0)
RASPBERRY_PI_HOLDER = ScrewPosts()
ESP32_HOLDER = SlidingNuts()

# ---------------- Schrauben und Kabel ----------------
M3_HOLE = 3.4  # Durchgang M3
M3_HEAD = 6.2  # Senkung für den Zylinderkopf
M3_NUT = 6.0  # Schlüsselweite der Muttertasche (Sicherungsmutter SW 5,5)
MAINS_CABLE = 6.0  # Netzkabel, Durchmesser
WALL_CABLE = 5.0  # Kabelclips an der Wand, Durchmesser

# ---------------- Bauch ----------------
SEAM_Z = -38.0  # Fuge zwischen Bauch unten und oben, aussen
SEAM_GAP = 0.45  # Spalt an der Aussenfuge
RING_CLEARANCE = 0.3  # Spiel des Steckrings pro Seite
DECK_DEPTH = 13.0  # Zwischenboden unter der Fuge
DECK_THICKNESS = 3.0
COLLAR = 4.0  # Kragen um die Kabeldurchlässe
VENT_D = 4.0  # Luftlöcher

# ---------------- Wartungsklappe und Schutzdach ----------------
COVER_W, COVER_H, COVER_Z = 86.0, 38.0, -15.0
COVER_GAP = 0.35  # Spalt ringsum
ROOF_CLEARANCE = 0.45
ROOF_THICKNESS = 2.4
ROOF_RIM = 6.0  # Höhe von Rand und Kragen
ROOF_CABLE = (10.0, 22.0)  # Kabeldurchlass

# Aus dem Export ausnehmen, z. B. {"87_wartungsklappe"}. Die Montageprüfung
# beurteilt weiterhin den gesamten Entwurf inklusive aller Gegenstücke.
EXCLUDE_PARTS: set[str] = set()
