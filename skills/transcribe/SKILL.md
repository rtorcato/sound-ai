---
name: transcribe
description: Transcribe audio or video to text with timestamps, locally. Writes .txt, .md, .srt, .vtt and whisper.cpp -oj JSON. Uses whisper.cpp (large-v3-turbo) on Apple silicon and faster-whisper on CPU; Parakeet is opt-in. Use when asked to transcribe, caption, subtitle or get a transcript of a recording or video.
---

# transcribe

Runs `scripts/transcribe.py` (Python 3.10+ and ffmpeg). Video input has its audio extracted first. Nothing is uploaded.

```sh
python3 skills/transcribe/scripts/transcribe.py talk.m4a
python3 skills/transcribe/scripts/transcribe.py clip.mp4 --out-dir out --formats srt,json --language en
```

Writes `<name>.txt`, `.md` (title, date, duration, text), `.srt`, `.vtt` and `.json` next to the input, or into `--out-dir`. `--formats` picks a subset.

## Engines

| Engine | Picked when | Needs |
|---|---|---|
| `whisper-cpp` | Default on Apple silicon | `brew install whisper-cpp` and a ggml model, default `~/.cache/sound-ai/models/ggml-large-v3-turbo.bin` (or `--model`, or `WHISPER_MODEL`) |
| `faster-whisper` | Default elsewhere | `pip install faster-whisper`; int8, model `small` by default (`--model distil-large-v3.5` for more accuracy) |
| `parakeet` | Only with `--engine parakeet` | `pip install parakeet-mlx` |

`MODELS.md` has the fetch commands (pinned and hash-checked for whisper.cpp), licences, and a note that faster-whisper and Parakeet fetch unpinned weights. The script never downloads a whisper.cpp model itself; if it is missing it says so and points at `MODELS.md`.

## JSON shape

The `.json` is whisper.cpp `-oj` compatible: `transcription[]` with `timestamps`, `offsets` (`from`/`to` in ms) and `text` with a leading space. video-ai's `video-voice retime --transcript` reads it unchanged, so keep the shape exact.

## Rules

- Parakeet is opt-in only. When it is used, the script prints the CC-BY-4.0 credit line and adds it to the `.md`; repeat it in the reply
- Say which engine and model ran, and the language
- Transcripts of private recordings stay local; never send them to a hosted service unless the user names one
- No speaker labels yet (diarization is later)
- Clean noisy audio first with `audio-cleanup`
