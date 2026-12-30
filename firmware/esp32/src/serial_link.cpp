/*
 * Protokoll Pi <-> ESP32 ueber USB (115200 Baud nominell, USB CDC ist schneller).
 *
 * Pi -> ESP32, je eine Zeile:
 *   HEAD <pan> <tilt>   Kopf bewegen (Grad, begrenzt in config.h)
 *   CENTER | SERVO OFF  Mitte | PWM aus
 *   LISTEN              Mikrofon streamen (Antwort: MIC-Bloecke), STOP beendet
 *   SPEAK [rate]        danach PCM-Bloecke, Ende mit END (Antwort: DONE nach dem letzten Ton)
 *   PCM <n>\n + n Byte  Sprache, int16 LE, mono, mit der Rate aus SPEAK (Standard 16 kHz)
 *   END                 keine weiteren PCM-Bloecke fuer diese Ausgabe
 *   PLAY startup|notification|user | TUNE | STOP
 *   REC | REPLAY | ORIGINAL          Mikrofontest (3 s) auf dem Roboter selbst
 *   AUDIO <vol> <gain> <hp 0|1> <hpHz> <gate 0|1> <gateDb>   Laufzeitwerte setzen
 *   SAVE | RESET        Audiowerte dauerhaft speichern | Standardwerte
 *   STATUS              Antwort: STATUS {json}
 *
 * ESP32 -> Pi: OK <befehl> | ERR <grund> | STATUS {json} | DONE | MIC <n>\n + n Byte
 * Zeilen, die mit '[' beginnen, sind Log-Ausgaben und werden vom Pi ignoriert.
 */
#include "serial_link.h"
#include "audio_manager.h"
#include "audio_settings.h"
#include "servo_controller.h"
#include "storage_manager.h"

namespace {
  String line;
  size_t pcmRemaining = 0;   // noch erwartete Byte des aktuellen PCM-Blocks
  uint8_t chunk[1024];

  void reply(const char* text) { Serial.println(text); }

  // Gleiche Felder wie die fruehere Web-API, damit die Steuerseite unveraendert lesen kann
  void status() {
    const AudioTuning t = AudioSettings::get();
    Serial.printf(
      "STATUS {\"audio\":\"%s\",\"recorded\":%s,\"micRms\":%d,\"micPeak\":%d,\"micClips\":%lu,"
      "\"tuning\":{\"micGain\":%.2f,\"volume\":%u,\"hpEnabled\":%s,\"hpHz\":%u,\"gateEnabled\":%s,\"gateDb\":%d},"
      "\"pan\":%d,\"tilt\":%d,\"targetPan\":%d,\"targetTilt\":%d,\"servoOutputOn\":%s,\"servoActive\":%s,"
      "\"heap\":%lu,\"freeBytes\":%lu,\"startup\":%u,\"notification\":%u,\"user\":%u}\n",
      AudioManager::stateName(), AudioManager::hasRecording() ? "true" : "false",
      AudioManager::microphoneRms(), AudioManager::microphonePeak(),
      (unsigned long)AudioManager::microphoneClips(), t.micGain, t.volumePercent,
      t.highPassEnabled ? "true" : "false", t.highPassHz, t.noiseGateEnabled ? "true" : "false",
      t.noiseGateDb, ServoController::pan(), ServoController::tilt(), ServoController::targetPan(),
      ServoController::targetTilt(), ServoController::outputsActive() ? "true" : "false",
      ServoController::hardwareEnabled() ? "true" : "false", (unsigned long)ESP.getFreeHeap(),
      (unsigned long)StorageManager::freeBytes(), (unsigned)StorageManager::size(Track::Startup),
      (unsigned)StorageManager::size(Track::Notification), (unsigned)StorageManager::size(Track::User));
  }

  bool audio(AudioCommand c) {
    if (!AudioManager::request(c)) { reply("ERR audio"); return false; }
    return true;
  }

