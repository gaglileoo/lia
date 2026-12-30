#include "audio_manager.h"
#include "config.h"
#include "microphone.h"
#include "music_player.h"
#include "audio_settings.h"
#include "audio_processing.h"
#include <driver/i2s.h>
#include <esp_heap_caps.h>
#include <math.h>
#include <freertos/stream_buffer.h>

namespace {
  enum class Phase : uint8_t { Idle, Music, Recording, Replay, Tune, Listen, Speech };
  struct Message {AudioCommand command;uint32_t token;};
  QueueHandle_t commands=nullptr;
  TaskHandle_t workerHandle=nullptr;
  volatile Phase phase=Phase::Idle;
  volatile bool outReady=false;
  volatile bool recordingSaved=false;
  volatile int rms=0;
  volatile int peak=0;
  volatile uint32_t clipping=0;
  volatile uint32_t stopAcknowledged=0;
  uint32_t stopIssued=0;
  int rate=Config::RECORD_RATE;
  bool writeFault=false; // Ausschliesslich von der Audio-Task verwendet.
  constexpr uint32_t WRITE_TIMEOUT_MS=50;
  volatile bool faultReported=false;

  // Sprache vom Pi (2 s Puffer) und Mikrofon zum Pi (1 s Puffer)
  StreamBufferHandle_t speechStream=nullptr;
  StreamBufferHandle_t micStream=nullptr;
  volatile bool speechEnded=false;
  volatile bool speechDone=false;
  volatile int speechRate=Config::RECORD_RATE;
  AudioProcessor listenProcessor;

  int16_t* voice=nullptr;
  size_t voiceFrames=0;
  size_t replayFrames=0;
  bool rawReplay=false;
  AudioProcessor playbackProcessor;
  double rmsSquares=0;
  size_t noteIndex=0;
  size_t noteSamples=0;

  constexpr int notes[][2] = {
    {392,170},{494,170},{587,210},{784,300},{0,100},
    {659,180},{587,180},{494,240},{523,310},{0,100},
    {587,180},{740,180},{880,340},{784,250},{587,360}
  };
  constexpr size_t NOTE_COUNT=sizeof(notes)/sizeof(notes[0]);

