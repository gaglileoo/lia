/*
 * LIA ESP32-S3 – Mikrofon, Audiowiedergabe und Servosteuerung ueber USB (CDC).
 * Pinbelegung in include/config.h, Befehle in src/serial_link.cpp.
 */
#include <Arduino.h>
#include <esp_system.h>
#include "config.h"
#include "storage_manager.h"
#include "microphone.h"
#include "audio_manager.h"
#include "audio_settings.h"
#include "servo_controller.h"
#include "serial_link.h"

namespace {
const char* resetReasonName(esp_reset_reason_t reason) {
  switch(reason) {
    case ESP_RST_POWERON: return "Power-on/Hardware-Reset";
    case ESP_RST_EXT: return "Externer Reset";
    case ESP_RST_SW: return "Software-Reset";
    case ESP_RST_PANIC: return "Panic/Absturz";
    case ESP_RST_INT_WDT: return "Interrupt-Watchdog";
    case ESP_RST_TASK_WDT: return "Task-Watchdog";
    case ESP_RST_WDT: return "Watchdog";
    case ESP_RST_DEEPSLEEP: return "Deep-Sleep";
    case ESP_RST_BROWNOUT: return "Brownout/Unterspannung";
    default: return "Unbekannt/sonstiger Reset";
  }
}
}

void setup() {
  Serial.setRxBufferSize(8192);  // Empfangspuffer fuer PCM-Audiodaten
  Serial.begin(115200);
  delay(500);
  Serial.println("[BOOT] LIA ESP32 Core v2.0");
  const esp_reset_reason_t reason=esp_reset_reason();
  Serial.printf("[BOOT] Resetgrund: %s (%d)\n",resetReasonName(reason),(int)reason);
  StorageManager::begin();
  AudioSettings::begin();
  bool mic = Microphone::begin();
  bool audio = AudioManager::begin();
  ServoController::begin();
  SerialLink::begin();
  Serial.printf("[BOOT] Audio=%s Mikrofon=%s\n",audio?"OK":"FEHLER",mic?"OK":"FEHLER");
  if(audio) AudioManager::request(AudioCommand::PlayStartup);
}

void loop() {
  SerialLink::update();
  ServoController::update();
  delay(1);
}
