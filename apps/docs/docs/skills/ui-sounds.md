---
sidebar_position: 4
title: ui-sounds
---

# ui-sounds

Short interface sounds for apps: tap, toggle, success, error and notify. Built from tones and noise envelopes, so there is no model, no sample and no licence risk.

**Stage:** v1, with an offline review page. **Runs on:** Python 3 (standard library only) and ffmpeg for OGG and MP3.

## Install

```sh
npx skills add rtorcato/sound-ai --skill ui-sounds
```

## Ask for it

```text
Make a UI sound set for the app: tap, toggle, success, error, notify. Short and soft.
```

## Use it directly

```sh
S=skills/ui-sounds/scripts/ui_sounds.py
python3 $S generate --out sounds/ --style soft
python3 $S check sounds/
```

| Command | Does |
|---|---|
| `generate --out DIR [--sounds a,b] [--formats wav,ogg,mp3] [--style soft\|crisp] [--peak-db -3]` | Writes `DIR/<sound>.<format>`, mono, 44.1 kHz, and prints the files and sizes as JSON |
| `check DIR` | Measures each sound against the limits below and exits 1 on a problem |
| `review DIR [--open]` | Writes `DIR/review.html` to compare the `DIR/<style>/` sets by ear |
| `list` | The five sounds and their duration limits |

The same options write the same samples every time.

## The sounds

| Sound | Shape | Limit |
|---|---|---|
| `tap` | One short, soft click-tone | 150 ms |
| `toggle` | Two quick tones rising | 250 ms |
| `success` | Three tones rising (C6, E6, G6) | 600 ms |
| `error` | Two low tones falling, duller edge | 600 ms |
| `notify` | One bell tone with a long tail | 1 s |

`soft` is the default. `crisp` is brighter and a little shorter.

## Outputs

A small set of WAV, OGG and MP3 files. The default set is about 165 KB of WAV, and each OGG and MP3 is 1 to 6 KB. `check` fails a file over 100 KB (WAV) or 20 KB (OGG, MP3). Peak level is -3 dBFS unless you pass `--peak-db`, and never above -1 dBFS.

If your ffmpeg has no `libvorbis`, the OGG files are Opus in an Ogg container. Not every player that handles OGG Vorbis handles Ogg Opus, so ship the MP3 as the fallback.

## What the guidelines say

Apple's Human Interface Guidelines and Material give principles, not numbers, for interface sound:

- Never make sound the only cue. Pair it with a visual or haptic change, because people silence their devices or use VoiceOver ([Apple HIG, Feedback](https://developer.apple.com/design/human-interface-guidelines/feedback)).
- Respect the silent switch and let people turn nonessential sounds off ([Apple HIG, Playing audio](https://developer.apple.com/design/human-interface-guidelines/playing-audio)).
- Tie each sound to a specific element, and match its weight to the interaction's importance ([Material, Applying sound to UI](https://m2.material.io/design/sound/applying-sound-to-ui.html)).
- Silence is part of the design: not every action needs a sound ([Material, About sound](https://m2.material.io/design/sound/about-sound.html)).

The duration, peak and size limits on this page are this skill's own defaults, not figures from either guideline.

## Review page

To choose between styles by ear, generate each style into its own folder under one run folder, then build the page:

```sh
for st in soft crisp; do python3 $S generate --out out/sounds/$st --style $st; done
python3 $S review out/sounds --open
```

`review DIR` writes `DIR/review.html`: a sound × style grid with each file's length, peak, size per format and `check` result. It is one static file that works opened from disk, with no server or network. Audio is linked by relative path, never embedded. In the page you play each sound (wav, ogg or mp3), pick one style per sound, add notes, A/B two cells, and copy one instruction back, such as `use style=soft for tap and toggle; error (soft): 3 dB quieter`. Picks and notes stay in the browser's localStorage, so rebuilding the page keeps them.
