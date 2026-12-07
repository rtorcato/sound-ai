---
sidebar_position: 2
title: voice
---

# voice

Text, or a script file, to speech. One CLI over several local engines, writing wav, aiff or mp3.

**Stage:** v1. **Engines:** Kokoro-82M (default), macOS `say` (zero-install fallback), Piper (run as a separate process), or any command you supply.

## Install

```sh
npx skills add rtorcato/sound-ai --skill voice
```

## Ask for it

```text
Narrate script.md in a calm British voice and save it as narration.wav.
```

The agent strips the Markdown, picks a voice, writes the file, and tells you the engine, the voice and its licence. Every voice is synthetic, and the reply says so.

## Engines

| `--engine` | Notes | Licence |
|---|---|---|
| `auto` | The default. Kokoro if it is installed, otherwise `say` | as below |
| `kokoro` | Kokoro-82M. mlx-audio on Apple silicon, kokoro-onnx on CPU | Apache-2.0 |
| `say` | Always there on a Mac | Apple system voice |
| `piper` | Called as a subprocess, never bundled or imported | Piper is GPL-3.0; each voice has its own licence, printed from its `MODEL_CARD` |
| `cmd` | Your own command: `--engine-cmd "tool {text_file} {out}"` | Whatever your command uses |

Hosted engines run only through `cmd`, only when you name one, with keys from the environment or Keychain. Voice cloning, ZONOS3 Voice Studio and hosted ElevenLabs are separate, later work.

## Set up Kokoro

`voice.py` itself needs only Python 3 and ffmpeg. Kokoro runs in whichever Python has it installed: set `SOUND_AI_PYTHON` to that interpreter if it lives in its own venv.

**Apple silicon (mlx-audio):**

```sh
uv venv ~/.venvs/kokoro -p 3.12
VIRTUAL_ENV=~/.venvs/kokoro uv pip install mlx-audio 'misaki[en]' \
  'en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl'
export SOUND_AI_PYTHON=~/.venvs/kokoro/bin/python
```

The spaCy model is listed because misaki otherwise tries to download it at run time, which fails inside a `uv` venv. The Kokoro weights (`mlx-community/Kokoro-82M-bf16`) download to the Hugging Face cache on first use.

**CPU (kokoro-onnx):** `pip install kokoro-onnx`, then put `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the [kokoro-onnx releases](https://github.com/thewh1teagle/kokoro-onnx/releases) in `~/.cache/sound-ai/models/kokoro/`, or point `KOKORO_ONNX_MODEL` and `KOKORO_ONNX_VOICES` at them.

## Run it yourself

```sh
S=skills/voice/scripts/voice.py
python3 $S --text-file script.txt --out narration.wav
python3 $S --text "Welcome back." --out hello.mp3 --voice bm_george --speed 1.1
python3 $S --engine say --voice Samantha --text-file script.txt --out take.aiff
python3 $S --engine piper --voice en_US-lessac-medium --text-file script.txt --out take.wav
python3 $S --engine kokoro --list-voices
```

stdout is a JSON summary:

```json
{
  "out": "narration.wav",
  "engine": "kokoro",
  "voice": "af_heart",
  "backend": "mlx",
  "licence": "Apache-2.0 (Kokoro-82M weights)",
  "synthetic": true
}
```

Errors go to stderr with exit code 1, and a failed run leaves no output file.

| Flag | Does |
|---|---|
| `--text` / `--text-file F` | What to say. `--text-file -` reads stdin |
| `--out PATH` | `.wav`, `.aiff` or `.mp3`, by extension |
| `--voice V` | Kokoro voice id (default `af_heart`; the first letter is the language), a `say` voice, or a Piper voice name or `.onnx` path |
| `--speed X` | 1.0 is normal |
| `--backend` | Kokoro backend: `auto`, `mlx` or `onnx` |
| `--list-voices` | The engine's voices, with licences, as JSON |

Piper voices live in `~/.cache/sound-ai/piper/` (or `PIPER_VOICES`), one `.onnx` per voice with its `.onnx.json` and `MODEL_CARD`.

## Compare voices

`compare` speaks one line in several voices into a folder, then writes an offline review page next to the takes:

```sh
S=skills/voice/scripts/voice.py
python3 $S compare --text "Your export is ready." --voices say:Daniel,say:Samantha,kokoro:af_heart --out-dir out/voice --open
python3 $S review out/voice --open   # rebuild the page after adding or replacing takes
```

Each take is `DIR/<engine>-<voice>.wav`, and `DIR/voices.json` records the line, engine, voice and licence. `review.html` is one static file that works opened from disk, with no server or network; audio is linked by relative path, never embedded. Every row is tagged SYNTHETIC. You play each take, pick one voice, add notes, A/B two takes, and copy back one instruction that names the voice, its engine and licence, and says to label it as synthetic wherever it is published. Picks and notes stay in the browser's localStorage. Audio in the folder that `compare` did not write is listed with its licence as unknown.

## For video-ai

`voice` takes `--text-file` and `--out`, writes wav, aiff or mp3, and exits non-zero on failure, so it plugs into video-ai's `video-voice` engine slot with no change to video-ai:

```sh
python3 voice.py narrate beats.json voice/ --engine cmd \
  --engine-cmd "python3 /path/to/sound-ai/skills/voice/scripts/voice.py --engine kokoro --text-file {text_file} --out {out}"
```

See [Narrating a video-ai video](../guides/narrate-video.md).

## Rules

- Every voice is labelled as synthetic in the reply.
- Voice cloning only with the speaker's consent, and never of a public figure.
- Model weights and generated audio are never committed.
