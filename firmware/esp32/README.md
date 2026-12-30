# LIA · ESP32-S3-Firmware

Die Firmware verbindet das INMP441-Mikrofon, einen I²S-Verstärker und zwei optionale Servos über USB mit dem Rechner. Für die [Testaufnahmen in Notebook 02](../../notebooks/02_testaufnahmen.ipynb) genügen der ESP32-S3 und das Mikrofon.

**Entwicklungsstand** · Die beschriebene Pinbelegung und die Funktionen entsprechen dem aktuellen Prototyp und können sich im weiteren Projektverlauf ändern.

## Inbetriebnahme

1. Diesen Ordner in [PlatformIO](https://platformio.org/) öffnen. Das Projekt ist für den ESP32-S3 DevKitC-1 N16R8 konfiguriert.
2. Den nativen USB-Anschluss des Boards mit einem USB-Datenkabel am Rechner anschliessen.
3. Im Firmware-Ordner `pio run -t upload` ausführen. PlatformIO baut die Firmware und lädt sie auf das Board.
4. Mit `pio device monitor` den seriellen Monitor öffnen und `STATUS` eingeben. Mit angeschlossenem Lautsprecher lässt sich die Wiedergabe über `TUNE` prüfen. `REC` nimmt drei Sekunden auf und spielt die Aufnahme ab.

**Vor dem Start von Notebook 02 den seriellen Monitor mit Strg+C schliessen.** Das Notebook benötigt denselben USB-Port.

Die selbst erstellten Klänge `startup.mp3` und `notification.mp3` in `data/sounds/` dienen nur zu Testzwecken. Sie können bearbeitet oder durch eigene MP3-Dateien mit denselben Namen ersetzt werden. Mit `pio run -t uploadfs` überträgst du die Dateien ins LittleFS. Für die Mikrofonaufnahme und den Testton `TUNE` ist dieser Schritt nicht erforderlich.

## Anschlüsse

| Modul | GPIO am ESP32-S3 |
|---|---|
| INMP441 | BCLK 4, WS 5, DATA 6 |
| I²S-Verstärker | BCLK 12, WS 13, DATA 14 |
| Servos | Pan 18, Tilt 17 |

Die Pinbelegung und Winkelgrenzen stehen in [config.h](include/config.h). Die Servos benötigen eine eigene, für das Modell geeignete Versorgung mit gemeinsamer Masse zum ESP32. Die Servos nicht über die 5V- oder 3V3-Pins des Boards versorgen. Den ersten Bewegungstest ohne montierte Mechanik durchführen. `SERVO OFF` beendet nur das Steuersignal. Die Stromversorgung bleibt aktiv.

## USB-Befehle

Der serielle Monitor ist auf 115200 Baud eingestellt. Jeder Textbefehl endet mit einem Zeilenumbruch. Das vollständige Protokoll steht in [serial_link.cpp](src/serial_link.cpp).

| Befehl | Funktion |
|---|---|
| `STATUS` | Aktuellen Zustand und Audiowerte als JSON ausgeben |
| `TUNE` | Testmelodie abspielen |
| `REC` | Drei Sekunden aufnehmen und wiedergeben |
| `REPLAY` / `ORIGINAL` | Letzte Aufnahme mit Filtern oder im Original abspielen |
| `PLAY startup` / `PLAY notification` / `PLAY user` | Gleichnamige MP3-Datei aus `/sounds/` abspielen, sofern vorhanden |
| `LISTEN` / `STOP` | Mikrofonstream starten oder laufende Audioaktion beenden |
| `AUDIO <vol> <gain> <hp> <hpHz> <gate> <gateDb>` | Lautstärke, Mikrofonverstärkung, Hochpass und Noise Gate setzen |
| `SAVE` | Aktive Audiowerte dauerhaft speichern |
| `RESET` | Standardwerte vorübergehend aktivieren. Anschliessend `SAVE` senden, um sie dauerhaft zu übernehmen |
| `HEAD <pan> <tilt>` / `CENTER` / `SERVO OFF` | Winkel einstellen, Mittelstellung anfahren oder Servosignale abschalten |

### Mikrofon einstellen

Mit `AUDIO 70 12 1 100 0 -50` lässt sich die Einstellung aus Notebook 02 ausprobieren. Die Mikrofonverstärkung beträgt 12, der Hochpass ist bei 100 Hz aktiv und das Noise Gate ausgeschaltet. Der Standardwert für die Verstärkung ist 3. Die Werte zuerst mit `STATUS` und einer Hörprobe prüfen und bei Bedarf mit `SAVE` speichern.

### Audiodaten übertragen

Aufnahme und Wiedergabe wechseln sich ab. `LISTEN` beendet die Wiedergabe und liefert gefilterte Mono-Daten mit 16 kHz. Auf jede Zeile `MIC <n>` folgen genau `n` Byte PCM-Daten im Format int16 Little Endian.

Für die Wiedergabe sendet der Rechner `SPEAK [rate]`, danach für jeden Block `PCM <n>` und die zugehörigen `n` Byte im selben PCM-Format. Die Abtastrate richtet sich nach dem Audiomaterial. Für Thorsten Low passen 16 000 Hz, für Thorsten Medium 22 050 Hz. Ohne Angabe verwendet die Firmware 16 000 Hz.

Nach dem letzten Block sendet der Rechner `END`. Die Firmware meldet das Ende der Wiedergabe mit `DONE`. Einzelne PCM-Blöcke erhalten keine Bestätigung. Fehler beginnen mit `ERR`, Logzeilen mit `[`.
