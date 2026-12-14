// firmware-lip-mic.ino — Beru lip stud microphone, nRF52840 / Arduino.
//
// Role: MEMS microphone in a small stud worn OUTSIDE the mouth, close to
// the voice. Streams mic audio to the phone over BLE. No speaker, no
// camera here — this piece only hears; the ear ruby speaks, the phone
// thinks (wake word "beru" / "بيرو", stop word "end", voiceprint, AI).
//
// Protocol: see PROTOCOL.md and beru-protocol.h (copy the header next to
// this sketch before compiling).
//
// HONEST NOTE: starting point for a hardware prototype. Untested on real
// hardware — expect PDM pin, gain, and battery-curve adjustments during
// bring-up. Keep the stud clean and removable; never implant anything.

#include <bluefruit.h>
#include <PDM.h>
#include "beru-protocol.h"

// ---- Pins (adjust to your board / PCB) --------------------------------------
const int BATTERY_PIN  = A1;  // battery voltage divider (e.g. 1M / 1M)
const int CHARGING_PIN = A2;  // charger IC status pin, LOW while charging
// PDM MEMS mic uses the board's PDM CLK/DATA pins (see PDM library docs
// for your nRF52840 board). Keep the mic port facing the mouth, with a
// hydrophobic mesh over it — breath and saliva are the enemy.

// ---- BLE --------------------------------------------------------------------
BLEService        lipService(BERU_LIP_SERVICE_UUID);
BLECharacteristic audioOut(BERU_LIP_AUDIO_OUT_UUID);  // lip -> phone, mic PCM
BLECharacteristic batteryChr(BERU_LIP_BATTERY_UUID);  // uint8 percent
BLECharacteristic controlChr(BERU_LIP_CONTROL_UUID);  // BeruControl
BLECharacteristic statusChr(BERU_LIP_STATUS_UUID);    // BeruStatus

// ---- State ------------------------------------------------------------------
volatile BeruState state = BERU_IDLE;
uint8_t  seq = 0;
uint32_t lastBatteryReportMs = 0;
uint8_t  lastBatteryPct = 255;              // force first report
bool     wasVoiceActive = false;

// PDM capture buffer (16-bit samples from the MEMS mic).
#define PDM_SAMPLES 256
short    pdmBuffer[PDM_SAMPLES];
volatile int pdmSamplesRead = 0;

void onPDMdata() {
  int bytes = PDM.available();
  PDM.read(pdmBuffer, bytes);
  pdmSamplesRead = bytes / 2;
}

