---
name: voice
description: Turn text or a script file into speech with a local voice. Kokoro-82M by default, macOS say as the zero-install fallback, Piper as a separate process, or any command you supply. Writes wav, aiff or mp3. Use when asked to narrate, read aloud, voice a script, make a voiceover, or generate speech for a video-ai video.
---

# voice

Runs `scripts/voice.py` (Python 3.10+ and ffmpeg; the script itself needs no pip packages). Every voice is synthetic, and the reply must say so.

```sh
S=skills/voice/scripts/voice.py
python3 $S --text-file script.txt --out narration.wav
python3 $S --text "Welcome back." --out hello.mp3 --voice bm_george
python3 $S --engine kokoro --list-voices
```

stdout is a JSON summary: `out`, `engine`, `voice`, `licence`, `synthetic: true`. Errors go to stderr with exit code 1.

## Engines

| `--engine` | Runs | Licence |
|---|---|---|
| `auto` (default) | Kokoro if installed, else `say` | as below |
| `kokoro` | Kokoro-82M. `--backend mlx` (Apple silicon, mlx-audio) or `onnx` (CPU, kokoro-onnx) | Apache-2.0 |
| `say` | macOS `say`, always there on a Mac | Apple system voice |
| `piper` | `piper` as a subprocess only, never imported or bundled | engine GPL-3.0; each voice has its own licence |
| `cmd` | `--engine-cmd "tool {text_file} {out}"` | whatever your command uses |

Kokoro runs in the Python named by `SOUND_AI_PYTHON` (default: the current one), so it can live in its own venv. Setup on the M4: `pip install mlx-audio 'misaki[en]'` and spaCy's `en_core_web_sm`; the model downloads to the Hugging Face cache on first use. On CPU: `pip install kokoro-onnx` and put `kokoro-v1.0.onnx` and `voices-v1.0.bin` in `~/.cache/sound-ai/models/kokoro/` (or set `KOKORO_ONNX_MODEL`, `KOKORO_ONNX_VOICES`). If none of that is installed, say so and offer `say`; never install it without asking.

Piper voices are `.onnx` files under `~/.cache/sound-ai/piper/` (or `PIPER_VOICES`); pass `--voice NAME` or a path. The licence comes from the voice's `MODEL_CARD`. If it says "unknown", tell the user to check it before publishing.

## Options

| Flag | Does |
|---|---|
| `--text` / `--text-file F` | What to say. `--text-file -` reads stdin |
| `--out PATH` | `.wav`, `.aiff` or `.mp3`. Written atomically; nothing is left on failure |
| `--voice V` | Kokoro voice id (`af_heart` default; first letter is the language), `say` voice name, or Piper voice |
| `--speed X` | 1.0 is normal |
| `--list-voices` | JSON list for the chosen engine, with each voice's licence |

## Compare voices

`compare` speaks one line in several voices into a folder, then writes an offline review page next to the takes:

```sh
S=skills/voice/scripts/voice.py
python3 $S compare --text "Your export is ready." --voices say:Daniel,say:Samantha,kokoro:af_heart --out-dir out/voice --open
python3 $S review out/voice --open   # rebuild the page after adding or replacing takes
```

Each take is `DIR/<engine>-<voice>.wav`, and `DIR/voices.json` records the line, engine, voice and licence. `review.html` is one static file that works opened from disk, with no server or network; audio is linked by relative path, never embedded. Every row is tagged SYNTHETIC. You play each take, pick one voice, add notes, A/B two takes, and copy back one instruction that names the voice, its engine and licence, and says to label it as synthetic wherever it is published. Picks and notes stay in the browser's localStorage. Audio in the folder that `compare` did not write is listed with its licence as unknown.

## video-ai

The `--text-file F --out PATH` contract fits video-ai's `video-voice` engine slot as it is:

```sh
python3 voice.py narrate beats.json voice/ --engine cmd \
  --engine-cmd "python3 /path/to/skills/voice/scripts/voice.py --engine kokoro --text-file {text_file} --out {out}"
```

video-ai owns beats, timing and the final mix. Don't run audio-cleanup's loudness on narration headed there.

## Rules

- Strip Markdown before speaking a script: headings, link URLs and emphasis marks read badly
- The reply names the engine, the voice and its licence, and says the voice is synthetic
- Local first. A hosted engine (ElevenLabs and so on) runs only through `cmd`, when the user names it, with the key from the env or Keychain
- No voice cloning in this skill. Cloning needs the speaker's consent and is never of a public figure
- Never commit model weights or generated audio, and never commit a review folder
