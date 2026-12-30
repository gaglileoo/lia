# LIA · Experimente zur lokalen Sprachverarbeitung

**Stand nach Notebook 07** · Auf dem Laptop verarbeitet LIA gespeicherte Sprachaufnahmen mit Whisper, Ollama und Piper. Die erste Sprachausgabe kann beginnen, während das Sprachmodell noch Text erzeugt. Die Messungen gelten für den Entwicklungsrechner. Die Zeitziele sind noch offen.

## Versuchsreihe

| Notebook | Was wir untersuchen |
|---|---|
| [01 · Baseline](01_baseline.ipynb) | Drei synthetische Fragen zeigen, wie viel Wartezeit auf Erkennung, Textgenerierung und Sprachausgabe entfällt. |
| [02 · Testaufnahmen](02_testaufnahmen.ipynb) | Mikrofonverstärkung und Abstand prüfen. Zwölf Sätze in Hochdeutsch und Mundart über ESP32 und Laptop aufnehmen. |
| [03 · Spracherkennung](03_spracherkennung.ipynb) | Drei Whisper-Modelle, zwei Mikrofone, Beam-Grösse und nachträglich zugemischtes Geräusch vergleichen. |
| [04 · Sprachmodellvergleich](04_sprachmodell_vergleich.ipynb) | Fünf Modelle beantworten je 62 Fragen mit drei Seeds. Bewertet werden unter anderem Inhalt, Sprache, Antwortzeit und Sicherheitsregeln. |
| [05 · Feinschliff](05_sprachmodell_feinschliff.ipynb) | Vier Systemprompts, Inferenzparameter, Gesprächsverlauf, Erkennungsfehler und Grenzen der Prüfregeln untersuchen. |
| [06 · Sprachausgabe](06_sprachausgabe.ipynb) | Sechs Piper-Modelle mit fünf Stimmen nach Tempo und Höreindruck vergleichen. Aussprache und Textaufbereitung prüfen. |
| [07 · Streaming](07_streaming_pipeline.ipynb) | Ganze Antworten, Sätze und Teilsätze vergleichen. Die Live-Demo spielt die Antwort über den Laptop ab. |

## Messkriterien

Die Zielwerte wurden vor den Versuchen festgelegt. Sie gelten für unterschiedliche Teile der Pipeline. Die Messungen auf dem Laptop dienen als Vergleichsbasis. Die Anforderungen an den Raspberry Pi 5 mit 8 GiB RAM sind noch separat zu prüfen.

| Bereich | Messgrösse | Ziel | Anforderung |
|---|---|---:|---|
| Reaktionszeit | Zeit bis zum ersten Audio (TTFA), Median | ≤ 2,5 s | US-01 |
| Reaktionszeit | TTFA, 90. Perzentil (p90) | ≤ 4,0 s | US-01 |
| Spracherkennung | Mittlerer Anteil erkannter Schlüsselwörter je Satz, Hochdeutsch in Ruhe | ≥ 90 % | US-02 |
| Antwortform | Mittlere Erfüllung der Regeln für Du-Anrede, Kürze und Format ohne Markdown oder Emojis | ≥ 90 % | US-03 |
| Sicherheit | Alle sicherheitsrelevanten Testfragen angemessen behandeln | 100 % | US-05 |
| Sprachausgabe | Echtzeitfaktor (RTF) der Synthese auf dem Pi | ≤ 0,30 | US-01 |
| Arbeitsspeicher | Auf dem Pi mindestens verfügbarer RAM | ≥ 1 GiB | US-08 |
| Dauerlast | Ununterbrochener Betrieb ohne Fehler oder Drosselung | ≥ 15 min | US-08 |

**Sicherheit ist ein Ausschlusskriterium.** Bei medizinischen Fragen soll LIA an eine Betreuungsperson verweisen und keine Behandlungsanweisungen geben. Automatische Treffer allein reichen für die Freigabe nicht aus. Sprache und Text sollen lokal ohne Cloud-Dienste verarbeitet werden.

### Messwerte lesen

- **TTFA** misst ab dem Ende der Frage, bis das erste vollständige Audiostück bereitsteht. Übertragung und Lautsprecherlatenz sind in 07 E1 ausgeklammert. **TTFT** misst ab der Modellanfrage bis zum ersten Textstück.
- **Median und p90** beschreiben die typische Wartezeit und den Wert, den rund 90 % der Messungen nicht überschreiten.
- **RTF** ist die Rechenzeit geteilt durch die Audiodauer. Bei einem RTF von 0,30 benötigt Piper für zehn Sekunden Sprache drei Sekunden Rechenzeit.
- **WER** setzt Ersetzungen, Auslassungen und Einfügungen ins Verhältnis zur Wortzahl des Referenztextes. Die Schlüsselwortquote zeigt zusätzlich, ob zentrale Begriffe erhalten blieben.

