#include "storage_manager.h"
#include "config.h"
#include <LittleFS.h>
#include <sys/stat.h>

namespace {
  bool mounted = false;
  constexpr const char* MOUNT_PATH = "/littlefs";

  // Fehlende optionale Dateien sind normal. FS.open/exists kann dafuer
  // in Arduino-ESP32 Fehlermeldungen erzeugen; stat prueft ohne Logspam.
  bool fileInfo(const char* path, struct stat& info) {
    if(!mounted || !path) return false;
    const String fullPath = String(MOUNT_PATH) + path;
    return ::stat(fullPath.c_str(), &info) == 0;
  }
  bool pathExists(const char* path) {
    struct stat info;
    return fileInfo(path, info);
  }
}

namespace StorageManager {
bool begin() {
  mounted = LittleFS.begin(true, MOUNT_PATH);
  if (mounted && !pathExists("/sounds")) LittleFS.mkdir("/sounds");
  Serial.printf("[FS] LittleFS %s; %lu KB frei\n", mounted ? "OK" : "FEHLER",
                (unsigned long)(mounted ? freeBytes()/1024 : 0));
  return mounted;
}
bool ready() { return mounted; }
const char* path(Track t) {
  switch(t) {
    case Track::Startup: return "/sounds/startup.mp3";
    case Track::Notification: return "/sounds/notification.mp3";
    case Track::User: return "/sounds/user.mp3";
    default: return nullptr;
  }
}
const char* label(Track t) {
  switch(t) {
    case Track::Startup: return "startup";
    case Track::Notification: return "notification";
    case Track::User: return "user";
    default: return "invalid";
  }
}
Track parseTrack(const String& s) {
  if (s=="startup") return Track::Startup;
  if (s=="notification") return Track::Notification;
  if (s=="user") return Track::User;
  return Track::Invalid;
}
bool exists(Track t) {
  struct stat info;
  return fileInfo(path(t), info) && S_ISREG(info.st_mode);
}
size_t size(Track t) {
  struct stat info;
  return fileInfo(path(t), info) && S_ISREG(info.st_mode) ? (size_t)info.st_size : 0;
}
size_t totalBytes() { return mounted ? LittleFS.totalBytes() : 0; }
size_t freeBytes() { return mounted ? LittleFS.totalBytes()-LittleFS.usedBytes() : 0; }
bool remove(Track t) {
  return mounted && path(t) && (!exists(t) || LittleFS.remove(path(t)));
}
}
