# MIDI Robots

ML music generation system outputting MIDI and OSC. Uses a Python orchestrator with an algorithmic generator (and optional Magenta.js ML inference), controlled live from Max/MSP.

## Architecture

```
Max/MSP (midi_robots.maxpat)
  |                    ^
  | OSC ctrl (7401)    | OSC display (7400)
  v                    |
Python (midi_robots.py)  --->  MIDI virtual port "MIDI_robots"
  |
  v (optional)
Node.js (ml_server.js)  -  Magenta.js inference
```

- **midi_robots.py** -- Python orchestrator. Algorithmic generator with temperature, energy, chromaticism, scale/key, and range controls. Outputs MIDI via `mido` and OSC via `python-osc`.
- **ml_server.js** -- Optional Node.js Magenta.js inference server. Communicates with Python via stdin/stdout JSON.
- **midi_robots.maxpat** -- Max/MSP companion patch. Receives note/transport/beat/energy display via OSC on port 7400. Sends control messages (temperature, tempo, scale, key, chromaticism, range, mode, transport, energy) back to Python on port 7401.
- **config.json** -- Default settings (120 BPM, C minor, autonomous mode).

## Hardware voice (AMYboard)

[`AMY/`](AMY/) is a standalone synth firmware for the
[AMYboard](https://amyboard.com) (ESP32-S3 running the AMY engine): a MIDI
keyboard plugs straight into the board and plays, no computer in the chain.
Two ways it meets this project:

- **As a sound source** — point `midi_robots.py` at the board's `AMYboard` USB
  MIDI port and the generator drives real hardware instead of a softsynth.
- **As an instrument** — flash it, plug a keyboard in, and it is a Juno-6 / DX7
  with a velocity curve, a CC map, an optional keyboard split and a patch
  console, with no host at all.

See [`AMY/README.md`](AMY/README.md) for wiring, the CC chart and USB host mode.

## Modes

- **Autonomous** -- Continuous self-generating music at tempo.
- **Jamming** -- Listens to MIDI input and responds in silence gaps.
- **Installation** -- Long-running generative mode with auto-evolving energy curves.

All modes switchable live from Max without restarting Python.

## Controls (from Max)

| Control       | Effect                                              |
|---------------|-----------------------------------------------------|
| Temperature   | Randomness: velocity spread, rhythm, leaps, phrases |
| Tempo         | BPM (20-300)                                        |
| Energy        | Density and loudness (0 = sparse/quiet, 1 = dense)  |
| Chromaticism  | Out-of-scale probability (0 = diatonic, 1 = chromatic) |
| Scale         | Major, minor, dorian, mixolydian, pentatonic, blues, chromatic |
| Key           | Root note (C through B)                             |
| Range         | MIDI note low/high bounds                           |
| Mode          | Autonomous / Jamming / Installation                 |
| Transport     | Start/stop generation                               |

## Requirements

- Python 3.10+
- Max/MSP 9 (with CNMAT externals for `OSC-route`)
- Node.js (optional, for ML inference)

## Quick Start

1. **Double-click `run_midi_robots.command`** -- auto-creates venv, installs dependencies, starts Python with defaults.
2. **Open `midi_robots.maxpat`** in Max/MSP.
3. Control everything from Max. Beat indicator flashes on each quarter note.

### Manual Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Optional: ML inference
npm install

# Run
python midi_robots.py --no-ml
```

### CLI Options

```
--no-ml           Skip ML server, algorithmic only
--mode MODE       Override mode (autonomous/jamming/installation)
--tempo BPM       Override tempo
--list-midi-ports List available MIDI ports
--test-osc        Send test OSC messages
--test-midi       Send test MIDI notes
-i, --interactive Interactive setup wizard
```

## OSC Protocol

### Python -> Max (port 7400)

| Address                  | Args           | Description          |
|--------------------------|----------------|----------------------|
| `/midi_robots/note`      | pitch vel dur  | Note event           |
| `/midi_robots/note_on`   | pitch vel      | Note on              |
| `/midi_robots/note_off`  | pitch          | Note off             |
| `/midi_robots/transport` | 0/1            | Transport state      |
| `/midi_robots/energy`    | float          | Energy level         |
| `/midi_robots/beat`      | 1              | Metronome pulse      |

### Max -> Python (port 7401)

| Address                            | Args  | Description       |
|------------------------------------|-------|-------------------|
| `/midi_robots/ctrl/temperature`    | float | 0.1 - 3.0        |
| `/midi_robots/ctrl/tempo`          | int   | BPM               |
| `/midi_robots/ctrl/scale`          | int   | Scale index       |
| `/midi_robots/ctrl/key`            | int   | 0-11 (C..B)       |
| `/midi_robots/ctrl/chromaticism`   | float | 0.0 - 1.0        |
| `/midi_robots/ctrl/range_low`      | int   | MIDI note 0-127   |
| `/midi_robots/ctrl/range_high`     | int   | MIDI note 0-127   |
| `/midi_robots/ctrl/mode`           | int   | 0/1/2             |
| `/midi_robots/ctrl/transport`      | int   | 0/1               |
| `/midi_robots/ctrl/energy`         | float | 0.0 - 1.0        |

## License

MIT
