#pragma once
#include <Arduino.h>
#include "audio_settings.h"

// Echtzeitfaehige, rein lokale DSP. Wird ausschliesslich aus der Audio-Task aufgerufen.
class AudioProcessor {
public:
  void reset();
  void process(const int16_t* source, int16_t* dest, size_t count,
               const AudioTuning& tuning, int sampleRate);
private:
  float lastInput_ = 0.0f;
  float lastHighPass_ = 0.0f;
  float envelope_ = 0.0f;
  float gateLevel_ = 1.0f;
};
