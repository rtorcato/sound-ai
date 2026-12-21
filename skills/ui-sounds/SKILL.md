---
name: ui-sounds
description: Generate short interface sounds (tap, toggle, success, error, notify) for an app or site, with no model and no samples. Writes a small set as WAV, OGG and MP3, and checks duration, peak level and file size. Use when asked for UI sounds, button clicks, notification chimes, success or error sounds, or an app sound set.
---

# ui-sounds

Runs `scripts/ui_sounds.py` (Python 3.10+ standard library, plus ffmpeg for OGG and MP3). Every sound is built from sine tones and a short noise burst under an envelope, so there is no model, no sample and no licence risk. Output is deterministic: the same options write the same samples.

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
| `review DIR [--open]` | Writes `DIR/review.html` to compare the `DIR/<style>/` sets by ear. See Review page |
| `list` | The five sounds and their duration limits |

## Review page

To choose between styles by ear, generate each style into its own folder under one run folder, then build the page:

```sh
for st in soft crisp; do python3 $S generate --out out/sounds/$st --style $st; done
python3 $S review out/sounds --open
```

`review DIR` writes `DIR/review.html`: a sound × style grid with each file's length, peak, size per format and `check` result. It is one static file that works opened from disk, with no server or network. Audio is linked by relative path, never embedded. In the page you play each sound (wav, ogg or mp3), pick one style per sound, add notes, A/B two cells, and copy one instruction back, such as `use style=soft for tap and toggle; error (soft): 3 dB quieter`. Picks and notes stay in the browser's localStorage, so rebuilding the page keeps them.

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
- After a review, follow the copied instruction, then rebuild the page with `review DIR`
- Everything is local. Nothing is uploaded
