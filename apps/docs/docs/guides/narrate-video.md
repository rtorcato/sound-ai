---
sidebar_position: 3
title: Narrating a video-ai video
---

# Narrating a video-ai video

[video-ai](https://github.com/rtorcato/video-ai) narrates a video with its `video-voice` skill, which has an engine slot. sound-ai's `voice` is meant to plug into it with no change to video-ai.

:::caution Planned
No sound-ai skill has shipped yet. This page describes the planned behaviour, taken from the [scope spike](https://github.com/rtorcato/sound-ai/issues/6). Nothing here has been run or benchmarked.
:::

**Skills used:** [`voice`](../skills/voice.md), [`transcribe`](../skills/transcribe.md)

## 1. Write the beats

`beats.json` lists the lines. video-ai owns beats, retiming and the final mix.

## 2. Narrate with sound-ai

```sh
python3 voice.py narrate beats.json voice/ \
  --engine cmd --engine-cmd "sound-voice --engine kokoro --text-file {text_file} --out {out}"
```

## 3. Retime from a recorded take (optional)

`transcribe` writes whisper.cpp-compatible JSON, which `video-voice retime` reads:

```sh
python3 voice.py retime beats.json --take take.wav --transcript "$(sound-transcribe take.wav --format whisper-json)"
```

## 4. Mix

video-ai mixes and masters the muxed video, because loudness must be set after muxing.

The `sound-voice` and `sound-transcribe` commands above are the planned names and may change when the skills ship.
