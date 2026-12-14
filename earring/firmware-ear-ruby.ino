// firmware-ear-ruby.ino — Beru ear ruby (8mm stud), nRF52840 / Arduino.
//
// Role: bone-conduction speaker + BLE + tiny battery. Plays the phone's
// spoken answers only in the user's ear. No microphone, no camera here —
// the lip stud hears, the phone thinks, this piece speaks.
//
// Phone is the brain: wake word "beru" / "بيرو", stop word "end",
// voiceprint check, AI answer, TTS streamed here as PCM packets.
// Protocol: see PROTOCOL.md and beru-protocol.h (copy the header next to
// this sketch before compiling).
//
// HONEST NOTE: starting point for a hardware prototype. Untested on real
// hardware — expect pin, driver, and battery-curve adjustments during
// bring-up. A finished 8mm product needs a custom PCB and pro assembly.

#include <bluefruit.h>
#include "beru-protocol.h"

// ---- Pins (adjust to your board / PCB) --------------------------------------
const int SPEAKER_PIN  = A0;  // PWM -> amplifier -> bone-conduction transducer
const int BATTERY_PIN  = A1;  // battery voltage divider (e.g. 1M / 1M)
const int CHARGING_PIN = A2;  // charger IC status pin, LOW while charging

// ---- BLE --------------------------------------------------------------------
BLEService        earService(BERU_EAR_SERVICE_UUID);
BLECharacteristic audioIn(BERU_EAR_AUDIO_IN_UUID);    // phone -> ear, TTS PCM
BLECharacteristic batteryChr(BERU_EAR_BATTERY_UUID);  // uint8 percent
BLECharacteristic controlChr(BERU_EAR_CONTROL_UUID);  // BeruControl
BLECharacteristic statusChr(BERU_EAR_STATUS_UUID);    // BeruStatus

// ---- State ------------------------------------------------------------------
volatile BeruState state = BERU_IDLE;
volatile uint8_t   volumePct = 70;          // 0..100, set by phone
uint8_t  lastSeq = 0;
bool     haveSeq = false;
uint32_t lastBatteryReportMs = 0;
uint8_t  lastBatteryPct = 255;              // force first report

// Small ring buffer so BLE callbacks never block on playback.
#define RING_SIZE 4096
uint8_t  ring[RING_SIZE];
volatile uint16_t ringHead = 0, ringTail = 0;

void ringPush(uint8_t sample) {
  uint16_t next = (ringHead + 1) % RING_SIZE;
  if (next != ringTail) { ring[ringHead] = sample; ringHead = next; }
  // If full, drop the sample: a tiny glitch beats a stalled BLE stack.
}
bool ringPop(uint8_t &sample) {
  if (ringTail == ringHead) return false;
  sample = ring[ringTail];
  ringTail = (ringTail + 1) % RING_SIZE;
  return true;
}

// ---- Battery ----------------------------------------------------------------
// Convert divider ADC reading to percent with a rough LiPo curve.
// Calibrate the two voltages against your real cell + divider resistors.
uint8_t readBatteryPct() {
  const float ADC_REF = 3.3f, DIVIDER = 2.0f;      // 1M/1M divider
  float v = analogRead(BATTERY_PIN) / 1023.0f * ADC_REF * DIVIDER;
  if (v >= 4.15f) return 100;
  if (v <= 3.30f) return 0;
  // Piecewise approximation of a LiPo discharge curve.
  if (v > 3.90f) return 70 + (uint8_t)((v - 3.90f) / 0.25f * 30);
  if (v > 3.70f) return 30 + (uint8_t)((v - 3.70f) / 0.20f * 40);
  return (uint8_t)((v - 3.30f) / 0.40f * 30);
}
bool isCharging() { return digitalRead(CHARGING_PIN) == LOW; }

void reportBatteryAndStatus(bool force) {
  uint8_t pct = readBatteryPct();
  bool crossedLow = (lastBatteryPct > BERU_LOW_BATTERY_PCT &&
                     pct <= BERU_LOW_BATTERY_PCT);
  if (!force && !crossedLow &&
      millis() - lastBatteryReportMs < BERU_BATTERY_REPORT_MS) return;
  lastBatteryReportMs = millis();
  lastBatteryPct = pct;
  if (Bluefruit.connected()) {
    batteryChr.notify8(pct);
    BeruStatus st{ (uint8_t)state, pct,
                   (uint8_t)((isCharging() ? BERU_STATUS_CHARGING : 0) |
                             (pct <= BERU_LOW_BATTERY_PCT
                                  ? BERU_STATUS_LOW_BATTERY : 0)) };
    statusChr.notify((uint8_t *)&st, sizeof(st));
  }
}

