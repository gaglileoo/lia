#pragma once
#include <Arduino.h>

enum class Track : uint8_t { Startup = 0, Notification = 1, User = 2, Invalid = 255 };

namespace StorageManager {
  bool begin();
  bool ready();
  const char* path(Track t);
  const char* label(Track t);
  Track parseTrack(const String& s);
  bool exists(Track t);
  size_t size(Track t);
  size_t totalBytes();
  size_t freeBytes();
  bool remove(Track t);
}
