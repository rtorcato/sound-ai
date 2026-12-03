---
sidebar_position: 4
title: ui-sounds
---

# ui-sounds

Short interface sounds for apps: tap, toggle, success, error and notify.

**Stage:** next, planned. **Runs on:** nothing but Python and ffmpeg. The sounds are built from tones and noise envelopes, so there is no model and no licence risk.

:::caution Planned
No sound-ai skill has shipped yet. This page describes the planned behaviour, taken from the [scope spike](https://github.com/rtorcato/sound-ai/issues/6). Nothing here has been run or benchmarked.
:::

## Install

```sh
npx skills add rtorcato/sound-ai --skill ui-sounds
```

## Ask for it

```text
Make a UI sound set for the app: tap, toggle, success, error, notify. Short and soft.
```

## Outputs

- A small set of WAV, OGG and MP3 files
- A preview page to listen to them

Volume, length and format rules will follow Apple HIG and Material sound guidance.
