#include "music_player.h"
#include "audio_manager.h"
#include <AudioGeneratorMP3.h>
#include <AudioFileSourceLittleFS.h>
#include <AudioOutput.h>
#include <new>

namespace {
class LiaI2SOutput : public AudioOutput {
  int32_t frames32[256];  // 128 Frames, jeweils zwei 32-bit Samples
  size_t count=0;
  bool started=false;
  size_t remaining=0;
  void drain() {
    if(count && !AudioManager::writeStereo(frames32,count)) started=false;
    count=0;
  }
public:
  void nextTick() { remaining=256; }
  LiaI2SOutput() { SetGain(0.34f); SetChannels(2); SetBitsPerSample(16); }
  bool begin() override { started=AudioManager::ready(); return started; }
  bool SetRate(int hz) override {
    drain();
    if(!started || !AudioManager::setOutputRate(hz)) {started=false;return false;}
    hertz=hz;
    return true;
  }
  bool ConsumeSample(int16_t samples[2]) override {
    // false bedeutet Rueckstau: der Decoder behaelt genau dieses Sample
    // fuer den naechsten Tick. Erst nach Annahme das Budget reduzieren.
    if(!started || remaining==0) return false;
    --remaining;
    MakeSampleStereo16(samples);
    frames32[count*2] = (int32_t)Amplify(samples[0])*65536;
    frames32[count*2+1] = (int32_t)Amplify(samples[1])*65536;
    if(++count==128) drain();
    return true;
  }
  void flush() override {drain();}
  bool stop() override {count=0;started=false;return true;}
};
AudioFileSourceLittleFS* file = nullptr;
AudioGeneratorMP3* decoder = nullptr;
LiaI2SOutput* output = nullptr;
bool running = false;
}

namespace MusicPlayer {
bool start(Track track) {
  stop();
  if(!AudioManager::ready() || !StorageManager::exists(track)) return false;
  file = new(std::nothrow) AudioFileSourceLittleFS(StorageManager::path(track));
  if(!file || !file->isOpen()) {stop();return false;}
  output = new(std::nothrow) LiaI2SOutput();
  if(!output) {stop();return false;}
  decoder = new(std::nothrow) AudioGeneratorMP3();
  if(!decoder || !decoder->begin(file,output)) { stop(); return false; }
  running=true;
  // keine Ausgabe hier: laeuft in der Audio-Task, Serial gehoert der Hauptschleife
  return true;
}
void stop() {
  if(decoder) {if(decoder->isRunning()) decoder->stop(); delete decoder;decoder=nullptr;}
  if(output) {output->stop();delete output;output=nullptr;}
  if(file) {file->close();delete file;file=nullptr;}
  running=false;
}
bool tick() {
  if(!running || !decoder) return false;
  output->nextTick();
  if(!decoder->isRunning() || !decoder->loop()) {
    output->flush();
    stop();return false;
  }
  return true;
}
bool playing() {return running;}
}
