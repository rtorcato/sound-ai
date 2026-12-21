---
sidebar_position: 3
title: audio-cleanup
---

# audio-cleanup

Turns a rough recording into one that is ready to publish: noise and dead air out, and the loudness target your platform expects. Mostly ffmpeg, so it is fast.

**Stage:** v1. **Runs on:** ffmpeg and RNNoise via `arnndn` (CPU). DeepFilterNet via mlx-audio is an opt-in on the M4.

## Install

```sh
npx skills add rtorcato/sound-ai --skill audio-cleanup
```

## Ask for it

```text
Clean up interview-raw.wav for the podcast. Keep the pause at 12:04.
```

The agent runs the chain below, measures the result and reports the numbers.

## What it does

1. **Measure.** LUFS, peak and noise floor.
2. **Denoise.** DeepFilterNet or `arnndn`.
3. **Trim.** Silence and fades.
4. **Loudness.** Two-pass `loudnorm`.
5. **Convert.** Sample rate and format.

Your original is never overwritten. Output goes next to it with a report of every step and its settings.

## Loudness targets

| Where it goes | Integrated | True peak |
|---|---|---|
| Podcasts | -16 LUFS | -1 dBTP |
| Web and video | -14 LUFS | -1 dBTP |

See [Loudness targets](../loudness-targets.md).

## Run it yourself

`scripts/clean.py` needs Python 3.10+ and ffmpeg, nothing else.

```sh
python3 skills/audio-cleanup/scripts/clean.py measure in.wav
python3 skills/audio-cleanup/scripts/clean.py loudness in.wav --out out.wav --preset podcast
python3 skills/audio-cleanup/scripts/clean.py denoise in.wav --out dn.wav
python3 skills/audio-cleanup/scripts/clean.py trim in.wav --out trimmed.wav --min-silence 1.5
python3 skills/audio-cleanup/scripts/clean.py convert in.wav --out out.mp3 --rate 44100
```

`denoise` downloads the RNNoise model `bd.rnnn` once to `~/.cache/sound-ai/`. The URL is pinned to a commit and the file is checked against a SHA-256 before use. The model repository's README states the model files are not creative work and not subject to copyright. The model is never committed.

## Options

| Say | Does |
|---|---|
| "light touch" | Denoise and loudness only |
| "for YouTube" | -14 LUFS target |
| "keep the pauses" | Skips silence trim |
| "just measure" | Report only, no changes |
