#pragma once
#include <Arduino.h>

namespace Microphone {
  bool begin();
  bool ready();
  // Blockweise I2S-Daten lesen, skaliert auf int16 PCM.
  size_t readSamples(int16_t* dst, size_t capacity);
}
