---
sidebar_position: 5
title: Review page
---

# Review page

Choosing a sound or a voice is a listening job. The review page puts every candidate in one grid, so you can play them, pick one, add notes, and hand the choice back to your agent as a single instruction.

`ui-sounds` and `voice` both build it. It is made by the skill's script, not hosted anywhere.

![The ui-sounds review page: a grid of five sounds by two styles, with each cell's waveform, length, peak, size and check result, a sound list on the left and the selected cell on the right](../static/img/review/ui-sounds-grid.png)

The ui-sounds page for a `soft` and a `crisp` run. Each row is a sound, each column a style, and the left list shows how many are picked. The bar above the grid sets the format that plays and whether waveforms share one time scale.

## ui-sounds: compare styles

Generate each style into its own folder under one run folder, then build the page:

```sh
S=skills/ui-sounds/scripts/ui_sounds.py
for st in soft crisp; do python3 $S generate --out out/sounds/$st --style $st; done
python3 $S review out/sounds --open
```

`review DIR` writes `DIR/review.html`, a grid of sounds by styles built from the `DIR/<style>/` folders. Each cell shows the file's length, peak, size per format and the `check` result. `--open` opens the page in your browser.

In the page you play each sound (wav, ogg or mp3), pick one style per sound, add notes, and A/B two cells. The instruction you copy back looks like `use style=soft for tap and toggle; error (soft): 3 dB quieter`.

![The A/B view with tap crisp as A and tap soft as B, side by side with the same measurements, and a note typed in the side panel](../static/img/review/ui-sounds-ab-note.png)

Here `tap` has one pick (`crisp`), a note on `soft`, and the two cells open in A/B. The A/B view puts both measurements side by side, and `Tab` swaps sides while playing. The side panel holds the pick, the note and quick chips such as "3 dB quieter".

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

![The voice review page: two takes of one line, each tagged SYNTHETIC, with the picked voice's engine and licence in the side panel](../static/img/review/voice-synthetic.png)

The voice page for one line spoken by two `say` voices. Every take carries the SYNTHETIC tag, and the side panel shows the engine and licence of the picked voice.

## The instruction you copy back

![The instruction panel listing one change and the text that Copy the instruction puts on the clipboard](../static/img/review/copy-instruction.png)

Every pick and note is turned into one plain-text instruction at the bottom of the page. **Copy the instruction** puts it on the clipboard, ready to paste into your agent's chat. It names the run folder and the files, and ends with the command that rebuilds the page.

## How the page behaves

- **One static file.** `review.html` works opened from disk, with no server and no network. Audio is linked by relative path, never embedded, so keep the page next to its audio when you move the folder.
- **Picks and notes are kept in the browser.** They live in localStorage, one entry per run folder, so rebuilding the page keeps them. Clearing the site data for the page clears them.
- **Copy the instruction back.** The page ends in one instruction for your agent. Copy it and paste it into the conversation. The page does not change any files itself.
- **Voices are tagged SYNTHETIC.** Every row on a voice page carries the tag, and the copied instruction keeps the "label it as synthetic" line.
