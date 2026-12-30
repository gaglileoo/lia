#pragma once
#include <Arduino.h>
#include "storage_manager.h"

enum class AudioCommand : uint8_t {
  Stop, PlayStartup, PlayNotification, PlayUser,
  StartRecordReplay, ReplayRecording, ReplayOriginal, PlayTestTune,
  Listen,  // Mikrofon laufend an den Pi streamen (bis Stop)
  Speak    // PCM vom Pi abspielen (bis endSpeech und Puffer leer)
};

namespace AudioManager {
  bool begin();
  bool ready();
  bool request(AudioCommand cmd);
  // Stop wird vor dem Upload angefordert, damit Decoder/Dateisystem frei sind.
  bool stopAndWait(uint32_t timeoutMs=1800);
  const char* stateName();
  bool isIdle();
  bool hasRecording();
  int microphoneRms();
  int microphonePeak();
  uint32_t microphoneClips();
  int outputSampleRate();
  bool setOutputRate(int hz);
  // false bei Treiberfehler/Timeout; nur aus der Audio-Task aufrufen.
  bool writeStereo(const int32_t* interleaved, size_t frames);
  bool writeMono(const int16_t* mono, size_t frames, int rate=0);  // rate 0 = 16 kHz

  // Streaming fuer die Sprachpipeline (16 kHz, int16 little endian, mono).
  // Nur aus der Hauptschleife aufrufen (ein Schreiber, ein Leser je Puffer).
  void setSpeechRate(int hz);  // vor Speak setzen; Standard 16 kHz, Piper liefert 22,05 kHz
  size_t speechSpace();
  size_t pushSpeech(const uint8_t* data, size_t len);
  void endSpeech();
  bool takeSpeechDone();   // true genau einmal, wenn eine Sprachausgabe fertig ist
  size_t readMic(uint8_t* dst, size_t capacity);
  bool takeWriteFault();   // true genau einmal nach einem I2S-Fehler (Meldung in der Hauptschleife)
}
