// usb_host_midi.h v1.0.0
//
// Optional USB MIDI HOST input for AMY_synth. Only compiled when
// USB_HOST_MIDI is 1 in AMY_synth.ino.
//
// The ESP32-S3's USB-OTG peripheral can act as a host, so a USB-only
// controller (no DIN, no TRS) can plug into the board's USB-C jack instead of
// a computer. What the *jack* can't do is feed the keyboard 5V or present
// host-side CC resistors, so an OTG adapter with its own power input sits in
// between. Keep the keyboard on a direct data path: enumerating through a hub
// depends on CONFIG_USB_HOST_HUBS_SUPPORTED being on in the core's prebuilt
// config. See ../README.md -> "USB host mode" for the parts and bring-up.
//
// The bridge itself is small: ESP32_Host_MIDI enumerates the device and hands
// us normalized MIDI bytes; we push them into AMY's stream parser, the same
// entry point AMY's own USB and UART paths use. Everything downstream — the
// velocity curve, the CC map, the split, patches — is untouched, because it
// all lives past this point in AMY's MIDI path.
//
// Library: "ESP32_Host_MIDI" by sauloverissimo, in the Arduino Library Manager.

#pragma once

#include <ESP32_Host_MIDI.h>
#include <USBConnection.h>

static USBConnection usb_host_port;

// Called by the library for every MIDI message that arrives, before it parses
// it into an event. `midi3` is the message normalized to three bytes.
static void usb_host_midi_to_amy(const uint8_t *raw, size_t raw_len, const uint8_t *midi3) {
  (void)raw;
  (void)raw_len;
  if (midi3 == nullptr || midi3[0] < 0x80) return;

  // Program change and channel pressure carry one data byte, everything else
  // carries two. Feeding a padded third byte would land in AMY's parser as a
  // running-status message and fire a second program change.
  uint8_t status = midi3[0] & 0xF0;
  size_t len = (status == 0xC0 || status == 0xD0) ? 2 : 3;

  // 1 = "came from a 4-byte packet interface" (USB / WebMIDI), same as AMY's
  // own USB gadget path.
  for (size_t i = 0; i < len; i++) amy_process_single_midi_byte(midi3[i], 1);
}

static void usb_host_midi_begin(void) {
  midiHandler.setRawMidiCallback(usb_host_midi_to_amy);
  midiHandler.addTransport(&usb_host_port);
  usb_host_port.begin();
  midiHandler.begin();
}

static void usb_host_midi_update(void) {
  midiHandler.task();
  // We bridge in the callback above, so the library's event queue is only
  // taking up RAM. Drop it every pass.
  midiHandler.clearQueue();
}
