#pragma once
#include <Arduino.h>
namespace ServoController {
 void begin();
 void update();
 void setPan(int degrees);
 void setTilt(int degrees);
 void center();
 int pan();
 int tilt();
 int targetPan();
 int targetTilt();
 bool hardwareEnabled();
 bool outputsActive();
 void setOutputsActive(bool enabled);
}
