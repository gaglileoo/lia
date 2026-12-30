#include "audio_processing.h"
#include <math.h>

void AudioProcessor::reset() {
  lastInput_ = 0.f;
  lastHighPass_ = 0.f;
  envelope_ = 0.f;
  gateLevel_ = 1.f;
}

void AudioProcessor::process(const int16_t* source, int16_t* dest, size_t count,
                            const AudioTuning& t, int sampleRate) {
  if (!source || !dest || sampleRate <= 0) return;
  const float dt = 1.f / (float)sampleRate;
  const float rc = 1.f / (2.f * PI * (float)t.highPassHz);
  const float hpAlpha = rc / (rc + dt);
  const float envAttack = dt / (0.010f + dt);
  const float envRelease = dt / (0.100f + dt);
  const float gateAttack = dt / (0.010f + dt);
  const float gateRelease = dt / (0.080f + dt);
  const float threshold = powf(10.f, (float)t.noiseGateDb / 20.f);
  for (size_t i = 0; i < count; i++) {
    float x = (float)source[i];
    float y = hpAlpha * (lastHighPass_ + x - lastInput_);
    lastInput_ = x;
    lastHighPass_ = y;
    if (t.highPassEnabled) x = y;
    x *= t.micGain;
    // Schwelle in dBFS; Gate mit geglaettetem Pegel vermeidet hartes Knacken.
    float level = fabsf(x) / 32768.f;
    envelope_ += (level > envelope_ ? envAttack : envRelease) * (level - envelope_);
    if (t.noiseGateEnabled) {
      float goal = envelope_ >= threshold ? 1.f : 0.f;
      gateLevel_ += (goal > gateLevel_ ? gateAttack : gateRelease) * (goal - gateLevel_);
      x *= gateLevel_;
    } else {
      gateLevel_ = 1.f;
    }
    x = constrain(x, -32768.f, 32767.f);
    dest[i] = (int16_t)lrintf(x);
  }
}
