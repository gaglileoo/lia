#pragma once
#include <Arduino.h>

// Alle Parameter koennen zur Laufzeit veraendert werden. Kein Flash-Schreiben beim Schieben.
struct AudioTuning {
  float micGain;          // 0.25 .. 12.0; nur Mikrofon-Wiedergabe
  uint8_t volumePercent; // 0 .. 100; alle Lautsprecher-Ausgaben
  bool highPassEnabled;
  uint16_t highPassHz;    // 50 .. 300 Hz
  bool noiseGateEnabled;
  int8_t noiseGateDb;     // -70 .. -20 dBFS
};

namespace AudioSettings {
  void begin();
  AudioTuning get();
  AudioTuning defaults();
  void set(const AudioTuning& values);
  bool save();            // Speichert nur auf ausdruecklichen Klick in NVS.
  void reset();           // Setzt nur Laufzeitwerte zurueck (Speichern separat).
}
