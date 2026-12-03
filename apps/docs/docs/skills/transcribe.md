---
sidebar_position: 1
title: transcribe
---

# transcribe

Audio or video to text, with timestamps. Writes plain text, Markdown, SRT, VTT and segment-timed JSON.

**Stage:** v1. **Runs on:** whisper.cpp with large-v3-turbo on a Mac, faster-whisper (int8) on CPU.

## Install

```sh
npx skills add rtorcato/sound-ai --skill transcribe
```

## Ask for it

```text
Transcribe voice-note.m4a to Markdown with timestamps.
```

## Run it yourself

```sh
python3 skills/transcribe/scripts/transcribe.py talk.m4a
python3 skills/transcribe/scripts/transcribe.py clip.mp4 --out-dir out --formats srt,json --language en
```

The engine is picked by platform: whisper.cpp on Apple silicon, faster-whisper elsewhere. Override with `--engine`. Model paths, licences and fetch commands are in `skills/transcribe/MODELS.md`. The script never downloads a whisper.cpp model for you.

## Outputs

- `.txt` and `.md` (title, date, duration, text)
- `.srt` and `.vtt` subtitles
- whisper.cpp `-oj` JSON, which video-ai's `video-voice retime` already reads

Speaker labels come later, because diarization needs gated model weights.

## Notes

- Everything runs locally. Transcripts of private recordings are never uploaded, and no hosted transcription is used unless you ask.
- The default models are MIT-licensed. Parakeet needs a credit line (CC-BY-4.0), and the skill prints it.
- Pairs with [`audio-cleanup`](./audio-cleanup.md): clean first, then transcribe.
