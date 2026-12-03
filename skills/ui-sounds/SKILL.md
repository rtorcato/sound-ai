---
name: ui-sounds
description: Generate short interface sounds (tap, toggle, success, error, notify) for an app or site, with no model and no samples. Writes a small set as WAV, OGG and MP3, and checks duration, peak level and file size. Use when asked for UI sounds, button clicks, notification chimes, success or error sounds, or an app sound set.
---

# ui-sounds

Runs `scripts/ui_sounds.py` (Python 3 standard library, plus ffmpeg for OGG and MP3). Every sound is built from sine tones and a short noise burst under an envelope, so there is no model, no sample and no licence risk. Output is deterministic: the same options write the same samples.

```sh
S=skills/ui-sounds/scripts/ui_sounds.py
python3 $S generate --out sounds/ --style soft
python3 $S check sounds/
```

## Commands

| Command | Does |
|---|---|
| `generate --out DIR [--sounds a,b] [--formats wav,ogg,mp3] [--style soft\|crisp] [--peak-db -3]` | Writes `DIR/<sound>.<format>`, mono, 44.1 kHz. Prints a JSON list of files and sizes |
| `check DIR` | Measures every known sound in `DIR` against the limits below. Prints JSON, exits 1 on a problem |
| `list` | The five sounds and their duration limits |

## The sounds

| Sound | Shape | Limit |
|---|---|---|
| `tap` | One short, soft click-tone | 150 ms |
| `toggle` | Two quick tones rising | 250 ms |
| `success` | Three tones rising (C6, E6, G6) | 600 ms |
| `error` | Two low tones falling, duller edge | 600 ms |
| `notify` | One bell tone with a long tail | 1 s |

`soft` is the default. `crisp` is brighter and a little shorter, with a faint click on `tap`.

## Limits `check` enforces

- Duration per sound, as in the table
- Peak at or below -1 dBFS. `generate` writes -3 dBFS by default, and `--peak-db` accepts -24 to -1
- Size: WAV 100 KB, OGG and MP3 20 KB each

## Guidance, and what it does not say

Apple's Human Interface Guidelines and Material give principles, not numbers, for UI sound:

- Never make sound the only cue. Pair it with a visual or haptic change, because people silence their devices or use VoiceOver ([Apple HIG, Feedback](https://developer.apple.com/design/human-interface-guidelines/feedback))
- Respect the silent switch and let people turn nonessential sounds off ([Apple HIG, Playing audio](https://developer.apple.com/design/human-interface-guidelines/playing-audio))
- Tie each sound to a specific element and give it weight to match the interaction's importance ([Material, Applying sound to UI](https://m2.material.io/design/sound/applying-sound-to-ui.html))
- Silence is part of the design: not every action needs a sound ([Material, About sound](https://m2.material.io/design/sound/about-sound.html))

The duration, peak and size limits above are this skill's own defaults, not figures from either guideline. Say so if the user asks where the numbers come from.

## Rules

- Offer the five sounds and the style; do not add sounds unasked. Suggest `tap` and `toggle` only for controls where a sound earns its place
- Remind the user to ship a way to turn sounds off, and to keep the visual cue
- Output stays out of git unless the user asks: generated audio never goes in this repo. Write to a path in the user's own project
- Everything is local. Nothing is uploaded
