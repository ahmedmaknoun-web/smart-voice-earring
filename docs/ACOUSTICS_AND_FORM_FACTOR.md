# Acoustics and form factor — honest design review

**Status: no hardware has been built. Nothing in this document is a
measurement.** It is a physics review of the current concept, written
before any prototype exists, so the form factor is chosen by evidence
rather than by the render. The decision between the options below is
**pending the measurements in the plan at the end of this document**.

Current concept: a visible ruby earring on the earlobe containing a
small speaker, Bluetooth radio and battery; a mouth-side piece holding
only a microphone; the phone does STT → AI → TTS. Visible, no camera.
That concept has an acoustics problem that software cannot fix, and it
is better to say so now than after building it.

## The core problem: an earlobe speaker is far from the ear canal

A sealed in-ear earbud works because its driver sits millimetres from
the eardrum and couples into the tiny sealed volume of the ear canal.
Almost all of its acoustic energy goes into that volume, so it needs
very little power to sound loud to the wearer — and, because the canal
is sealed, very little sound escapes to anyone else.

An earlobe speaker has none of those advantages:

- **Distance.** The earlobe hangs roughly a few centimetres below and
  outside the ear-canal opening (exact distance varies by ear and by
  how the earring hangs). In open air, sound pressure falls with
  distance — doubling the distance costs about 6 dB — so a driver a
  few centimetres away must produce far more acoustic output than a
  sealed driver millimetres away to reach the same level at the
  eardrum. (This is order-of-magnitude physics, not a measurement of
  this device; the real numbers are what the prototype plan measures.)
- **No seal, no coupling.** Nothing directs the sound into the canal.
  The canal opening is a small target, most of the radiated sound
  misses it, and what enters does so without the pressure build-up a
  seal provides.
- **It radiates in every direction.** A driver small compared with the
  wavelength of speech frequencies is effectively omnidirectional: it
  cannot "beam" sound at the ear and away from bystanders. Turning it
  up for the wearer turns it up for everyone nearby by the same amount.
- **Weak bass, thin speech.** A tiny open driver also loses low
  frequencies to front/back cancellation (the wave from the back of
  the diaphragm cancels the front at long wavelengths). Speech
  intelligibility lives mostly in the midrange, so speech is still
  possible — but it will sound thin, and consonants, which carry
  meaning, are exactly what gets masked first in noise.

The combined result: **to be clearly audible to the wearer, especially
in street or café noise, an earlobe speaker must play loud enough that
people nearby can likely hear — and possibly understand — the
assistant's answers.** That directly undermines the "private answer in
your ear" promise. In a quiet room at low volume it may be acceptable;
as a private channel in public, the physics is against it. Cranking
the volume further is not a fix: it worsens leakage, drains the tiny
battery faster, and prolonged loud playback near the ear is a hearing
risk even without a seal.

None of this kills the project. It means the *speaker placement* is an
open engineering decision, and the ruby does not have to be the speaker.

## Options

### (a) Ear clip near the tragus

Move the speaker off the lobe to a clip that sits at the tragus/concha
(the cartilage at the canal entrance) and aims a small driver or sound
port toward the canal opening, without sealing it — the approach used
by open-ear clip earbuds.

- Much shorter path to the canal than the lobe, so less output power
  for the same level at the eardrum, and correspondingly less leakage.
- Still open-ear: leakage is reduced, not eliminated, and ambient
  noise still competes with the answer.
- The ruby can stay on the lobe as the visible jewel/decoration, with
  the clip as a separate, plainer piece — or the jewel moves to the
  clip. Either way the look changes from "one earring does everything".
- Comfort depends on clip force and cartilage pressure over hours;
  must be tested, not assumed.

### (b) Bone conduction behind the ear, ruby as decoration

A transducer pressed against the mastoid bone behind the ear vibrates
the skull; the cochlea picks it up directly, bypassing the ear canal.

- Best privacy of the three: very little airborne sound is radiated,
  so bystanders hear little or nothing at normal levels. (Not zero —
  at high drive levels bone-conduction headsets do leak some sound,
  and the wearer's own perception of privacy must be verified by the
  leakage measurement, not assumed.)
- Leaves the ear canal completely open — good for situational
  awareness, bad for masking: loud surroundings still compete, because
  ambient sound arrives through the open canal at full strength.
- Sound quality is typically narrower-band and less natural than
  air conduction; speech intelligibility is the metric that matters
  here, not music fidelity.
- Needs firm, consistent contact pressure, which means a band, hook or
  larger behind-ear housing — the hardest option to shrink toward
  8–12 mm, and the transducer plus contact mechanics set a size floor.
- The ruby earring becomes pure decoration (and could still hold e.g.
  a status light or touch control — undecided, not promised).

### (c) Keep the earlobe speaker as a fashion variant, with stated limits

