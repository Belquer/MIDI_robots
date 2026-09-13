// AMY_synth.ino v1.1.0
//
// Standalone MIDI synth for AMYboard (or any AMY-supported board): plug a
// MIDI keyboard straight into the board and play. No computer in the chain.
//
// AMY already knows how to be a synth — it boots a Juno-6 on MIDI channel 1
// and handles note on/off, program change, bank select, sustain pedal, pitch
// bend and voice stealing for you. What this sketch adds is the performance
// layer you actually want on stage:
//
//   * a chosen startup patch + polyphony instead of the default
//   * a velocity curve (light touches speak, hard hits still hit 1.0)
//   * an optional keyboard SPLIT (bass patch below the split note, lead above)
//   * a table of MIDI CC -> synth parameter mappings (mod wheel to filter,
//     CC7 channel volume, reverb/chorus/echo sends ...)
//   * a serial console for browsing all 256+ patches live while you play
//   * a MIDI monitor, so "nothing happens when I press a key" is debuggable
//
// The curve, the split and the CC map are all installed as AMY *MIDI mappings*
// (the `ic` / `io` wire commands): AMY applies them inside its own MIDI path,
// so note timing and voice allocation stay exactly as fast as the built-in
// route. Nothing per-note runs in loop().
//
// ---------------------------------------------------------------------------
// WIRING — AMYboard
//
//   Keyboard with 3.5mm TRS MIDI out (Type A):
//       keyboard MIDI OUT ---- TRS cable ---- AMYboard MIDI IN
//
//   Keyboard with 5-pin DIN MIDI out (most controllers):
//       keyboard MIDI OUT ---- DIN-to-TRS-A adapter ---- AMYboard MIDI IN
//       (a Type B adapter works too — see MIDI_TYPE_B below)
//
//   Keyboard with USB only (Arturia/Akai/Novation mini keys, no DIN):
//       AMYboard's USB-C ships as a DEVICE port, so out of the box it cannot
//       power or talk to a USB keyboard. Three ways round it:
//         a) a standalone "USB MIDI host" box (~$25) between the two, which
//            converts USB MIDI to DIN, then DIN -> TRS-A into MIDI IN,
//         b) keep a computer/phone in the chain and send USB MIDI to the
//            board's own USB port (AMY enumerates as "AMYboard" MIDI device;
//            this sketch listens on USB and the TRS jack at the same time), or
//         c) set USB_HOST_MIDI 1 below — the S3 can run its USB port as a
//            host; a ~$8 OTG adapter with a power-in port feeds the keyboard
//            5V the jack can't. See ../README.md -> "USB host mode".
//
//   Audio: LINE OUT (3.5mm stereo) -> amp / powered speakers / interface.
//   Set the LEVEL DIP switches OFF (up) for line level, ON (down) for 10Vpp
//   modular level. Power over USB-C or the Eurorack 10-pin header.
//
// WIRING — any other ESP32 / ESP32-S3 / RP2040 / Teensy
//
//   Set the pins in the #else block below. Audio needs an I2S DAC (PCM5102 or
//   UDA1334 both work with no register setup). MIDI IN needs a standard 3.3V
//   opto-isolated MIDI input circuit (6N138 / H11L1) feeding MIDI_IN_PIN.
//
// ---------------------------------------------------------------------------
// INSTALL
//
//   Arduino IDE 2.x
//     Boards Manager : "esp32 by Espressif" >= 3.3.8
//     Board          : ESP32 Arduino > AMYboard
//     Library Manager: "AMY"
//     Upload. If it refuses: hold BOOT + RST, release RST, then BOOT, retry.
//
//   Or double-click "Flash AMYboard.command" in the folder above (arduino-cli).
//
// See ../README.md for the CC chart, the patch banks and troubleshooting.

#include <AMY-Arduino.h>
#include <stdarg.h>

#if USB_HOST_MIDI
#include "usb_host_midi.h"
#endif

#define VERSION "1.1.0"

// ============================================================================
//  PERFORMANCE CONFIG — this is the part you edit
// ============================================================================

// The MIDI channel your keyboard transmits on. In AMY the MIDI channel IS the
// synth number, so channel 1 = synth 1. If you hear nothing, turn MIDI_MONITOR
// on and watch the serial console: it prints the channel every message arrives
// on, so you can just copy the number it shows into here.
#define MIDI_CHANNEL     1

