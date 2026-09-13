# AMY synth — a MIDI keyboard straight into an AMYboard

A standalone hardware synth: keyboard in one side, line out the other, no
computer in between. The [AMYboard](https://amyboard.com) (ESP32-S3, US$29,
10HP Eurorack) runs the [AMY](https://github.com/shorepine/amy) synthesis
engine — virtual analog, FM, wavetable, PCM — and `AMY_synth/AMY_synth.ino`
turns it into a playable instrument: startup patch, velocity curve, optional
keyboard split, a MIDI CC map, and a serial console for browsing patches while
you play.

The same sketch runs on any AMY-supported board (ESP32, ESP32-S3, ESP32-P4,
ESP32-C6, RP2040/RP2350, Teensy 4.x) with an I2S DAC — see
[Other boards](#other-boards).

**In this repo** it also makes a hardware voice for the generator: point
`midi_robots.py` at the `AMYboard` USB MIDI port instead of (or alongside) the
`MIDI_robots` virtual port, and the ML output plays on real hardware with no
softsynth in the chain. Keep the board in its default USB device mode for
that — [host mode](#usb-host-mode) is for playing it from a keyboard with no
computer present.

## Current configuration

| | |
| --- | --- |
| Board | AMYboard (ESP32-S3-WROOM-1, 16MB flash, 8MB PSRAM) |
| MIDI in | 3.5mm TRS Type A, **plus** USB MIDI at the same time |
| MIDI channel | 1 |
| Startup patch | 0 (Juno-6) |
| Polyphony | 8 voices |
| Split | off |
| Velocity | logarithmic, knee 0.05 |
| Drums | GM kit on MIDI channel 10 |
| Console | UART0, 115200, on the back debug header (**not** USB-C) |
| USB host mode | off |

Everything above is a `#define` at the top of the sketch.

## Hardware

### Connecting the keyboard

| Keyboard has | Do this |
| --- | --- |
| 3.5mm TRS MIDI out (Type A) | TRS cable straight into **MIDI IN**. |
| 5-pin DIN MIDI out | DIN→TRS-A adapter into **MIDI IN**. |
| TRS Type B (older Novation / Akai) | Type B adapter, and set `MIDI_TYPE_B 1`. |
| USB only, no DIN | See below — the USB-C port can't host it. |

**The USB-only case.** AMYboard's USB-C ships as a *device* (gadget) port: it
pretends to be a MIDI instrument for a computer. Three ways to play a
USB-only controller:

1. **USB MIDI host box** (~$25, e.g. a Doremidi/Hobbytronics USB-MIDI host).
   Keyboard USB → host box → DIN out → DIN-to-TRS-A adapter → MIDI IN. Nothing
   in the sketch changes; the board just sees ordinary serial MIDI. Best
   option for a gig rig — it leaves USB-C free for power and uploads.
2. **Keep the computer**, plugged into the board's USB-C. AMY enumerates as an
   `AMYboard` MIDI device and this sketch listens on USB and the TRS jack
   simultaneously, so a laptop, iPad or phone can drive it while the DIN jack
   stays free.
3. **Run the board's own port as a host** — see [USB host mode](#usb-host-mode).

### Audio and power

```
   keyboard MIDI OUT ──(TRS-A / DIN adapter)──► [ MIDI IN ]
                                                          AMYboard
   powered speakers / amp / interface ◄─(3.5mm stereo)── [ LINE OUT ]

   USB-C  ── 5V power + serial console + USB MIDI (optional)
   or Eurorack 10-pin ── +12V
```

Set the **LEVEL DIP switches** OFF (toward the top) for line level, ON for
10Vpp modular level. The board also has line/S-PDIF in, two ±10V CV ins and
outs, a MicroSD slot and an I2C Grove connector — none of which this sketch
uses yet.

## USB host mode

The ESP32-S3's USB peripheral supports host mode; "device port" is a role, not
a wall. What the AMYboard's jack can't do is **source 5V** on VBUS or present
**host-side CC resistors** — it is wired as a sink. An OTG adapter with its own
power input solves both from outside, with nothing to modify on the board.

### What to buy

A **USB-C OTG adapter with a power-in port** (~$8 — the kind sold for phones:
C plug, USB-A socket for the device, second C socket for a charger) plus any
5V phone charger. This is the part to get: the charger supplies VBUS, and the
keyboard's data lines run **straight** to the board.

A **powered hub** also supplies VBUS, but it puts a hub chip in the data path,
and hub support in the ESP-IDF USB host stack is a build-time option
(`CONFIG_USB_HOST_HUBS_SUPPORTED`) that the Arduino core's prebuilt config may
or may not have on — the MIDI host library itself says "no hub". If a hub is
what you have, try it; if the keyboard never shows up, that's the hub, not
your wiring. The Y-adapter has no such question mark.

### Wiring

```
   5V charger ──┐
                ▼
   AMYboard USB-C ◄──(C plug) OTG adapter (A socket)──► USB MIDI keyboard
```

The charger's 5V reaches both the keyboard and the AMYboard — on a device jack
that's just ordinary power in, so the board can run off it. (With Eurorack
+12V also connected, the board takes the higher voltage; that's normal.)

### Firmware

1. *Library Manager* → install **ESP32_Host_MIDI** (by sauloverissimo).
2. In `AMY_synth.ino`, set `#define USB_HOST_MIDI 1`.
3. Flash. From here on the board won't auto-reset for uploads, so enter the
   bootloader by hand each time: hold **BOOT**, tap **RST**, release **BOOT**.

The library's docs tell you to set *Tools → USB Mode → USB Host*. AMYboard has
no USB Mode menu — it is hardwired to USB-OTG (TinyUSB) mode, which is the one
host mode needs, so there is nothing to change.

The bridge is `usb_host_midi.h`: the library enumerates the keyboard and hands
over normalized MIDI bytes, which go into `amy_process_single_midi_byte()` —
the same parser AMY's own USB and UART paths feed. Everything downstream (the
velocity curve, the CC map, the split, patches) is untouched, and TRS MIDI IN
keeps working alongside it.

### Bring-up order

1. Charger into the adapter, **keyboard into the adapter, adapter not yet on
   the board**. The keyboard's own LED/screen should light — that proves VBUS
   is reaching it. Dark means the adapter isn't passing power through; swap it
   before touching anything else.
2. Connect the adapter to the AMYboard. Two beeps = firmware up.
3. Watch the console on the debug header (or just the LED) and press a key.
   `MIDI_MONITOR 1` prints the channel of everything arriving.
4. Silence with a lit keyboard usually means the controller isn't
   class-compliant (needs a vendor driver) — those can't be hosted by anything
   without that driver, computer included.

### What it costs

| | Gadget mode (default) | Host mode |
| --- | --- | --- |
| USB MIDI from a computer | yes | no — the port is a host now |
| TRS MIDI IN | yes | yes |
| Flashing over USB-C | automatic | manual BOOT + RST |
| Console | debug header | debug header (unchanged) |
| Extra hardware | none | OTG adapter + 5V charger |

Nothing is lost on the console side, because on AMYboard the Arduino console
was never on USB-C in the first place — see below.

## Flashing

**Arduino IDE 2.x**

1. *File → Preferences →* board manager URL
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
2. *Boards Manager* → **esp32 by Espressif**, version **3.3.8 or newer**.
3. *Tools → Board → ESP32 Arduino* → **AMYboard** (bottom of the list).
4. *Sketch → Include Library → Manage Libraries* → **AMY**.
5. Open `AMY_synth/AMY_synth.ino` and Upload.

**Or** double-click **`Flash AMYboard.command`** (needs `arduino-cli`; it
installs the board package and library on first run).

If the upload fails: hold **BOOT** and **RST**, release **RST** first, then
**BOOT**, and upload again.

Two short beeps at power-up mean the firmware is running and the audio path is
good. The on-board LED blinks on every note.

## Playing it

**Patches.** AMY ships with real preset banks, selected by number:

| Range | Bank |
| --- | --- |
| 0-127 | Juno-6 |
| 128-255 | DX7 |
| 256 | additive piano |
| 384-390 | Gamma9001 GM drum kits |
| 1024+ | your own patches, loaded at runtime |

Program change from the keyboard moves inside the current bank; CC0 (bank
select) jumps banks — so `CC0=1` then `PC 2` lands on DX7 patch 130. Set the
startup sound with `MAIN_PATCH`.

**MIDI CC map.** Handled by the table in the sketch — edit a row, reflash:

| CC | Controls | Range |
| --- | --- | --- |
| 1 | mod wheel → filter cutoff | 180 Hz – 12 kHz, log |
| 74 | brightness → filter cutoff | 180 Hz – 12 kHz, log |
| 71 | resonance | 0.7 – 8 |
| 7 | channel volume | 0 – 1 |
| 10 | pan | left – right |
| 5 | portamento time | 0 – 400 ms |
| 91 | reverb send | 0 – 1 |
| 93 | chorus send | 0 – 1 |
| 95 | echo send (300 ms) | 0 – 0.6 |

Handled natively by AMY and deliberately left out of the table: **CC0** bank
select, **CC64** sustain pedal, **CC123** all notes off, program change, pitch
bend (±2 semitones).

If a CC seems dead on one patch and alive on another, the parameter isn't in
that patch's voice — a filter sweep does nothing on a patch with no filter.

**Velocity.** `VELOCITY_LOG 1` gives an exponential response: light keys stay
quiet, the top of the range still reaches full velocity. `VELOCITY_KNEE` sets
the curvature — 0.02 is dramatic, 0.2 is nearly straight. Velocity 0 always
maps to 0, so keyboards that send note-on-velocity-0 instead of note-off never
leave a note hanging.

**Split.** Set `SPLIT_ENABLE 1`. Notes below `SPLIT_NOTE` play `SPLIT_PATCH` on
their own synth with their own voice pool; notes above play the main patch.
The CC map drives both halves at once.

**Serial console** (115200). On AMYboard this is **UART0** — GPIO43 TX /
GPIO44 RX, on the debug header at the back — not the USB-C jack: the AMYboard
Arduino board definition ships with USB CDC on boot off, so in Arduino builds
USB-C carries MIDI and firmware uploads only. Hang any USB-serial adapter off
the debug header and you get this, live, while you play:

```
  <number>   load that patch          |  .   panic, all notes off
  + / -      step through 0-255       |  s   status + CPU render load
  ?          help                     |
  anything else goes to AMY as a wire command:
      y0h0.8     more reverb
      i1F400     close the filter to 400 Hz
      i1n60l1    play middle C
      i1iv12     re-allocate the synth with 12 voices
```

`MIDI_MONITOR 1` prints every incoming message with its channel — the fastest
way to find out what your keyboard is actually sending. Turn it off for gigs.

## How it works

AMY is already a MIDI synth: it parses the wire, owns note allocation and voice
stealing, and answers program change and pedal on its own. This sketch never
touches a note in `loop()`. Instead it installs **MIDI mappings** at boot —
AMY's `ic` (control change) and `io` (note) wire commands — which say "when CC
1 arrives on channel 1, run this wire command with the scaled value spliced
in". AMY applies them inside its own MIDI path, so the performance layer costs
nothing per note and can't jitter the timing.

The split is the same trick per key: 128 note mappings, each aimed at the synth
for its half of the keyboard. That's also the hook for anything weirder — give
one key its own mapping and any wire command you like, and the bottom C fires
an 808 kick, or reloads a patch, or opens the filter. There's an example in
`install_note_map()`.

The only C callback in the sketch is the MIDI monitor / LED blink, which runs
off `amy_external_midi_input_hook` and does nothing but print and set a flag.

## Other boards

`#ifndef AMYBOARD_ARDUINO` in the sketch holds the pins for everything else:

| Setting | Default | Notes |
| --- | --- | --- |
| `I2S_MCLK_PIN` | 7 | not needed by every DAC |
| `I2S_BCLK_PIN` | 8 | |
| `I2S_LRC_PIN` | 9 | on RP2040/RP2350 must be BCLK + 1 |
| `I2S_DOUT_PIN` | 10 | |
| `I2S_DIN_PIN` | 11 | audio in |
| `MIDI_IN_PIN` | 5 | from an opto-isolated MIDI input (6N138 / H11L1) |
| `MIDI_OUT_PIN` | 4 | |

PCM5101/PCM5102 and UDA1334 DACs work with no register setup. On Teensy the
I2S and MIDI pins are fixed (`BCLK 21`, `LRC 20`, `DOUT 7`, `MIDI IN 34`) and
the config values are ignored.

## Troubleshooting

| Symptom | Cause |
| --- | --- |
| No beeps at boot | Not running, or audio not connected. Check LINE OUT and the LEVEL DIP switches. |
| Beeps, but keys do nothing | Wrong TRS type (try `MIDI_TYPE_B 1`), or the keyboard is on another channel — watch the monitor and set `MIDI_CHANNEL`. |
| Monitor shows notes, still silent | The channel has no synth. `MIDI_CHANNEL` must match the channel in the printout. |
| Crackle or dropouts | Too many voices: drop `MAIN_VOICES`, or `MIDI_MONITOR 0` (printing steals time from the MIDI task). `s` in the console shows the render load. |
| Notes hang | Send `.` in the console. If it repeats, the keyboard is dropping note-offs — some send them only as note-on velocity 0, which is handled, but check for a stuck sustain pedal (CC64). |
| No console over USB-C | Expected: the Arduino console is UART0 on the debug header. USB-C carries MIDI and uploads. |
| Host mode: keyboard dead | VBUS isn't reaching it. Test the keyboard on the adapter + charger alone, before connecting the board. |
| Host mode: keyboard lit, never attaches | A hub in the data path the USB host stack can't enumerate. Go direct with a power-injecting OTG adapter. |
| Host mode: won't flash | Auto-reset is gone in host mode. Hold BOOT, tap RST, release BOOT, then upload. |

## Files

```
AMY/
├── README.md                 this file
├── Flash AMYboard.command    double-click compile + upload (arduino-cli)
└── AMY_synth/
    ├── AMY_synth.ino         the synth
    └── usb_host_midi.h       USB host bridge (only built when USB_HOST_MIDI 1)
```

## Reference

- [AMY](https://github.com/shorepine/amy) — engine, and its
  [API reference](https://github.com/shorepine/amy/blob/main/docs/api.md)
  (the wire codes used by the CC map)
- [AMYboard docs](https://github.com/shorepine/tulipcc/blob/main/docs/amyboard/README.md)
  — hardware, jacks, DIP switches, MicroPython firmware
- [Supported boards matrix](https://github.com/shorepine/amy/issues/354)
