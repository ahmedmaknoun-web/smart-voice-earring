# Hardware integration test plan (Prototype 0.1, ~12 mm)

Nothing below has been done yet — there is no physical unit. Record date,
device, firmware version, and result for every line. Battery/charging and
wearable electronics must use suitable parts under qualified supervision.

## Stage B — voice loop on phone/computer (software, do first)
- [ ] Wake word "beru"/"بيرو" recognized (10 tries, count successes)
- [ ] Arabic question → transcript understandable
- [ ] English question → transcript understandable
- [ ] Real AI answer (AI_API_KEY set), not the labelled demo fallback
- [ ] Answer spoken aloud; returns to IDLE afterwards
- [ ] Internet off → spoken error, program keeps running
- [ ] Mic-active indicator visible while listening; no secret recording
- [ ] Private mode stops capture immediately and does not reopen the mic
- [ ] Wake-plus-question in one utterance ("beru, what time is it?")
- [ ] A question containing the word "end" does not switch the device off
- [ ] Confirm the user understands live STT audio is sent to Google
- [ ] Mean response time + failure count over a fixed 20-question set

## Stage C — BLE proof (dev boards, ~12 mm class test units)
- [ ] Both units advertise with correct names/services (nRF Connect scan)
- [ ] Bonding + encryption established; unpaired device cannot read audio
- [ ] Control write changes state on both units
- [ ] Battery read + notify matches multimeter within ±10%
- [ ] Audio packets: CRC failures and sequence loss counted over 5 min
- [ ] Disconnect → phone reconnects with backoff; units re-advertise
- [ ] Latency mouth→ear measured; stability at 1 m / 3 m / through pocket

## Stage D — physical prototype
- [ ] Audio intelligibility in quiet and street noise (listener test)
- [ ] Comfort/weight over 1 hour; skin irritation check
- [ ] Battery runtime measured (not estimated) at typical use
- [ ] Sound leakage measured: can a bystander understand the answer?
- [ ] Size/weight recorded as built (first prototype ~12 mm target;
      8 mm only claimed if actually achieved and measured)
- [ ] Temperature during use and charging within safe limits
- [ ] Hygiene/cleaning of lip piece assessed

## Acceptance rule
A feature is "implemented" only with evidence: passing test, photo, video,
measurement, or log. Otherwise label it Experimental or Planned.