// Startup sound. Patch banks:
//     0-127   Juno-6      (0 is the classic brass/organ init patch)
//   128-255   DX7         (130 is a good electric piano)
//        256  additive piano
//   384-390   Gamma9001 GM drum kits
// Program change messages from the keyboard switch patches within the bank,
// and CC0 (bank select) hops banks — so PC still works while you play.
#define MAIN_PATCH       0
#define MAIN_VOICES      8      // polyphony. Drop to 6 if you hear crackle.

// Keyboard split. Notes below SPLIT_NOTE play SPLIT_PATCH on its own synth
// (its own voice pool), notes from SPLIT_NOTE up play MAIN_PATCH.
#define SPLIT_ENABLE     0
#define SPLIT_NOTE       60     // 60 = middle C
#define SPLIT_SYNTH      2      // any free synth number that isn't the channel
#define SPLIT_PATCH      130    // DX7 e-piano under a Juno lead
#define SPLIT_VOICES     3

// Velocity response. LOG gives the exponential feel of a real synth: quiet
// keys stay quiet, the top of the range still reaches full velocity. KNEE sets
// how curved it is — smaller is more dramatic (0.02 very curved, 0.2 nearly
// straight). Velocity 0 always maps to 0, so note-off-as-note-on-zero (which
// most keyboards send) never leaves a note hanging.
#define VELOCITY_LOG     1
#define VELOCITY_KNEE    0.05f

// AMY's stock setup: Juno on channel 1, GM drum kit on channel 10. Leave this
// on if you want drum pads on channel 10 to work; we override channel 1 below.
#define DEFAULT_SYNTHS   1

// Two beeps at boot = firmware is alive and audio is wired correctly.
#define STARTUP_BLEEP    1

// Console + MIDI monitor, 115200. On AMYboard this is UART0 (GPIO43 TX /
// GPIO44 RX, on the debug header at the back) — NOT the USB-C jack: the
// AMYboard Arduino board definition ships with USB CDC on boot off, so USB-C
// carries MIDI and firmware uploads only. Hang a USB-serial adapter off the
// debug header to get the console. Type '?' for help.
#define SERIAL_CONSOLE   1

// Print every incoming MIDI message. Priceless while patching cables, worth
// turning off afterwards — printing costs time in AMY's MIDI callback.
#define MIDI_MONITOR     1

// Blink the on-board LED on note-on.
#define LED_ON_NOTE      1

// AMYboard's MIDI IN jack can be wired for TRS Type A (the MIDI Association
// standard, and what almost everything ships with) or Type B (older Novation /
// Akai). Set this to 1 for a Type B cable or adapter.
#define MIDI_TYPE_B      0

// Run the board's own USB-C port as a MIDI HOST, so a USB-only controller
// plugs straight in. Needs the "ESP32_Host_MIDI" library and an OTG adapter
// with a power-in port (the jack cannot source 5V). Keep the keyboard on a
// direct data path — a hub needs USB host hub support compiled into the core.
// Turning this on gives up USB MIDI *gadget* mode (a port is one or the other)
// and means holding BOOT + RST to flash. The TRS MIDI IN jack keeps working.
#define USB_HOST_MIDI    0

#ifndef AMYBOARD_ARDUINO
// ---- pins for a non-AMYboard board (I2S DAC + opto-isolated MIDI in) ----
#define I2S_MCLK_PIN     7
#define I2S_BCLK_PIN     8
#define I2S_LRC_PIN      9      // on RP2040/RP2350 this MUST be BCLK + 1
#define I2S_DOUT_PIN     10
#define I2S_DIN_PIN      11
#define MIDI_OUT_PIN     4
#define MIDI_IN_PIN      5
#endif

#define MAIN_SYNTH       MIDI_CHANNEL

// ============================================================================
//  CC MAP — MIDI continuous controllers to synth parameters
// ============================================================================
//
// Each row is: CC number, log/linear, min, max, offset, scope, wire command.
//
// The value 0..127 is scaled into min..max (log scaling uses offset as its
// knee, exactly like the velocity curve) and substituted into the wire command
// wherever "%v" appears. "%i" becomes the MIDI channel. SYNTH-scoped commands
// are sent to the playing synth (and mirrored to the split synth when the
// split is on); GLOBAL commands address bus 0, where the effects live.
//
// Wire codes worth knowing:  F = filter cutoff,  R = resonance,  Q = pan,
// m = portamento ms,  iV = synth level,  h = reverb,  k = chorus,  M = echo,
// x = 3-band EQ,  GD = distortion drive.  Full list: AMY docs/api.md.
//
// Not listed here = handled natively by AMY and left alone: CC0 bank select,
// CC64 sustain pedal, CC123 all notes off, program change, pitch bend.