  bool setupDac() {
    i2s_config_t c={};
    c.mode=(i2s_mode_t)(I2S_MODE_MASTER|I2S_MODE_TX);
    c.sample_rate=Config::RECORD_RATE;
    c.bits_per_sample=I2S_BITS_PER_SAMPLE_32BIT;
    c.channel_format=I2S_CHANNEL_FMT_RIGHT_LEFT;
    c.communication_format=I2S_COMM_FORMAT_STAND_I2S;
    c.dma_buf_count=8;
    c.dma_buf_len=128;
    c.tx_desc_auto_clear=true;
    i2s_pin_config_t p={};
    p.mck_io_num=I2S_PIN_NO_CHANGE;
    p.bck_io_num=Config::DAC_BCLK;
    p.ws_io_num=Config::DAC_WS;
    p.data_out_num=Config::DAC_DATA;
    p.data_in_num=I2S_PIN_NO_CHANGE;
    if(i2s_driver_install(I2S_NUM_0,&c,0,nullptr)!=ESP_OK) return false;
    if(i2s_set_pin(I2S_NUM_0,&p)!=ESP_OK){i2s_driver_uninstall(I2S_NUM_0);return false;}
    i2s_zero_dma_buffer(I2S_NUM_0);
    return true;
  }
  void stopCurrent(bool keepSpeech=false) {
    MusicPlayer::stop();
    if(phase==Phase::Speech) speechDone=true;
    phase=Phase::Idle;
    // Bei SPEAK den Puffer behalten: der Pi darf PCM schon senden, bevor die Task den Befehl sieht
    if(speechStream && !keepSpeech) xStreamBufferReset(speechStream);
    if(outReady) {
      rate=-1;
      AudioManager::setOutputRate(Config::RECORD_RATE);
      i2s_zero_dma_buffer(I2S_NUM_0);
    }
  }
  void apply(const Message& m) {
    stopCurrent(m.command==AudioCommand::Speak);
    switch(m.command) {
      case AudioCommand::Stop: stopAcknowledged=m.token; break;
      case AudioCommand::PlayStartup:
        if(MusicPlayer::start(Track::Startup)) phase=Phase::Music;
        else {noteIndex=0;noteSamples=0;phase=Phase::Tune;}
        break;
      case AudioCommand::PlayNotification:
        if(MusicPlayer::start(Track::Notification)) phase=Phase::Music;
        break;
      case AudioCommand::PlayUser:
        if(MusicPlayer::start(Track::User)) phase=Phase::Music;
        break;
      case AudioCommand::StartRecordReplay:
        if(voice && Microphone::ready()) {
          recordingSaved=false;
          rms=0;peak=0;clipping=0;
          voiceFrames=0;
          replayFrames=0;
          rmsSquares=0;
          i2s_zero_dma_buffer(I2S_NUM_1);
          phase=Phase::Recording;
        }
        break;
      case AudioCommand::ReplayRecording:
        if(recordingSaved && voice) {rawReplay=false;playbackProcessor.reset();replayFrames=0;phase=Phase::Replay;}
        break;
      case AudioCommand::ReplayOriginal:
        if(recordingSaved && voice) {rawReplay=true;replayFrames=0;phase=Phase::Replay;}
        break;
      case AudioCommand::PlayTestTune:
        noteIndex=0;noteSamples=0;phase=Phase::Tune;
        break;
      case AudioCommand::Listen:
        // Halbduplex: Zuhoeren beendet jede Wiedergabe (stopCurrent oben), LIA hoert sich nicht selbst.
        if(micStream && Microphone::ready()) {
          xStreamBufferReset(micStream);
          listenProcessor.reset();
          peak=0;clipping=0;
          i2s_zero_dma_buffer(I2S_NUM_1);
          phase=Phase::Listen;
        }
        break;
      case AudioCommand::Speak:
        if(speechStream) {speechEnded=false;speechDone=false;phase=Phase::Speech;}
        break;
    }
  }
  void recordingTick() {
    if(!voice || voiceFrames>=Config::RECORD_FRAMES) {phase=Phase::Idle;return;}
    size_t n=Microphone::readSamples(voice+voiceFrames,
                 min((size_t)128,Config::RECORD_FRAMES-voiceFrames));
    for(size_t i=0;i<n;i++) {
      double x=voice[voiceFrames+i];
      rmsSquares+=x*x;
      int a=abs(voice[voiceFrames+i]);
      if(a>peak) peak=a;
      if(a>=32500) clipping++;
    }
    voiceFrames+=n;
    if(voiceFrames>=Config::RECORD_FRAMES) {
      rms=(int)sqrt(rmsSquares/Config::RECORD_FRAMES);
      recordingSaved=true;
      rawReplay=false;
      playbackProcessor.reset();
      replayFrames=0;
      phase=Phase::Replay;
    }
  }
  void replayTick() {
    if(!voice || !recordingSaved || replayFrames>=Config::RECORD_FRAMES) {
      phase=Phase::Idle;return;
    }
    size_t n=min((size_t)128,Config::RECORD_FRAMES-replayFrames);
    if(rawReplay) {
      if(!AudioManager::writeMono(voice+replayFrames,n)) return;
    } else {
      int16_t filtered[128];
      AudioProcessor &processor=playbackProcessor;
      processor.process(voice+replayFrames,filtered,n,AudioSettings::get(),Config::RECORD_RATE);
      if(!AudioManager::writeMono(filtered,n)) return;
    }
    replayFrames+=n;
    if(replayFrames>=Config::RECORD_FRAMES) phase=Phase::Idle;
  }
  void toneTick() {
    if(noteIndex>=NOTE_COUNT) {phase=Phase::Idle;return;}
    int hz=notes[noteIndex][0];
    size_t total=Config::RECORD_RATE*notes[noteIndex][1]/1000;
    size_t frames=min((size_t)128,total-noteSamples);
    int16_t samples[128];
    for(size_t i=0;i<frames;i++) {
      size_t k=noteSamples+i;
      float edge = fminf(1.0f, fminf((float)k,(float)(total-k-1))/128.0f);
      samples[i] = hz>0 ? (int16_t)(2400.f*edge*sinf(
                       2.f*PI*(float)hz*(float)k/(float)Config::RECORD_RATE)) : 0;
    }
    if(!AudioManager::writeMono(samples,frames)) return;
    noteSamples+=frames;
    if(noteSamples>=total) {noteIndex++;noteSamples=0;}
  }
  void listenTick() {
    int16_t raw[128], out[128];
    size_t n=Microphone::readSamples(raw,128);
    if(!n) return;
    // Gleiche Filter wie beim Mikrofontest: Verstaerkung, Hochpass, Noise Gate
    listenProcessor.process(raw,out,n,AudioSettings::get(),Config::RECORD_RATE);
    for(size_t i=0;i<n;i++) {
      int a=abs(out[i]);
      if(a>peak) peak=a;
      if(a>=32500) clipping++;
    }
    xStreamBufferSend(micStream,out,n*sizeof(int16_t),0); // voll -> verwerfen statt blockieren
  }
  void speechTick() {
    int16_t samples[128];
    size_t bytes=xStreamBufferReceive(speechStream,samples,sizeof(samples),0);
    if(bytes>=2) {AudioManager::writeMono(samples,bytes/2,speechRate);return;}
    if(speechEnded) {phase=Phase::Idle;speechDone=true;}
  }
  void audioTask(void*) {
    for(;;) {
      Message m;
      if(xQueueReceive(commands,&m,0)==pdTRUE) apply(m);
      switch(phase) {
        case Phase::Music: if(!MusicPlayer::tick()) phase=Phase::Idle; break;
        case Phase::Recording: recordingTick(); break;
        case Phase::Replay: replayTick(); break;
        case Phase::Tune: toneTick(); break;
        case Phase::Listen: listenTick(); break;
        case Phase::Speech: speechTick(); break;
        default: break;
      }
      if(writeFault) {
        // Einmal pro Fehler stoppen, statt denselben defekten Transfer
        // endlos zu wiederholen. Ein neuer Befehl darf erneut versuchen.
        stopCurrent();
        writeFault=false;
        faultReported=true; // Meldung schreibt die Hauptschleife (nur sie nutzt Serial)
      }
      vTaskDelay(1);
    }
  }
}

