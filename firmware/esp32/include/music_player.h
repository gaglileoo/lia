#pragma once
#include "storage_manager.h"

namespace MusicPlayer {
  bool start(Track track);
  void stop();
  // Ein kleines Stück MP3 decodieren. true = spielt weiter.
  bool tick();
  bool playing();
}