Keep the original concept exactly as drawn — speaker, radio and battery
in the ruby on the lobe — and be honest about what it is:

- Best look and simplest story: one visible jewel, nothing in or on
  the ear canal, nothing behind the ear.
- Weakest privacy and weakest volume-in-noise of the three, for the
  physics reasons above. Suitable for quiet environments and
  non-sensitive answers; **not** a private channel in public.
- If this variant ships, its limits must be stated wherever it is
  described — no "only you can hear it" claims.
- Smallest potential housing, but the higher drive power needed works
  against battery life in a very small cell.

A hybrid is also possible later (e.g. clip for private use, ruby-only
fashion variant), but only after measurements show what each placement
actually delivers. Do not design the hybrid on paper first.

## Comparison

Qualitative expectations from physics and from how comparable open-ear
and bone-conduction products behave — **not measurements of this
device**. Every cell is to be replaced by measured values from the
prototype plan below.

| Criterion | (a) Ear clip near tragus | (b) Bone conduction behind ear | (c) Earlobe speaker (fashion) |
|---|---|---|---|
| Privacy / leakage | Medium — reduced vs lobe, still audible nearby at high volume | Best — little airborne leakage at normal levels | Worst — omnidirectional, must play loud to reach the ear |
| Volume / intelligibility in noise | Medium — short path, but open canal admits noise | Medium — canal open to noise; narrower-band sound | Worst — long path, no seal, thin low end |
| Comfort | Clip pressure on cartilage; test over hours | Contact pressure behind ear; band/hook needed | Best — just an earring, if weight is low |
| Size | Small clip + separate ruby possible | Largest — transducer + contact housing | Smallest single piece in principle |
| Battery | Medium drive power | Medium drive power, larger housing allows bigger cell | Highest drive power into the smallest cell — worst pairing |
| Look | Jewel plus a visible clip | Jewel is decoration; functional part behind ear | The original one-jewel look, unchanged |

## Prototype measurement plan

**Build big first, on development boards, then shrink.** The first
prototype target is ~12 mm class hardware (dev boards will be bigger
still — that is fine and expected); 8 mm is a later shrink target, not
a starting point. No size, battery or privacy claim is made until the
corresponding line below has a recorded measurement.

### Stage 1 — bench rig, no miniaturisation

- Dev-board radio + amplifier + candidate transducers for all three
  placements (small open driver for lobe and clip positions,
  bone-conduction transducer for behind-ear), powered from a bench
  supply / large battery so size does not distort the acoustics test.
- Same recorded TTS answer set (Arabic/Tunisian, English, French;
  short factual answers of the kind the assistant gives) played through
  each placement at matched wearer-perceived loudness.

### Stage 2 — measurements (record date, setup, and raw values)

1. **Leakage / privacy at 0.5 m and 1 m.** For each placement, with the
   wearer confirming "clearly intelligible" level in quiet: sound level
   at 0.5 m and 1 m, and — more important — whether a listener at those
   distances can *understand the words*, not just hear a murmur.
   Repeat with background noise (recorded street/café noise at a stated
   level) after raising volume to restore wearer intelligibility.
2. **Intelligibility in noise (wearer).** Fixed question/answer set in
   quiet and in the same background noise; score words correctly
   repeated back by the wearer, per placement, per language.
3. **Latency, mic → AI → speaker.** End-to-end time from end of the
   user's speech to first audible answer, broken into stages (BLE
   uplink, STT, AI, TTS, BLE downlink) so the slow stage is visible.
   Report median and worst case over a fixed set, on a stated network.
   The <3 s figure in the roadmap is a target to test against, not a
   result.
4. **Battery life.** Only meaningful on real cells: measure current
   draw in idle / listening / speaking states on the dev rig first,
   then runtime of the ~12 mm prototype cell under a stated usage
   profile (e.g. N questions per hour). Report measured hours, never
   extrapolated marketing hours.
5. **Comfort and fit.** Wear each placement for at least an hour;
   record pressure points, slipping, heat, and whether placement (and
   therefore sound) stays consistent while walking/talking.

### Stage 3 — decide, then shrink

- Choose the form factor from the Stage 2 numbers against criteria set
  *before* seeing results (e.g. maximum acceptable intelligible leakage
  at 0.5 m, minimum intelligibility score in noise, minimum battery
  hours). If no option meets the privacy criterion, the product
  description changes — the criterion does not quietly move.
- Only then shrink toward the 8 mm target in steps (~12 mm first
  prototype), re-measuring leakage, intelligibility and battery at
  each step, because smaller drivers and cells change all three.
- Update this document and the README with the measured values and the
  decision. Until then: **form-factor decision pending measurements,
  no hardware exists, no privacy/volume/battery claims.**

See also [hardware-testing.md](hardware-testing.md) for the BLE and
integration test plan, and [roadmap.md](roadmap.md) for staging.
