---
sidebar_position: 1
title: transcribe
---

# transcribe

Audio or video to text, with timestamps. Writes plain text, SRT, VTT and word-timed JSON.

**Stage:** v1, planned. **Runs on:** whisper.cpp with large-v3-turbo on a Mac, faster-whisper (int8) on CPU.

:::caution Planned
No sound-ai skill has shipped yet. This page describes the planned behaviour, taken from the [scope spike](https://github.com/rtorcato/sound-ai/issues/6). Nothing here has been run or benchmarked.
:::

## Install

```sh
npx skills add rtorcato/sound-ai --skill transcribe
```

## Ask for it

```text
Transcribe voice-note.m4a to Markdown with timestamps.
```

## Outputs

- `.txt` and `.md` (title, date, duration, text)
- `.srt` and `.vtt` subtitles
- whisper.cpp `-oj` JSON, which video-ai's `video-voice retime` already reads

Speaker labels come later, because diarization needs gated model weights.

## Notes

- Everything runs locally. Transcripts of private recordings are never uploaded, and no hosted transcription is used unless you ask.
- The default models are MIT-licensed. Parakeet needs a credit line (CC-BY-4.0), and the skill prints it.
- Pairs with [`audio-cleanup`](./audio-cleanup.md): clean first, then transcribe.
