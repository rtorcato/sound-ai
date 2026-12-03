---
sidebar_position: 1
title: Cleaning up a podcast episode
---

# Cleaning up a podcast episode

Two people, two mics, two rooms. By the end you have one mastered episode at -16 LUFS and a transcript.

:::caution Planned
No sound-ai skill has shipped yet. This page describes the planned behaviour, taken from the [scope spike](https://github.com/rtorcato/sound-ai/issues/6). Nothing here has been run or benchmarked.
:::

**Skills used:** [`audio-cleanup`](../skills/audio-cleanup.md), [`transcribe`](../skills/transcribe.md)

## 1. Gather the takes

Put each speaker's track in one folder. WAV or FLAC is best. MP3 works but cleans less well.

## 2. Clean each track

```text
Clean host.wav and guest.wav for a podcast. The guest's fan is loud.
```

`audio-cleanup` runs per track, so the guest gets heavier denoise and the host does not. Listen to the first minute of each cleaned file. Heavy denoise can make voices sound underwater, so ask for a "light touch" if so.

## 3. Mix and level to -16 LUFS

```sh
ffmpeg -i clean/host.wav -i clean/guest.wav -filter_complex amix=inputs=2 -af loudnorm=I=-16:TP=-1:LRA=11 episode.wav
```

## 4. Transcribe

`transcribe` writes `episode.srt` and `episode.md`.

## 5. Export

`audio-cleanup` converts to a 128 kbps MP3 and keeps the WAV master.

## Checklist

- [ ] Each track cleaned, first minute listened to
- [ ] Episode at -16 LUFS, true peak under -1 dBTP
- [ ] Transcript matches what was said
- [ ] Originals kept next to the outputs