// ---- BLE callbacks ------------------------------------------------------------
void onAudio(uint16_t conn, BLECharacteristic *chr, uint8_t *data, uint16_t len) {
  if (len <= BERU_AUDIO_HEADER_BYTES) return;
  uint8_t seq = data[0], flags = data[1];
  if (haveSeq && seq != (uint8_t)(lastSeq + 1)) {
    // Dropped packet(s): nothing to do for raw PCM, but a product codec
    // would conceal the gap here.
  }
  lastSeq = seq; haveSeq = true;
  if (flags & BERU_FLAG_START_OF_UTTERANCE) { ringHead = ringTail = 0; }
  if (state != BERU_ANSWERING) return;  // only speak when phone says so
  for (uint16_t i = BERU_AUDIO_HEADER_BYTES; i < len; i++) ringPush(data[i]);
}

void onControl(uint16_t conn, BLECharacteristic *chr, uint8_t *data, uint16_t len) {
  if (len < sizeof(BeruControl)) return;
  BeruControl ctrl;
  memcpy(&ctrl, data, sizeof(ctrl));
  state = (BeruState)ctrl.state;
  volumePct = min(ctrl.volume, (uint8_t)100);
  if (state != BERU_ANSWERING) { ringHead = ringTail = 0; }  // flush audio
  reportBatteryAndStatus(true);
}

void onDisconnect(uint16_t conn, uint8_t reason) {
  state = BERU_IDLE;
  haveSeq = false;
  ringHead = ringTail = 0;
  startAdvertising();  // let the phone reconnect on its own
}

// ---- Advertising (low power: fast briefly, then slow) -----------------------
void startAdvertising() {
  Bluefruit.Advertising.clearData();
  Bluefruit.Advertising.addFlags(BLE_GAP_ADV_FLAGS_LE_ONLY_GENERAL_DISC_MODE);
  Bluefruit.Advertising.addTxPower();
  Bluefruit.Advertising.addService(earService);
  Bluefruit.ScanResponse.addName();
  Bluefruit.Advertising.restartOnDisconnect(true);
  Bluefruit.Advertising.setInterval(BERU_ADV_FAST_INTERVAL,
                                    BERU_ADV_SLOW_INTERVAL);
  Bluefruit.Advertising.setFastTimeout(BERU_ADV_FAST_TIMEOUT_S);
  Bluefruit.Advertising.start(0);  // 0 = advertise until connected
}

// ---- Setup / loop -------------------------------------------------------------
void setup() {
  pinMode(SPEAKER_PIN, OUTPUT);
  pinMode(CHARGING_PIN, INPUT_PULLUP);
  analogWrite(SPEAKER_PIN, 128);  // PCM midpoint = silence

  Bluefruit.begin();
  Bluefruit.setTxPower(-4);       // short range to the phone = less battery
  Bluefruit.setName("Beru-Ear");
  Bluefruit.Periph.setDisconnectCallback(onDisconnect);

  earService.begin();

  audioIn.setProperties(CHR_PROPS_WRITE_WO_RESP);
  audioIn.setPermission(SECMODE_OPEN, SECMODE_OPEN);  // prototype only!
  audioIn.setMaxLen(BERU_AUDIO_HEADER_BYTES + BERU_AUDIO_PAYLOAD_MAX);
  audioIn.setWriteCallback(onAudio);
  audioIn.begin();

  batteryChr.setProperties(CHR_PROPS_READ | CHR_PROPS_NOTIFY);
  batteryChr.setPermission(SECMODE_OPEN, SECMODE_OPEN);
  batteryChr.begin();

  controlChr.setProperties(CHR_PROPS_WRITE);
  controlChr.setPermission(SECMODE_OPEN, SECMODE_OPEN);
  controlChr.setWriteCallback(onControl);
  controlChr.begin();

  statusChr.setProperties(CHR_PROPS_READ | CHR_PROPS_NOTIFY);
  statusChr.setPermission(SECMODE_OPEN, SECMODE_OPEN);
  statusChr.begin();

  startAdvertising();
}

void loop() {
  // Play queued PCM at 16 kHz. A product would use a timer/DMA + I2S amp;
  // this simple loop is enough to hear the first prototype speak.
  uint8_t sample;
  if (state == BERU_ANSWERING && ringPop(sample)) {
    int centered = (int)sample - 128;
    int scaled = 128 + centered * volumePct / 100;
    analogWrite(SPEAKER_PIN, constrain(scaled, 0, 255));
    delayMicroseconds(1000000 / BERU_SAMPLE_RATE_HZ);
  } else {
    analogWrite(SPEAKER_PIN, 128);  // silence midpoint
    delay(5);                       // idle: let the MCU sleep between events
  }
  reportBatteryAndStatus(false);
}
