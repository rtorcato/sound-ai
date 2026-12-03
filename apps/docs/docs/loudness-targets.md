---
sidebar_position: 10
title: Loudness targets
---

# Loudness targets

Loudness is measured in LUFS (integrated) with a true-peak ceiling in dBTP. `audio-cleanup` measures first, then applies a two-pass `loudnorm` so the result lands on the target.

| Where it goes | Integrated | True peak |
|---|---|---|
| Podcasts | -16 LUFS | -1 dBTP |
| Web and video | -14 LUFS | -1 dBTP |

:::caution Planned
No sound-ai skill has shipped yet. This page describes the planned behaviour, taken from the [scope spike](https://github.com/rtorcato/sound-ai/issues/6). Nothing here has been run or benchmarked.
:::

## Why two passes

The first pass measures the file. The second applies a linear gain from those numbers, which keeps the dynamics instead of squashing them.

```sh
# pass 1: measure
ffmpeg -i in.wav -af loudnorm=I=-16:TP=-1:LRA=11:print_format=json -f null -
# pass 2: apply with the measured values and linear=true
```
