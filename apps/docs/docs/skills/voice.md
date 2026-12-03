---
sidebar_position: 2
title: voice
---

# voice

Text, or a script file, to speech. One CLI over several engines.

**Stage:** v1, planned. **Engines:** Kokoro-82M (default), macOS `say` (zero-install fallback), Piper (run as a separate process), and an optional ZONOS3 Voice Studio.

:::caution Planned
No sound-ai skill has shipped yet. This page describes the planned behaviour, taken from the [scope spike](https://github.com/rtorcato/sound-ai/issues/6). Nothing here has been run or benchmarked.
:::

## Install

```sh
npx skills add rtorcato/sound-ai --skill voice
```

## Ask for it

```text
Narrate script.md in a calm voice and save it as narration.wav.
```

## Engines

| Engine | Notes |
|---|---|
| Kokoro-82M | Apache-2.0, runs on a Mac and on CPU. The default |
| macOS `say` | Always there on a Mac |
| Piper | GPL-3.0, so it is called as a subprocess and never bundled. Check each voice's licence |
| ZONOS3 | Optional, off by default. The skill checks it is running and never starts it |
| Hosted engines | Only when you name one. Keys come from the environment |

## For video-ai

`voice` accepts `--text-file` and `--out`, writes wav, aiff or mp3, and exits non-zero on failure, so it fits video-ai's `--engine cmd` slot. See [Narrating a video-ai video](../guides/narrate-video.md).

## Rules

- Every voice is labelled as synthetic in the reply.
- Voice cloning only with the speaker's consent, and never of a public figure.
