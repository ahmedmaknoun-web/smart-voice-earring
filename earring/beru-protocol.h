// beru-protocol.h — shared BLE protocol for Beru smart jewelry.
// Copy this file next to BOTH firmware sketches so ear ruby and lip mic
// always agree on UUIDs, packet format, and states. See PROTOCOL.md.
//
// Voice only. No camera, no covert features. The phone is the brain:
// wake word "beru" / "بيرو", stop word "end", voiceprint check, AI answer,
// text-to-speech back to the ear ruby. The jewelry only hears and speaks.

#pragma once
#include <stdint.h>

// ---- BLE services -----------------------------------------------------------
// Ear ruby (speaker):  service 0xBE00
// Lip mic  (microphone): service 0xBE10
// Short 16-bit UUIDs are fine for a prototype. For a product, register /
// generate full 128-bit UUIDs and enable BLE bonding + encryption, because
// voice audio is private. This prototype leaves permissions open only to
// make first bring-up easy — do NOT ship it that way.

#define BERU_EAR_SERVICE_UUID      0xBE00
#define BERU_EAR_AUDIO_IN_UUID     0xBE01  // write w/o resp: phone -> ear (TTS PCM)
#define BERU_EAR_BATTERY_UUID      0xBE02  // read + notify:  uint8 percent 0..100
#define BERU_EAR_CONTROL_UUID      0xBE03  // write:          phone -> ear (BeruControl)
#define BERU_EAR_STATUS_UUID       0xBE04  // read + notify:  BeruStatus

#define BERU_LIP_SERVICE_UUID      0xBE10
#define BERU_LIP_AUDIO_OUT_UUID    0xBE11  // notify:         lip -> phone (mic PCM)
#define BERU_LIP_BATTERY_UUID      0xBE12  // read + notify:  uint8 percent 0..100
#define BERU_LIP_CONTROL_UUID      0xBE13  // write:          phone -> lip (BeruControl)
#define BERU_LIP_STATUS_UUID       0xBE14  // read + notify:  BeruStatus

// ---- Audio format -----------------------------------------------------------
// Mono PCM, 16 kHz, 8-bit unsigned on the wire (keeps packets small and the
// ear speaker driver trivial). The lip mic captures 16-bit PDM and down-
// converts to 8-bit before sending. A product would use a codec (e.g. LC3 /
// Opus) instead of raw PCM — raw PCM is only for the first prototype.
#define BERU_SAMPLE_RATE_HZ        16000
#define BERU_AUDIO_PAYLOAD_MAX     180   // bytes of PCM per packet (fits MTU 247)

// Packet header (2 bytes) prepended to every audio packet, both directions:
//   byte 0: sequence number (wraps 255 -> 0, lets the phone detect drops)
//   byte 1: flags (below)
#define BERU_FLAG_START_OF_UTTERANCE 0x01  // first packet after wake word
#define BERU_FLAG_END_OF_UTTERANCE   0x02  // last packet before silence
#define BERU_FLAG_VOICE_ACTIVE       0x04  // VAD says speech is present
#define BERU_AUDIO_HEADER_BYTES      2

// ---- States (owned by the phone, mirrored on both devices) ------------------
enum BeruState : uint8_t {
  BERU_IDLE      = 0,  // waiting for wake word "beru" / "بيرو"
  BERU_LISTENING = 1,  // wake word heard, capturing the question
  BERU_ANSWERING = 2,  // phone is speaking the answer into the ear ruby
  BERU_OFF       = 3,  // stop word "end" heard / user turned it off
};

// ---- Control packet (phone -> device, 2 bytes) ------------------------------
struct __attribute__((packed)) BeruControl {
  uint8_t state;    // BeruState
  uint8_t volume;   // 0..100, ear ruby only (lip mic ignores it)
};

// ---- Status packet (device -> phone, 3 bytes) -------------------------------
struct __attribute__((packed)) BeruStatus {
  uint8_t state;        // BeruState currently mirrored on the device
  uint8_t batteryPct;   // 0..100
  uint8_t flags;        // bit0: charging, bit1: low battery (<15%)
};
#define BERU_STATUS_CHARGING    0x01
#define BERU_STATUS_LOW_BATTERY 0x02

// ---- Battery ----------------------------------------------------------------
// 20-30 mAh LiPo in the 8mm ear ruby: roughly 1-2 hours of real use.
// Report every 30 s while connected, and immediately when crossing 15%.
#define BERU_BATTERY_REPORT_MS  30000
#define BERU_LOW_BATTERY_PCT    15

// ---- Advertising / reconnect ------------------------------------------------
// Low-power advertising: fast for 30 s after boot/disconnect (so the phone
// finds it quickly), then slow. On disconnect, restart advertising so the
// phone can reconnect without touching the jewelry.
#define BERU_ADV_FAST_INTERVAL  32    // units of 0.625 ms -> 20 ms
#define BERU_ADV_SLOW_INTERVAL  1600  // units of 0.625 ms -> 1000 ms
#define BERU_ADV_FAST_TIMEOUT_S 30
