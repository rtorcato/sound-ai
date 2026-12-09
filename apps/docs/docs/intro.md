---
slug: /
sidebar_position: 1
title: Introduction
---

# sound-ai

Voices, transcripts and clean audio, produced by your agent. sound-ai is a set of agent skills for audio work. It is built for Claude and meant to work with any agent that reads `SKILL.md` skills.

:::caution Planned
No sound-ai skill has shipped yet. This page describes the planned behaviour, taken from the [scope spike](https://github.com/rtorcato/sound-ai/issues/6). Nothing here has been run or benchmarked.
:::

## Skills

| Skill | What it does | Stage |
|---|---|---|
| [`transcribe`](./skills/transcribe.md) | Audio or video to text, SRT, VTT and word-timed JSON | v1, planned |
| [`voice`](./skills/voice.md) | Text or a script file to speech, through one CLI over several engines | v1, planned |
| [`audio-cleanup`](./skills/audio-cleanup.md) | Denoise, loudness, trim silence, convert, measure | v1, planned |
| [`ui-sounds`](./skills/ui-sounds.md) | Short interface sounds built from tones, no model | v1, with an offline review page |

To compare outputs by ear, open the [Review page](./review.md): one offline page for `ui-sounds` styles and `voice` takes, with picks you copy back to your agent.

Music, sound effects and stem separation are later. Most good weights for them are non-commercial or revenue-capped, so they wait until the licences are sorted.

## The command line

Want one command for it all? Install the optional `sound-ai` command, then check your machine:

```sh
uv tool install git+https://github.com/rtorcato/sound-ai
sound-ai doctor
```

It maps one subcommand to each skill: `sound-ai voice`, `transcribe`, `clean`, `ui-sounds`, plus `doctor`. See [The `sound-ai` command](./cli.md) for every option. The skills work without it.

## Principles

- **Local first.** Defaults are local models with permissive licences. A hosted engine runs only when you name it.
- **Private by default.** Transcripts of private recordings stay on your machine.
- **Synthetic voices are labelled.** Voice cloning needs the speaker's consent, and never of a public figure.
- **Your original is never overwritten.**

## Guides

- [Cleaning up a podcast episode](./guides/podcast-episode.md)
- [Voice notes to Markdown](./guides/voice-notes.md)
- [Narrating a video-ai video](./guides/narrate-video.md)