  void handle(const String& cmd) {
    char word[12] = {0};
    sscanf(cmd.c_str(), "%11s", word);
    const String w(word);
    if (w == "HEAD") {
      int pan, tilt;
      if (sscanf(cmd.c_str(), "HEAD %d %d", &pan, &tilt) != 2) { reply("ERR HEAD <pan> <tilt>"); return; }
      ServoController::setPan(pan);
      ServoController::setTilt(tilt);
    } else if (w == "CENTER") {
      ServoController::center();
    } else if (cmd == "SERVO OFF") {
      ServoController::setOutputsActive(false);
    } else if (w == "LISTEN") {
      if (!audio(AudioCommand::Listen)) return;
    } else if (w == "SPEAK") {
      int hz = 0;
      sscanf(cmd.c_str(), "SPEAK %d", &hz);
      AudioManager::setSpeechRate(hz);
      if (!audio(AudioCommand::Speak)) return;
    } else if (w == "PCM") {
      pcmRemaining = (size_t)cmd.substring(4).toInt();
      return;  // kein OK pro Block, sonst zu viel Verkehr
    } else if (w == "END") {
      AudioManager::endSpeech();
      return;  // Antwort kommt als DONE, wenn der letzte Ton gespielt ist
    } else if (w == "PLAY") {
      const Track t = StorageManager::parseTrack(cmd.substring(5));
      if (t == Track::Invalid) { reply("ERR PLAY startup|notification|user"); return; }
      if (!audio(t == Track::Startup ? AudioCommand::PlayStartup
                 : t == Track::Notification ? AudioCommand::PlayNotification : AudioCommand::PlayUser)) return;
    } else if (w == "TUNE") {
      if (!audio(AudioCommand::PlayTestTune)) return;
    } else if (w == "STOP") {
      if (!audio(AudioCommand::Stop)) return;
    } else if (w == "REC") {
      if (!audio(AudioCommand::StartRecordReplay)) return;
    } else if (w == "REPLAY" || w == "ORIGINAL") {
      if (!AudioManager::hasRecording()) { reply("ERR keine Aufnahme"); return; }
      if (!audio(w == "REPLAY" ? AudioCommand::ReplayRecording : AudioCommand::ReplayOriginal)) return;
    } else if (w == "AUDIO") {
      int vol, hp, hpHz, gate, gateDb;
      float gain;
      if (sscanf(cmd.c_str(), "AUDIO %d %f %d %d %d %d", &vol, &gain, &hp, &hpHz, &gate, &gateDb) != 6) {
        reply("ERR AUDIO <vol> <gain> <hp> <hpHz> <gate> <gateDb>");
        return;
      }
      AudioSettings::set({gain, (uint8_t)constrain(vol, 0, 100), hp != 0, (uint16_t)hpHz, gate != 0, (int8_t)gateDb});
    } else if (w == "SAVE") {
      if (!AudioSettings::save()) { reply("ERR SAVE"); return; }
    } else if (w == "RESET") {
      AudioSettings::reset();
    } else if (w == "STATUS") {
      status();
      return;
    } else {
      reply("ERR unbekannt");
      return;
    }
    Serial.printf("OK %s\n", word);
  }

  // PCM-Byte nur so weit lesen, wie Platz im Sprachpuffer ist (Rest wartet im USB-Puffer)
  void readPcm() {
    size_t n = min(min(pcmRemaining, sizeof(chunk)), AudioManager::speechSpace());
    n = min(n, (size_t)Serial.available());
    if (pcmRemaining > 1) n &= ~(size_t)1;  // ganze Samples
    if (!n) return;
    n = Serial.readBytes(chunk, n);
    AudioManager::pushSpeech(chunk, n);
    pcmRemaining -= n;
  }
}

namespace SerialLink {
void begin() { line.reserve(96); }

void update() {
  if (pcmRemaining) readPcm();
  while (!pcmRemaining && Serial.available()) {
    const char c = (char)Serial.read();
    if (c == '\n') {
      line.trim();
      if (line.length()) handle(line);
      line = "";
    } else if (line.length() < 95) {
      line += c;
    }
  }
  const size_t n = AudioManager::readMic(chunk, sizeof(chunk));
  if (n) {
    Serial.printf("MIC %u\n", (unsigned)n);
    Serial.write(chunk, n);
  }
  if (AudioManager::takeSpeechDone()) reply("DONE");
  if (AudioManager::takeWriteFault()) reply("[AUDIO] I2S-Fehler: Wiedergabe gestoppt");
}
}
