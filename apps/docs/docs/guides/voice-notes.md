---
sidebar_position: 2
title: Voice notes to Markdown
---

# Voice notes to Markdown

Drop a voice memo in, get clean notes with timestamps out. Everything runs on your machine and nothing is uploaded.

:::caution Planned
No sound-ai skill has shipped yet. This page describes the planned behaviour, taken from the [scope spike](https://github.com/rtorcato/sound-ai/issues/6). Nothing here has been run or benchmarked.
:::

**Skills used:** [`audio-cleanup`](../skills/audio-cleanup.md), [`transcribe`](../skills/transcribe.md)

## 1. Get the file

Copy the memo into a folder, for example `notes/`. A watch-folder job that does this for you is a later idea, not part of v1.

## 2. Clean it

```text
Clean voice-note.m4a, light touch.
```

## 3. Transcribe to Markdown

```text
Transcribe clean/voice-note.wav to Markdown with timestamps.
```

You get a `.md` file with the title, date, duration and text, plus an SRT if you want it.

## Checklist

- [ ] The transcript stayed local
- [ ] Names and numbers checked against the audio
