#!/bin/bash
# Flash AMYboard.command v1.0.0
# Double-click helper to compile + upload AMY_synth to an AMYboard (ESP32-S3).
# Installs the esp32 board package and the AMY library on first run.
cd "$(dirname "$0")"

FQBN="esp32:esp32:amyboard"
SKETCH="AMY_synth"
ESP32_INDEX="https://espressif.github.io/arduino-esp32/package_esp32_index.json"

echo "AMY — Flash AMYboard v1.0.0"
echo

if ! command -v arduino-cli >/dev/null 2>&1; then
  echo "ERROR: arduino-cli not found. Install it with:"
  echo "       brew install arduino-cli"
  read -p "Press Enter to close..."
  exit 1
fi

# Board package + library (both no-ops once installed).
if ! arduino-cli core list 2>/dev/null | grep -q "^esp32:esp32"; then
  echo "Installing esp32 board support (this takes a few minutes the first time)..."
  arduino-cli core update-index --additional-urls "$ESP32_INDEX"
  arduino-cli core install esp32:esp32 --additional-urls "$ESP32_INDEX" || {
    echo "Board install FAILED."; read -p "Press Enter to close..."; exit 1; }
fi
if ! arduino-cli lib list 2>/dev/null | grep -qi "^AMY"; then
  echo "Installing the AMY library..."
  arduino-cli lib install "AMY" || {
    echo "Library install FAILED."; read -p "Press Enter to close..."; exit 1; }
fi

# Find the board. AMYboard shows up as a USB CDC port.
PORT=$(ls /dev/cu.usbmodem* /dev/cu.usbserial* /dev/cu.wchusbserial* 2>/dev/null | head -n 1)
if [ -z "$PORT" ]; then
  echo "ERROR: no board found (looked for /dev/cu.usbmodem*, usbserial*,"
  echo "       wchusbserial*). Plug the AMYboard in over USB-C and re-run."
  read -p "Press Enter to close..."
  exit 1
fi
echo "Using port: $PORT"
echo

echo "Compiling $SKETCH ..."
if ! arduino-cli compile --fqbn "$FQBN" "$SKETCH"; then
  echo "COMPILE FAILED."
  read -p "Press Enter to close..."
  exit 1
fi

echo
echo "Uploading $SKETCH to $PORT ..."
if ! arduino-cli upload --fqbn "$FQBN" --port "$PORT" "$SKETCH"; then
  echo "UPLOAD FAILED. Put the board in bootloader mode and retry:"
  echo "  hold BOOT + RST, release RST first, then BOOT."
  read -p "Press Enter to close..."
  exit 1
fi

echo
echo "DONE. You should hear two beeps from LINE OUT."
echo "The console and MIDI monitor are on UART0 (debug header at the back),"
echo "115200 — not this USB-C port. Hang a USB-serial adapter off it and type"
echo "? for commands."
read -p "Press Enter to close..."