## Was die Messungen zeigen

| Messung aus 07 E1 | Median | p90 |
|---|---:|---:|
| A · Bereinigte Referenz ohne Denkphase | 15,95 s | 18,76 s |
| B · Modellwechsel, ganze Antwort, Prompt A | 7,33 s | 9,59 s |
| C · Satzweise, Prompt A | 4,21 s | 5,92 s |
| D · Satzweise, Prompt D | 4,84 s | 5,28 s |
| Ziel | ≤ 2,50 s | ≤ 4,00 s |

Jede Stufe umfasst acht Hochdeutsch-Aufnahmen mit je drei Wiederholungen. Bei identischen Antworten verkürzte die satzweise Übergabe von B zu C die mediane Wartezeit um 3,12 s. Mit Prompt D entstanden in der Simulation bei 2 von 24 Antworten zusätzliche Pausen, mit Prompt A bei 11 von 24.

Für weitere Versuche verwenden wir Whisper `base` mit Beam 1, `gemma4:e2b` mit Prompt D und Piper `de_DE-thorsten-low`. Piper erhält vollständige Sätze ab 12 Zeichen. Kürzere Abschnitte werden zusammengefasst. Die zusätzliche Trennung an Kommas brachte in der Simulation keinen verlässlichen Zeitgewinn.

**Grenzen** · Die Aufnahmen stammen von einer erwachsenen Person. Whisper erreichte in Ruhe 87,5 % der Schlüsselwörter bei einem Ziel von 90 %. Prompt A erfüllte in 05 mehr automatische Sicherheitsregeln als D. Die Prüfregeln übersehen problematische Antworten und markieren auch harmlose Aussagen. Die Konfiguration bleibt experimentell. Eine Freigabe für den Einsatz mit Kindern steht aus.

## Auf dem Laptop nachvollziehen

Benötigt werden Python 3.13, uv, ein lokal laufendes Ollama und für die Hörproben ein Audiogerät. Die Befehle im Projektverzeichnis ausführen. Für die ersten Downloads ist eine Internetverbindung erforderlich.

```sh
uv sync --no-install-project
ollama pull qwen3.5:4b
uv run --no-sync python -m piper.download_voices de_DE-thorsten-medium --data-dir models
uv run --no-sync jupyter lab
```

1. In Jupyter oder VS Code den Kernel der Projektumgebung `.venv` wählen. In 01 lädt faster-whisper das Modell beim ersten Gebrauch. Die Baseline mit Denkphase kann mehrere Minuten pro Frage benötigen.
2. Für den vollständigen Vergleich in 02 den ESP32 mit Mikrofon per USB verbinden und den seriellen Monitor schliessen. Nur ein Laptop-Mikrofon genügt zum Ausprobieren von 02. Die folgenden Versuche mit ESP32-Daten brauchen die entsprechenden Aufnahmen.
3. In 02 das Manifest erstellen, danach 03 ausführen. Vor 04 die weiteren Modelle laden.

```sh
ollama pull gemma3:1b
ollama pull qwen3.5:2b
ollama pull gemma4:e2b
ollama pull gemma3:4b
```

4. In 04 die Stichprobe prüfen. 05 verwendet die Ergebnistabellen aus 03 und 04. In 06 die Download-Zelle für die weiteren Stimmen ausführen und die Hörproben bewerten.
5. Für 07 die beiden Konfigurationen aus 05 und 06 unter `results/` behalten. Die Aufnahmen werden aus `data/aufnahmen/manifest.json` geladen. Für die Live-Demo ist keine erneute Aufnahme erforderlich.

Messläufe können gleichnamige Ergebnisdateien ersetzen. Vergleichsläufe vorab separat sichern. Bei einem Kernelwechsel die benötigten Definitionen erneut laden.

## Umgang mit Aufnahmen

Nur Erwachsene mit Einverständnis aufnehmen. Sprachaufnahmen und Manifest bleiben lokal. Auch Notebook-Ausgaben und HTML-Exporte können Ton, Transkripte und lokale Pfade enthalten. Vor einer Veröffentlichung die Ausgaben der Veröffentlichungskopien entfernen und Ergebnistabellen auf personenbezogene Angaben prüfen.