#define SCOPE_SYNTH  0
#define SCOPE_GLOBAL 1

typedef struct {
  uint8_t     cc;
  uint8_t     is_log;
  float       min_val;
  float       max_val;
  float       offset;
  uint8_t     scope;
  const char *cmd;      // wire command; %v = mapped value, %i = MIDI channel
} cc_map_t;

static const cc_map_t CC_MAP[] = {
  //  cc  log     min     max   offset  scope         command
  {   1,   1,   180.f, 12000.f,  60.f, SCOPE_SYNTH,  "F%v"                   }, // mod wheel  -> filter cutoff
  {  74,   1,   180.f, 12000.f,  60.f, SCOPE_SYNTH,  "F%v"                   }, // brightness -> filter cutoff
  {  71,   0,     0.7f,    8.f,   0.f, SCOPE_SYNTH,  "R%v"                   }, // timbre     -> resonance
  {   7,   0,     0.f,     1.f,   0.f, SCOPE_SYNTH,  "iV%v"                  }, // volume     -> synth level
  {  10,   0,     0.f,     1.f,   0.f, SCOPE_SYNTH,  "Q%v"                   }, // pan
  {   5,   0,     0.f,   400.f,   0.f, SCOPE_SYNTH,  "m%V"                   }, // portamento time (ms)
  {  91,   0,     0.f,     1.f,   0.f, SCOPE_GLOBAL, "y0h%v"                 }, // reverb send
  {  93,   0,     0.f,     1.f,   0.f, SCOPE_GLOBAL, "y0k%v"                 }, // chorus send
  {  95,   0,     0.f,     0.6f,  0.f, SCOPE_GLOBAL, "y0M%v,300,500,0.35,0"  }, // echo send (300ms)
};
#define NUM_CC_MAP (sizeof(CC_MAP) / sizeof(CC_MAP[0]))

// ============================================================================
//  Wire helpers
// ============================================================================

// AMY's wire protocol takes a mutable buffer, so build every message here.
static void wire(const char *fmt, ...) {
  char msg[AMY_WIRE_COMMAND_LEN];
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(msg, sizeof(msg), fmt, ap);
  va_end(ap);
  amy_add_message(msg);
}

static void load_patch(uint8_t synth, uint16_t patch, uint16_t voices) {
  amy_event e = amy_default_event();
  e.synth = synth;
  e.patch_number = patch;
  e.num_voices = voices;
  amy_add_event(&e);
}

// Silence everything on a synth (AMY reads note 0 + velocity 0 as all-notes-off).
static void panic(uint8_t synth) {
  amy_event e = amy_default_event();
  e.synth = synth;
  e.midi_note = 0;
  e.velocity = 0;
  amy_add_event(&e);
}

// ============================================================================
//  Mapping install
// ============================================================================

static void install_cc_map(void) {
  for (unsigned i = 0; i < NUM_CC_MAP; i++) {
    const cc_map_t *m = &CC_MAP[i];
    char tmpl[AMY_WIRE_COMMAND_LEN / 2];

    if (m->scope == SCOPE_GLOBAL) {
      snprintf(tmpl, sizeof(tmpl), "%s", m->cmd);
    } else if (SPLIT_ENABLE) {
      // Two commands in one template, separated by a wire terminator, so one
      // knob moves both halves of the split together.
      snprintf(tmpl, sizeof(tmpl), "i%%i%sZi%d%s", m->cmd, SPLIT_SYNTH, m->cmd);
    } else {
      snprintf(tmpl, sizeof(tmpl), "i%%i%s", m->cmd);
    }

    // i<chan> ic<cc>,<log>,<min>,<max>,<offset>,<template>
    wire("i%dic%d,%d,%.4f,%.4f,%.4f,%sZ",
         MIDI_CHANNEL, m->cc, m->is_log, m->min_val, m->max_val, m->offset, tmpl);
  }
}

