---
name: audio-cleanup
description: Clean up a rough audio recording for publishing. Measure loudness, normalise to a podcast (-16 LUFS) or web (-14 LUFS) target, denoise with RNNoise, trim silence, fade, and convert sample rate or format. Use when asked to clean up, normalise, level, denoise or trim audio, or to check LUFS.
---

# audio-cleanup

Runs `scripts/clean.py` (Python 3.10+ and ffmpeg, no pip packages). The original is never overwritten: `--out` must be a different file.

## Chain

Run in this order unless the user asks otherwise, feeding each output to the next step:

1. `measure`: report the starting numbers
2. `denoise`
3. `trim`
4. `loudness`
5. `convert`
6. `measure` again, and report before and after

```sh
S=skills/audio-cleanup/scripts/clean.py
python3 $S measure in.wav
python3 $S denoise in.wav --out 1-dn.wav
python3 $S trim 1-dn.wav --out 2-trim.wav --min-silence 1.5
python3 $S loudness 2-trim.wav --out 3-loud.wav --preset podcast
python3 $S convert 3-loud.wav --out final.mp3 --rate 44100
```

## Commands

| Command | Does |
|---|---|
| `measure IN` | JSON: integrated LUFS, true peak, LRA, duration, sample rate, channels |
| `loudness IN --out OUT [--preset web\|podcast] [--target LUFS]` | Two-pass EBU R128 `loudnorm` with `linear=true`. `web` is -14 LUFS, `podcast` is -16 LUFS, true peak -1 dBTP |
| `denoise IN --out OUT [--model F.rnnn] [--mix 0..1]` | RNNoise through ffmpeg `arnndn` |
| `trim IN --out OUT [--threshold-db -50] [--min-silence S] [--keep 0.2]` | Cuts leading and trailing silence. `--min-silence` also cuts inner gaps longer than S seconds |
| `fade IN --out OUT [--in S] [--out-seconds S]` | Fade in and/or out |
| `convert IN --out OUT [--rate HZ] [--channels N]` | Resample, remix, change format by the output extension |

## Rules

- "Keep the pauses" means skip `trim`. "Just measure" means `measure` only. "Light touch" means denoise and loudness only
- Denoise fetches the RNNoise model `bd.rnnn` once to `~/.cache/sound-ai/` on first use, pinned to a commit and checked against a SHA-256. The model repo's README says the model files are not creative work and not subject to copyright. Never commit it
- Optional on the M4: DeepFilterNet via mlx-audio. It is opt-in, so only use it when the user asks, and say it needs a model download
- Report every step with its settings, and the before and after LUFS and true peak
- Everything is local. Audio never leaves the machine
