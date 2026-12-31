# Hardware

LIA besteht aus 13 verschiedenen Druckteilen. Alle entstehen aus Python-Code in [`cad/lia_cad`](cad/lia_cad), die fertigen STL-Dateien liegen in Drucklage in [`stl/`](stl).

![Montage von LIA](../docs/media/aufbau.gif)

## Druck

| | |
|---|---|
| Drucker | Creality K2 Pro |
| Material | PLA |
| Wände | 3 bis 4 |

## Druckteile

| Datei | Teil | Anzahl | Hinweis |
|---|---|---|---|
| `80_kopfplatte.stl` | Kopfplatte mit Tilt-Aufnahme | 1 | kopfüber, ohne Stützen |
| `81_gesicht.stl` | Gesicht, Display klickt von hinten ein | 1 | |
| `82_hinterkopf.stl` | Hinterkopf | 1 | |
| `84_seitenteil_links.stl` | Hals links | 1 | wird mit `84b` zusammengesteckt |
| `84b_seitenteil_rechts.stl` | Hals rechts | 1 | |
| `85_schulter.stl` | Schulter mit Aufnahme für den Pan-Servo | 1 | |
| `86_bauch_unten.stl` | ESP32, Verstärker, Servo-Sicherungen, Lautsprecher | 1 | |
| `86b_bauch_oben.stl` | Raspberry Pi und Mikrofon | 1 | Stützen nur in der Öffnung der Klappe |
| `87_wartungsklappe.stl` | Klappe vor den Anschlüssen des Pi | 1 | mit Stützen und Brim |
| `88_steckstift_2x.stl` | Stifte zwischen Kopfplatte und Gesicht | 2 | |
| `89_spreizstift_3x.stl` | Stifte zwischen Gesicht und Hinterkopf | 3 | |
| `90_schutzdach.stl` | hält lose Teile vom Pi fern | 1 | |
| `91_mutternschieber_4x.stl` | Muttern unter der ESP32-Platine | 4 | |

## Kleinteile

| Teil | Anzahl | Wofür |
|---|---|---|
| Schraube M3 × 10 mit Sicherungsmutter | 9 | 2 Kopf, 2 Bauch, 1 Klappe, 4 ESP32 |
| Schraube M2,5 × 8 | 4 | Raspberry Pi |
| Kabelbinder | 2 | Verstärker und Sicherungsplatine |
| Servo MG90S oder SG90 | 2 | Pan und Tilt, Schrauben liegen bei |

## Teile selbst erzeugen

Voraussetzung ist [uv](https://docs.astral.sh/uv/). Alle Befehle laufen im Ordner `hardware/cad`:

```sh
cd hardware/cad

# alle Teile erzeugen und prüfen, Ausgabe in hardware/stl/
uv run --extra cad python -m lia_cad.build --pruefen

# nur Teile, deren Name 86 enthält
uv run --extra cad python -m lia_cad.build --teil 86 --pruefen

# Modell im Browser ansehen
uv run --extra cad python -m lia_cad.preview

# Montage-GIF erzeugen, Ausgabe in docs/media/aufbau.gif
uv run --extra cad --with vtk==9.7.3 python -m lia_cad.aufbau
```

`--pruefen` kontrolliert, ob sich Teile überschneiden und ob sich die Elektronik einsetzen lässt. Schlägt eine Prüfung fehl, bleiben die bisherigen STL-Dateien erhalten.

## Etwas ändern

Der Code ist das Original. STL-Dateien nicht von Hand bearbeiten, sondern neu erzeugen und zusammen mit dem Code committen.

| Ich möchte … | Datei | Beispiel |
|---|---|---|
| eine andere Platine einbauen | `params.py` | `ESP32 = Board(79, 69, holes=(72.5, 35.5))` |
| Anschläge dicker machen | `params.py` | `AMPLIFIER_HOLDER = TrayHolder(wall=3)` |
| einen anderen Lautsprecher verwenden | `params.py` | `SPEAKER = Disc(27, 4.0)` |
| ein Bauteil verschieben | `layout.py` | `AMPLIFIER_AT = Place(-51, 0, 90)` |
| Pi und ESP32 tauschen | `layout.py` | `LOWER_DECK` und `UPPER_DECK` |
| eine Halterung anders bauen | `features.py` | `board_tray`, `disc_pocket`, `screw_posts` |
| die Farben der Vorschau ändern | `preview.py` | `colors` in `assembly()` |

**Tipp:** Nach einer Änderung an den Halterungen `86_bauch_unten` im Slicer auf 50 mm Höhe abschneiden und als Probestück drucken.

**Grenzen**

- **Torso:** Grösse (`TORSO_SCALE`) und Wandstärke (`TORSO_WALL`) lassen sich nicht frei ändern, weil einige Radien in `belly.py` und `cover.py` fest sind.
- **Wartungsklappe:** Auflage und Rippen folgen einer neuen Grösse nicht automatisch.
- **Pi und ESP32 tauschen:** Die Halterungen wandern mit. Kabeldurchlässe, Klappe und kleine Halterungen müssen danach angepasst werden.

## Aufbau des Codes

| Datei | Inhalt |
|---|---|
| `params.py` | Masse von Servos, Platinen, Halterungen, Schrauben und Klappe |
| `layout.py` | Lage der Bauteile im Torso |
| `features.py` | wiederverwendbare Elemente ohne festen Ort |
| `components.py` | vereinfachte Elektronik für Prüfungen und Vorschau |
| `shell.py` | Aussenform des Torsos |
| `shoulder.py`, `belly.py`, `cover.py` | Schulter, Bauch, Klappe und Schutzdach |
| `head.py`, `neck.py`, `tilt_mount.py` | Kopf, Hals und Tilt-Aufnahme |
| `head_shape.py`, `head_profiles.py`, `dome.py`, `profiles.py` | Formen und Konturen |
| `geometry.py` | Grundkörper und Hilfsfunktionen |
| `build.py`, `checks.py` | Export und Prüfungen |
| `preview.py`, `aufbau.py` | Ansicht im Browser und Montage-GIF |

## Koordinaten

Alle Masse in Millimetern. x zeigt nach vorne, y zur Seite (Kippachse), z nach oben. Der Ursprung liegt auf der Pan-Achse. Winkel um die Hochachse: 0 vorne, 90 links, 180 hinten, 270 rechts.