static void install_note_map(void) {
  // A note mapping turns "note N, velocity V" into a wire command, with V
  // scaled by the same min/max/offset curve the CCs use. Code -1 means "every
  // note"; a real note number maps just that key, which is how the split is
  // built. %n is the note number, %v the curved velocity.
  if (!SPLIT_ENABLE) {
    wire("i%dio-1,%d,0,1,%.4f,i%%in%%nl%%vZ",
         MIDI_CHANNEL, VELOCITY_LOG, VELOCITY_KNEE);
    return;
  }

  // Split: one mapping per key, each pointing at the synth for its half of the
  // keyboard. Costs ~10KB of mapping structs (PSRAM on AMYboard) and buys a
  // split that runs entirely inside AMY's MIDI path.
  //
  // Want a single key to do something else — a drum hit, a patch change, an
  // effect stomp? Give that note its own mapping here and any wire command you
  // like, e.g. bottom C fires the 808 kick on channel 10:
  //     wire("i%dio24,0,0,1,0,i10n36l%%vZ", MIDI_CHANNEL);
  for (int note = 0; note < 128; note++) {
    uint8_t target = (note < SPLIT_NOTE) ? SPLIT_SYNTH : MAIN_SYNTH;
    char tmpl[32];
    snprintf(tmpl, sizeof(tmpl), "i%d%s", target, "n%nl%v");
    wire("i%dio%d,%d,0,1,%.4f,%sZ",
         MIDI_CHANNEL, note, VELOCITY_LOG, VELOCITY_KNEE, tmpl);
  }
}

// ============================================================================
//  MIDI monitor / LED — AMY calls this for every message it receives
// ============================================================================

static volatile bool note_flash = false;

#if MIDI_MONITOR || LED_ON_NOTE
static void midi_input_hook(uint8_t *bytes, uint16_t len, uint8_t is_sysex) {
  if (is_sysex || len < 1) return;
  uint8_t status  = bytes[0] & 0xF0;
  uint8_t channel = (bytes[0] & 0x0F) + 1;

  if (status == 0x90 && len > 2 && bytes[2] > 0) note_flash = true;

#if MIDI_MONITOR
  // Keep this short: it runs in AMY's MIDI task, not in loop().
  if (status == 0x90 && len > 2 && bytes[2] > 0)
    Serial.printf("ch%-2d note on   %3d vel %3d\n", channel, bytes[1], bytes[2]);
  else if ((status == 0x80 || status == 0x90) && len > 2)
    Serial.printf("ch%-2d note off  %3d\n", channel, bytes[1]);
  else if (status == 0xB0 && len > 2)
    Serial.printf("ch%-2d cc %3d = %3d\n", channel, bytes[1], bytes[2]);
  else if (status == 0xC0 && len > 1)
    Serial.printf("ch%-2d program %3d\n", channel, bytes[1]);
  else if (status == 0xE0 && len > 2)
    Serial.printf("ch%-2d pitch bend %d\n", channel, ((bytes[2] << 7) | bytes[1]) - 8192);
#endif
}
#endif

// ============================================================================
//  Serial console — browse patches while you play
// ============================================================================

#if SERIAL_CONSOLE
static uint16_t current_patch = MAIN_PATCH;
static char     line[96];
static uint8_t  line_len = 0;

static void console_help(void) {
  Serial.println();
  Serial.println("  <number>   load that patch on the playing synth");
  Serial.println("             0-127 Juno-6 | 128-255 DX7 | 256 piano | 384-390 drum kits");
  Serial.println("  + / -      step through the Juno and DX7 banks (0-255)");
  Serial.println("  .          panic (all notes off)");
  Serial.println("  s          status");
  Serial.println("  ?          this help");
  Serial.println("  anything else is sent to AMY as a wire command, e.g.");
  Serial.println("             y0h0.8   more reverb");
  Serial.println("             i1F400   close the filter down to 400 Hz");
  Serial.println("             i1n60l1  play middle C");
  Serial.println();
}

static void console_status(void) {
  Serial.printf("patch %u on synth %d, %d voices, render load %.0f%%",
                current_patch, MAIN_SYNTH, MAIN_VOICES, amy_get_render_load() * 100.0f);
  if (SPLIT_ENABLE)
    Serial.printf(" | split below note %d: patch %d on synth %d",
                  SPLIT_NOTE, SPLIT_PATCH, SPLIT_SYNTH);
  Serial.println();
}

static void console_exec(char *cmd) {
  if (!cmd[0]) return;

  if (cmd[0] == '?') { console_help(); return; }
  if (cmd[0] == 's') { console_status(); return; }
  if (cmd[0] == '.') {
    panic(MAIN_SYNTH);
    if (SPLIT_ENABLE) panic(SPLIT_SYNTH);
    Serial.println("panic — all notes off");
    return;
  }
  if (cmd[0] == '+' || cmd[0] == '-') {
    // Step inside the two big playable banks; type a number to reach the rest.
    current_patch = (uint16_t)((current_patch + (cmd[0] == '+' ? 1 : 255)) % 256);
    load_patch(MAIN_SYNTH, current_patch, MAIN_VOICES);
    Serial.printf("patch %u\n", current_patch);
    return;
  }
  if (cmd[0] >= '0' && cmd[0] <= '9') {
    current_patch = (uint16_t)atoi(cmd);
    load_patch(MAIN_SYNTH, current_patch, MAIN_VOICES);
    Serial.printf("patch %u\n", current_patch);
    return;
  }
  amy_add_message(cmd);
  Serial.printf("sent: %s\n", cmd);
}

