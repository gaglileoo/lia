# LIA – Local Intelligent Assistant

LIA soll Kinder bei längeren Spitalaufenthalten als Lernbegleiterin unterstützen. Im Rahmen unseres Wirtschaftsinformatik-Studiums an der ZHAW untersuchen wir, wie LIA gesprochene Fragen lokal verarbeiten und kindgerecht beantworten kann.

![Montage von LIA](docs/media/aufbau.gif)

## Aktueller Stand

Der Prototyp läuft auf dem Laptop. Er erkennt aufgenommene Fragen und liest die Antwort Satz für Satz vor, während das Sprachmodell noch weiterschreibt. Bisher haben wir mit der Stimme einer erwachsenen Person getestet. Für den Einsatz mit Kindern ist LIA noch nicht freigegeben.

Das Gehäuse ist fertig konstruiert und kommt aus dem 3D-Drucker. Als Nächstes bauen wir die Elektronik ein.

## Einstieg

- [Notebooks 01–07](notebooks/README.md) – Einrichtung, Versuche und Ergebnisse
- [ESP32-Firmware](firmware/esp32/) – eigene Sprachaufnahmen über das Mikrofon am ESP32-S3
- [Hardware](hardware/README.md) – Druckteile, Schrauben und der Python-Code, der die Teile erzeugt

## Team

Leonardo Gaglio · Diogo Da Costa Lopes · Pascal Störrlein