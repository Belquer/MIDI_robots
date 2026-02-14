#!/usr/bin/env python3
"""
MIDI Robots - ML Music Generation System
Live MIDI and OSC generation using Magenta.js models
Supports autonomous, jamming, and installation modes
"""

import mido
from pythonosc import udp_client
from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import ThreadingOSCUDPServer
import json
import sys
import time
import random
import threading
import subprocess
import os
from pathlib import Path


# Musical scales (intervals from root)
SCALES = {
    'major':            [0, 2, 4, 5, 7, 9, 11],
    'minor':            [0, 2, 3, 5, 7, 8, 10],
    'dorian':           [0, 2, 3, 5, 7, 9, 10],
    'mixolydian':       [0, 2, 4, 5, 7, 9, 10],
    'pentatonic_major': [0, 2, 4, 7, 9],
    'pentatonic_minor': [0, 3, 5, 7, 10],
    'blues':            [0, 3, 5, 6, 7, 10],
    'chromatic':        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
}

NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


class MLServer:
    """Bridge to the Node.js Magenta.js inference server"""

    def __init__(self, model_name='melody_rnn', temperature=1.0):
        self.model_name = model_name
        self.temperature = temperature
        self.process = None
        self.ready = False
        self._lock = threading.Lock()

    def start(self):
        """Start the Node.js ML server as a subprocess"""
        script_dir = Path(__file__).parent
        ml_server_path = script_dir / 'ml_server.js'

        if not ml_server_path.exists():
            print("Warning: ml_server.js not found. Using algorithmic fallback.")
            return False

        if not self._check_node():
            print("Warning: Node.js not found. Using algorithmic fallback.")
            return False

        if not (script_dir / 'node_modules').exists():
            print("Warning: node_modules not found. Run 'npm install' first.")
            print("Using algorithmic fallback.")
            return False

        try:
            self.process = subprocess.Popen(
                ['node', str(ml_server_path)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(script_dir),
                text=True,
                bufsize=1
            )

            # Send load_model command
            self._send({
                'action': 'load_model',
                'model': self.model_name,
                'temperature': self.temperature
            })

            # Wait for ready response
            response = self._receive(timeout=30)
            if response and response.get('status') == 'ready':
                self.ready = True
                print(f"ML server ready (model: {self.model_name})")
                return True
            else:
                print(f"ML server failed to load model: {response}")
                self.stop()
                return False

        except Exception as e:
            print(f"Failed to start ML server: {e}")
            return False

    def stop(self):
        """Stop the ML server"""
        if self.process:
            try:
                self._send({'action': 'quit'})
                self.process.wait(timeout=5)
            except Exception:
                self.process.kill()
            self.process = None
            self.ready = False

    def generate(self, primer_notes=None, steps=32, temperature=None):
        """Generate a sequence of notes from the ML model"""
        if not self.ready:
            return None

        cmd = {
            'action': 'generate',
            'steps': steps,
            'temperature': temperature or self.temperature
        }
        if primer_notes:
            cmd['primer'] = primer_notes

        with self._lock:
            self._send(cmd)
            response = self._receive(timeout=10)

        if response and 'notes' in response:
            return response['notes']
        return None

    def set_temperature(self, temperature):
        """Update the generation temperature"""
        self.temperature = temperature
        if self.ready:
            self._send({'action': 'set_temperature', 'temperature': temperature})

    def _send(self, data):
        """Send a JSON command to the Node.js process"""
        try:
            line = json.dumps(data) + '\n'
            self.process.stdin.write(line)
            self.process.stdin.flush()
        except (BrokenPipeError, OSError):
            self.ready = False

    def _receive(self, timeout=5):
        """Receive a JSON response from the Node.js process"""
        try:
            # Simple blocking read with timeout via select
            import select
            ready, _, _ = select.select([self.process.stdout], [], [], timeout)
            if ready:
                line = self.process.stdout.readline().strip()
                if line:
                    return json.loads(line)
        except Exception:
            pass
        return None

    def _check_node(self):
        """Check if Node.js is available"""
        try:
            subprocess.run(['node', '--version'], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False


class AlgorithmicGenerator:
    """Fallback algorithmic note generator (no ML required)"""

    def __init__(self, config):
        mode = config.get('mode', {})
        self.scale_name = mode.get('scale', 'pentatonic_minor')
        self.key = mode.get('key', 'C')
        self.octave_range = mode.get('octave_range', [48, 84])
        self.velocity_range = mode.get('velocity_range', [60, 120])
        self.base_rest_probability = mode.get('rest_probability', 0.15)
        self.rest_probability = self.base_rest_probability
        self.temperature = config.get('model', {}).get('temperature', 1.0)
        self.steps_per_quarter = config.get('model', {}).get('steps_per_quarter', 4)
        self.base_velocity_range = tuple(self.velocity_range)
        self.chromaticism = config.get('model', {}).get('chromaticism', 0.0)
        self.energy = 0.5  # 0.0 = sparse/quiet, 1.0 = dense/loud

        # Parse key to MIDI root
        self.root = NOTE_NAMES.index(self.key) if self.key in NOTE_NAMES else 0

        # Build scale pitches within range
        scale_intervals = SCALES.get(self.scale_name, SCALES['pentatonic_minor'])
        self.pitches = []
        for octave_start in range(0, 128, 12):
            for interval in scale_intervals:
                pitch = octave_start + self.root + interval
                if self.octave_range[0] <= pitch <= self.octave_range[1]:
                    self.pitches.append(pitch)

        # State for random walk
        self.current_index = len(self.pitches) // 2
        self.direction = 1
        self.phrase_position = 0
        self.phrase_length = random.randint(4, 16)

    def set_temperature(self, temperature):
        """Update temperature — scales randomness of generation across all dimensions"""
        self.temperature = max(0.1, min(3.0, temperature))
        # Rest probability: scales with temperature (more rests at high temp too)
        self.rest_probability = self.base_rest_probability * (0.5 + 0.5 * self.temperature)

    def set_scale(self, scale_name, key=None):
        """Change scale (and optionally key) at runtime, rebuild pitch table"""
        if scale_name in SCALES:
            self.scale_name = scale_name
        if key and key in NOTE_NAMES:
            self.key = key
            self.root = NOTE_NAMES.index(key)
        # Rebuild pitches
        scale_intervals = SCALES.get(self.scale_name, SCALES['pentatonic_minor'])
        self.pitches = []
        for octave_start in range(0, 128, 12):
            for interval in scale_intervals:
                pitch = octave_start + self.root + interval
                if self.octave_range[0] <= pitch <= self.octave_range[1]:
                    self.pitches.append(pitch)
        # Clamp current_index to new pitch list
        self.current_index = min(self.current_index, len(self.pitches) - 1)
        print(f"  [scale] {self.key} {self.scale_name} ({len(self.pitches)} pitches)")

    def set_chromaticism(self, value):
        """Set chromaticism level (0.0 = diatonic, 1.0 = fully chromatic)"""
        self.chromaticism = max(0.0, min(1.0, value))

    def set_range(self, low, high):
        """Change MIDI note range at runtime, rebuild pitch table"""
        low = max(0, min(127, int(low)))
        high = max(0, min(127, int(high)))
        if high <= low:
            high = low + 12  # at least one octave
        self.octave_range = [low, high]
        # Rebuild pitches with new range
        scale_intervals = SCALES.get(self.scale_name, SCALES['pentatonic_minor'])
        self.pitches = []
        for octave_start in range(0, 128, 12):
            for interval in scale_intervals:
                pitch = octave_start + self.root + interval
                if self.octave_range[0] <= pitch <= self.octave_range[1]:
                    self.pitches.append(pitch)
        # Reset walk to middle of new range
        self.current_index = len(self.pitches) // 2
        low_name = NOTE_NAMES[low % 12] + str(low // 12 - 1)
        high_name = NOTE_NAMES[high % 12] + str(high // 12 - 1)
        print(f"  [range] {low_name}–{high_name} (MIDI {low}–{high}, {len(self.pitches)} pitches)")

    def generate_step(self):
        """Generate the next note (or rest) — shaped by temperature and energy"""
        temp = self.temperature
        energy = self.energy

        # Rest probability: energy controls density, temperature adds variation
        energy_rest = max(0.05, 0.5 - energy * 0.45)  # high energy = fewer rests
        rest_prob = energy_rest * (0.5 + 0.5 * temp)
        if random.random() < rest_prob:
            return None  # Rest

        # --- Movement: leap probability and direction bias scale with temperature ---
        leap_prob = 0.15 * temp
        if random.random() < leap_prob:
            max_leap = max(2, int(4 * temp))
            step = random.choice(list(range(-max_leap, -1)) + list(range(2, max_leap + 1)))
        else:
            # Direction bias: low temp = very predictable, high temp = random
            direction_bias = max(0.5, min(0.95, 1.0 - 0.3 * temp))
            if random.random() < direction_bias:
                step = self.direction
            else:
                step = -self.direction

        self.current_index = max(0, min(len(self.pitches) - 1, self.current_index + step))
        pitch = self.pitches[self.current_index]

        # --- Chromatic deviation: independent chromaticism control ---
        if self.chromaticism > 0 and random.random() < self.chromaticism * 0.5:
            offset = random.choice([-1, 1])
            pitch = max(0, min(127, pitch + offset))

        # --- Velocity: energy sets center, temperature widens spread ---
        base_min, base_max = self.base_velocity_range
        vel_spread = int((base_max - base_min) * min(1.5, temp))
        vel_center = int(40 + energy * 80)  # energy drives loudness
        vel_min = max(1, vel_center - vel_spread // 2)
        vel_max = min(127, vel_center + vel_spread // 2)
        velocity = random.randint(vel_min, vel_max)

        # --- Duration: temperature shifts rhythm character ---
        if temp < 0.7:
            # Low temp: long, legato notes
            duration_weights = [(1, 0.05), (2, 0.15), (4, 0.45), (8, 0.35)]
        elif temp > 1.5:
            # High temp: short, staccato bursts
            duration_weights = [(1, 0.50), (2, 0.30), (4, 0.15), (8, 0.05)]
        else:
            # Mid temp: balanced
            duration_weights = [(1, 0.30), (2, 0.35), (4, 0.25), (8, 0.10)]

        duration_steps = random.choices(
            [d for d, _ in duration_weights],
            [w for _, w in duration_weights]
        )[0]

        # --- Phrase management: temperature shapes phrase length ---
        self.phrase_position += 1
        if self.phrase_position >= self.phrase_length:
            self.phrase_position = 0
            if temp < 0.7:
                self.phrase_length = random.randint(8, 32)
            elif temp > 1.5:
                self.phrase_length = random.randint(2, 8)
            else:
                self.phrase_length = random.randint(4, 16)
            self.direction *= -1
            # Occasionally reset to middle
            if random.random() < 0.3:
                self.current_index = len(self.pitches) // 2

        return {
            'pitch': pitch,
            'velocity': velocity,
            'duration_steps': duration_steps
        }

    def generate_sequence(self, steps=32):
        """Generate a sequence of notes"""
        notes = []
        for _ in range(steps):
            note = self.generate_step()
            if note:
                notes.append(note)
        return notes

    def update_context(self, midi_notes):
        """Update generator state based on incoming MIDI notes (for jamming mode)"""
        if not midi_notes:
            return
        # Snap current position to nearest scale pitch to the last input note
        last_pitch = midi_notes[-1]
        min_dist = 999
        for i, p in enumerate(self.pitches):
            dist = abs(p - last_pitch)
            if dist < min_dist:
                min_dist = dist
                self.current_index = i


class MIDIRobots:
    def __init__(self, config_file='config.json'):
        """Initialize the MIDI Robots system"""
        self.load_config(config_file)

        # OSC client setup
        self.osc_client = udp_client.SimpleUDPClient(
            self.config['osc']['host'],
            self.config['osc']['port']
        )

        # OSC addresses
        self.note_address = self.config['osc'].get('note_address', '/midi_robots/note')
        self.note_on_address = self.config['osc'].get('note_on_address', '/midi_robots/note_on')
        self.note_off_address = self.config['osc'].get('note_off_address', '/midi_robots/note_off')
        self.cc_address = self.config['osc'].get('cc_address', '/midi_robots/cc')
        self.transport_address = self.config['osc'].get('transport_address', '/midi_robots/transport')

        # MIDI setup
        self.midi_channel = self.config['midi'].get('channel', 0)
        self.virtual_port_name = self.config['midi'].get('virtual_port_name', 'MIDI_robots')
        self.midi_out = None
        self.midi_in = None

        # Mode
        mode_config = self.config.get('mode', {})
        self.mode = mode_config.get('type', 'autonomous')
        self.tempo_bpm = mode_config.get('tempo_bpm', 120)

        # ML server
        model_config = self.config.get('model', {})
        self.ml_server = MLServer(
            model_name=model_config.get('name', 'melody_rnn'),
            temperature=model_config.get('temperature', 1.0)
        )

        # Algorithmic fallback
        self.algo_gen = AlgorithmicGenerator(self.config)

        # State
        self.running = False
        self.use_ml = False
        self.steps_per_quarter = model_config.get('steps_per_quarter', 4)

        # Temperature (shared state for both ML and algo)
        self.temperature = model_config.get('temperature', 1.0)

        # OSC control server
        self.control_port = self.config['osc'].get('control_port', 7401)
        self.osc_server = None

        # Mode switching and transport
        self._mode_switch = None  # set to mode name to request switch
        self.playing = True  # transport state (pause/resume generation)

        # Energy (installation mode)
        self.energy = 0.5
        self._energy_override = None  # when set, overrides auto-evolve

        # Jamming mode state
        self.input_buffer = []
        self.input_lock = threading.Lock()
        self.last_input_time = 0
        self.silence_threshold = 2.0  # seconds of silence before AI responds

    def load_config(self, config_file):
        """Load configuration from JSON file"""
        try:
            with open(config_file, 'r') as f:
                self.config = json.load(f)
        except FileNotFoundError:
            print(f"Error: Config file '{config_file}' not found.")
            sys.exit(1)
        except json.JSONDecodeError:
            print(f"Error: Config file '{config_file}' is not valid JSON.")
            sys.exit(1)

    def setup_midi_output(self):
        """Open MIDI output (virtual port)"""
        try:
            self.midi_out = mido.open_output(self.virtual_port_name, virtual=True)
            print(f"MIDI output: {self.virtual_port_name} (virtual port)")
        except Exception as e:
            print(f"Error opening MIDI output: {e}")
            print("Continuing with OSC output only.")

    def setup_midi_input(self, port_name=None):
        """Open MIDI input with interactive port selection"""
        ports = mido.get_input_names()

        if not ports:
            print("No MIDI input ports found.")
            return False

        print("\n=================================")
        print("Available MIDI input ports:")
        print("=================================")
        for i, p in enumerate(ports):
            print(f"  {i}: {p}")
        print("=================================")

        if port_name is None:
            while True:
                try:
                    choice = input("\nSelect MIDI input port number: ")
                    port_index = int(choice)
                    if 0 <= port_index < len(ports):
                        port_name = ports[port_index]
                        break
                    else:
                        print(f"Invalid choice. Please enter 0-{len(ports)-1}")
                except ValueError:
                    print("Please enter a valid number")
                except KeyboardInterrupt:
                    print("\nCancelled")
                    return False

        try:
            self.midi_in = mido.open_input(port_name, callback=self.on_midi_input)
            print(f"MIDI input: {port_name}")
            return True
        except Exception as e:
            print(f"Error opening MIDI input: {e}")
            return False

    def setup_osc_control(self):
        """Start OSC server on control_port to receive tempo/temperature changes"""
        dispatcher = Dispatcher()
        dispatcher.map("/midi_robots/ctrl/temperature", self._on_temperature)
        dispatcher.map("/midi_robots/ctrl/tempo", self._on_tempo)
        dispatcher.map("/midi_robots/ctrl/scale", self._on_scale)
        dispatcher.map("/midi_robots/ctrl/key", self._on_key)
        dispatcher.map("/midi_robots/ctrl/chromaticism", self._on_chromaticism)
        dispatcher.map("/midi_robots/ctrl/range_low", self._on_range_low)
        dispatcher.map("/midi_robots/ctrl/range_high", self._on_range_high)
        dispatcher.map("/midi_robots/ctrl/mode", self._on_mode)
        dispatcher.map("/midi_robots/ctrl/transport", self._on_transport)
        dispatcher.map("/midi_robots/ctrl/energy", self._on_energy)

        try:
            self.osc_server = ThreadingOSCUDPServer(
                (self.config['osc']['host'], self.control_port),
                dispatcher
            )
            server_thread = threading.Thread(target=self.osc_server.serve_forever, daemon=True)
            server_thread.start()
            print(f"OSC control listening on port {self.control_port}")
        except Exception as e:
            print(f"Warning: Could not start OSC control server on port {self.control_port}: {e}")

    def _on_temperature(self, address, *args):
        """Handle incoming temperature control from Max/MSP"""
        if args:
            val = float(args[0])
            self.temperature = max(0.1, min(3.0, val))
            self.ml_server.set_temperature(self.temperature)
            self.algo_gen.set_temperature(self.temperature)
            # Echo back so Max/MSP displays stay in sync
            self.osc_client.send_message('/midi_robots/temperature', round(self.temperature, 2))
            print(f"  [ctrl] temperature: {self.temperature:.2f}")

    def _on_tempo(self, address, *args):
        """Handle incoming tempo control from Max/MSP"""
        if args:
            val = int(args[0])
            self.tempo_bpm = max(20, min(300, val))
            # Echo back
            self.osc_client.send_message('/midi_robots/tempo', self.tempo_bpm)
            print(f"  [ctrl] tempo: {self.tempo_bpm} BPM")

    def _on_scale(self, address, *args):
        """Handle incoming scale change from Max/MSP (integer index)"""
        if args:
            idx = int(args[0])
            scale_names = list(SCALES.keys())
            if 0 <= idx < len(scale_names):
                self.algo_gen.set_scale(scale_names[idx])
                self.osc_client.send_message('/midi_robots/scale', idx)

    def _on_key(self, address, *args):
        """Handle incoming key change from Max/MSP (integer 0-11 = C..B)"""
        if args:
            idx = int(args[0])
            if 0 <= idx < 12:
                self.algo_gen.set_scale(self.algo_gen.scale_name, key=NOTE_NAMES[idx])
                self.osc_client.send_message('/midi_robots/key', idx)

    def _on_chromaticism(self, address, *args):
        """Handle incoming chromaticism control from Max/MSP (float 0.0-1.0)"""
        if args:
            val = float(args[0])
            self.algo_gen.set_chromaticism(val)
            self.osc_client.send_message('/midi_robots/chromaticism', round(self.algo_gen.chromaticism, 2))
            print(f"  [ctrl] chromaticism: {self.algo_gen.chromaticism:.2f}")

    def _on_range_low(self, address, *args):
        """Handle incoming range low control from Max/MSP (int 0-127)"""
        if args:
            low = int(args[0])
            self.algo_gen.set_range(low, self.algo_gen.octave_range[1])
            self.osc_client.send_message('/midi_robots/range_low', self.algo_gen.octave_range[0])

    def _on_range_high(self, address, *args):
        """Handle incoming range high control from Max/MSP (int 0-127)"""
        if args:
            high = int(args[0])
            self.algo_gen.set_range(self.algo_gen.octave_range[0], high)
            self.osc_client.send_message('/midi_robots/range_high', self.algo_gen.octave_range[1])

    def _on_mode(self, address, *args):
        """Handle incoming mode switch from Max/MSP (int 0=autonomous, 1=jamming, 2=installation)"""
        if args:
            idx = int(args[0])
            modes = ['autonomous', 'jamming', 'installation']
            if 0 <= idx < len(modes) and modes[idx] != self.mode:
                self._mode_switch = modes[idx]
                self.osc_client.send_message('/midi_robots/mode', idx)
                print(f"  [ctrl] switching to mode: {modes[idx]}")

    def _on_transport(self, address, *args):
        """Handle incoming transport toggle from Max/MSP (int 0/1)"""
        if args:
            val = int(args[0])
            self.playing = bool(val)
            self.osc_client.send_message(self.transport_address, int(self.playing))
            print(f"  [ctrl] transport: {'playing' if self.playing else 'paused'}")

    def _on_energy(self, address, *args):
        """Handle incoming energy control from Max/MSP (float 0.0-1.0)"""
        if args:
            val = float(args[0])
            self._energy_override = max(0.0, min(1.0, val))
            self.energy = self._energy_override
            self.algo_gen.energy = self.energy
            self.osc_client.send_message('/midi_robots/energy', round(self.energy, 2))
            print(f"  [ctrl] energy: {self.energy:.2f}")

    def _reset_mode_state(self):
        """Reset generator state when switching modes"""
        with self.input_lock:
            self.input_buffer.clear()
            self.last_input_time = 0
        self.algo_gen.current_index = len(self.algo_gen.pitches) // 2
        self.algo_gen.direction = 1
        self.algo_gen.phrase_position = 0
        self.algo_gen.phrase_length = random.randint(4, 16)

    def start_ml_server(self):
        """Attempt to start the ML inference server"""
        print("Starting ML inference server...")
        self.use_ml = self.ml_server.start()
        if not self.use_ml:
            print("Using algorithmic generator (fallback).")

    # --- Output ---

    def send_note(self, pitch, velocity, duration_ms):
        """Send a note to both MIDI and OSC outputs"""
        self.send_midi_note(pitch, velocity, duration_ms)
        self.send_osc_note(pitch, velocity, duration_ms)

        note_name = NOTE_NAMES[pitch % 12]
        octave = (pitch // 12) - 1
        print(f"  {note_name}{octave} vel={velocity} dur={duration_ms}ms")

    def send_midi_note(self, pitch, velocity, duration_ms):
        """Send a MIDI note on/off pair"""
        if not self.midi_out:
            return
        note_on = mido.Message('note_on', note=pitch, velocity=velocity, channel=self.midi_channel)
        self.midi_out.send(note_on)
        # Schedule note_off
        threading.Timer(duration_ms / 1000.0, self._send_note_off, args=[pitch]).start()

    def _send_note_off(self, pitch):
        """Send MIDI note off"""
        if not self.midi_out:
            return
        note_off = mido.Message('note_off', note=pitch, velocity=0, channel=self.midi_channel)
        self.midi_out.send(note_off)

    def send_osc_note(self, pitch, velocity, duration_ms):
        """Send note data via OSC"""
        self.osc_client.send_message(self.note_address, [pitch, velocity, duration_ms])
        self.osc_client.send_message(self.note_on_address, [pitch, velocity])
        # Schedule note_off OSC
        threading.Timer(duration_ms / 1000.0, self._send_osc_note_off, args=[pitch]).start()

    def _send_osc_note_off(self, pitch):
        """Send OSC note off"""
        self.osc_client.send_message(self.note_off_address, [pitch])

    def send_cc(self, control, value):
        """Send a MIDI CC message to both MIDI and OSC"""
        if self.midi_out:
            msg = mido.Message('control_change', control=control, value=value, channel=self.midi_channel)
            self.midi_out.send(msg)
        self.osc_client.send_message(self.cc_address, [control, value])

    # --- Input processing (jamming mode) ---

    def on_midi_input(self, msg):
        """Callback for incoming MIDI messages"""
        if msg.type == 'note_on' and msg.velocity > 0:
            with self.input_lock:
                self.input_buffer.append(msg.note)
                self.last_input_time = time.time()
        elif msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0):
            pass  # We track note-ons for context

    # --- Modes ---

    def _step_duration(self):
        """Current step duration in seconds (recomputed from live tempo)"""
        return 60.0 / self.tempo_bpm / self.steps_per_quarter

    def _start_metronome(self):
        """Start a background metronome that sends /midi_robots/beat on every quarter note"""
        def metronome_loop():
            next_beat = time.perf_counter()
            while self.running:
                if not self.playing:
                    time.sleep(0.05)
                    next_beat = time.perf_counter()
                    continue
                now = time.perf_counter()
                if now >= next_beat:
                    self.osc_client.send_message('/midi_robots/beat', 1)
                    beat_interval = 60.0 / self.tempo_bpm
                    next_beat += beat_interval
                else:
                    sleep_time = next_beat - now - 0.001
                    if sleep_time > 0:
                        time.sleep(sleep_time)

        t = threading.Thread(target=metronome_loop, daemon=True)
        t.start()

    def run(self):
        """Main dispatch by mode — loops on mode switches"""
        self.running = True

        # Start OSC control listener for tempo/temperature
        self.setup_osc_control()

        # Send transport start
        self.osc_client.send_message(self.transport_address, 1)

        # Start metronome beat indicator
        self._start_metronome()

        try:
            while self.running:
                self._mode_switch = None
                print(f"\n--- Mode: {self.mode} ---")

                if self.mode == 'autonomous':
                    self.run_autonomous()
                elif self.mode == 'jamming':
                    self.run_jamming()
                elif self.mode == 'installation':
                    self.run_installation()
                else:
                    print(f"Unknown mode: {self.mode}")
                    break

                # If a mode switch was requested, apply it and re-dispatch
                if self._mode_switch:
                    self.mode = self._mode_switch
                    self._reset_mode_state()
                else:
                    break
        except KeyboardInterrupt:
            print("\n\nStopping...")
        finally:
            self.running = False
            self.osc_client.send_message(self.transport_address, 0)
            self.cleanup()
            print("Goodbye!")

    def run_autonomous(self):
        """Continuous ML/algorithmic generation at tempo"""
        print(f"Generating... (tempo: {self.tempo_bpm} BPM)")

        if self.use_ml:
            self._run_autonomous_ml()
        else:
            self._run_autonomous_algo()

    def _run_autonomous_algo(self):
        """Autonomous mode with algorithmic generator"""
        next_step_time = time.perf_counter()

        while self.running:
            if self._mode_switch:
                return
            if not self.playing:
                time.sleep(0.05)
                next_step_time = time.perf_counter()
                continue

            now = time.perf_counter()
            if now >= next_step_time:
                sd = self._step_duration()
                note = self.algo_gen.generate_step()
                if note:
                    duration_ms = int(note['duration_steps'] * sd * 1000)
                    self.send_note(note['pitch'], note['velocity'], duration_ms)

                # Advance by duration_steps if we have a note, else 1 step (rest)
                steps = note['duration_steps'] if note else 1
                next_step_time += sd * steps
            else:
                # Sleep until next step (with small margin for accuracy)
                sleep_time = next_step_time - now - 0.001
                if sleep_time > 0:
                    time.sleep(sleep_time)

    def _run_autonomous_ml(self):
        """Autonomous mode with ML generation"""
        # Generate in chunks and play back
        while self.running:
            if self._mode_switch:
                return
            if not self.playing:
                time.sleep(0.05)
                continue

            notes = self.ml_server.generate(steps=32)
            if not notes:
                print("ML generation failed, falling back to algorithmic")
                self._run_autonomous_algo()
                return

            for note_data in notes:
                if not self.running or self._mode_switch:
                    return
                if not self.playing:
                    time.sleep(0.05)
                    continue
                pitch = note_data.get('pitch', 60)
                velocity = note_data.get('velocity', 80)
                # Duration from startTime/endTime (in seconds)
                start = note_data.get('startTime', 0)
                end = note_data.get('endTime', start + 0.25)
                duration_ms = int((end - start) * 1000)
                duration_ms = max(50, min(duration_ms, 4000))

                self.send_note(pitch, velocity, duration_ms)

                # Wait for note duration before playing next
                time.sleep(max(0.05, (end - start)))

    def run_jamming(self):
        """Listen to MIDI input and respond in gaps"""
        if not self.midi_in:
            configured_port = self.config['midi'].get('input_port')
            if not self.setup_midi_input(configured_port):
                print("Cannot start jamming mode without MIDI input.")
                print("Falling back to autonomous mode.")
                self.run_autonomous()
                return

        print(f"Jamming mode: listening for input (silence threshold: {self.silence_threshold}s)")
        print("Play something and the AI will respond in the gaps!\n")

        while self.running:
            if self._mode_switch:
                return
            if not self.playing:
                time.sleep(0.05)
                continue

            now = time.time()
            with self.input_lock:
                has_input = len(self.input_buffer) > 0
                time_since_input = now - self.last_input_time if self.last_input_time > 0 else 999

            if has_input and time_since_input > self.silence_threshold:
                # Human stopped playing - AI responds
                with self.input_lock:
                    context = list(self.input_buffer)
                    self.input_buffer.clear()

                print(f"\n--- AI responding (context: {len(context)} notes) ---")

                if self.use_ml:
                    # Use ML model with human notes as primer
                    primer = [{'pitch': n, 'velocity': 80} for n in context[-16:]]
                    notes = self.ml_server.generate(primer_notes=primer, steps=16)
                    if notes:
                        for note_data in notes:
                            if not self.running or self._mode_switch:
                                return
                            pitch = note_data.get('pitch', 60)
                            velocity = note_data.get('velocity', 80)
                            start = note_data.get('startTime', 0)
                            end = note_data.get('endTime', start + 0.25)
                            duration_ms = int((end - start) * 1000)
                            duration_ms = max(50, min(duration_ms, 4000))
                            self.send_note(pitch, velocity, duration_ms)
                            time.sleep(max(0.05, (end - start)))
                    else:
                        self._respond_algo(context)
                else:
                    self._respond_algo(context)

                print("--- AI done ---\n")
            else:
                time.sleep(0.05)

    def _respond_algo(self, context):
        """Generate an algorithmic response to human input"""
        self.algo_gen.update_context(context)
        response_length = min(len(context), 16)
        for _ in range(max(4, response_length)):
            if not self.running:
                break
            sd = self._step_duration()
            note = self.algo_gen.generate_step()
            if note:
                duration_ms = int(note['duration_steps'] * sd * 1000)
                self.send_note(note['pitch'], note['velocity'], duration_ms)
                time.sleep(sd * note['duration_steps'])
            else:
                time.sleep(sd)

    def run_installation(self):
        """Long-running generative mode with density/energy curves"""
        import math

        # Installation parameters
        section_length = 64  # steps per section
        current_step = 0
        energy = 0.5  # 0.0 to 1.0

        print("Installation mode: generative with energy curves")
        print("Energy will evolve over time.\n")

        next_step_time = time.perf_counter()

        while self.running:
            if self._mode_switch:
                return
            if not self.playing:
                time.sleep(0.05)
                next_step_time = time.perf_counter()
                continue

            now = time.perf_counter()
            if now >= next_step_time:
                sd = self._step_duration()

                # Energy: use manual override or auto-evolve
                if self._energy_override is not None:
                    energy = self._energy_override
                else:
                    energy = 0.5 + 0.4 * math.sin(current_step * 0.02)
                self.energy = energy
                self.algo_gen.energy = energy

                note = self.algo_gen.generate_step()
                if note:
                    duration_ms = int(note['duration_steps'] * sd * 1000)
                    self.send_note(note['pitch'], note['velocity'], duration_ms)

                    # Send energy level via OSC for visualization
                    self.osc_client.send_message('/midi_robots/energy', round(energy, 2))

                    steps = note['duration_steps']
                else:
                    steps = 1

                next_step_time += sd * steps
                current_step += steps

                # Section transitions
                if current_step % section_length == 0:
                    # Occasionally change scale
                    if random.random() < 0.3:
                        new_scale = random.choice(list(SCALES.keys()))
                        self.algo_gen.scale_name = new_scale
                        self.algo_gen.pitches = []
                        intervals = SCALES[new_scale]
                        for oct in range(0, 128, 12):
                            for iv in intervals:
                                p = oct + self.algo_gen.root + iv
                                if self.algo_gen.octave_range[0] <= p <= self.algo_gen.octave_range[1]:
                                    self.algo_gen.pitches.append(p)
                        print(f"  [section] scale changed to {new_scale}")
            else:
                sleep_time = next_step_time - now - 0.001
                if sleep_time > 0:
                    time.sleep(sleep_time)

    # --- Utilities ---

    def cleanup(self):
        """Clean up all resources"""
        if self.osc_server:
            self.osc_server.shutdown()
        self.ml_server.stop()
        if self.midi_out:
            # Send all notes off
            for ch in range(16):
                self.midi_out.send(mido.Message('control_change', control=123, value=0, channel=ch))
            self.midi_out.close()
        if self.midi_in:
            self.midi_in.close()


def list_midi_ports():
    """List all available MIDI ports"""
    print("\nMIDI Input Ports:")
    print("=" * 50)
    inputs = mido.get_input_names()
    if inputs:
        for i, p in enumerate(inputs):
            print(f"  {i}: {p}")
    else:
        print("  (none found)")

    print("\nMIDI Output Ports:")
    print("=" * 50)
    outputs = mido.get_output_names()
    if outputs:
        for i, p in enumerate(outputs):
            print(f"  {i}: {p}")
    else:
        print("  (none found)")
    print()


def interactive_setup(config):
    """Interactive setup wizard"""
    while True:
        print("\n" + "=" * 60)
        print("MIDI Robots - Interactive Setup")
        print("=" * 60)

        # Mode selection
        print("\nSelect generation mode:")
        print("[1] Autonomous - continuous self-generating music")
        print("[2] Jamming - AI responds to your MIDI input")
        print("[3] Installation - generative with evolving energy")

        while True:
            choice = input("\nEnter choice (1-3): ").strip()
            if choice == "1":
                config['mode']['type'] = 'autonomous'
                break
            elif choice == "2":
                config['mode']['type'] = 'jamming'
                break
            elif choice == "3":
                config['mode']['type'] = 'installation'
                break
            else:
                print("Invalid choice. Please enter 1, 2, or 3.")

        # Tempo
        print(f"\nCurrent tempo: {config['mode'].get('tempo_bpm', 120)} BPM")
        tempo_input = input("Enter tempo BPM (or press Enter to keep current): ").strip()
        if tempo_input:
            try:
                config['mode']['tempo_bpm'] = int(tempo_input)
            except ValueError:
                print("Invalid tempo, keeping current value.")

        # Scale selection
        print("\nAvailable scales:")
        scale_list = list(SCALES.keys())
        for i, name in enumerate(scale_list):
            print(f"  [{i}] {name}")

        scale_input = input(f"\nSelect scale (0-{len(scale_list)-1}, or Enter for pentatonic_minor): ").strip()
        if scale_input:
            try:
                idx = int(scale_input)
                if 0 <= idx < len(scale_list):
                    config['mode']['scale'] = scale_list[idx]
            except ValueError:
                pass

        # Summary
        print("\n" + "=" * 60)
        print("Configuration Summary:")
        print("=" * 60)
        print(f"Mode: {config['mode']['type']}")
        print(f"Tempo: {config['mode'].get('tempo_bpm', 120)} BPM")
        print(f"Scale: {config['mode'].get('scale', 'pentatonic_minor')}")
        print(f"OSC: {config['osc']['host']}:{config['osc']['port']}")
        print(f"MIDI Output: {config['midi'].get('virtual_port_name', 'MIDI_robots')} (virtual)")
        print("=" * 60)

        confirm = input("\nProceed with this configuration? (y/n): ").strip().lower()
        if confirm == 'y':
            return config
        else:
            print("\nRestarting setup...\n")


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(
        description='MIDI Robots - ML Music Generation System'
    )
    parser.add_argument(
        '-c', '--config',
        default='config.json',
        help='Path to configuration file (default: config.json)'
    )
    parser.add_argument(
        '--mode',
        choices=['autonomous', 'jamming', 'installation'],
        help='Override generation mode from config'
    )
    parser.add_argument(
        '--model',
        choices=['melody_rnn', 'drums_rnn', 'improv_rnn', 'performance_rnn'],
        help='Override ML model from config'
    )
    parser.add_argument(
        '--tempo',
        type=int,
        help='Override tempo (BPM) from config'
    )
    parser.add_argument(
        '--list-midi-ports',
        action='store_true',
        help='List available MIDI ports and exit'
    )
    parser.add_argument(
        '--test-osc',
        action='store_true',
        help='Send test OSC messages and exit'
    )
    parser.add_argument(
        '--test-midi',
        action='store_true',
        help='Send test MIDI notes and exit'
    )
    parser.add_argument(
        '--no-ml',
        action='store_true',
        help='Skip ML server, use algorithmic generator only'
    )
    parser.add_argument(
        '-i', '--interactive',
        action='store_true',
        help='Interactive setup mode'
    )

    args = parser.parse_args()

    # List MIDI ports
    if args.list_midi_ports:
        list_midi_ports()
        return

    # Load config
    try:
        with open(args.config, 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        print(f"Error: Config file '{args.config}' not found.")
        sys.exit(1)

    # Test OSC
    if args.test_osc:
        client = udp_client.SimpleUDPClient(
            config['osc']['host'],
            config['osc']['port']
        )
        note_addr = config['osc'].get('note_address', '/midi_robots/note')
        transport_addr = config['osc'].get('transport_address', '/midi_robots/transport')

        print(f"Sending test messages to {config['osc']['host']}:{config['osc']['port']}")
        client.send_message(transport_addr, 1)
        print(f"  Sent to {transport_addr}: 1")
        client.send_message(note_addr, [60, 100, 500])
        print(f"  Sent to {note_addr}: [60, 100, 500]")
        time.sleep(0.5)
        client.send_message(note_addr, [64, 90, 500])
        print(f"  Sent to {note_addr}: [64, 90, 500]")
        time.sleep(0.5)
        client.send_message(note_addr, [67, 80, 500])
        print(f"  Sent to {note_addr}: [67, 80, 500]")
        time.sleep(0.5)
        client.send_message(transport_addr, 0)
        print(f"  Sent to {transport_addr}: 0")
        print("Test messages sent!")
        return

    # Test MIDI
    if args.test_midi:
        virtual_name = config['midi'].get('virtual_port_name', 'MIDI_robots')
        try:
            out = mido.open_output(virtual_name, virtual=True)
            print(f"Opened virtual MIDI port: {virtual_name}")
            print("Sending test notes (C major chord)...")

            for pitch in [60, 64, 67]:
                out.send(mido.Message('note_on', note=pitch, velocity=100))
                name = NOTE_NAMES[pitch % 12]
                print(f"  Note on: {name} (MIDI {pitch})")

            time.sleep(1.0)

            for pitch in [60, 64, 67]:
                out.send(mido.Message('note_off', note=pitch, velocity=0))

            print("Test notes sent! (port stays open for 5s)")
            print("Check your DAW to see if 'MIDI_robots' appears as an input.")
            time.sleep(5.0)
            out.close()
        except Exception as e:
            print(f"Error: {e}")
        return

    # Interactive setup
    if args.interactive:
        config = interactive_setup(config)
        # Save updated config
        with open(args.config, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"\nConfiguration saved to {args.config}\n")

    # Apply CLI overrides
    if args.mode:
        config['mode']['type'] = args.mode
    if args.model:
        config['model']['name'] = args.model
    if args.tempo:
        config['mode']['tempo_bpm'] = args.tempo

    # Create and run the system
    system = MIDIRobots(args.config)

    # Print banner
    mode = config['mode']['type']
    tempo = config['mode'].get('tempo_bpm', 120)
    model = config['model'].get('name', 'melody_rnn')

    print(f"\n{'='*60}")
    print(f"MIDI Robots - ML Music Generation")
    print(f"{'='*60}")
    print(f"Mode: {mode}")
    print(f"Tempo: {tempo} BPM")
    print(f"Model: {model}")
    print(f"Temperature: {config['model'].get('temperature', 1.0)}")
    print(f"OSC Output: {config['osc']['host']}:{config['osc']['port']}")
    print(f"OSC Control: {config['osc']['host']}:{config['osc'].get('control_port', 7401)}")
    print(f"MIDI Output: {config['midi'].get('virtual_port_name', 'MIDI_robots')} (virtual)")
    print(f"\nPress Ctrl+C to stop")
    print(f"{'='*60}\n")

    # Setup MIDI output
    system.setup_midi_output()

    # Start ML server (unless --no-ml)
    if not args.no_ml:
        system.start_ml_server()
    else:
        print("ML server disabled. Using algorithmic generator.")

    # Run
    system.run()


if __name__ == '__main__':
    main()
