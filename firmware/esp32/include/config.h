#pragma once
#include <Arduino.h>

#ifndef LIA_ENABLE_SERVO_OUTPUT
#define LIA_ENABLE_SERVO_OUTPUT 0
#endif

namespace Config {
// Beibehaltene, bereits funktionierende Pinbelegung
constexpr int MIC_BCLK = 4;
constexpr int MIC_WS   = 5;
constexpr int MIC_DATA = 6;
constexpr int DAC_BCLK = 12;
constexpr int DAC_WS   = 13;
constexpr int DAC_DATA = 14;

// Pan-/Tilt-Servos (eigene 5-V-Versorgung, gemeinsame Masse)
constexpr int SERVO_PAN_PIN = 18;
constexpr int SERVO_TILT_PIN = 17;
constexpr uint8_t SERVO_PAN_CH = 4;
constexpr uint8_t SERVO_TILT_CH = 5;
constexpr int PAN_MIN = 45;
constexpr int PAN_MAX = 135;
constexpr int TILT_MIN = 60;
constexpr int TILT_MAX = 120;
constexpr int SERVO_NEUTRAL = 90;

constexpr int RECORD_RATE = 16000;
constexpr int RECORD_SECONDS = 3;
constexpr size_t RECORD_FRAMES = RECORD_RATE * RECORD_SECONDS;
}
