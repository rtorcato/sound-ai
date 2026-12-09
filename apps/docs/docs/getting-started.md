---
sidebar_position: 2
title: Install
---

# Install

:::caution Planned
No sound-ai skill has shipped yet. This page describes the planned behaviour, taken from the [scope spike](https://github.com/rtorcato/sound-ai/issues/6). Nothing here has been run or benchmarked.
:::

## What you need

- [ffmpeg](https://ffmpeg.org/) on your `PATH`
- Python 3
- An agent that reads `SKILL.md` skills, such as Claude Code

Model downloads happen on first use, never in CI.

## Install the skills

Once skills ship, install them straight from GitHub:

```sh
npx skills add rtorcato/sound-ai
```

or one at a time:

```sh
npx skills add rtorcato/sound-ai --skill audio-cleanup
```

Each skill is a folder you can also copy on its own into your agent's skills directory.

Want one command that lists the scripts and checks your setup? The [`sound-ai` command](./cli.md) is optional; the skills never need it.

## Check your setup

```sh
ffmpeg -version
python3 --version
```

## Next

Pick a [guide](./guides/podcast-episode.md) or read a skill page, starting with [`audio-cleanup`](./skills/audio-cleanup.md).
