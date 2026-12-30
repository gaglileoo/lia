#include "microphone.h"
#include "config.h"
#include <driver/i2s.h>

namespace {
  bool micReady = false;
}
namespace Microphone {
bool begin() {
  i2s_config_t cfg = {};
  cfg.mode = (i2s_mode_t)(I2S_MODE_MASTER|I2S_MODE_RX);
  cfg.sample_rate = Config::RECORD_RATE;
  cfg.bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT;
  cfg.channel_format = I2S_CHANNEL_FMT_ONLY_LEFT; // INMP441 L/R an GND
  cfg.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  cfg.dma_buf_count = 8;
  cfg.dma_buf_len = 128;
  i2s_pin_config_t pins = {};
  pins.mck_io_num = I2S_PIN_NO_CHANGE;
  pins.bck_io_num = Config::MIC_BCLK;
  pins.ws_io_num = Config::MIC_WS;
  pins.data_out_num = I2S_PIN_NO_CHANGE;
  pins.data_in_num = Config::MIC_DATA;
  if(i2s_driver_install(I2S_NUM_1,&cfg,0,nullptr)!=ESP_OK) return false;
  if(i2s_set_pin(I2S_NUM_1,&pins)!=ESP_OK) { i2s_driver_uninstall(I2S_NUM_1); return false; }
  i2s_zero_dma_buffer(I2S_NUM_1);
  micReady = true;
  return true;
}
bool ready() { return micReady; }
size_t readSamples(int16_t* dst, size_t capacity) {
  if(!micReady || !dst || capacity==0) return 0;
  int32_t raw[128];
  size_t need = min((size_t)128,capacity);
  size_t bytes = 0;
  if(i2s_read(I2S_NUM_1,raw,need*4,&bytes,pdMS_TO_TICKS(100)) != ESP_OK) return 0;
  size_t count = bytes/4;
  for(size_t i=0;i<count;i++) {
    // INMP441 liefert linksbuendiges 24-Bit PCM; ohne alte 8-fache Rohverstaerkung.
    int32_t x = raw[i] >> 16;
    x = constrain(x,-32768,32767);
    dst[i] = (int16_t)x;
  }
  return count;
}
}
