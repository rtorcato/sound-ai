---
sidebar_position: 5
title: Review page
---

# Review page

Choosing a sound or a voice is a listening job. The review page puts every candidate in one grid, so you can play them, pick one, add notes, and hand the choice back to your agent as a single instruction.

`ui-sounds` and `voice` both build it. It is made by the skill's script, not hosted anywhere.

## ui-sounds: compare styles

Generate each style into its own folder under one run folder, then build the page:

```sh
S=skills/ui-sounds/scripts/ui_sounds.py
for st in soft crisp; do python3 $S generate --out out/sounds/$st --style $st; done
python3 $S review out/sounds --open
```

`review DIR` writes `DIR/review.html`, a grid of sounds by styles built from the `DIR/<style>/` folders. Each cell shows the file's length, peak, size per format and the `check` result. `--open` opens the page in your browser.

In the page you play each sound (wav, ogg or mp3), pick one style per sound, add notes, and A/B two cells. The instruction you copy back looks like `use style=soft for tap and toggle; error (soft): 3 dB quieter`.

A flat folder, with sounds directly in `DIR`, is an error that says how to lay it out. See [`ui-sounds`](./skills/ui-sounds.md).

## voice: compare voices

`compare` speaks one line in several voices and writes the page next to the takes. `review` rebuilds the page after you add or replace takes:

```sh
S=skills/voice/scripts/voice.py
python3 $S compare --text "Your export is ready." --voices say:Daniel,say:Samantha,kokoro:af_heart --out-dir out/voice --open
python3 $S review out/voice --open
```

Each take is `DIR/<engine>-<voice>.wav`, and `DIR/voices.json` records the line, engine, voice, licence and language. Audio in the folder that `compare` did not write is listed with the licence "unknown: check it before publishing".

In the page you play each take, pick one voice, add notes, and A/B two takes. The instruction you copy back names the voice, its engine and licence, and says to label it as synthetic wherever it is published. See [`voice`](./skills/voice.md).

## How the page behaves

- **One static file.** `review.html` works opened from disk, with no server and no network. Audio is linked by relative path, never embedded, so keep the page next to its audio when you move the folder.
- **Picks and notes are kept in the browser.** They live in localStorage, one entry per run folder, so rebuilding the page keeps them. Clearing the site data for the page clears them.
- **Copy the instruction back.** The page ends in one instruction for your agent. Copy it and paste it into the conversation. The page does not change any files itself.
- **Voices are tagged SYNTHETIC.** Every row on a voice page carries the tag, and the copied instruction keeps the "label it as synthetic" line.