namespace AudioManager {
bool begin() {
  outReady=setupDac();
  if(psramFound()) voice=(int16_t*)heap_caps_malloc(Config::RECORD_FRAMES*sizeof(int16_t),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
  if(!voice) voice=(int16_t*)heap_caps_malloc(Config::RECORD_FRAMES*sizeof(int16_t),MALLOC_CAP_8BIT);
  if(!voice) Serial.println("[AUDIO] FEHLER: Kein Platz fuer 3 s Aufnahme");
  commands=xQueueCreate(1,sizeof(Message));
  if(!commands) return false;
  speechStream=xStreamBufferCreate(2*22050*sizeof(int16_t),2);  // 2 s bei 22,05 kHz
  micStream=xStreamBufferCreate(Config::RECORD_RATE*sizeof(int16_t),2);
  BaseType_t ok=xTaskCreatePinnedToCore(audioTask,"lia_audio",16384,nullptr,2,&workerHandle,1);
  Serial.printf("[AUDIO] DAC=%s Aufnahmebuffer=%s Task=%s\n",
    outReady?"OK":"FEHLER",voice?"OK":"FEHLER",ok==pdPASS?"OK":"FEHLER");
  return outReady && ok==pdPASS;
}
bool ready() {return outReady && workerHandle!=nullptr;}
bool request(AudioCommand cmd) {
  if(!commands || !ready()) return false;
  Message m={cmd,0};
  return xQueueOverwrite(commands,&m)==pdTRUE;
}
bool stopAndWait(uint32_t timeoutMs) {
  if(!commands || !workerHandle) return false;
  uint32_t token=++stopIssued;
  Message m={AudioCommand::Stop,token};
  if(xQueueOverwrite(commands,&m)!=pdTRUE) return false;
  uint32_t started=millis();
  while(millis()-started<timeoutMs) {
    if(stopAcknowledged==token && phase==Phase::Idle) return true;
    delay(5);
  }
  return false;
}
const char* stateName() {
  switch(phase) {
    case Phase::Music: return "music";
    case Phase::Recording: return "recording";
    case Phase::Replay: return "replay";
    case Phase::Tune: return "tune";
    case Phase::Listen: return "listen";
    case Phase::Speech: return "speech";
    default: return "idle";
  }
}
bool isIdle() {return phase==Phase::Idle;}
bool hasRecording() {return recordingSaved;}
int microphoneRms() {return rms;}
int microphonePeak() {return peak;}
uint32_t microphoneClips() {return clipping;}
int outputSampleRate() {return rate;}
bool setOutputRate(int hz) {
  if(!outReady || hz<8000 || hz>48000) {writeFault=true;return false;}
  if(rate==hz) return true;
  if(i2s_set_clk(I2S_NUM_0,hz,I2S_BITS_PER_SAMPLE_32BIT,I2S_CHANNEL_STEREO)!=ESP_OK) {writeFault=true;return false;}
  rate=hz;
  i2s_zero_dma_buffer(I2S_NUM_0);
  return true;
}
bool writeStereo(const int32_t* interleaved, size_t frames) {
  if(!outReady || writeFault || !interleaved || !frames) return false;
  // Einziger I2S-Ausgang: Software-Lautstaerke fuer alle Audioquellen.
  // Dynamisch pro Block, ohne Reinitialisierung und ohne zweite Audio-Task.
  const uint8_t vol=AudioSettings::get().volumePercent;
  size_t index=0;
  while(index<frames) {
    size_t n=min((size_t)128,frames-index);
    size_t bytes=0;
    const int32_t* data=interleaved+index*2;
    int32_t scaled[256];
    if(vol!=100) {
      for(size_t i=0;i<n*2;i++) {
        scaled[i]=(int32_t)(((int64_t)interleaved[index*2+i]*vol)/100);
      }
      data=scaled;
    }
    const size_t expected=n*2*sizeof(int32_t);
    const esp_err_t result=i2s_write(I2S_NUM_0,data,expected,&bytes,pdMS_TO_TICKS(WRITE_TIMEOUT_MS));
    if(result!=ESP_OK || bytes!=expected) {
      // Auch ein ESP_OK mit nur teilweise geschriebenen Daten ist ein
      // fehlgeschlagener Block. Nicht stillschweigend als abgespielt zaehlen.
      writeFault=true;
      return false;
    }
    index+=n;
  }
  return true;
}
bool writeMono(const int16_t* mono, size_t frames, int hz) {
  if(!outReady || !mono || !frames) return false;
  if(hz<=0) hz=Config::RECORD_RATE;
  if(rate!=hz && !setOutputRate(hz)) return false;
  int32_t interleaved[256];
  for(size_t i=0;i<frames && i<128;i++) {
    interleaved[i*2]=(int32_t)mono[i]*65536;
    interleaved[i*2+1]=interleaved[i*2];
  }
  return writeStereo(interleaved,min(frames,(size_t)128));
}
void setSpeechRate(int hz) {speechRate=(hz>=8000 && hz<=48000)?hz:Config::RECORD_RATE;}
size_t speechSpace() {return speechStream?xStreamBufferSpacesAvailable(speechStream):0;}
size_t pushSpeech(const uint8_t* data, size_t len) {
  return speechStream?xStreamBufferSend(speechStream,data,len,0):0;
}
void endSpeech() {speechEnded=true;}
bool takeSpeechDone() {bool d=speechDone;speechDone=false;return d;}
size_t readMic(uint8_t* dst, size_t capacity) {
  if(!micStream || phase!=Phase::Listen) return 0;
  return xStreamBufferReceive(micStream,dst,capacity & ~(size_t)1,0);
}
bool takeWriteFault() {bool f=faultReported;faultReported=false;return f;}
}
