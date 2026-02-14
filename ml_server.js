#!/usr/bin/env node
/**
 * MIDI Robots - ML Inference Server
 * Headless Node.js process using Magenta.js for music generation
 * Communicates with Python orchestrator via stdin/stdout JSON
 */

const readline = require('readline');

// Model checkpoint URLs (hosted by Google)
const CHECKPOINTS = {
  melody_rnn: 'https://storage.googleapis.com/magentadata/js/checkpoints/music_rnn/melody_rnn',
  drums_rnn: 'https://storage.googleapis.com/magentadata/js/checkpoints/music_rnn/drum_kit_rnn',
  improv_rnn: 'https://storage.googleapis.com/magentadata/js/checkpoints/music_rnn/chord_pitches_improv',
};

let model = null;
let modelName = null;
let temperature = 1.0;
let mm = null;

// Send a JSON response to Python (stdout)
function respond(data) {
  process.stdout.write(JSON.stringify(data) + '\n');
}

// Log to stderr (doesn't interfere with JSON protocol)
function log(msg) {
  process.stderr.write(`[ml_server] ${msg}\n`);
}

// Load Magenta.js modules
async function loadMagenta() {
  try {
    mm = require('@magenta/music/node/music_rnn');
    log('Magenta.js loaded');
    return true;
  } catch (e) {
    log(`Failed to load @magenta/music: ${e.message}`);
    log('Run: npm install');
    return false;
  }
}

// Create a primer NoteSequence from pitch data
function createPrimerSequence(primerNotes, stepsPerQuarter = 4) {
  if (!primerNotes || primerNotes.length === 0) {
    // Default primer: single middle C
    primerNotes = [{ pitch: 60, velocity: 80 }];
  }

  const stepDuration = 0.5; // seconds per step at 120 BPM, 4 steps/quarter
  const notes = primerNotes.map((n, i) => ({
    pitch: n.pitch || 60,
    velocity: n.velocity || 80,
    startTime: i * stepDuration,
    endTime: (i + 1) * stepDuration,
    instrument: 0,
    program: 0,
    isDrum: false,
  }));

  const totalTime = notes.length * stepDuration;

  return {
    ticksPerQuarter: 220,
    totalTime: totalTime,
    timeSignatures: [{ time: 0, numerator: 4, denominator: 4 }],
    tempos: [{ time: 0, qpm: 120 }],
    notes: notes,
  };
}

// Handle incoming commands from Python
async function handleCommand(cmd) {
  switch (cmd.action) {
    case 'load_model': {
      const name = cmd.model || 'melody_rnn';
      const checkpoint = CHECKPOINTS[name];

      if (!checkpoint) {
        respond({ status: 'error', message: `Unknown model: ${name}` });
        return;
      }

      if (!mm) {
        const loaded = await loadMagenta();
        if (!loaded) {
          respond({ status: 'error', message: 'Failed to load Magenta.js' });
          return;
        }
      }

      log(`Loading model: ${name} from ${checkpoint}`);

      try {
        if (model) {
          model.dispose();
        }

        model = new mm.MusicRNN(checkpoint);
        await model.initialize();
        modelName = name;
        temperature = cmd.temperature || 1.0;

        log(`Model ${name} loaded and ready`);
        respond({ status: 'ready', model: name });
      } catch (e) {
        log(`Error loading model: ${e.message}`);
        respond({ status: 'error', message: e.message });
      }
      break;
    }

    case 'generate': {
      if (!model) {
        respond({ status: 'error', message: 'No model loaded' });
        return;
      }

      const steps = cmd.steps || 32;
      const temp = cmd.temperature || temperature;
      const primerNotes = cmd.primer || null;

      try {
        // Build a quantized primer sequence
        const core = require('@magenta/music/node/core');
        const primerSeq = createPrimerSequence(primerNotes);
        const quantizedSeq = core.sequences.quantizeNoteSequence(primerSeq, 4);

        log(`Generating ${steps} steps at temperature ${temp}...`);

        // For improv_rnn, we can pass chord progressions
        let chords = undefined;
        if (modelName === 'improv_rnn' && cmd.chords) {
          chords = cmd.chords; // e.g., ["C", "G", "Am", "F"]
        }

        const result = await model.continueSequence(
          quantizedSeq,
          steps,
          temp,
          chords
        );

        // Extract notes from the generated sequence
        const notes = (result.notes || []).map((n) => ({
          pitch: n.pitch,
          velocity: n.velocity || 80,
          startTime: n.startTime || 0,
          endTime: n.endTime || 0,
          quantizedStartStep: n.quantizedStartStep,
          quantizedEndStep: n.quantizedEndStep,
        }));

        log(`Generated ${notes.length} notes`);
        respond({ status: 'ok', notes: notes });
      } catch (e) {
        log(`Generation error: ${e.message}`);
        respond({ status: 'error', message: e.message });
      }
      break;
    }

    case 'set_temperature': {
      temperature = cmd.temperature || 1.0;
      log(`Temperature set to ${temperature}`);
      respond({ status: 'ok', temperature: temperature });
      break;
    }

    case 'quit': {
      log('Shutting down');
      if (model) {
        model.dispose();
      }
      respond({ status: 'ok', message: 'goodbye' });
      process.exit(0);
      break;
    }

    default:
      respond({ status: 'error', message: `Unknown action: ${cmd.action}` });
  }
}

// Main: read JSON commands from stdin line by line
async function main() {
  log('ML inference server starting...');

  const rl = readline.createInterface({
    input: process.stdin,
    output: process.stdout,
    terminal: false,
  });

  rl.on('line', async (line) => {
    const trimmed = line.trim();
    if (!trimmed) return;

    try {
      const cmd = JSON.parse(trimmed);
      await handleCommand(cmd);
    } catch (e) {
      respond({ status: 'error', message: `Invalid JSON: ${e.message}` });
    }
  });

  rl.on('close', () => {
    log('stdin closed, shutting down');
    if (model) {
      model.dispose();
    }
    process.exit(0);
  });
}

main();
