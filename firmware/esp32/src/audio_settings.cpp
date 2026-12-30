#include "audio_settings.h"
#include <Preferences.h>
#include <math.h>

namespace {
  portMUX_TYPE tuningLock = portMUX_INITIALIZER_UNLOCKED;
  constexpr AudioTuning DEFAULTS = {3.0f, 70, true, 100, false, -50};
  AudioTuning active = DEFAULTS;

  AudioTuning valid(AudioTuning x) {
    if (!isfinite(x.micGain)) x.micGain = DEFAULTS.micGain;
    x.micGain = constrain(x.micGain, 0.25f, 12.0f);
    x.volumePercent = (uint8_t)constrain((int)x.volumePercent, 0, 100);
    x.highPassHz = (uint16_t)constrain((int)x.highPassHz, 50, 300);
    x.noiseGateDb = (int8_t)constrain((int)x.noiseGateDb, -70, -20);
    return x;
  }
}

namespace AudioSettings {
void begin() {
  Preferences p;
  AudioTuning x = DEFAULTS;
  if (p.begin("lia-audio", true)) {
    x.micGain = p.getFloat("micGain", x.micGain);
    x.volumePercent = p.getUChar("volume", x.volumePercent);
    x.highPassEnabled = p.getBool("hpEnabled", x.highPassEnabled);
    x.highPassHz = p.getUShort("hpHz", x.highPassHz);
    x.noiseGateEnabled = p.getBool("gateOn", x.noiseGateEnabled);
    x.noiseGateDb = p.getChar("gateDb", x.noiseGateDb);
    p.end();
  }
  set(x);
  Serial.println("[TUNING] Audio-Einstellungen geladen");
}
AudioTuning get() {
  portENTER_CRITICAL(&tuningLock);
  AudioTuning x = active;
  portEXIT_CRITICAL(&tuningLock);
  return x;
}
AudioTuning defaults() { return DEFAULTS; }
void set(const AudioTuning& x) {
  AudioTuning normalized = valid(x);
  portENTER_CRITICAL(&tuningLock);
  active = normalized;
  portEXIT_CRITICAL(&tuningLock);
}
void reset() { set(DEFAULTS); }
bool save() {
  AudioTuning x = get();
  Preferences p;
  if (!p.begin("lia-audio", false)) return false;
  bool ok =
    p.putFloat("micGain", x.micGain) == sizeof(float) &&
    p.putUChar("volume", x.volumePercent) == 1 &&
    p.putBool("hpEnabled", x.highPassEnabled) == 1 &&
    p.putUShort("hpHz", x.highPassHz) == 2 &&
    p.putBool("gateOn", x.noiseGateEnabled) == 1 &&
    p.putChar("gateDb", x.noiseGateDb) == 1;
  p.end();
  return ok;
}
}
