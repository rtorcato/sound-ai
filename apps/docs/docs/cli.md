---
sidebar_position: 3
title: The sound-ai command
---

# The `sound-ai` command

`sound-ai` is one command that lists and runs every skill script, and checks your machine before a job. It only forwards to the scripts in `skills/`, with their own arguments.

## It is optional

Every skill works on its own. Each `SKILL.md` runs from a copied folder with no CLI installed, so you never need this page to use a skill. Install the command if you want one place to see what exists and a way to check your setup.

## Install

You need Python 3.10 or newer. Install it from GitHub with [uv](https://docs.astral.sh/uv/):

```sh
uv tool install git+https://github.com/rtorcato/sound-ai
```

or with pipx:

```sh
pipx install git+https://github.com/rtorcato/sound-ai
```

From a checkout of the repo, `uv tool install .` does the same.

The command runs the scripts with its own Python. An engine that is a Python package must be installed into that Python. For example, to add the faster-whisper engine:

```sh
uv tool install --with faster-whisper git+https://github.com/rtorcato/sound-ai
```

Kokoro can live in another environment. Point `SOUND_AI_PYTHON` at that Python.

## `--help` and the command map

```sh
sound-ai --help
```

prints every subcommand, grouped by skill. `sound-ai` with no arguments, or `help`, prints the same. Each subcommand hands everything after it to one script, unchanged, so run a subcommand with `--help` to see that script's own usage.

| Command | Skill | What it does |
| --- | --- | --- |
| `sound-ai voice` | [`voice`](./skills/voice.md) | Text to speech (`--text` or `--text-file`, with `--out`). Also `compare` and `review`. |
| `sound-ai transcribe` | [`transcribe`](./skills/transcribe.md) | Speech to text: `.txt`, `.md`, `.srt`, `.vtt` and `.json`. |
| `sound-ai clean` | [`audio-cleanup`](./skills/audio-cleanup.md) | `measure`, `loudness`, `denoise`, `trim`, `fade` and `convert`. |
| `sound-ai ui-sounds` | [`ui-sounds`](./skills/ui-sounds.md) | Procedural interface sounds: `generate`, `check`, `review` and `list`. |
| `sound-ai doctor` | none | Checks your setup. See below. |

Examples:

```sh
sound-ai transcribe interview.m4a
sound-ai clean loudness take.wav --out take-loud.wav
sound-ai voice --text "Hello there." --out hello.wav
sound-ai ui-sounds generate --out sounds/
```

An unknown command prints the help to stderr and exits with code 2. Pressing Ctrl+C exits with 130.

## `sound-ai doctor`

```sh
sound-ai doctor
```

checks what the scripts need up front, instead of halfway through a job. It prints one line per check, and under each one that is not ok, a `fix:` line.

| Check | Required | What it looks for |
| --- | --- | --- |
| `python` | yes | Python 3.10 or newer. |
| `ffmpeg` | yes | Both `ffmpeg` and `ffprobe` on your `PATH`. |
| `whisper` | yes | The engine `transcribe` uses by default on your machine: whisper.cpp with a model, or faster-whisper importable. |
| `parakeet` | no | `parakeet-mlx` on your `PATH`. |
| `kokoro` | no | The Kokoro voice engine. |
| `say` | no | macOS `say`. |
| `piper` | no | `piper` on your `PATH` (or `PIPER_BIN`) and at least one voice. |

### Reading the output

Each line starts with a status:

- `ok`: the check passed.
- `MISSING`: a required piece is missing. Do the `fix:` line below it. These make `doctor` exit with code 1, and the last line says how many are missing.
- `not set up`: an optional engine you have not installed. It never fails `doctor`. Set it up only if you want that engine.

When everything required is present, the last line is `all good` and the exit code is 0.

A failure's `fix:` line names the command or step. For example, a missing ffmpeg says `brew install ffmpeg` on macOS or `apt-get install ffmpeg` on Debian and Ubuntu. If a `whisper` failure says faster-whisper is not importable, it is missing from the Python the command runs in. Reinstall with `--with faster-whisper` as shown above.