static void console_poll(void) {
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      line[line_len] = '\0';
      console_exec(line);
      line_len = 0;
    } else if (line_len < sizeof(line) - 1) {
      line[line_len++] = c;
    }
  }
}
#endif  // SERIAL_CONSOLE

// ============================================================================
//  setup / loop
// ============================================================================

void setup() {
#ifdef LED_BUILTIN
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, HIGH);
#endif

#if SERIAL_CONSOLE || MIDI_MONITOR
  Serial.begin(115200);   // deliberately not waiting for the port: the synth
                          // has to work standalone, with no computer attached
#endif

  amy_config_t amy_config = amy_default_config();
  amy_config.features.startup_bleep  = STARTUP_BLEEP;
  amy_config.features.default_synths = DEFAULT_SYNTHS;

#if MIDI_MONITOR || LED_ON_NOTE
  amy_config.amy_external_midi_input_hook = midi_input_hook;
#endif

#ifdef AMYBOARD_ARDUINO
  // AMYboard fills in its own I2S and MIDI pins, and listens on the TRS jack
  // and USB at the same time. Only the TRS wiring standard is ours to pick.
  #if MIDI_TYPE_B
  amy_config.midi_out = AMYBOARD_MIDI_OUT_TYPE_B;
  #endif
  #if USB_HOST_MIDI
  // Drop AMY's USB device stack: the port is about to be a host instead, and
  // two stacks cannot own one PHY. TRS MIDI stays.
  amy_config.midi = AMY_MIDI_IS_UART;
  #endif
#else
  amy_config.audio            = AMY_AUDIO_IS_I2S;
  amy_config.i2s_mclk         = I2S_MCLK_PIN;
  amy_config.i2s_bclk         = I2S_BCLK_PIN;
  amy_config.i2s_lrc          = I2S_LRC_PIN;
  amy_config.i2s_dout         = I2S_DOUT_PIN;
  amy_config.i2s_din          = I2S_DIN_PIN;
  amy_config.midi             = AMY_MIDI_IS_UART;
  amy_config.midi_out         = MIDI_OUT_PIN;
  amy_config.midi_in          = MIDI_IN_PIN;
#endif

  amy_start(amy_config);

  // Order matters: the synths have to exist before the mappings that aim at
  // them, because storing a mapping is what marks a MIDI channel as live.
  load_patch(MAIN_SYNTH, MAIN_PATCH, MAIN_VOICES);
#if SPLIT_ENABLE
  load_patch(SPLIT_SYNTH, SPLIT_PATCH, SPLIT_VOICES);
#endif
  install_note_map();
  install_cc_map();

#if USB_HOST_MIDI
  usb_host_midi_begin();
#endif

#if SERIAL_CONSOLE || MIDI_MONITOR
  Serial.println();
  Serial.println("AMY_synth v" VERSION);
#if USB_HOST_MIDI
  Serial.printf("listening on MIDI channel %d (TRS MIDI IN + USB host)\n", MIDI_CHANNEL);
#else
  Serial.printf("listening on MIDI channel %d (TRS MIDI IN + USB device)\n", MIDI_CHANNEL);
#endif
  #if SERIAL_CONSOLE
  console_status();
  Serial.println("type ? for commands");
  #endif
#endif
}

void loop() {
  // AMY needs this called often — it renders audio blocks and services MIDI.
  amy_update();

#if USB_HOST_MIDI
  usb_host_midi_update();
#endif

#if SERIAL_CONSOLE
  console_poll();
#endif

#if LED_ON_NOTE && defined(LED_BUILTIN)
  static uint32_t led_off_at = 0;
  uint32_t now = millis();
  if (note_flash) {
    note_flash = false;
    digitalWrite(LED_BUILTIN, HIGH);
    led_off_at = now + 40;
  } else if (led_off_at && now > led_off_at) {
    digitalWrite(LED_BUILTIN, LOW);
    led_off_at = 0;
  }
#endif
}