// ---- Battery ----------------------------------------------------------------
// Same rough LiPo curve as the ear ruby; calibrate against your real cell.
uint8_t readBatteryPct() {
  const float ADC_REF = 3.3f, DIVIDER = 2.0f;      // 1M/1M divider
  float v = analogRead(BATTERY_PIN) / 1023.0f * ADC_REF * DIVIDER;
  if (v >= 4.15f) return 100;
  if (v <= 3.30f) return 0;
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

// ---- Voice activity detection -------------------------------------------------
// Simple energy gate: in IDLE we only stream when speech is present, so the
// phone can hear the wake word "beru" without the radio burning battery on
// silence. Tune the threshold on real hardware / real rooms.
bool voiceActive(const short *samples, int count) {
  long energy = 0;
  for (int i = 0; i < count; i++) energy += abs(samples[i]);
  return count > 0 && (energy / count) > 350;  // threshold: tune me
}

// ---- Audio streaming ------------------------------------------------------------
void streamAudio() {
  if (pdmSamplesRead <= 0 || !Bluefruit.connected()) return;
  if (state == BERU_OFF || state == BERU_ANSWERING) {
    pdmSamplesRead = 0;  // muted while the ear ruby is speaking (echo guard)
    return;
  }
  bool active = voiceActive(pdmBuffer, pdmSamplesRead);
  // IDLE: VAD-gated (wake-word spotting). LISTENING: stream everything.
  if (state == BERU_IDLE && !active && !wasVoiceActive) {
    pdmSamplesRead = 0;
    return;
  }

  uint8_t packet[BERU_AUDIO_HEADER_BYTES + BERU_AUDIO_PAYLOAD_MAX];
  int offset = 0;
  while (offset < pdmSamplesRead) {
    int chunk = min(pdmSamplesRead - offset, BERU_AUDIO_PAYLOAD_MAX);
    uint8_t flags = active ? BERU_FLAG_VOICE_ACTIVE : 0;
    if (active && !wasVoiceActive) flags |= BERU_FLAG_START_OF_UTTERANCE;
    if (!active && wasVoiceActive) flags |= BERU_FLAG_END_OF_UTTERANCE;
    packet[0] = seq++;
    packet[1] = flags;
    // Down-convert 16-bit PDM samples to 8-bit unsigned PCM for the wire.
    for (int i = 0; i < chunk; i++) {
      int s = pdmBuffer[offset + i] >> 8;          // -128..127
      packet[BERU_AUDIO_HEADER_BYTES + i] = (uint8_t)(s + 128);
    }
    audioOut.notify(packet, BERU_AUDIO_HEADER_BYTES + chunk);
    offset += chunk;
  }
  wasVoiceActive = active;
  pdmSamplesRead = 0;
}

// ---- BLE callbacks --------------------------------------------------------------
void onControl(uint16_t conn, BLECharacteristic *chr, uint8_t *data, uint16_t len) {
  if (len < sizeof(BeruControl)) return;
  BeruControl ctrl;
  memcpy(&ctrl, data, sizeof(ctrl));
  state = (BeruState)ctrl.state;   // volume is for the ear ruby; ignored here
  reportBatteryAndStatus(true);
}

void onDisconnect(uint16_t conn, uint8_t reason) {
  state = BERU_IDLE;
  wasVoiceActive = false;
  startAdvertising();  // let the phone reconnect on its own
}

// ---- Advertising (low power: fast briefly, then slow) ---------------------------
void startAdvertising() {
  Bluefruit.Advertising.clearData();
  Bluefruit.Advertising.addFlags(BLE_GAP_ADV_FLAGS_LE_ONLY_GENERAL_DISC_MODE);
  Bluefruit.Advertising.addTxPower();
  Bluefruit.Advertising.addService(lipService);
  Bluefruit.ScanResponse.addName();
  Bluefruit.Advertising.restartOnDisconnect(true);
  Bluefruit.Advertising.setInterval(BERU_ADV_FAST_INTERVAL,
                                    BERU_ADV_SLOW_INTERVAL);
  Bluefruit.Advertising.setFastTimeout(BERU_ADV_FAST_TIMEOUT_S);
  Bluefruit.Advertising.start(0);  // 0 = advertise until connected
}

// ---- Setup / loop -----------------------------------------------------------------
void setup() {
  pinMode(CHARGING_PIN, INPUT_PULLUP);

  Bluefruit.begin();
  Bluefruit.setTxPower(-4);       // short range to the phone = less battery
  Bluefruit.setName("Beru-LipMic");
  Bluefruit.Periph.setDisconnectCallback(onDisconnect);

  lipService.begin();

  audioOut.setProperties(CHR_PROPS_NOTIFY);
  audioOut.setPermission(SECMODE_OPEN, SECMODE_OPEN);  // prototype only!
  audioOut.setMaxLen(BERU_AUDIO_HEADER_BYTES + BERU_AUDIO_PAYLOAD_MAX);
  audioOut.begin();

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

  PDM.onReceive(onPDMdata);
  PDM.setGain(30);                 // tune for a mic a few cm from the mouth
  PDM.begin(1, BERU_SAMPLE_RATE_HZ);  // mono, 16 kHz

  startAdvertising();
}

void loop() {
  streamAudio();
  reportBatteryAndStatus(false);
  delay(2);  // small yield; PDM + BLE interrupts do the real work
}
