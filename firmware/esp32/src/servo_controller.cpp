#include "servo_controller.h"
#include "config.h"

namespace {
  portMUX_TYPE guard = portMUX_INITIALIZER_UNLOCKED;
  int panSetpoint = Config::SERVO_NEUTRAL;
  int tiltSetpoint = Config::SERVO_NEUTRAL;
  float panPosition = Config::SERVO_NEUTRAL;
  float tiltPosition = Config::SERVO_NEUTRAL;
  uint32_t lastStep = 0;
  bool runtimeEnabled = false;
  bool panCommanded = false;
  bool tiltCommanded = false;
  bool pwmInitialized = false;

  void pwmAngle(int channel,int deg) {
#if LIA_ENABLE_SERVO_OUTPUT
    // Konservative 1000..2000 us; mechanische Endpunkte pruefen!
    int pulseUs=1000 + ((deg*1000)/180);
    // ESP32-S3 LEDC: maximal 14 Bit. 50 Hz = 20.000 us pro Periode.
    uint32_t duty=(uint32_t)((uint64_t)pulseUs*16383/20000);
    const bool commanded = channel == Config::SERVO_PAN_CH ? panCommanded : tiltCommanded;
    if(pwmInitialized) ledcWrite(channel,(runtimeEnabled && commanded) ? duty : 0);
#else
    (void)channel;(void)deg;
#endif
  }
  float stepToward(float current, int target) {
    if(current < target) return min(current + 0.7f,(float)target);
    if(current > target) return max(current - 0.7f,(float)target);
    return current;
  }
}
namespace ServoController {
void begin() {
#if LIA_ENABLE_SERVO_OUTPUT
  const uint32_t fPan=ledcSetup(Config::SERVO_PAN_CH,50,14);
  const uint32_t fTilt=ledcSetup(Config::SERVO_TILT_CH,50,14);
  pwmInitialized=(fPan>0 && fTilt>0);
  if(pwmInitialized) {
    ledcAttachPin(Config::SERVO_PAN_PIN,Config::SERVO_PAN_CH);
    ledcAttachPin(Config::SERVO_TILT_PIN,Config::SERVO_TILT_CH);
    pwmAngle(Config::SERVO_PAN_CH,Config::SERVO_NEUTRAL);
    pwmAngle(Config::SERVO_TILT_CH,Config::SERVO_NEUTRAL);
  } else {
    runtimeEnabled=false;
    Serial.println("[SERVO] FEHLER: PWM nicht initialisiert");
  }
#endif
  Serial.printf("[SERVO] %s Pan=%d Tilt=%d\n",
#if LIA_ENABLE_SERVO_OUTPUT
    "PWM vorbereitet; wartet auf Regler",
#else
    "Simulation (keine Hardware-Ausgabe)",
#endif
    Config::SERVO_PAN_PIN,Config::SERVO_TILT_PIN);
}
void setPan(int degrees) {
  portENTER_CRITICAL(&guard);
  panSetpoint=constrain(degrees,Config::PAN_MIN,Config::PAN_MAX);
  panCommanded=true;
  runtimeEnabled=true;
  portEXIT_CRITICAL(&guard);
}
void setTilt(int degrees) {
  portENTER_CRITICAL(&guard);
  tiltSetpoint=constrain(degrees,Config::TILT_MIN,Config::TILT_MAX);
  tiltCommanded=true;
  runtimeEnabled=true;
  portEXIT_CRITICAL(&guard);
}
void center() {setPan(Config::SERVO_NEUTRAL);setTilt(Config::SERVO_NEUTRAL);}
int targetPan() {portENTER_CRITICAL(&guard);int x=panSetpoint;portEXIT_CRITICAL(&guard);return x;}
int targetTilt() {portENTER_CRITICAL(&guard);int x=tiltSetpoint;portEXIT_CRITICAL(&guard);return x;}
int pan() {return (int)roundf(panPosition);}
int tilt() {return (int)roundf(tiltPosition);}
bool hardwareEnabled() {return LIA_ENABLE_SERVO_OUTPUT==1 && pwmInitialized;}
bool outputsActive() {return hardwareEnabled() && runtimeEnabled && (panCommanded || tiltCommanded);}
void setOutputsActive(bool enabled) {
#if LIA_ENABLE_SERVO_OUTPUT
  if(!pwmInitialized) return;
  runtimeEnabled = enabled;
  if(!enabled) {
    panCommanded=false;
    tiltCommanded=false;
    panSetpoint=pan();
    tiltSetpoint=tilt();
    ledcWrite(Config::SERVO_PAN_CH,0);
    ledcWrite(Config::SERVO_TILT_CH,0);
  }
#else
  (void)enabled;
#endif
}
void update() {
  if(millis()-lastStep < 20) return;
  lastStep=millis();
  if(runtimeEnabled && panCommanded) panPosition=stepToward(panPosition,targetPan());
  if(runtimeEnabled && tiltCommanded) tiltPosition=stepToward(tiltPosition,targetTilt());
  pwmAngle(Config::SERVO_PAN_CH,pan());
  pwmAngle(Config::SERVO_TILT_CH,tilt());
}
}
