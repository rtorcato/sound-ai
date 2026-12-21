---
sidebar_position: 3
title: Narrating a video-ai video
---

# Narrating a video-ai video

[video-ai](https://github.com/rtorcato/video-ai) narrates a video with its `video-voice` skill, which has an engine slot. sound-ai's `voice` is meant to plug into it with no change to video-ai.

**Skills used:** [`voice`](../skills/voice.md), [`transcribe`](../skills/transcribe.md)

## 1. Write the beats

`beats.json` lists the lines. video-ai owns beats, retiming and the final mix.

## 2. Narrate with sound-ai

```sh
python3 voice.py narrate beats.json voice/ \
  --engine cmd --engine-cmd "python3 /path/to/sound-ai/skills/voice/scripts/voice.py --engine kokoro --text-file {text_file} --out {out}"
```

## 3. Retime from a recorded take (optional)

Run [`transcribe`](../skills/transcribe.md) on the take to get a JSON transcript with word timings:

```sh
python3 skills/transcribe/scripts/transcribe.py take.wav --formats json
```

Then pass that file to `video-voice retime` in video-ai. See the video-ai docs for its arguments.

## 4. Mix

video-ai mixes and masters the muxed video, because loudness must be set after muxing.
